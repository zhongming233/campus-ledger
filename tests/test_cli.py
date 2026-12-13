from ledger import store
from ledger.cli import main


def test_add_via_cli(tmp_path, capsys):
    db_path = tmp_path / "ledger.db"
    assert main(["add", "12.5", "午饭", "-c", "餐饮"], db_path=db_path) == 0
    conn = store.connect(db_path)
    store.init_db(conn)
    txs = store.list_transactions(conn)
    conn.close()
    assert len(txs) == 1
    assert txs[0].category == "餐饮"


def test_add_output_format(tmp_path, capsys):
    db_path = tmp_path / "ledger.db"
    assert main(["add", "12.5", "午饭", "-c", "餐饮"], db_path=db_path) == 0
    out = capsys.readouterr().out
    assert out.startswith("已记录 #1：")
    assert "餐饮 12.50 元 午饭" in out


def test_add_default_category(tmp_path):
    db_path = tmp_path / "ledger.db"
    assert main(["add", "12.5", "午饭"], db_path=db_path) == 0
    conn = store.connect(db_path)
    store.init_db(conn)
    txs = store.list_transactions(conn)
    conn.close()
    assert txs[0].category == "其他"


def test_add_empty_description_rejected(tmp_path, capsys):
    db_path = tmp_path / "ledger.db"
    rc = main(["add", "12.5", "", "-c", "餐饮"], db_path=db_path)
    assert rc == 2
    assert "说明" in capsys.readouterr().err


def test_add_missing_description_rejected(tmp_path, capsys):
    db_path = tmp_path / "ledger.db"
    rc = main(["add", "12.5"], db_path=db_path)
    assert rc == 2
    assert "说明不能为空" in capsys.readouterr().err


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
    assert rc == 2
    assert "错误" in capsys.readouterr().err


def test_stats_via_cli(tmp_path, capsys):
    db_path = tmp_path / "ledger.db"
    main(["add", "12.5", "午饭", "-c", "餐饮"], db_path=db_path)
    assert main(["stats", "--month", "2026-12"], db_path=db_path) == 0
    assert "支出" in capsys.readouterr().out
