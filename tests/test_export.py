import csv

from ledger import export as export_mod, store


def _read_rows(path):
    """读取导出的 CSV 为二维列表（utf-8-sig 会自动去掉 BOM）。"""
    text = path.read_text(encoding="utf-8-sig")
    return list(csv.reader(text.splitlines()))


def test_export_csv(tmp_path, conn):
    store.add_transaction(conn, type="expense", amount_cents=1250, category="餐饮",
                         description="午饭", date="2026-12-09")
    out = tmp_path / "out.csv"
    n = export_mod.export_csv(conn, str(out))
    assert n == 1
    content = out.read_text(encoding="utf-8-sig")
    assert "日期" in content
    assert "餐饮" in content
    assert "12.50" in content


def test_export_filter_by_category(tmp_path, conn):
    store.add_transaction(conn, type="expense", amount_cents=1250, category="餐饮", date="2026-12-09")
    store.add_transaction(conn, type="expense", amount_cents=300, category="交通", date="2026-12-09")
    out = tmp_path / "out.csv"
    n = export_mod.export_csv(conn, str(out), category="餐饮")
    assert n == 1
    content = out.read_text(encoding="utf-8-sig")
    assert "餐饮" in content
    assert "交通" not in content


def test_export_header_is_four_columns(tmp_path, conn):
    """表头严格按 spec 第 5 节，只有 4 列：日期、分类、金额(元)、说明。"""
    store.add_transaction(conn, type="expense", amount_cents=1250, category="餐饮",
                         description="午饭", date="2026-12-09")
    out = tmp_path / "out.csv"
    export_mod.export_csv(conn, str(out))
    assert _read_rows(out)[0] == ["日期", "分类", "金额(元)", "说明"]


def test_export_row_columns_order(tmp_path, conn):
    """每行依次是 日期、分类、金额(元)、说明。"""
    store.add_transaction(conn, type="expense", amount_cents=1250, category="餐饮",
                         description="午饭", date="2026-12-09")
    out = tmp_path / "out.csv"
    export_mod.export_csv(conn, str(out))
    assert _read_rows(out)[1] == ["2026-12-09", "餐饮", "12.50", "午饭"]


def test_export_sorted_old_to_new(tmp_path, conn):
    """按日期从旧到新排列。"""
    store.add_transaction(conn, type="expense", amount_cents=300, category="餐饮",
                         description="第三天", date="2026-12-03")
    store.add_transaction(conn, type="expense", amount_cents=100, category="餐饮",
                         description="第一天", date="2026-12-01")
    store.add_transaction(conn, type="expense", amount_cents=200, category="餐饮",
                         description="第二天", date="2026-12-02")
    out = tmp_path / "out.csv"
    export_mod.export_csv(conn, str(out))
    rows = _read_rows(out)
    assert [r[0] for r in rows[1:]] == ["2026-12-01", "2026-12-02", "2026-12-03"]
    assert [r[3] for r in rows[1:]] == ["第一天", "第二天", "第三天"]


def test_export_filter_by_month(tmp_path, conn):
    """给月份时只导出该月记录。"""
    store.add_transaction(conn, type="expense", amount_cents=1250, category="餐饮",
                         description="十二月", date="2026-12-09")
    store.add_transaction(conn, type="expense", amount_cents=300, category="交通",
                         description="十一月", date="2026-11-09")
    out = tmp_path / "out.csv"
    n = export_mod.export_csv(conn, str(out), month="2026-12")
    assert n == 1
    assert [r[3] for r in _read_rows(out)[1:]] == ["十二月"]


def test_export_has_utf8_bom(tmp_path, conn):
    """文件以 UTF-8 BOM 开头，Excel 打开中文不乱码。"""
    store.add_transaction(conn, type="expense", amount_cents=1250, category="餐饮",
                         date="2026-12-09")
    out = tmp_path / "out.csv"
    export_mod.export_csv(conn, str(out))
    assert out.read_bytes().startswith(b"\xef\xbb\xbf")


def test_export_overwrites_existing_file(tmp_path, conn):
    """目标文件已存在时直接覆盖。"""
    out = tmp_path / "out.csv"
    out.write_text("旧内容\n", encoding="utf-8")
    store.add_transaction(conn, type="expense", amount_cents=1250, category="餐饮",
                         description="午饭", date="2026-12-09")
    export_mod.export_csv(conn, str(out))
    content = out.read_text(encoding="utf-8-sig")
    assert "旧内容" not in content
    assert "午饭" in content


def test_export_empty_only_header(tmp_path, conn):
    """没有记录时只写表头，返回 0。"""
    out = tmp_path / "out.csv"
    n = export_mod.export_csv(conn, str(out))
    assert n == 0
    assert _read_rows(out) == [["日期", "分类", "金额(元)", "说明"]]
