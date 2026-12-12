from campus_ledger import db, repository as repo


def test_init_seeds_presets(conn):
    assert [a.name for a in repo.list_accounts(conn)] == ["现金"]
    expense = [c.name for c in repo.list_categories(conn, "expense")]
    income = [c.name for c in repo.list_categories(conn, "income")]
    assert "餐饮" in expense and "其他" in expense
    assert "生活费" in income and "其他" in income


def test_init_is_idempotent(conn):
    db.init_db(conn)
    db.init_db(conn)
    assert len(repo.list_accounts(conn)) == 1
    assert len(repo.list_categories(conn)) == 11  # 7 支出 + 4 收入
