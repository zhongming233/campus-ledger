from campus_ledger import db, repository as repo
from campus_ledger.cli import main


def test_add_via_cli(tmp_path, capsys):
    db_path = tmp_path / "ledger.db"
    assert main(["add", "12.5", "午饭", "-c", "餐饮"], db_path=db_path) == 0
    conn = db.connect(db_path)
    db.init_db(conn)
    txs = repo.list_transactions(conn)
    conn.close()
    assert len(txs) == 1
    assert txs[0].category == "餐饮"


def test_list_via_cli(tmp_path, capsys):
    db_path = tmp_path / "ledger.db"
    main(["add", "12.5", "午饭", "-c", "餐饮"], db_path=db_path)
    assert main(["list"], db_path=db_path) == 0
    out = capsys.readouterr().out
    assert "午饭" in out
    assert "餐饮" in out


def test_invalid_amount_via_cli(tmp_path, capsys):
    db_path = tmp_path / "ledger.db"
    rc = main(["add", "abc", "x", "-c", "餐饮"], db_path=db_path)
    assert rc == 1
    assert "错误" in capsys.readouterr().err


def test_stats_via_cli(tmp_path, capsys):
    db_path = tmp_path / "ledger.db"
    main(["add", "12.5", "午饭", "-c", "餐饮"], db_path=db_path)
    assert main(["stats", "--month", "2026-12"], db_path=db_path) == 0
    assert "支出" in capsys.readouterr().out
