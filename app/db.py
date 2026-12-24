"""转存记录数据库：本地 SQLite，文件放在数据目录的 db 子目录里。

宿主机上就是 ./data/db/transfers.db，容器重建、升级都不会丢。
只用标准库 sqlite3，不加新依赖。每次转存（成功或失败）都记一条，
网页界面的「转存记录」和 GET /api/history 读的就是这里。
"""

import sqlite3
import threading
from datetime import datetime

from . import config

_lock = threading.Lock()


def _connect() -> sqlite3.Connection:
    config.DB_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _lock, _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS transfers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                input TEXT NOT NULL,
                magnet TEXT,
                name TEXT,
                folder TEXT,
                ok INTEGER NOT NULL,
                stage TEXT,
                message TEXT,
                target TEXT NOT NULL DEFAULT 'xunlei'
            )
            """
        )
        # 老库迁移：补 target 列（转存目标网盘），旧记录默认迅雷，不丢数据
        cols = [r[1] for r in conn.execute("PRAGMA table_info(transfers)")]
        if "target" not in cols:
            conn.execute(
                "ALTER TABLE transfers ADD COLUMN"
                " target TEXT NOT NULL DEFAULT 'xunlei'")


def record_transfer(
    input_text: str,
    magnet: str,
    name: str,
    folder: str,
    ok: bool,
    stage: str,
    message: str,
    target: str = "xunlei",
) -> None:
    """记一条转存记录；记录失败不能影响转存本身，所以吞掉异常。"""
    try:
        with _lock, _connect() as conn:
            conn.execute(
                "INSERT INTO transfers"
                " (created_at, input, magnet, name, folder, ok, stage, message,"
                " target)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    input_text,
                    magnet or "",
                    name or "",
                    folder or "",
                    1 if ok else 0,
                    stage or "",
                    message or "",
                    target or "xunlei",
                ),
            )
    except Exception:
        pass


def list_transfers(limit: int = 20) -> list[dict]:
    try:
        with _lock, _connect() as conn:
            rows = conn.execute(
                "SELECT * FROM transfers ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        items = []
        for row in rows:
            item = dict(row)
            item["ok"] = bool(item["ok"])
            items.append(item)
        return items
    except Exception:
        return []


def clear_transfers() -> int:
    """清空全部转存记录（只删记录，不动网盘文件），返回删掉的条数。"""
    with _lock, _connect() as conn:
        cur = conn.execute("DELETE FROM transfers")
        return cur.rowcount
