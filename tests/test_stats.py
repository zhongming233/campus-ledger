from ledger import store, stats


def test_sum_by_month():
    rows = [
        ("2026-12", 1250),
        ("2026-12", 300),
        ("2026-11", 2000),
    ]
    assert stats.sum_by_month(rows) == {"2026-12": 1550, "2026-11": 2000}


def test_sum_by_month_empty():
    assert stats.sum_by_month([]) == {}


def test_sum_by_category():
    rows = [
        ("餐饮", 1250),
        ("交通", 300),
        ("餐饮", 500),
    ]
    assert stats.sum_by_category(rows) == {"餐饮": 1750, "交通": 300}


def test_sum_by_category_sorted():
    rows = [
        ("交通", 300),
        ("餐饮", 1250),
        ("购物", 800),
    ]
    # 金额从大到小：餐饮 1250 > 购物 800 > 交通 300
    assert list(stats.sum_by_category(rows)) == ["餐饮", "购物", "交通"]


def test_sum_by_category_tie_break():
    rows = [
        ("购物", 300),
        ("交通", 300),
        ("餐饮", 300),
    ]
    # 金额相同时按分类名排序：交通 < 购物 < 餐饮
    assert list(stats.sum_by_category(rows)) == ["交通", "购物", "餐饮"]


def test_sum_by_category_empty():
    assert stats.sum_by_category([]) == {}


def test_monthly_stats(conn):
    store.add_transaction(conn, type="expense", amount_cents=1250, category="餐饮", date="2026-12-09")
    store.add_transaction(conn, type="expense", amount_cents=300, category="交通", date="2026-12-08")
    store.add_transaction(conn, type="income", amount_cents=200000, category="生活费", date="2026-12-01")

    data = stats.monthly_stats(conn, "2026-12")
    assert data["total_expense"] == 1550
    assert data["total_income"] == 200000
    assert [n for n, _ in data["expense"]] == ["餐饮", "交通"]  # 金额降序


def test_transfer_not_counted_in_stats(conn):
    store.add_account(conn, "支付宝")
    store.add_transaction(conn, type="transfer", amount_cents=10000,
                         account="现金", to_account="支付宝", date="2026-12-09")
    data = stats.monthly_stats(conn, "2026-12")
    assert data["total_expense"] == 0
    assert data["total_income"] == 0


def test_format_stats_contains_net(conn):
    store.add_transaction(conn, type="income", amount_cents=5000, category="生活费", date="2026-12-01")
    store.add_transaction(conn, type="expense", amount_cents=1250, category="餐饮", date="2026-12-09")
    text = stats.format_stats(stats.monthly_stats(conn, "2026-12"))
    assert "净结余" in text
    assert "￥37.50" in text  # 5000 - 1250 = 3750 分
