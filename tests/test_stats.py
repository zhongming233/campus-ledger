from campus_ledger import repository as repo, stats


def test_monthly_stats(conn):
    repo.add_transaction(conn, type="expense", amount_cents=1250, category="餐饮", date="2026-12-09")
    repo.add_transaction(conn, type="expense", amount_cents=300, category="交通", date="2026-12-08")
    repo.add_transaction(conn, type="income", amount_cents=200000, category="生活费", date="2026-12-01")

    data = stats.monthly_stats(conn, "2026-12")
    assert data["total_expense"] == 1550
    assert data["total_income"] == 200000
    assert [n for n, _ in data["expense"]] == ["餐饮", "交通"]  # 金额降序


def test_transfer_not_counted_in_stats(conn):
    repo.add_account(conn, "支付宝")
    repo.add_transaction(conn, type="transfer", amount_cents=10000,
                         account="现金", to_account="支付宝", date="2026-12-09")
    data = stats.monthly_stats(conn, "2026-12")
    assert data["total_expense"] == 0
    assert data["total_income"] == 0


def test_format_stats_contains_net(conn):
    repo.add_transaction(conn, type="income", amount_cents=5000, category="生活费", date="2026-12-01")
    repo.add_transaction(conn, type="expense", amount_cents=1250, category="餐饮", date="2026-12-09")
    text = stats.format_stats(stats.monthly_stats(conn, "2026-12"))
    assert "净结余" in text
    assert "￥37.50" in text  # 5000 - 1250 = 3750 分
