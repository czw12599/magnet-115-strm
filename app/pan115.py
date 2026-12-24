"""115 网盘扫码登录 + 文件夹浏览 + 云下载提交（beta）。

接口为 115 网页端非官方接口（参考 p115qrcode / 115helper 等开源项目
公开的端点说明后自行实现，未复制其代码）。随时可能因 115 改版失效，
失效时在面板日志里如实报错，不做绕过尝试；云下载弹验证码时同样
直接报失败。

登录凭据（cookie）只保存在数据卷 pan115.json（0600），不进仓库、
不写日志、不回传前端。扫码绑定电视端（tv）终端，避免顶掉用户
手机和网页端的登录。
"""

import asyncio
import json
import os
import re
import time
from pathlib import Path

import httpx

from . import config

APP = "tv"  # 电视端终端，低冲突，不顶手机/网页端
_QR_BASE = "https://qrcodeapi.115.com"
_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
       "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
_HEADERS = {"User-Agent": _UA, "Referer": "https://115.com/"}
_CFG_FILE = config.DATA_DIR / "pan115.json"
_QR_TTL = 240  # 二维码有效期（秒），过期自动换新


class Pan115Error(Exception):
    def __init__(self, message: str, stage: str = "pan115"):
        super().__init__(message)
        self.stage = stage


# ---------- 纯解析函数（方便离线测试） ----------

def parse_qr_token(payload: dict) -> dict:
    """token 接口响应 {state, data:{uid,time,sign}} -> {uid,time,sign}。"""
    if not isinstance(payload, dict) or not payload.get("state"):
        raise Pan115Error(f"获取二维码失败：{_err_text(payload)}", "qr")
    data = payload.get("data") or {}
    uid, sign = str(data.get("uid") or ""), str(data.get("sign") or "")
    if not uid or not sign or data.get("time") is None:
        raise Pan115Error("获取二维码失败：接口返回不完整", "qr")
    return {"uid": uid, "time": data["time"], "sign": sign}


def parse_qr_status(payload: dict) -> tuple[int, str]:
    """status 接口响应 -> (状态码, 说明)。0 等待 1 已扫 2 已登录 -1 过期 -2 取消。"""
    if not isinstance(payload, dict):
        return -99, "状态接口返回异常"
    data = payload.get("data") if isinstance(payload.get("data"), dict) else payload
    try:
        code = int(data.get("status", -99))
    except (TypeError, ValueError):
        code = -99
    return code, str(data.get("msg") or data.get("message") or "")


def extract_cookie(payload: dict) -> str:
    """登录结果响应 data.cookie {UID,CID,SEID,...} -> cookie 字符串。"""
    if not isinstance(payload, dict) or not payload.get("state", True):
        raise Pan115Error(f"115 登录失败：{_err_text(payload)}", "qr")
    data = payload.get("data") if isinstance(payload.get("data"), dict) else payload
    cookie = (data or {}).get("cookie") or {}
    if not isinstance(cookie, dict) or not cookie.get("UID"):
        raise Pan115Error("115 登录失败：接口未返回登录凭据", "qr")
    return "; ".join(f"{k}={v}" for k, v in cookie.items() if v)


def parse_folders(payload: dict) -> list[dict]:
    """webapi files 响应 -> [{name, cid}]，只留文件夹。"""
    if not isinstance(payload, dict) or not payload.get("state"):
        raise Pan115Error(f"读取 115 文件夹失败：{_err_text(payload)}", "folders")
    folders = []
    for item in payload.get("data") or []:
        if not isinstance(item, dict):
            continue
        fid = item.get("fid")
        # 文件夹没有 fid（或为 0），文件有 fid
        if fid not in (None, "", 0, "0"):
            continue
        cid = str(item.get("cid") or "")
        name = str(item.get("n") or item.get("name") or "")
        if cid and name:
            folders.append({"name": name, "cid": cid})
    return folders


def parse_items(payload: dict) -> list[dict]:
    """webapi files 响应 -> [{name, fid, cid, size, is_dir}]。

    文件项有 fid，大小在 s（个别接口为 fs/size）；文件夹无 fid，
    cid 是文件夹自身 id。字段做容错，拿不准的大小按 0 处理
    （0 大小不会被清理误删，见 cleanup_small_files）。
    """
    if not isinstance(payload, dict) or not payload.get("state"):
        raise Pan115Error(f"读取 115 文件列表失败：{_err_text(payload)}",
                          "folders")
    items = []
    for item in payload.get("data") or []:
        if not isinstance(item, dict):
            continue
        name = str(item.get("n") or item.get("fn")
                   or item.get("name") or "")
        if not name:
            continue
        fid = item.get("fid")
        is_dir = fid in (None, "", 0, "0")
        size = 0
        for key in ("s", "fs", "size"):
            try:
                size = int(item.get(key) or 0)
            except (TypeError, ValueError):
                size = 0
            if size:
                break
        items.append({
            "name": name,
            "fid": "" if is_dir else str(fid),
            "cid": str(item.get("cid") or ""),
            "size": size,
            "is_dir": is_dir,
        })
    return items


def match_torrent_folder(items: list[dict], torrent_name: str) -> dict | None:
    """在目标目录列表里找新建的种子文件夹：名字全等优先，
    其次前 16 字符前缀匹配（与迅雷版一致）。只认文件夹。"""
    if not torrent_name:
        return None
    dirs = [it for it in items if it.get("is_dir") and it.get("cid")]
    for it in dirs:
        if it["name"] == torrent_name:
            return it
    for it in dirs:
        if it["name"].startswith(torrent_name[:16]):
            return it
    return None


def plan_rename(files: list[dict], folder_name: str,
                threshold_bytes: int) -> list[tuple[str, str, str]]:
    """改名计划 [(fid, 旧名, 新名)]，规则与迅雷版一致：
    对象为大小>=阈值的文件（阈值 0 时全部）；单文件改成
    「文件夹名.扩展名」，多文件保留尾部分集号改成
    「文件夹名-序号.扩展名」。"""
    targets = [f for f in files
               if not f.get("is_dir") and f.get("fid")
               and int(f.get("size") or 0) >= threshold_bytes]
    plan: list[tuple[str, str, str]] = []
    used: set[str] = set()
    for idx, f in enumerate(
            sorted(targets, key=lambda x: str(x.get("name"))), 1):
        old_name = str(f.get("name") or "")
        stem, dot, ext = old_name.rpartition(".")
        if not dot:
            stem, ext = old_name, ""
        else:
            ext = "." + ext
        if len(targets) == 1:
            new_name = folder_name + ext
        else:
            m = re.search(r"[_\- ]?(\d{1,3})$", stem)
            num = m.group(1) if m else str(idx)
            new_name = f"{folder_name}-{num}{ext}"
        if new_name in used or old_name == new_name:
            continue
        used.add(new_name)
        plan.append((str(f["fid"]), old_name, new_name))
    return plan


def build_delete_payload(pid: str, fids: list[str]) -> dict:
    """rb/delete 表单：pid=所在文件夹 cid，fid[n]=要删的文件 id。
    这是移到回收站（可恢复），不是彻底删除。"""
    data = {"pid": str(pid or "0"), "ignore_warn": "1"}
    for i, fid in enumerate(fids):
        data[f"fid[{i}]"] = str(fid)
    return data


def build_rename_payload(plan: list[tuple[str, str, str]]) -> dict:
    """files/batch_rename 表单：files_new_name[fid]=新名。"""
    data = {"format": "json"}
    for fid, _old, new in plan:
        data[f"files_new_name[{fid}]"] = new
    return data


def parse_add_task(payload: dict) -> dict:
    """add_task_url 响应 -> {ok, message, info_hash}。"""
    if not isinstance(payload, dict):
        return {"ok": False, "message": "115 接口返回异常", "info_hash": ""}
    if payload.get("state"):
        return {"ok": True,
                "message": "已提交到 115 云下载，去 115 App 看下载进度",
                "info_hash": str(payload.get("info_hash") or "")}
    msg = _err_text(payload)
    if is_captcha(payload):
        msg = "115 要求输入验证码，beta 版暂不支持，请稍后重试或去 115 App 手动添加"
    return {"ok": False, "message": msg, "info_hash": ""}


def is_captcha(payload: dict) -> bool:
    text = json.dumps(payload, ensure_ascii=False).lower() if payload else ""
    return "验证码" in text or "captcha" in text or "911" in text


def _err_text(payload) -> str:
    if isinstance(payload, dict):
        for key in ("error_msg", "errmsg", "msg", "message", "error"):
            if payload.get(key):
                return str(payload[key])
        code = payload.get("errcode") or payload.get("errno") or payload.get("code")
        if code:
            return f"115 接口错误（代码 {code}）"
    return "115 接口返回异常"


def uid_from_cookie(cookie: str) -> str:
    m = re.search(r"(?:^|;\s*)UID=([^;]+)", cookie or "")
    if not m:
        return ""
    return m.group(1).split("_")[0].strip()


# ---------- 凭据存储（只进数据卷） ----------

def _load_cookie() -> str:
    try:
        saved = json.loads(_CFG_FILE.read_text(encoding="utf-8"))
        return str(saved.get("cookie") or "").strip()
    except Exception:
        return ""


def _save_cookie(cookie: str) -> None:
    _CFG_FILE.parent.mkdir(parents=True, exist_ok=True)
    _CFG_FILE.write_text(
        json.dumps({"cookie": cookie, "app": APP,
                    "saved_at": int(time.time())}, ensure_ascii=False),
        encoding="utf-8")
    try:
        os.chmod(_CFG_FILE, 0o600)
    except Exception:
        pass


def _clear_cookie() -> None:
    try:
        _CFG_FILE.unlink()
    except Exception:
        pass


class Pan115Client:
    def __init__(self) -> None:
        self._pending: dict | None = None  # 待扫码的 {uid,time,sign,created}

    def _http(self, timeout: float = 20) -> httpx.AsyncClient:
        return httpx.AsyncClient(timeout=timeout, follow_redirects=True,
                                 headers=_HEADERS)

    @property
    def has_cookie(self) -> bool:
        return bool(_load_cookie())

    # ----- 扫码登录 -----
    async def qr_start(self, force: bool = False) -> dict:
        if (not force and self._pending
                and time.time() - self._pending["created"] < _QR_TTL):
            return self._pending
        try:
            async with self._http() as http:
                resp = await http.get(f"{_QR_BASE}/api/1.0/web/1.0/token/")
                resp.raise_for_status()
                token = parse_qr_token(resp.json())
        except Pan115Error:
            raise
        except Exception as exc:
            raise Pan115Error(f"获取二维码失败：{exc}", "qr") from exc
        self._pending = {**token, "created": time.time()}
        return self._pending

    async def qr_png(self) -> bytes:
        pending = await self.qr_start()
        try:
            async with self._http() as http:
                resp = await http.get(
                    f"{_QR_BASE}/api/1.0/web/1.0/qrcode",
                    params={"uid": pending["uid"]})
                resp.raise_for_status()
                return resp.content
        except Exception as exc:
            raise Pan115Error(f"二维码图片获取失败：{exc}", "qr") from exc

    async def qr_poll(self) -> dict:
        """查一次扫码状态；确认登录后保存凭据。"""
        if not self._pending:
            return {"status": "idle", "message": "尚未生成二维码"}
        if time.time() - self._pending["created"] >= _QR_TTL:
            self._pending = None
            return {"status": "expired", "message": "二维码已过期，正在刷新"}
        pending = self._pending
        try:
            # status 是长轮询接口，超时按「还在等扫码」处理
            async with self._http(timeout=12) as http:
                resp = await http.get(
                    f"{_QR_BASE}/get/status/",
                    params={"uid": pending["uid"], "time": pending["time"],
                            "sign": pending["sign"]})
                code, msg = parse_qr_status(resp.json())
        except httpx.TimeoutException:
            return {"status": "waiting", "message": "等待扫码中"}
        except Exception as exc:
            return {"status": "error", "message": f"状态查询失败：{exc}"}
        if code == 0:
            return {"status": "waiting", "message": msg or "等待扫码中"}
        if code == 1:
            return {"status": "scanned", "message": "已扫码，请在手机上确认登录"}
        if code == -1:
            self._pending = None
            return {"status": "expired", "message": "二维码已过期，正在刷新"}
        if code == -2:
            self._pending = None
            return {"status": "canceled", "message": "已取消登录，可重新扫码"}
        if code != 2:
            return {"status": "error", "message": msg or f"扫码状态异常（{code}）"}
        # 已确认：换取登录凭据并绑定电视端终端
        try:
            async with self._http() as http:
                resp = await http.post(
                    f"{_QR_BASE}/app/1.0/{APP}/1.0/login/qrcode/",
                    data={"account": pending["uid"]})
                cookie = extract_cookie(resp.json())
        except Pan115Error:
            raise
        except Exception as exc:
            raise Pan115Error(f"115 登录失败：{exc}", "qr") from exc
        _save_cookie(cookie)
        self._pending = None
        return {"status": "logged_in", "message": "115 登录成功"}

    async def login_status(self) -> dict:
        cookie = _load_cookie()
        if not cookie:
            return {"logged_in": False, "detail": "未登录"}
        try:
            await self._files("0", limit=1, cookie=cookie)
            return {"logged_in": True, "detail": "已登录 115 网盘（电视端）"}
        except Pan115Error as exc:
            return {"logged_in": False,
                    "detail": f"登录可能已失效，请重新扫码（{exc}）"}
        except Exception as exc:
            return {"logged_in": False, "detail": f"状态检查失败：{exc}"}

    def logout(self) -> dict:
        _clear_cookie()
        self._pending = None
        return {"ok": True, "message": "已退出 115 登录，本地凭据已删除"}

    # ----- 文件夹 -----
    async def _files(self, cid: str, limit: int = 1000,
                     cookie: str | None = None) -> dict:
        cookie = cookie if cookie is not None else _load_cookie()
        if not cookie:
            raise Pan115Error("115 未登录，请先扫码登录", "login")
        async with self._http() as http:
            resp = await http.get(
                "https://webapi.115.com/files",
                params={"aid": 1, "cid": cid, "offset": 0, "limit": limit,
                        "show_dir": 1, "format": "json"},
                headers={"Cookie": cookie})
            resp.raise_for_status()
            return resp.json()

    async def list_folders(self, cid: str = "0") -> dict:
        try:
            payload = await self._files(str(cid or "0"))
        except Pan115Error:
            raise
        except Exception as exc:
            raise Pan115Error(f"读取 115 文件夹失败：{exc}", "folders") from exc
        return {"ok": True, "cid": str(cid or "0"),
                "folders": parse_folders(payload)}

    async def _post_form(self, url: str, data: dict, cookie: str) -> dict:
        async with self._http() as http:
            resp = await http.post(url, data=data,
                                   headers={"Cookie": cookie})
            resp.raise_for_status()
            return resp.json()

    async def cleanup_small_files(
        self, cid: str, torrent_name: str, threshold_bytes: int,
        rename_main: bool = False,
    ) -> dict:
        """转存成功后，进目标文件夹里新建的种子文件夹，删小文件+改名。

        语义镜像迅雷版：只动匹配到的种子文件夹内部文件，删走
        回收站（可恢复），绝不删文件夹本身、绝不动目标目录原有
        文件。单文件种子若不建文件夹、直接落文件到目标目录，
        匹配不到文件夹就跳过并说明，不冒险动目标目录。
        返回 {ok, deleted, renamed, note}。
        """
        cookie = _load_cookie()
        if not cookie:
            raise Pan115Error("115 未登录，请先扫码登录", "login")
        entry = None
        inner: list[dict] = []
        small: list[dict] = []
        found_at = None
        # 115 建文件夹可能比迅雷慢，最多等约 90 秒（18 次 × 5 秒）
        for attempt in range(18):
            items = parse_items(await self._files(str(cid or "0"),
                                                  cookie=cookie))
            entry = match_torrent_folder(items, torrent_name)
            if entry is not None:
                if found_at is None:
                    found_at = attempt
                inner = parse_items(await self._files(entry["cid"],
                                                      cookie=cookie))
                small = [f for f in inner
                         if not f["is_dir"] and f["fid"]
                         and 0 < f["size"] < threshold_bytes]
                # 与迅雷版一致：找到小文件或文件夹出现后又等了
                # 约 15 秒（文件列表应已齐）就动手
                if small or attempt - found_at >= 3:
                    break
            if attempt < 17:
                await asyncio.sleep(5)
        if entry is None:
            return {"ok": True, "deleted": [], "renamed": "",
                    "note": "没找到新建的种子文件夹（单文件种子可能"
                            "直接落在目标目录），跳过清理与改名"}
        renamed = ""
        if rename_main:
            plan = plan_rename(inner, entry["name"], threshold_bytes)
            if plan:
                payload = await self._post_form(
                    "https://webapi.115.com/files/batch_rename",
                    build_rename_payload(plan), cookie)
                if not (isinstance(payload, dict) and payload.get("state")):
                    raise Pan115Error(
                        f"115 改名失败：{_err_text(payload)}", "rename")
                renamed = "、".join(f"{old} → {new}"
                                     for _fid, old, new in plan)
        if not small:
            note = "种子里没有小于阈值的文件，无需清理"
            if renamed:
                note += f"；已改名：{renamed}"
            return {"ok": True, "deleted": [], "renamed": renamed,
                    "note": note}
        if renamed:
            await asyncio.sleep(1)  # 写接口之间留间隔，防 115 风控
        payload = await self._post_form(
            "https://webapi.115.com/rb/delete",
            build_delete_payload(entry["cid"],
                                 [f["fid"] for f in small]), cookie)
        if not (isinstance(payload, dict) and payload.get("state")):
            raise Pan115Error(
                f"115 清理小文件失败：{_err_text(payload)}", "cleanup")
        names = [f["name"] for f in small]
        note = f"已清理 {len(names)} 个小文件（已移到 115 回收站）"
        if renamed:
            note += f"；已改名：{renamed}"
        return {"ok": True, "deleted": names, "renamed": renamed,
                "note": note}

    # ----- 云下载 -----
    async def add_offline(self, magnet: str, cid: str) -> dict:
        cookie = _load_cookie()
        if not cookie:
            raise Pan115Error("115 未登录，请先扫码登录", "login")
        uid = uid_from_cookie(cookie)
        try:
            async with self._http() as http:
                # sign/time 是云下载接口要求的动态参数
                resp = await http.get(
                    "https://115.com/",
                    params={"ct": "offline", "ac": "space",
                            "_": int(time.time() * 1000)},
                    headers={"Cookie": cookie})
                space = resp.json()
                sign = space.get("sign") or (space.get("data") or {}).get("sign")
                stime = space.get("time") or (space.get("data") or {}).get("time")
                if not sign or stime is None:
                    raise Pan115Error(
                        f"获取 115 云下载签名失败：{_err_text(space)}", "pan115")
                resp = await http.post(
                    "https://115.com/web/lixian/",
                    params={"ct": "lixian", "ac": "add_task_url"},
                    data={"url": magnet, "savepath": "",
                          "wp_path_id": str(cid or "0"), "uid": uid,
                          "sign": sign, "time": stime},
                    headers={"Cookie": cookie})
                result = parse_add_task(resp.json())
        except Pan115Error:
            raise
        except Exception as exc:
            raise Pan115Error(f"提交 115 云下载失败：{exc}", "pan115") from exc
        if not result["ok"]:
            raise Pan115Error(result["message"], "pan115")
        return result


pan115 = Pan115Client()
