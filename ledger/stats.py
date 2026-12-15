"""按月按分类统计。"""

import sqlite3
from typing import List, Tuple

from .money import fmt_amount
from .util import pad


def sum_by_month(rows) -> dict:
    """按月份汇总金额（分）。

    rows：可迭代的 (月份 'YYYY-MM', 金额分) 二元组。
    返回 {月份: 合计分}；空输入返回空字典。纯函数，不碰数据库。
    """
    totals: dict = {}
    for month, cents in rows:
        totals[month] = totals.get(month, 0) + cents
    return totals


def sum_by_category(rows) -> dict:
    """按分类汇总金额（分）。

    rows：可迭代的 (分类名, 金额分) 二元组。
    返回 {分类: 合计分}；空输入返回空字典。纯函数，不碰数据库。
    排序：金额从大到小，金额相同时按分类名升序。
    """
    totals: dict = {}
    for name, cents in rows:
        totals[name] = totals.get(name, 0) + cents
    ordered = dict(sorted(totals.items(), key=lambda item: (-item[1], item[0])))
    return ordered


def monthly_stats(conn: sqlite3.Connection, month: str) -> dict:
    """返回指定月份的支出/收入按分类汇总（转账不计入）。"""
    def _query(type: str) -> List[Tuple[str, int]]:
        rows = conn.execute(
            "SELECT c.name AS name, SUM(t.amount_cents) AS total "
            "FROM transactions t JOIN categories c ON t.category_id = c.id "
            "WHERE t.type = ? AND strftime('%Y-%m', t.date) = ? "
            "GROUP BY c.name ORDER BY total DESC, c.name",
            (type, month),
        ).fetchall()
        return [(r["name"], r["total"]) for r in rows]

    expense = _query("expense")
    income = _query("income")
    return {
        "month": month,
        "expense": expense,
        "income": income,
        "total_expense": sum(total for _, total in expense),
        "total_income": sum(total for _, total in income),
    }


def format_stats(data: dict) -> str:
    """把统计结果渲染为文本。"""
    lines = [f"{data['month']} 收支统计", ""]

    lines.append("支出：")
    if data["expense"]:
        for name, total in data["expense"]:
            lines.append(f"  {pad(name, 8)} {fmt_amount(total)}")
    else:
        lines.append("  （无）")
    lines.append(f"  支出合计  {fmt_amount(data['total_expense'])}")
    lines.append("")

    lines.append("收入：")
    if data["income"]:
        for name, total in data["income"]:
            lines.append(f"  {pad(name, 8)} {fmt_amount(total)}")
    else:
        lines.append("  （无）")
    lines.append(f"  收入合计  {fmt_amount(data['total_income'])}")
    lines.append("")

    net = data["total_income"] - data["total_expense"]
    lines.append(f"净结余  {fmt_amount(net)}")
    return "\n".join(lines)
