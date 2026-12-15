"""导出交易明细为 CSV。"""

import csv
import sqlite3
from typing import Optional

from .store import list_transactions
from .money import cents_to_yuan

# 按 spec 第 5 节：日期、分类、金额(元)、说明
CSV_HEADER = ["日期", "分类", "金额(元)", "说明"]


def export_csv(
    conn: sqlite3.Connection,
    path: str,
    *,
    month: Optional[str] = None,
    category: Optional[str] = None,
) -> int:
    """导出明细到 CSV 文件，返回导出的记录条数。

    按 spec 第 5 节：4 列（日期、分类、金额(元)、说明），日期从旧到新，
    使用 utf-8-sig（带 BOM）便于 Excel 直接打开中文，目标文件存在时直接覆盖。
    """
    txs = list_transactions(conn, limit=None, month=month, category=category)
    # list_transactions 默认按日期从新到旧，导出要求从旧到新（同日按记录先后）。
    txs = sorted(txs, key=lambda tx: (tx.date, tx.id))
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(CSV_HEADER)
        for tx in txs:
            writer.writerow(
                [
                    tx.date,
                    tx.category or "",
                    cents_to_yuan(tx.amount_cents),
                    tx.description or "",
                ]
            )
    return len(txs)
