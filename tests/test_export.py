from campus_ledger import export as export_mod, repository as repo


def test_export_csv(tmp_path, conn):
    repo.add_transaction(conn, type="expense", amount_cents=1250, category="餐饮",
                         description="午饭", date="2026-12-09")
    out = tmp_path / "out.csv"
    n = export_mod.export_csv(conn, str(out))
    assert n == 1
    content = out.read_text(encoding="utf-8-sig")
    assert "日期" in content
    assert "餐饮" in content
    assert "12.50" in content


def test_export_filter_by_category(tmp_path, conn):
    repo.add_transaction(conn, type="expense", amount_cents=1250, category="餐饮", date="2026-12-09")
    repo.add_transaction(conn, type="expense", amount_cents=300, category="交通", date="2026-12-09")
    out = tmp_path / "out.csv"
    n = export_mod.export_csv(conn, str(out), category="餐饮")
    assert n == 1
    content = out.read_text(encoding="utf-8-sig")
    assert "餐饮" in content
    assert "交通" not in content
