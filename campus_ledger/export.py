"""导出交易明细为 CSV。"""

import csv
import sqlite3
from typing import Optional

from .models import TYPE_LABELS
from .repository import list_transactions
from .util import cents_to_yuan

CSV_HEADER = ["日期", "类型", "金额", "分类", "说明", "账户", "转入账户"]


def export_csv(
    conn: sqlite3.Connection,
    path: str,
    *,
    month: Optional[str] = None,
    category: Optional[str] = None,
) -> int:
    """导出明细到 CSV 文件，返回导出的记录条数。使用 utf-8-sig 便于 Excel 打开中文。"""
    txs = list_transactions(conn, limit=None, month=month, category=category)
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(CSV_HEADER)
        for tx in txs:
            writer.writerow(
                [
                    tx.date,
                    TYPE_LABELS.get(tx.type, tx.type),
                    cents_to_yuan(tx.amount_cents),
                    tx.category or "",
                    tx.description or "",
                    tx.account or "",
                    tx.to_account or "",
                ]
            )
    return len(txs)
