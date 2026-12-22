"""数据库连接与事务辅助。

所有写操作统一走 write_tx()，以 BEGIN IMMEDIATE 开启写事务：
- 拿到写锁后再判断库存/借阅上限，避免"先查后改"被并发穿透；
- 任何异常自动 ROLLBACK，保证借还操作的事务一致性。
"""
from __future__ import annotations

import os
import pathlib
import sqlite3
from contextlib import contextmanager

BASE_DIR = pathlib.Path(__file__).resolve().parent
DB_PATH = os.environ.get("LIB_DB", str(BASE_DIR / "lib.db"))
SCHEMA_PATH = BASE_DIR / "schema.sql"


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, isolation_level=None, timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


@contextmanager
def write_tx():
    """写事务：成功提交，异常回滚。

    用 BEGIN IMMEDIATE 一开始就拿写锁，避免"读到库存够、写的时候被抢走"。
    ROLLBACK 本身可能失败（BEGIN 就没成功、或连接已断），必须吞掉它的异常，
    否则会盖住真正的业务错误——线上排查时这种"错误被替换"最要命。
    """
    conn = connect()
    started = False
    try:
        conn.execute("BEGIN IMMEDIATE")
        started = True
        yield conn
    except BaseException:
        if started:
            try:
                conn.execute("ROLLBACK")
            except sqlite3.Error:
                pass
        raise
    else:
        conn.execute("COMMIT")
    finally:
        conn.close()


@contextmanager
def read_conn():
    conn = connect()
    try:
        yield conn
    finally:
        conn.close()


def init_db(force: bool = False) -> None:
    """建库建表。force=True 时先删除旧库（演示前重置数据用）。"""
    if force and os.path.exists(DB_PATH):
        for suffix in ("", "-wal", "-shm"):
            p = DB_PATH + suffix
            if os.path.exists(p):
                os.remove(p)
    conn = connect()
    try:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    finally:
        conn.close()


def log(conn: sqlite3.Connection, actor: str, action: str, detail: str = "") -> None:
    conn.execute(
        "INSERT INTO operation_log(actor, action, detail) VALUES (?,?,?)",
        (actor, action, detail),
    )