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


def test_list_order_new_to_old(tmp_path, capsys):
    db_path = tmp_path / "ledger.db"
    main(["add", "10", "第一天", "-c", "餐饮", "-d", "2026-12-01"], db_path=db_path)
    main(["add", "15", "第二天", "-c", "交通", "-d", "2026-12-02"], db_path=db_path)
    main(["add", "20", "第三天", "-c", "购物", "-d", "2026-12-03"], db_path=db_path)
    capsys.readouterr()  # 丢弃 add 的输出
    assert main(["list"], db_path=db_path) == 0
    out = capsys.readouterr().out
    assert out.index("第三天") < out.index("第二天") < out.index("第一天")


def test_list_empty_message(tmp_path, capsys):
    db_path = tmp_path / "ledger.db"
    assert main(["list"], db_path=db_path) == 0
    assert "还没有记录" in capsys.readouterr().out


def test_list_invalid_limit(tmp_path, capsys):
    db_path = tmp_path / "ledger.db"
    rc = main(["list", "-n", "0"], db_path=db_path)
    assert rc == 2
    assert "正整数" in capsys.readouterr().err


def test_invalid_amount_via_cli(tmp_path, capsys):
    db_path = tmp_path / "ledger.db"
    rc = main(["add", "abc", "x", "-c", "餐饮"], db_path=db_path)
    assert rc == 2
    assert "错误" in capsys.readouterr().err


def test_stats_via_cli(tmp_path, capsys):
    db_path = tmp_path / "ledger.db"
    main(["add", "12.5", "午饭", "-c", "餐饮", "-d", "2026-12-09"], db_path=db_path)
    main(["add", "3", "地铁", "-c", "交通", "-d", "2026-12-08"], db_path=db_path)
    capsys.readouterr()
    assert main(["stats", "-m", "2026-12"], db_path=db_path) == 0
    out = capsys.readouterr().out
    assert out.splitlines() == [
        "2026-12 共 2 笔，合计 15.50 元",
        "餐饮 12.50 元",
        "交通 3.00 元",
    ]


def test_stats_sorted_by_amount_then_category(tmp_path, capsys):
    db_path = tmp_path / "ledger.db"
    main(["add", "5", "a", "-c", "购物", "-d", "2026-12-01"], db_path=db_path)
    main(["add", "5", "b", "-c", "交通", "-d", "2026-12-02"], db_path=db_path)
    main(["add", "8", "c", "-c", "餐饮", "-d", "2026-12-03"], db_path=db_path)
    capsys.readouterr()
    assert main(["stats", "-m", "2026-12"], db_path=db_path) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "2026-12 共 3 笔，合计 18.00 元"
    assert lines[1:] == ["餐饮 8.00 元", "交通 5.00 元", "购物 5.00 元"]


def test_stats_empty_month(tmp_path, capsys):
    db_path = tmp_path / "ledger.db"
    assert main(["stats", "-m", "2026-11"], db_path=db_path) == 0
    assert capsys.readouterr().out.strip() == "2026-11 没有记录。"


def test_stats_rejects_invalid_month(tmp_path, capsys):
    db_path = tmp_path / "ledger.db"
    rc = main(["stats", "-m", "2026-13"], db_path=db_path)
    assert rc == 2
    err = capsys.readouterr().err
    assert err.startswith("错误：")
    assert "月份" in err


def test_stats_rejects_malformed_month(tmp_path, capsys):
    db_path = tmp_path / "ledger.db"
    rc = main(["stats", "-m", "2026/12"], db_path=db_path)
    assert rc == 2
    assert "月份" in capsys.readouterr().err


def test_export_via_cli_output(tmp_path, capsys):
    db_path = tmp_path / "ledger.db"
    main(["add", "12.5", "午饭", "-c", "餐饮", "-d", "2026-12-09"], db_path=db_path)
    capsys.readouterr()  # 丢弃 add 的输出
    out_file = tmp_path / "out.csv"
    assert main(["export", str(out_file)], db_path=db_path) == 0
    out = capsys.readouterr().out
    assert out.strip() == f"已导出 1 条记录到 {out_file}"


def test_export_cli_month_filter(tmp_path, capsys):
    db_path = tmp_path / "ledger.db"
    main(["add", "12.5", "十二月", "-c", "餐饮", "-d", "2026-12-09"], db_path=db_path)
    main(["add", "3", "十一月", "-c", "交通", "-d", "2026-11-09"], db_path=db_path)
    capsys.readouterr()
    out_file = tmp_path / "out.csv"
    assert main(["export", str(out_file), "-m", "2026-12"], db_path=db_path) == 0
    content = out_file.read_text(encoding="utf-8-sig")
    assert "十二月" in content
    assert "十一月" not in content


def test_export_rejects_invalid_month(tmp_path, capsys):
    db_path = tmp_path / "ledger.db"
    out_file = tmp_path / "out.csv"
    rc = main(["export", str(out_file), "-m", "2026-13"], db_path=db_path)
    assert rc == 2
    err = capsys.readouterr().err
    assert err.startswith("错误：")
    assert "月份" in err


def test_export_rejects_malformed_month(tmp_path, capsys):
    db_path = tmp_path / "ledger.db"
    out_file = tmp_path / "out.csv"
    rc = main(["export", str(out_file), "-m", "2026/12"], db_path=db_path)
    assert rc == 2
    assert "月份" in capsys.readouterr().err
