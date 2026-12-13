"""SQLite 连接、建表与预设数据初始化。"""

import os
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = Path("ledger.db")
ENV_DB_PATH = "LEDGER_DB"
OLD_DB_PATH = Path.home() / ".campus-ledger" / "ledger.db"

PRESET_ACCOUNTS = ["现金"]
PRESET_EXPENSE_CATEGORIES = ["餐饮", "交通", "购物", "学习", "娱乐", "日用", "其他"]
PRESET_INCOME_CATEGORIES = ["生活费", "兼职", "奖学金", "其他"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS categories (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL,
    kind       TEXT NOT NULL CHECK (kind IN ('expense', 'income')),
    UNIQUE (name, kind)
);

CREATE TABLE IF NOT EXISTS transactions (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    type          TEXT NOT NULL CHECK (type IN ('expense', 'income', 'transfer')),
    amount_cents  INTEGER NOT NULL,
    category_id   INTEGER,
    description   TEXT,
    account_id    INTEGER,
    to_account_id INTEGER,
    date          TEXT NOT NULL,
    created_at    TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (category_id)   REFERENCES categories(id),
    FOREIGN KEY (account_id)    REFERENCES accounts(id),
    FOREIGN KEY (to_account_id) REFERENCES accounts(id)
);

CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(date);
"""


def resolve_path(cli_path=None) -> Path:
    """按 --db > 环境变量 LEDGER_DB > ./ledger.db 的优先级确定数据库位置。"""
    if cli_path:
        return Path(cli_path)
    env = os.environ.get(ENV_DB_PATH)
    if env:
        return Path(env)
    return DEFAULT_DB_PATH


def connect(path=None) -> sqlite3.Connection:
    """打开（必要时创建）数据库连接，开启外键约束。"""
    path = resolve_path(path) if path is None else Path(path)
    if path.parent != Path("."):
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    """建表并写入预设数据（幂等，可重复调用）。"""
    conn.executescript(SCHEMA)
    for name in PRESET_ACCOUNTS:
        conn.execute("INSERT OR IGNORE INTO accounts(name) VALUES (?)", (name,))
    for name in PRESET_EXPENSE_CATEGORIES:
        conn.execute(
            "INSERT OR IGNORE INTO categories(name, kind) VALUES (?, 'expense')",
            (name,),
        )
    for name in PRESET_INCOME_CATEGORIES:
        conn.execute(
            "INSERT OR IGNORE INTO categories(name, kind) VALUES (?, 'income')",
            (name,),
        )
    conn.commit()
