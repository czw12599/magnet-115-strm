"""115-STRM 模块：选目录树生成 STRM（源自 115-strm-auto）。"""

import hashlib
import json
import os
import re
import threading
import time
from datetime import datetime, timedelta
import urllib.parse
import urllib.request
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

ALIST_MOUNT = "/" + os.getenv("ALIST_MOUNT", "/115").strip("/")
# AList 地址/账号：环境变量作默认值，页面保存的配置（/data/alist.json）优先。
# 页面填用户名密码后只存换到的令牌，不存密码原文。
_CFG_FILE = Path(os.getenv("DATA_DIR", "/data")) / "alist.json"
_cfg = {"url": os.getenv("ALIST_URL", "").rstrip("/"),
        "username": "",
        "token": os.getenv("ALIST_TOKEN", "").strip()}
try:
    _saved = json.loads(_CFG_FILE.read_text(encoding="utf-8"))
    for _k in ("url", "username", "token"):
        if _saved.get(_k):
            _cfg[_k] = str(_saved[_k]).strip()
    _cfg["url"] = _cfg["url"].rstrip("/")
except Exception:
    pass


def alist_url() -> str:
    return _cfg["url"]


def alist_token() -> str:
    return _cfg["token"]


def _save_cfg() -> None:
    _CFG_FILE.parent.mkdir(parents=True, exist_ok=True)
    _CFG_FILE.write_text(json.dumps(_cfg, ensure_ascii=False), encoding="utf-8")
    try:
        os.chmod(_CFG_FILE, 0o600)
    except Exception:
        pass

STRM_DIR = os.getenv("STRM_DIR", "/strm")
INTERVAL_MIN = int(os.getenv("INTERVAL_MIN", "0"))  # 0=不定时，面板手动生成
EXCLUDE_LEVELS = int(os.getenv("EXCLUDE_LEVELS", "1"))
DELETE_ABSENT = os.getenv("DELETE_ABSENT", "1") not in ("0", "false", "no")
MEDIA_EXTENSIONS = {
    e.strip().lower().lstrip(".")
    for e in os.getenv(
        "MEDIA_EXTENSIONS",
        "mp4,mkv,avi,mov,wmv,flv,webm,mpg,mpeg,vob,iso,ts,m2ts,"
        "mp3,flac,wav,aac,ogg,wma,m4a,ape",
    ).split(",")
    if e.strip()
}

_last_tree_key = ""
_state = {"last_sync": "", "last_result": "尚未同步", "tree": "", "running": False}

# 自动任务：设置/上次检查/下次运行/目录树指纹都存数据卷，更新镜像不丢。
_AUTO_FILE = Path(os.getenv("DATA_DIR", "/data")) / "strm_auto.json"
_auto = {"enabled": False, "mode": "interval", "interval_hours": 6,
         "daily_time": "03:00", "last_check": "", "last_result": "",
         "next_run": 0, "fingerprint": ""}
try:
    _saved_auto = json.loads(_AUTO_FILE.read_text(encoding="utf-8"))
    for _k in _auto:
        if _k in _saved_auto:
            _auto[_k] = _saved_auto[_k]
except Exception:
    pass
_last_tree_key = str(_auto.get("fingerprint") or "")


def _save_auto() -> None:
    _AUTO_FILE.parent.mkdir(parents=True, exist_ok=True)
    _AUTO_FILE.write_text(json.dumps(_auto, ensure_ascii=False),
                          encoding="utf-8")


def _compute_next_run(now: float | None = None) -> float:
    now = time.time() if now is None else now
    if _auto["mode"] == "daily":
        try:
            hh, mm = (int(x) for x in str(_auto["daily_time"]).split(":"))
        except Exception:
            hh, mm = 3, 0
        target = datetime.fromtimestamp(now).replace(
            hour=hh, minute=mm, second=0, microsecond=0)
        if target.timestamp() <= now:
            target += timedelta(days=1)
        return target.timestamp()
    return now + max(1, int(_auto["interval_hours"])) * 3600


def _auto_status() -> dict:
    nxt = float(_auto.get("next_run") or 0)
    return {"enabled": bool(_auto["enabled"]), "mode": _auto["mode"],
            "interval_hours": int(_auto["interval_hours"]),
            "daily_time": str(_auto["daily_time"]),
            "last_check": _auto["last_check"],
            "last_result": _auto["last_result"],
            "next_run": (time.strftime("%Y-%m-%d %H:%M", time.localtime(nxt))
                         if _auto["enabled"] and nxt else "")}


def log(msg: str) -> None:
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)


def http_json(url: str, payload: dict) -> dict:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json",
                 **({"Authorization": alist_token()} if alist_token() else {})},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8", "replace"))


def http_get(url: str) -> bytes:
    req = urllib.request.Request(
        url,
        headers={"Authorization": alist_token()} if alist_token() else {},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return resp.read()


def list_dir(path: str) -> list[dict]:
    data = http_json(f"{alist_url()}/api/fs/list",
                     {"path": path, "refresh": True})
    if data.get("code") != 200:
        raise RuntimeError(f"AList 列目录失败（{path}）：{data.get('message')}")
    return (data.get("data") or {}).get("content") or []


def find_tree_candidates() -> list[str]:
    """根目录+二级文件夹里全部目录树相对路径，最新在前。"""
    """在挂载根目录及其二级文件夹里找最新的一份 *_目录树.txt，返回相对路径。"""
    candidates: list[tuple[str, dict]] = []

    def collect(prefix: str, items: list[dict]) -> None:
        for it in items:
            name = str(it.get("name", ""))
            if not it.get("is_dir") and name.endswith("目录树.txt"):
                candidates.append((f"{prefix}/{name}" if prefix else name, it))

    root_items = list_dir(ALIST_MOUNT)
    collect("", root_items)
    for it in root_items:
        if it.get("is_dir"):
            sub = str(it.get("name", ""))
            try:
                collect(sub, list_dir(f"{ALIST_MOUNT}/{sub}"))
            except Exception as exc:
                log(f"列二级文件夹 {sub} 失败，跳过：{exc}")
    if not candidates:
        return []

    def sort_key(pair: tuple[str, dict]) -> tuple:
        _rel, it = pair
        digits = re.findall(r"\d{8,}", str(it.get("name", "")))
        return (digits[-1] if digits else "", str(it.get("modified", "")))

    candidates.sort(key=sort_key, reverse=True)
    return [rel for rel, _it in candidates]


def find_latest_tree() -> str | None:
    found = find_tree_candidates()
    return found[0] if found else None


def parse_tree(text: str) -> list[str]:
    """解析 115 目录树，返回全部条目的相对路径列表。"""
    paths: list[str] = []
    stack: list[str] = []
    for raw in text.splitlines():
        line = raw.lstrip("\ufeff").strip()
        if not line:
            continue
        depth = line.count("|")
        name = line.split("|-")[-1].strip()
        if not name:
            continue
        while len(stack) > depth:
            stack.pop()
        if len(stack) == depth and stack:
            stack.pop()
        stack.append(name)
        paths.append("/".join(stack))
    return paths


def sync_once(tree_name: str | None = None, force: bool = False) -> None:
    global _last_tree_key
    tree_name = tree_name or find_latest_tree()
    if not tree_name:
        _state["last_result"] = (f"没找到目录树文件，请先在 115 里生成一份"
                                 f"放到 {ALIST_MOUNT}")
        log(_state["last_result"])
        return
    url = (f"{alist_url()}/d" + urllib.parse.quote(ALIST_MOUNT) + "/"
           + urllib.parse.quote(tree_name))  # 中文路径必须编码
    raw = http_get(url)
    key = hashlib.sha256(raw).hexdigest()
    if key == _last_tree_key and not force:
        _state["last_result"] = "目录树未变化，已跳过同步"
        _state["tree"] = tree_name
        log(f"目录树未变化（{tree_name}），已跳过同步")
        return
    text = None
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff") or b"\x00" in raw[:200]:
        text = raw.decode("utf-16", "replace")
    for enc in (() if text else ("utf-8-sig", "gb18030", "utf-8")):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        text = raw.decode("utf-8", "replace")
    paths = parse_tree(text)
    generated: set[str] = set()
    count = 0
    for path in paths:
        parts = path.split("/")
        if len(parts) <= EXCLUDE_LEVELS:
            continue
        rel = "/".join(parts[EXCLUDE_LEVELS:])
        ext = rel.rsplit(".", 1)[-1].lower() if "." in rel else ""
        if ext not in MEDIA_EXTENSIONS:
            continue
        strm_path = os.path.join(STRM_DIR, rel + ".strm")
        os.makedirs(os.path.dirname(strm_path), exist_ok=True)
        content = (f"{alist_url()}/d" + urllib.parse.quote(ALIST_MOUNT)
                   + "/" + urllib.parse.quote(rel))
        old = ""
        if os.path.exists(strm_path):
            with open(strm_path, encoding="utf-8") as f:
                old = f.read()
        if old != content:
            with open(strm_path, "w", encoding="utf-8") as f:
                f.write(content)
            count += 1
        generated.add(os.path.abspath(strm_path))
    deleted = 0
    if DELETE_ABSENT and os.path.isdir(STRM_DIR):
        for root, _dirs, files in os.walk(STRM_DIR, topdown=False):
            for fn in files:
                if fn.endswith(".strm"):
                    full = os.path.abspath(os.path.join(root, fn))
                    if full not in generated:
                        os.remove(full)
                        deleted += 1
            if root != STRM_DIR and not os.listdir(root):
                os.rmdir(root)
    _last_tree_key = key
    _auto["fingerprint"] = key
    try:
        _save_auto()
    except Exception:
        pass
    msg = (f"已同步 {tree_name}：解析 {len(paths)} 条，"
           f"共 {len(generated)} 个 STRM，"
           f"新建/更新 {count}，删除 {deleted}")
    _state.update(last_sync=time.strftime("%Y-%m-%d %H:%M:%S"),
                  last_result=msg, tree=tree_name)
    log(msg)



router = APIRouter()


class SyncBody(BaseModel):
    tree: str = ""


@router.get("/api/strm/status")
def strm_status() -> dict:
    return {"alist": alist_url(), "username": _cfg["username"],
            "has_token": bool(alist_token()), "mount": ALIST_MOUNT,
            "auto": _auto_status(), **_state}


class AlistBody(BaseModel):
    url: str = ""
    username: str = ""
    password: str = ""


@router.post("/api/strm/alist")
def strm_alist(body: AlistBody) -> dict:
    """保存 AList 地址+账号：登录换令牌并实测列挂载目录，成功才落盘。"""
    url = body.url.strip().rstrip("/")
    if url and "://" not in url:
        url = "http://" + url
    url = url or alist_url()
    username = body.username.strip()
    token = alist_token()
    try:
        if body.password:
            if not username:
                return {"ok": False, "message": "填了密码也要填用户名"}
            req = urllib.request.Request(
                f"{url}/api/auth/login",
                data=json.dumps({"username": username,
                                 "password": body.password}).encode(),
                headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8", "replace"))
            token = str((data.get("data") or {}).get("token") or "")
            if data.get("code") != 200 or not token:
                return {"ok": False,
                        "message": f"AList 登录失败：{data.get('message') or '未返回令牌'}"}
        req = urllib.request.Request(
            f"{url}/api/fs/list",
            data=json.dumps({"path": ALIST_MOUNT, "refresh": True}).encode(),
            headers={"Content-Type": "application/json",
                     **({"Authorization": token} if token else {})},
            method="POST")
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
        if data.get("code") != 200:
            return {"ok": False,
                    "message": f"连接测试失败（{ALIST_MOUNT}）：{data.get('message')}"}
    except Exception as exc:
        return {"ok": False, "message": f"连接失败：{exc}"}
    _cfg.update(url=url, username=username or _cfg["username"], token=token)
    try:
        _save_cfg()
    except Exception as exc:
        return {"ok": False, "message": f"测试通过但保存失败：{exc}"}
    return {"ok": True, "message": "已保存，AList 连接正常"}


@router.get("/api/strm/trees")
def strm_trees() -> dict:
    try:
        return {"trees": find_tree_candidates()}
    except Exception as exc:
        return {"trees": [], "message": f"读取失败：{exc}"}


@router.post("/api/strm/sync")
def strm_sync(body: SyncBody) -> dict:
    if _state["running"]:
        return {"ok": False, "message": "正在同步中，请稍等"}
    _state["running"] = True
    try:
        sync_once(body.tree or None, force=True)
        return {"ok": True, "message": _state["last_result"]}
    except Exception as exc:
        _state["last_result"] = f"同步失败：{exc}"
        return {"ok": False, "message": _state["last_result"]}
    finally:
        _state["running"] = False


def _auto_run_once() -> None:
    if _state["running"]:
        _auto["last_result"] = "上次同步还在进行，本次跳过"
    else:
        _state["running"] = True
        try:
            sync_once()
            _auto["last_result"] = _state["last_result"]
        except Exception as exc:
            _auto["last_result"] = f"自动同步失败：{exc}"
            _state["last_result"] = _auto["last_result"]
            log(_auto["last_result"])
        finally:
            _state["running"] = False
    _auto["last_check"] = time.strftime("%Y-%m-%d %H:%M")
    _auto["next_run"] = _compute_next_run()
    try:
        _save_auto()
    except Exception:
        pass


def _auto_loop() -> None:
    while True:
        try:
            if _auto["enabled"]:
                if not _auto.get("next_run"):
                    _auto["next_run"] = _compute_next_run()
                    _save_auto()
                elif time.time() >= float(_auto["next_run"]):
                    _auto_run_once()
        except Exception as exc:
            log(f"自动任务检查出错：{exc}")
        time.sleep(20)


threading.Thread(target=_auto_loop, daemon=True,
                 name="strm-auto").start()


class AutoBody(BaseModel):
    enabled: bool = False
    mode: str = "interval"
    interval_hours: int = 6
    daily_time: str = "03:00"


@router.post("/api/strm/auto")
def strm_auto(body: AutoBody) -> dict:
    mode = body.mode if body.mode in ("interval", "daily") else "interval"
    hours = body.interval_hours if body.interval_hours in (1, 2, 3, 4, 5, 6) else 6
    daily = body.daily_time.strip()
    if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", daily):
        daily = "03:00"
    _auto.update(enabled=bool(body.enabled), mode=mode,
                 interval_hours=hours, daily_time=daily)
    _auto["next_run"] = _compute_next_run() if body.enabled else 0
    try:
        _save_auto()
    except Exception as exc:
        return {"ok": False, "message": f"保存失败：{exc}"}
    if body.enabled:
        nxt = time.strftime("%Y-%m-%d %H:%M",
                            time.localtime(float(_auto["next_run"])))
        return {"ok": True, "message": f"自动任务已开启，下次运行 {nxt}",
                "auto": _auto_status()}
    return {"ok": True, "message": "自动任务已关闭", "auto": _auto_status()}


STRM_PAGE = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>magnet-115-strm · 115-STRM</title>
<link rel="icon" type="image/svg+xml" href="/favicon.ico">
<style>
:root{--blue:#2563eb;--ink:#0f172a;--muted:#64748b;--line:#e2e8f0;--bg:#eef2f7;
--radius:18px;--shadow:0 10px 30px rgba(15,23,42,.08),0 2px 6px rgba(15,23,42,.05)}
*{box-sizing:border-box}
body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;color:var(--ink);
background:radial-gradient(900px 420px at 85% -80px,rgba(6,182,212,.20),transparent 60%),
radial-gradient(800px 400px at -10% 0,rgba(37,99,235,.16),transparent 55%),var(--bg);min-height:100vh}
.wrap{max-width:860px;margin:0 auto;padding:28px 16px 56px}
.hero{position:relative;overflow:hidden;border-radius:24px;padding:28px 26px 24px;color:#fff;
background:linear-gradient(120deg,#1d4ed8 0%,#2563eb 45%,#0891b2 100%);
box-shadow:0 18px 40px rgba(37,99,235,.28);margin-bottom:18px}
.hero::after{content:"";position:absolute;right:-70px;top:-70px;width:230px;height:230px;border-radius:50%;background:rgba(255,255,255,.12)}
.hero-top{display:flex;align-items:center;gap:16px;position:relative;z-index:1}
.logo{width:58px;height:58px;flex:0 0 58px;border-radius:16px;background:rgba(255,255,255,.18);
border:1px solid rgba(255,255,255,.35);display:flex;align-items:center;justify-content:center;font-size:30px}
h1{font-size:25px;line-height:1.25;margin:0;font-weight:800;letter-spacing:.5px}
.ver{font-size:12px;font-weight:700;color:#0f172a;background:#fde68a;border-radius:999px;
padding:3px 10px;vertical-align:middle;margin-left:8px;white-space:nowrap}
.sub{color:rgba(255,255,255,.88);font-size:14px;margin-top:5px;line-height:1.6}
.tabs{display:flex;gap:10px;margin-bottom:16px}
.tabs a{flex:1;text-align:center;padding:12px;border-radius:12px;text-decoration:none;font-weight:600}
.tabs .on{background:linear-gradient(135deg,#2563eb,#0284c7);color:#fff;box-shadow:0 6px 16px rgba(37,99,235,.25)}
.tabs .off{background:#fff;color:#334155;border:1px solid #e2e8f0}
.card{background:#fff;border:1px solid rgba(226,232,240,.9);border-radius:var(--radius);
padding:20px 20px 18px;margin-bottom:16px;box-shadow:var(--shadow)}
.card-head{display:flex;align-items:center;gap:10px;margin-bottom:14px}
.card-head .ic{width:34px;height:34px;border-radius:10px;display:flex;align-items:center;
justify-content:center;font-size:17px;background:#eff6ff}
.card-head h2{font-size:16.5px;margin:0;font-weight:700}
.card-head .desc{margin-left:auto;font-size:12.5px;color:var(--muted)}
.row{display:flex;justify-content:space-between;gap:16px;padding:10px 2px;
border-bottom:1px solid #f1f5f9;font-size:14.5px}
.row span{color:var(--muted);flex:none}
.row b{font-weight:500;text-align:right;word-break:break-all}
label{display:block;font-size:13.5px;font-weight:600;color:#334155;margin:16px 0 7px}
input[type="text"],input[type="password"]{width:100%;padding:12px 14px;font-size:15px;border:1.5px solid #cbd5e1;border-radius:12px;outline:none;background:#f8fafc}
input:focus{border-color:var(--blue);background:#fff;box-shadow:0 0 0 4px rgba(37,99,235,.14)}
select{width:100%;padding:12px 14px;font-size:15px;border:1.5px solid #cbd5e1;border-radius:12px;
outline:none;background:#f8fafc}
select:focus{border-color:var(--blue);background:#fff;box-shadow:0 0 0 4px rgba(37,99,235,.14)}
button{background:linear-gradient(120deg,var(--blue),#0284c7);color:#fff;border:0;border-radius:11px;
padding:12px 22px;font-size:15px;font-weight:600;cursor:pointer;width:100%;margin-top:14px;
box-shadow:0 6px 16px rgba(37,99,235,.25);transition:.15s}
button:hover:not(:disabled){transform:translateY(-1px)}
button:disabled{background:#94a3b8;box-shadow:none;cursor:wait}
.switch{margin-left:auto;display:flex;align-items:center;gap:9px;font-size:13.5px;font-weight:600;color:#334155;cursor:pointer}
.sw{width:50px;height:28px;border-radius:999px;background:#cbd5e1;position:relative;flex:none;transition:.15s}
.sw::after{content:"";position:absolute;left:3px;top:3px;width:22px;height:22px;border-radius:50%;background:#fff;box-shadow:0 1px 4px rgba(0,0,0,.25);transition:.15s}
.sw.on{background:linear-gradient(120deg,#2563eb,#0284c7)}
.sw.on::after{left:25px}
.seg{display:flex;background:#f1f5f9;border:1px solid #e2e8f0;border-radius:12px;padding:4px;gap:4px}
.seg div{flex:1;text-align:center;padding:10px;border-radius:9px;font-size:14.5px;font-weight:600;color:#64748b;cursor:pointer}
.seg .on{background:#fff;color:#2563eb;box-shadow:0 2px 8px rgba(15,23,42,.10)}
.cols{display:flex;gap:14px}
.cols>div{flex:1;min-width:0}
.dim{opacity:.45}
input[type="time"]{width:100%;padding:12px 14px;font-size:15px;border:1.5px solid #cbd5e1;border-radius:12px;outline:none;background:#f8fafc}
.hint{font-size:13px;color:var(--muted);line-height:1.7;margin-top:12px}
#autoMsg{margin-top:12px;font-size:14px;color:#2563eb;min-height:20px;line-height:1.6}
#msg{margin-top:14px;font-size:14px;color:#2563eb;min-height:20px;line-height:1.6}
.footer{text-align:center;color:#94a3b8;font-size:12.5px;margin-top:6px;line-height:1.7}
.footer a{color:#2563eb;text-decoration:none}
@media (max-width:560px){.wrap{padding:16px 10px 40px}.hero{padding:22px 18px 18px;border-radius:20px}
h1{font-size:21px}.logo{width:48px;height:48px;flex-basis:48px;font-size:25px}.card{padding:16px 14px}}
__THEME_CSS__
.auto-row1{display:flex;gap:12px;align-items:center;margin-top:6px;flex-wrap:wrap}
.auto-row1 .seg{flex:1;min-width:280px;margin-top:0}
.auto-row1 select,.auto-row1 input[type=time]{width:190px;margin-top:0}
.auto-status{display:flex;flex-wrap:wrap;gap:8px 26px;margin-top:14px;padding:12px 15px;
background:#f8fafc;border:1px solid #e8eef6;border-radius:13px;font-size:13.5px;color:#94a3b8}
.auto-status b{color:#0f172a;font-weight:600}
.auto-foot{display:flex;align-items:center;gap:14px;margin-top:14px}
.auto-foot .hint{flex:1;margin-top:0}
.auto-foot button{width:auto;margin-top:0;padding:12px 30px;white-space:nowrap}
body[data-theme="dark"] .auto-status{background:#0b1120;border-color:#1e293b;color:#64748b}
body[data-theme="dark"] .auto-status b{color:#e2e8f0}
body[data-theme="orange"] .auto-status{background:#fffaf3;border-color:#fde2c4;color:#a1805f}
body[data-theme="orange"] .auto-status b{color:#3f2a17}
</style></head><body>
__TOPBAR__
__SIDEBAR__
<div class="wrap">
<div class="card">
<div class="card-head"><div class="ic">🔗</div><h2>AList 设置</h2>
<span class="desc" id="alistState">-</span></div>
<label>AList 地址</label>
<input type="text" id="alistUrl" placeholder="例如 http://192.168.1.100:5244">
<label>用户名</label>
<input type="text" id="alistUser" placeholder="AList 用户名" autocomplete="username">
<label>密码</label>
<input type="password" id="alistPass" placeholder="AList 密码" autocomplete="current-password">
<button id="alistBtn" onclick="saveAlist()">保存并测试连接</button>
<div id="alistMsg" style="margin-top:14px;font-size:14px;color:#2563eb;min-height:20px;line-height:1.6"></div>
</div>
<div class="card">
<div class="card-head"><div class="ic">⏰</div><h2>自动任务</h2>
<div class="switch" onclick="toggleAuto()"><span id="autoState">已关闭</span><div class="sw" id="autoSw"></div></div></div>
<div class="auto-row1">
<div class="seg"><div id="segInterval" class="on" onclick="setMode('interval')">每隔几小时</div><div id="segDaily" onclick="setMode('daily')">每天固定时间</div></div>
<select id="autoHours"><option value="1">每 1 小时</option><option value="2">每 2 小时</option><option value="3">每 3 小时</option><option value="4">每 4 小时</option><option value="5">每 5 小时</option><option value="6">每 6 小时</option></select>
<input type="time" id="autoTime" value="03:00" style="display:none">
</div>
<div class="auto-status">
<span>上次检查 <b id="autoLast">-</b></span>
<span>结果 <b id="autoResult">-</b></span>
<span>下次运行 <b id="autoNext">-</b></span>
</div>
<div class="auto-foot">
<div class="hint">到点自动找最新目录树，变了才同步生成 STRM，没变就跳过。设置存数据卷，更新镜像不丢。</div>
<button id="autoBtn" onclick="saveAuto()">保存设置</button>
</div>
<div id="autoMsg"></div>
</div>
<div class="card">
<div class="card-head"><div class="ic">🎬</div><h2>115-STRM 自动生成</h2>
<button id="syncBtn" onclick="syncNow()" style="width:auto;margin:0 0 0 auto;padding:9px 18px;font-size:14px">⟳ 立即同步</button></div>
<div class="row"><span>AList</span><b id="alist">-</b></div>
<div class="row"><span>115 挂载路径</span><b id="mount">-</b></div>
<div class="row"><span>当前目录树</span><b id="tree">-</b></div>
<div class="row"><span>上次同步</span><b id="last">-</b></div>
<div class="row"><span>结果</span><b id="result">-</b></div>
<label>选择目录树文件</label>
<select id="treeSel"></select>
<button id="btn" onclick="sync()">立即生成 STRM</button>
<div id="msg"></div>
</div>
<div class="footer">magnet-115-strm · <a href="https://github.com/czw12599/magnet-115-strm" target="_blank" rel="noopener">github.com/czw12599/magnet-115-strm</a></div>
</div>
</main>
</div>
<script>
async function refresh(){
  const j=await (await fetch('/api/strm/status')).json();
  alist.textContent=j.alist; mount.textContent=j.mount;
  if(!window._alistFilled){ window._alistFilled=true;
    alistUrl.value=j.alist||''; alistUser.value=j.username||''; }
  alistState.textContent=j.has_token?'已保存登录令牌':'未登录（访客模式）';
  alistPass.placeholder=j.has_token?'已保存，留空不改密码':'AList 密码';
  if(j.auto){ if(!window._autoFilled){ window._autoFilled=true;
      autoEnabled=!!j.auto.enabled; autoMode=j.auto.mode||'interval';
      autoHours.value=String(j.auto.interval_hours||6);
      autoTime.value=j.auto.daily_time||'03:00'; renderAuto(); }
    autoLast.textContent=j.auto.last_check||'-';
    autoResult.textContent=j.auto.last_result||'-';
    autoNext.textContent=j.auto.next_run||'-'; }
  tree.textContent=j.tree||'未同步'; last.textContent=j.last_sync||'-';
  result.textContent=j.last_result;
  btn.disabled=j.running; btn.textContent=j.running?'生成中…':'立即生成 STRM';
  syncBtn.disabled=j.running; syncBtn.textContent=j.running?'同步中…':'⟳ 立即同步';
}
async function loadTrees(){
  try{
    const j=await (await fetch('/api/strm/trees')).json();
    treeSel.innerHTML=j.trees.map(t=>'<option>'+t+'</option>').join('')
      ||'<option value="">没找到目录树文件</option>';
  }catch(e){ treeSel.innerHTML='<option value="">读取失败</option>'; }
}
async function saveAlist(){
  alistBtn.disabled=true; alistBtn.textContent='测试中…'; alistMsg.textContent='';
  try{
    const j=await (await fetch('/api/strm/alist',{method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({url:alistUrl.value,username:alistUser.value,password:alistPass.value})})).json();
    alistMsg.textContent=j.message;
    if(j.ok){ alistPass.value=''; window._alistFilled=false; loadTrees(); }
  }catch(e){ alistMsg.textContent='请求失败：'+e; }
  alistBtn.disabled=false; alistBtn.textContent='保存并测试连接';
  refresh();
}
async function syncNow(){
  syncBtn.disabled=true; syncBtn.textContent='同步中…'; msg.textContent='';
  try{
    const j=await (await fetch('/api/strm/sync',{method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({tree:''})})).json();
    msg.textContent=j.message;
  }catch(e){ msg.textContent='请求失败：'+e; }
  refresh(); loadTrees();
}
async function sync(){
  btn.disabled=true; btn.textContent='生成中…'; msg.textContent='';
  try{
    const j=await (await fetch('/api/strm/sync',{method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({tree:treeSel.value})})).json();
    msg.textContent=j.message;
  }catch(e){ msg.textContent='请求失败：'+e; }
  refresh();
}
let autoEnabled=false, autoMode='interval';
function renderAuto(){
  autoSw.className='sw'+(autoEnabled?' on':'');
  autoState.textContent=autoEnabled?'已开启':'已关闭';
  segInterval.className=autoMode==='interval'?'on':'';
  segDaily.className=autoMode==='daily'?'on':'';
  autoHours.style.display=autoMode==='interval'?'':'none';
  autoTime.style.display=autoMode==='daily'?'':'none';
}
function toggleAuto(){ autoEnabled=!autoEnabled; renderAuto(); }
function setMode(m){ autoMode=m; renderAuto(); }
async function saveAuto(){
  autoBtn.disabled=true; autoBtn.textContent='保存中…'; autoMsg.textContent='';
  try{
    const j=await (await fetch('/api/strm/auto',{method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({enabled:autoEnabled,mode:autoMode,
        interval_hours:parseInt(autoHours.value),daily_time:autoTime.value})})).json();
    autoMsg.textContent=j.message;
  }catch(e){ autoMsg.textContent='请求失败：'+e; }
  autoBtn.disabled=false; autoBtn.textContent='保存设置';
  refresh();
}

async function copyText(text){
  try{ await navigator.clipboard.writeText(text); return true; }catch(e){}
  try{ const ta=document.createElement('textarea'); ta.value=text;
    ta.style.position='fixed'; ta.style.opacity='0'; document.body.appendChild(ta);
    ta.select(); const ok=document.execCommand('copy'); ta.remove(); return ok;
  }catch(e){ return false; }
}
async function checkUpdate(){
  const info=document.getElementById('updateInfo');
  info.textContent='正在检查 …';
  try{
    const j=await (await fetch('/api/update-check')).json();
    if(!j.ok){ info.textContent='检查失败：'+(j.message||''); return; }
    if(!j.has_update){ info.textContent='已是最新版 v'+j.current; return; }
    const copied=await copyText(j.update_command);
    info.textContent='发现新版 v'+j.latest+'（当前 v'+j.current+'）'+
      (copied?'，拉取命令已复制':'，命令：'+j.update_command);
  }catch(e){ info.textContent='检查失败：'+e; }
}
document.getElementById('btnUpdate').onclick=checkUpdate;
refresh(); loadTrees(); setInterval(refresh,5000);
</script>__THEME_JS__</body></html>"""


@router.get("/strm", response_class=HTMLResponse)
def strm_page() -> str:
    from .main import APP_VERSION
    from .theme import SHELL_CSS, THEME_CSS, THEME_JS, sidebar_html, topbar_html
    return (STRM_PAGE.replace("__APP_VERSION__", APP_VERSION)
            .replace("__THEME_CSS__", THEME_CSS + SHELL_CSS)
            .replace("__TOPBAR__", topbar_html("🎬", update=True))
            .replace("__SIDEBAR__", sidebar_html("strm"))
            .replace("__THEME_JS__", THEME_JS)
            .replace("__APP_VERSION__", APP_VERSION))
