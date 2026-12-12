"""数据模型与常量。"""

from dataclasses import dataclass
from typing import Optional

EXPENSE = "expense"
INCOME = "income"
TRANSFER = "transfer"

TYPE_LABELS = {
    EXPENSE: "支出",
    INCOME: "收入",
    TRANSFER: "转账",
}

CATEGORY_KINDS = (EXPENSE, INCOME)


@dataclass
class Account:
    id: int
    name: str


@dataclass
class Category:
    id: int
    name: str
    kind: str


@dataclass
class Transaction:
    id: int
    type: str
    amount_cents: int
    category_id: Optional[int]
    category: Optional[str]
    description: Optional[str]
    account_id: Optional[int]
    account: Optional[str]
    to_account_id: Optional[int]
    to_account: Optional[str]
    date: str
