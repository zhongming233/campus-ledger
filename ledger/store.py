"""所有数据库读写：连接、建表、账户 / 分类 / 交易的增删改查。"""

import os
import sqlite3
from pathlib import Path
from typing import List, Optional

from .models import Account, Category, Transaction, TYPE_LABELS
from .util import check_date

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


_SELECT = (
    "SELECT t.id, t.type, t.amount_cents, t.category_id, c.name AS category, "
    "t.description, t.account_id, a.name AS account, "
    "t.to_account_id, a2.name AS to_account, t.date "
    "FROM transactions t "
    "LEFT JOIN categories c ON t.category_id = c.id "
    "LEFT JOIN accounts a ON t.account_id = a.id "
    "LEFT JOIN accounts a2 ON t.to_account_id = a2.id"
)


# ---------- 账户 ----------

def list_accounts(conn: sqlite3.Connection) -> List[Account]:
    rows = conn.execute("SELECT id, name FROM accounts ORDER BY id").fetchall()
    return [Account(r["id"], r["name"]) for r in rows]


def get_account_by_name(conn: sqlite3.Connection, name: str) -> Optional[Account]:
    row = conn.execute(
        "SELECT id, name FROM accounts WHERE name = ?", (name,)
    ).fetchone()
    return Account(row["id"], row["name"]) if row else None


def add_account(conn: sqlite3.Connection, name: str) -> Account:
    name = name.strip()
    if not name:
        raise ValueError("账户名不能为空")
    try:
        cur = conn.execute("INSERT INTO accounts(name) VALUES (?)", (name,))
    except sqlite3.IntegrityError:
        raise ValueError(f"账户已存在：{name}")
    conn.commit()
    return Account(cur.lastrowid, name)


def delete_account(conn: sqlite3.Connection, name: str) -> None:
    acc = get_account_by_name(conn, name)
    if acc is None:
        raise ValueError(f"账户不存在：{name}")
    used = conn.execute(
        "SELECT COUNT(*) AS c FROM transactions WHERE account_id = ? OR to_account_id = ?",
        (acc.id, acc.id),
    ).fetchone()["c"]
    if used:
        raise ValueError(f"账户「{name}」仍有 {used} 条交易记录，无法删除")
    conn.execute("DELETE FROM accounts WHERE id = ?", (acc.id,))
    conn.commit()


# ---------- 分类 ----------

def list_categories(
    conn: sqlite3.Connection, kind: Optional[str] = None
) -> List[Category]:
    if kind is not None:
        rows = conn.execute(
            "SELECT id, name, kind FROM categories WHERE kind = ? ORDER BY id",
            (kind,),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT id, name, kind FROM categories ORDER BY kind, id"
        ).fetchall()
    return [Category(r["id"], r["name"], r["kind"]) for r in rows]


def get_category_by_name(
    conn: sqlite3.Connection, name: str, kind: str
) -> Optional[Category]:
    row = conn.execute(
        "SELECT id, name, kind FROM categories WHERE name = ? AND kind = ?",
        (name, kind),
    ).fetchone()
    return Category(row["id"], row["name"], row["kind"]) if row else None


def _resolve_category(conn: sqlite3.Connection, name: str, type: str) -> Category:
    cat = get_category_by_name(conn, name, type)
    if cat is not None:
        return cat
    exists = conn.execute(
        "SELECT COUNT(*) AS c FROM categories WHERE name = ?", (name,)
    ).fetchone()["c"]
    if exists:
        raise ValueError(f"分类「{name}」与类型「{TYPE_LABELS[type]}」不匹配")
    raise ValueError(f"分类不存在：{name}")


def add_category(conn: sqlite3.Connection, name: str, kind: str) -> Category:
    name = name.strip()
    if not name:
        raise ValueError("分类名不能为空")
    if kind not in ("expense", "income"):
        raise ValueError("分类类型必须是 expense 或 income")
    try:
        cur = conn.execute(
            "INSERT INTO categories(name, kind) VALUES (?, ?)", (name, kind)
        )
    except sqlite3.IntegrityError:
        raise ValueError(f"分类已存在：{name}")
    conn.commit()
    return Category(cur.lastrowid, name, kind)


def delete_category(conn: sqlite3.Connection, name: str, kind: Optional[str] = None) -> None:
    if kind is not None:
        cat = get_category_by_name(conn, name, kind)
        if cat is None:
            raise ValueError(f"分类不存在：{name}（{TYPE_LABELS.get(kind, kind)}）")
    else:
        rows = conn.execute(
            "SELECT id, name, kind FROM categories WHERE name = ?", (name,)
        ).fetchall()
        if not rows:
            raise ValueError(f"分类不存在：{name}")
        if len(rows) > 1:
            raise ValueError(
                f"分类「{name}」在支出和收入中都存在，请指定类型（expense 或 income）"
            )
        cat = Category(rows[0]["id"], rows[0]["name"], rows[0]["kind"])

    used = conn.execute(
        "SELECT COUNT(*) AS c FROM transactions WHERE category_id = ?", (cat.id,)
    ).fetchone()["c"]
    if used:
        raise ValueError(f"分类「{name}」仍有 {used} 条交易记录，无法删除")
    conn.execute("DELETE FROM categories WHERE id = ?", (cat.id,))
    conn.commit()


# ---------- 交易 ----------

def add_transaction(
    conn: sqlite3.Connection,
    *,
    type: str,
    amount_cents: int,
    category: Optional[str] = None,
    description: Optional[str] = None,
    account: Optional[str] = None,
    to_account: Optional[str] = None,
    date: str,
) -> Transaction:
    if type not in TYPE_LABELS:
        raise ValueError(f"无效类型：{type}")
    if not isinstance(amount_cents, int) or amount_cents <= 0:
        raise ValueError("金额必须为正整数（分）")
    check_date(date)

    account = account or "现金"
    acc = get_account_by_name(conn, account)
    if acc is None:
        raise ValueError(f"账户不存在：{account}")

    category_id = None
    to_account_id = None
    if type == "transfer":
        if not to_account:
            raise ValueError("转账需要指定转入账户")
        to_acc = get_account_by_name(conn, to_account)
        if to_acc is None:
            raise ValueError(f"转入账户不存在：{to_account}")
        if to_acc.id == acc.id:
            raise ValueError("转入账户不能与转出账户相同")
        to_account_id = to_acc.id
    else:
        if not category:
            raise ValueError("收入/支出需要指定分类")
        cat = _resolve_category(conn, category, type)
        category_id = cat.id

    cur = conn.execute(
        "INSERT INTO transactions"
        "(type, amount_cents, category_id, description, account_id, to_account_id, date) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (type, amount_cents, category_id, description, acc.id, to_account_id, date),
    )
    conn.commit()
    return get_transaction(conn, cur.lastrowid)


def get_transaction(conn: sqlite3.Connection, id: int) -> Transaction:
    row = conn.execute(_SELECT + " WHERE t.id = ?", (id,)).fetchone()
    if row is None:
        raise ValueError(f"记录不存在：{id}")
    return _row_to_tx(row)


def list_transactions(
    conn: sqlite3.Connection,
    *,
    limit: Optional[int] = 10,
    month: Optional[str] = None,
    category: Optional[str] = None,
    type: Optional[str] = None,
) -> List[Transaction]:
    conds: List[str] = []
    params: List[object] = []
    if month:
        conds.append("strftime('%Y-%m', t.date) = ?")
        params.append(month)
    if category:
        conds.append("c.name = ?")
        params.append(category)
    if type:
        conds.append("t.type = ?")
        params.append(type)

    query = _SELECT
    if conds:
        query += " WHERE " + " AND ".join(conds)
    query += " ORDER BY t.date DESC, t.id DESC"
    if limit is not None:
        query += " LIMIT ?"
        params.append(limit)

    rows = conn.execute(query, params).fetchall()
    return [_row_to_tx(r) for r in rows]


def update_transaction(
    conn: sqlite3.Connection,
    id: int,
    *,
    type: Optional[str] = None,
    amount_cents: Optional[int] = None,
    category: Optional[str] = None,
    description: Optional[str] = None,
    account: Optional[str] = None,
    to_account: Optional[str] = None,
    date: Optional[str] = None,
) -> Transaction:
    cur = get_transaction(conn, id)

    new_type = type if type is not None else cur.type
    new_amount = amount_cents if amount_cents is not None else cur.amount_cents
    new_description = description if description is not None else cur.description
    new_date = date if date is not None else cur.date
    new_account = account if account is not None else cur.account
    new_to_account = to_account if to_account is not None else cur.to_account
    new_category = category if category is not None else cur.category

    if new_type not in TYPE_LABELS:
        raise ValueError(f"无效类型：{new_type}")
    if new_amount <= 0:
        raise ValueError("金额必须为正整数（分）")
    check_date(new_date)

    acc = get_account_by_name(conn, new_account)
    if acc is None:
        raise ValueError(f"账户不存在：{new_account}")

    category_id = None
    to_account_id = None
    if new_type == "transfer":
        if not new_to_account:
            raise ValueError("转账需要指定转入账户")
        to_acc = get_account_by_name(conn, new_to_account)
        if to_acc is None:
            raise ValueError(f"转入账户不存在：{new_to_account}")
        if to_acc.id == acc.id:
            raise ValueError("转入账户不能与转出账户相同")
        to_account_id = to_acc.id
    else:
        if not new_category:
            raise ValueError("收入/支出需要指定分类")
        cat = _resolve_category(conn, new_category, new_type)
        category_id = cat.id

    conn.execute(
        "UPDATE transactions SET type = ?, amount_cents = ?, category_id = ?, "
        "description = ?, account_id = ?, to_account_id = ?, date = ? WHERE id = ?",
        (new_type, new_amount, category_id, new_description, acc.id, to_account_id, new_date, id),
    )
    conn.commit()
    return get_transaction(conn, id)


def delete_transaction(conn: sqlite3.Connection, id: int) -> None:
    cur = conn.execute("DELETE FROM transactions WHERE id = ?", (id,))
    conn.commit()
    if cur.rowcount == 0:
        raise ValueError(f"记录不存在：{id}")


def _row_to_tx(row: sqlite3.Row) -> Transaction:
    return Transaction(
        id=row["id"],
        type=row["type"],
        amount_cents=row["amount_cents"],
        category_id=row["category_id"],
        category=row["category"],
        description=row["description"],
        account_id=row["account_id"],
        account=row["account"],
        to_account_id=row["to_account_id"],
        to_account=row["to_account"],
        date=row["date"],
    )
