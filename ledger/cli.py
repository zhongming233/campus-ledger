"""命令行入口：argparse 子命令 + 交互式菜单。"""

import argparse
import re
import sys
from datetime import date

from . import export as export_mod
from . import stats as stats_mod
from . import store
from .models import TYPE_LABELS
from .money import cents_to_yuan, fmt_amount, yuan_to_cents
from .util import display_width, pad


def current_month() -> str:
    return date.today().strftime("%Y-%m")


def _open(db_path):
    conn = store.connect(db_path)
    store.init_db(conn)
    return conn


# ---------- 解析器 ----------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ledger", description="大学生命令行记账工具（无参数进入交互式菜单）"
    )
    parser.add_argument(
        "--db",
        dest="db",
        default=None,
        help="数据库文件路径。默认 ./ledger.db，也可用环境变量 LEDGER_DB 指定",
    )
    sub = parser.add_subparsers(dest="command")

    p_add = sub.add_parser("add", help="记一笔")
    p_add.add_argument("amount", help="金额（元）")
    p_add.add_argument("description", nargs="?", default="", help="说明")
    p_add.add_argument("-t", "--type", choices=["expense", "income", "transfer"],
                       default="expense", help="类型，默认 expense（支出）")
    p_add.add_argument("-c", "--category", default=None, help="分类名称，默认「其他」")
    p_add.add_argument("-a", "--account", default=None, help="账户，默认「现金」")
    p_add.add_argument("--to-account", dest="to_account", default=None,
                       help="转入账户（转账时必填）")
    p_add.add_argument("-d", "--date", default=date.today().isoformat(),
                       help="日期 YYYY-MM-DD，默认今天")

    p_list = sub.add_parser("list", help="列出最近记录")
    p_list.add_argument("-n", "--limit", type=int, default=10, help="显示条数，默认 10")
    p_list.add_argument("--month", default=None, help="按月份筛选 YYYY-MM")
    p_list.add_argument("--category", default=None, help="按分类筛选")

    p_stats = sub.add_parser("stats", help="按月按分类统计")
    p_stats.add_argument("-m", "--month", default=None, help="YYYY-MM，默认当月")

    p_export = sub.add_parser("export", help="导出 CSV 明细")
    p_export.add_argument("-m", "--month", default=None, help="按月份筛选 YYYY-MM")
    p_export.add_argument("--category", default=None, help="按分类筛选")
    p_export.add_argument("file", nargs="?", default=None, help="输出文件路径")
    p_export.add_argument("--out", default=None, help="输出文件（等价写法）")

    p_edit = sub.add_parser("edit", help="修改记录")
    p_edit.add_argument("id", type=int)
    p_edit.add_argument("--type", choices=["expense", "income", "transfer"])
    p_edit.add_argument("--amount", default=None, help="金额（元）")
    p_edit.add_argument("--description", dest="description", default=None)
    p_edit.add_argument("--category", default=None)
    p_edit.add_argument("--account", default=None)
    p_edit.add_argument("--to-account", dest="to_account", default=None)
    p_edit.add_argument("--date", default=None)

    p_rm = sub.add_parser("rm", help="删除记录")
    p_rm.add_argument("id", type=int)

    p_acc = sub.add_parser("accounts", help="账户管理")
    acc_sub = p_acc.add_subparsers(dest="account_action")
    acc_sub.add_parser("list", help="列出账户")
    acc_add = acc_sub.add_parser("add", help="添加账户")
    acc_add.add_argument("name")
    acc_rm = acc_sub.add_parser("rm", help="删除账户")
    acc_rm.add_argument("name")

    p_cat = sub.add_parser("categories", help="分类管理")
    cat_sub = p_cat.add_subparsers(dest="category_action")
    cat_sub.add_parser("list", help="列出分类")
    cat_add = cat_sub.add_parser("add", help="添加分类")
    cat_add.add_argument("name")
    cat_add.add_argument("kind", choices=["expense", "income"], help="分类类型")
    cat_rm = cat_sub.add_parser("rm", help="删除分类")
    cat_rm.add_argument("name")
    cat_rm.add_argument("kind", nargs="?", choices=["expense", "income"], default=None,
                        help="分类类型（同名存在于支出/收入时需指定）")

    return parser


# ---------- 展示 ----------

def _account_display(tx) -> str:
    if tx.type == "transfer":
        return f"{tx.account}→{tx.to_account}"
    return tx.account or ""


def _fmt_tx_line(tx) -> str:
    return (
        f"{tx.date} {TYPE_LABELS.get(tx.type, tx.type)} {fmt_amount(tx.amount_cents)} "
        f"{tx.category or ''} {tx.description or ''} ({_account_display(tx)})"
    )


def _fmt_add_result(tx) -> str:
    """add 成功输出，符合 spec：已记录 #<编号>：<日期> <分类> <金额> 元 <说明>。"""
    amount = f"{cents_to_yuan(tx.amount_cents)} 元"
    if tx.type == "transfer":
        kind = f"转账（{tx.account}→{tx.to_account}）"
    elif tx.type == "income":
        kind = f"收入 {tx.category or ''}"
    else:
        kind = tx.category or ""
    fields = [tx.date, kind, amount, tx.description or ""]
    return f"已记录 #{tx.id}：" + " ".join(f for f in fields if f)


def _print_table(header, rows):
    widths = []
    for i, h in enumerate(header):
        w = display_width(h)
        for r in rows:
            w = max(w, display_width(r[i]))
        widths.append(w)

    def line(row):
        return "  ".join(pad(cell, widths[i]) for i, cell in enumerate(row))

    print(line(header))
    print("  ".join("-" * w for w in widths))
    for r in rows:
        print(line(r))


def print_transactions(txs) -> None:
    if not txs:
        print("还没有记录。")
        return
    header = ["编号", "日期", "分类", "金额(元)", "说明"]
    rows = []
    for t in txs:
        category = t.category or ""
        if t.type == "transfer":
            category = f"转账（{t.account}→{t.to_account}）"
        rows.append([
            str(t.id),
            t.date,
            category,
            cents_to_yuan(t.amount_cents),
            t.description or "",
        ])
    _print_table(header, rows)


# ---------- 子命令处理 ----------

def cmd_add(args, conn) -> int:
    if not args.description.strip():
        raise ValueError("说明不能为空")
    category = None if args.type == "transfer" else (args.category or "其他")
    tx = store.add_transaction(
        conn,
        type=args.type,
        amount_cents=yuan_to_cents(args.amount),
        category=category,
        description=args.description,
        account=args.account,
        to_account=args.to_account,
        date=args.date,
    )
    print(_fmt_add_result(tx))
    return 0


def cmd_list(args, conn) -> int:
    if args.limit <= 0:
        raise ValueError("条数必须是正整数")
    print_transactions(
        store.list_transactions(
            conn, limit=args.limit, month=args.month, category=args.category
        )
    )
    return 0


def _check_month(month: str) -> None:
    """校验月份是否为有效的 YYYY-MM，否则抛 ValueError。"""
    if not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", month or ""):
        raise ValueError(f"月份格式应为 YYYY-MM：{month!r}")
    if month < "0001-01":
        raise ValueError(f"月份不存在：{month}")


def cmd_stats(args, conn) -> int:
    month = args.month or current_month()
    _check_month(month)
    txs = [
        tx for tx in store.list_transactions(conn, limit=None, month=month)
        if tx.type != "transfer"
    ]
    if not txs:
        print(f"{month} 没有记录。")
        return 0
    rows = [(tx.category or "", tx.amount_cents) for tx in txs]
    by_category = stats_mod.sum_by_category(rows)
    total = sum(tx.amount_cents for tx in txs)
    lines = [f"{month} 共 {len(txs)} 笔，合计 {cents_to_yuan(total)} 元"]
    for name, cents in by_category.items():
        lines.append(f"{name} {cents_to_yuan(cents)} 元")
    print("\n".join(lines))
    return 0


def cmd_export(args, conn) -> int:
    out = args.file or args.out or "ledger_export.csv"
    if args.month is not None:
        _check_month(args.month)
    n = export_mod.export_csv(conn, out, month=args.month, category=args.category)
    print(f"已导出 {n} 条记录到 {out}")
    return 0


def cmd_edit(args, conn) -> int:
    changes = {}
    if args.type is not None:
        changes["type"] = args.type
    if args.amount is not None:
        changes["amount_cents"] = yuan_to_cents(args.amount)
    if args.description is not None:
        changes["description"] = args.description
    if args.category is not None:
        changes["category"] = args.category
    if args.account is not None:
        changes["account"] = args.account
    if args.to_account is not None:
        changes["to_account"] = args.to_account
    if args.date is not None:
        changes["date"] = args.date
    if not changes:
        print("错误：请至少指定一个要修改的字段", file=sys.stderr)
        return 2
    tx = store.update_transaction(conn, args.id, **changes)
    print("已更新：", _fmt_tx_line(tx))
    return 0


def cmd_rm(args, conn) -> int:
    store.delete_transaction(conn, args.id)
    print(f"已删除记录 {args.id}")
    return 0


def cmd_accounts(args, conn) -> int:
    action = args.account_action or "list"
    if action == "list":
        for a in store.list_accounts(conn):
            print(f"[{a.id}] {a.name}")
    elif action == "add":
        a = store.add_account(conn, args.name)
        print(f"已添加账户：{a.name}")
    elif action == "rm":
        store.delete_account(conn, args.name)
        print(f"已删除账户：{args.name}")
    return 0


def cmd_categories(args, conn) -> int:
    action = args.category_action or "list"
    if action == "list":
        for c in store.list_categories(conn):
            print(f"[{c.id}] {TYPE_LABELS.get(c.kind, c.kind)} {c.name}")
    elif action == "add":
        c = store.add_category(conn, args.name, args.kind)
        print(f"已添加分类：{TYPE_LABELS.get(c.kind, c.kind)} {c.name}")
    elif action == "rm":
        store.delete_category(conn, args.name, kind=args.kind)
        print(f"已删除分类：{args.name}")
    return 0


def dispatch(args, conn) -> int:
    cmd = args.command
    if cmd == "add":
        return cmd_add(args, conn)
    if cmd == "list":
        return cmd_list(args, conn)
    if cmd == "stats":
        return cmd_stats(args, conn)
    if cmd == "export":
        return cmd_export(args, conn)
    if cmd == "edit":
        return cmd_edit(args, conn)
    if cmd == "rm":
        return cmd_rm(args, conn)
    if cmd == "accounts":
        return cmd_accounts(args, conn)
    if cmd == "categories":
        return cmd_categories(args, conn)
    return 0


# ---------- 交互式菜单 ----------

def _interactive_add(conn) -> None:
    type_map = {
        "": "expense", "支出": "expense", "expense": "expense",
        "收入": "income", "income": "income",
        "转账": "transfer", "transfer": "transfer",
    }
    t = input("类型（支出/收入/转账，默认支出）：").strip()
    if t not in type_map:
        raise ValueError("类型必须是 支出/收入/转账")
    tx_type = type_map[t]
    amount_cents = yuan_to_cents(input("金额（元）：").strip())
    description = input("说明（可空）：").strip() or None

    account = "现金"
    category = None
    to_account = None
    if tx_type == "transfer":
        account = input("转出账户（默认现金）：").strip() or "现金"
        to_account = input("转入账户：").strip()
    else:
        account = input("账户（默认现金）：").strip() or "现金"
        category = input("分类：").strip()
    date_str = input(f"日期（默认 {date.today().isoformat()}）：").strip() \
        or date.today().isoformat()

    tx = store.add_transaction(
        conn, type=tx_type, amount_cents=amount_cents, category=category,
        description=description, account=account, to_account=to_account, date=date_str,
    )
    print("已记一笔：", _fmt_tx_line(tx))


def _interactive_list(conn) -> None:
    s = input("显示最近多少条（默认 10）：").strip()
    limit = int(s) if s else 10
    print_transactions(store.list_transactions(conn, limit=limit))


def _interactive_stats(conn) -> None:
    month = input(f"月份 YYYY-MM（默认 {current_month()}）：").strip() or current_month()
    print(stats_mod.format_stats(stats_mod.monthly_stats(conn, month)))


def _interactive_export(conn) -> None:
    out = input("输出文件（默认 ledger_export.csv）：").strip() or "ledger_export.csv"
    n = export_mod.export_csv(conn, out)
    print(f"已导出 {n} 条记录到 {out}")


def _interactive_accounts(conn) -> None:
    print("1) 列出  2) 添加  3) 删除")
    c = input("选择：").strip()
    if c == "1":
        for a in store.list_accounts(conn):
            print(f"[{a.id}] {a.name}")
    elif c == "2":
        name = input("账户名：").strip()
        store.add_account(conn, name)
        print(f"已添加账户：{name}")
    elif c == "3":
        name = input("账户名：").strip()
        store.delete_account(conn, name)
        print(f"已删除账户：{name}")
    else:
        print("无效选项")


def _interactive_categories(conn) -> None:
    print("1) 列出  2) 添加  3) 删除")
    c = input("选择：").strip()
    if c == "1":
        for cat in store.list_categories(conn):
            print(f"[{cat.id}] {TYPE_LABELS.get(cat.kind, cat.kind)} {cat.name}")
    elif c == "2":
        name = input("分类名：").strip()
        kind = input("类型（expense/income）：").strip()
        cat = store.add_category(conn, name, kind)
        print(f"已添加分类：{TYPE_LABELS.get(cat.kind, cat.kind)} {cat.name}")
    elif c == "3":
        name = input("分类名：").strip()
        store.delete_category(conn, name)
        print(f"已删除分类：{name}")
    else:
        print("无效选项")


def _interactive_edit(conn) -> None:
    tid = int(input("记录 ID：").strip())
    print("当前记录：", _fmt_tx_line(store.get_transaction(conn, tid)))

    m = {"支出": "expense", "收入": "income", "转账": "transfer"}
    changes = {}
    v = input("类型（支出/收入/转账，留空不变）：").strip()
    if v:
        if v not in m:
            raise ValueError("类型无效")
        changes["type"] = m[v]
    v = input("金额（留空不变）：").strip()
    if v:
        changes["amount_cents"] = yuan_to_cents(v)
    v = input("说明（留空不变）：").strip()
    if v:
        changes["description"] = v
    v = input("分类（留空不变）：").strip()
    if v:
        changes["category"] = v
    v = input("账户（留空不变）：").strip()
    if v:
        changes["account"] = v
    v = input("转入账户（留空不变）：").strip()
    if v:
        changes["to_account"] = v
    v = input("日期 YYYY-MM-DD（留空不变）：").strip()
    if v:
        changes["date"] = v

    if not changes:
        print("未修改任何字段")
        return
    updated = store.update_transaction(conn, tid, **changes)
    print("已更新：", _fmt_tx_line(updated))


def _interactive_delete(conn) -> None:
    tid = int(input("记录 ID：").strip())
    store.delete_transaction(conn, tid)
    print(f"已删除记录 {tid}")


def interactive(conn) -> int:
    while True:
        print()
        print("===== campus-ledger 记账 =====")
        print("1) 记一笔     2) 最近记录")
        print("3) 按月统计   4) 导出 CSV")
        print("5) 账户管理   6) 分类管理")
        print("7) 修改记录   8) 删除记录")
        print("0) 退出")
        choice = input("请选择：").strip()
        if choice == "0":
            print("再见！")
            return 0
        try:
            if choice == "1":
                _interactive_add(conn)
            elif choice == "2":
                _interactive_list(conn)
            elif choice == "3":
                _interactive_stats(conn)
            elif choice == "4":
                _interactive_export(conn)
            elif choice == "5":
                _interactive_accounts(conn)
            elif choice == "6":
                _interactive_categories(conn)
            elif choice == "7":
                _interactive_edit(conn)
            elif choice == "8":
                _interactive_delete(conn)
            else:
                print("无效选项，请重新输入")
        except ValueError as e:
            print(f"错误：{e}")
    return 0


# ---------- 入口 ----------

def main(argv=None, db_path=None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    parser = build_parser()
    args = parser.parse_args(argv)

    conn = _open(db_path or args.db)
    try:
        if args.command is None:
            return interactive(conn)
        try:
            return dispatch(args, conn)
        except ValueError as e:
            print(f"错误：{e}", file=sys.stderr)
            return 2
    finally:
        conn.close()
