import pytest

from ledger import store


def test_init_seeds_presets(conn):
    assert [a.name for a in store.list_accounts(conn)] == ["现金"]
    expense = [c.name for c in store.list_categories(conn, "expense")]
    income = [c.name for c in store.list_categories(conn, "income")]
    assert "餐饮" in expense and "其他" in expense
    assert "生活费" in income and "其他" in income


def test_init_is_idempotent(conn):
    store.init_db(conn)
    store.init_db(conn)
    assert len(store.list_accounts(conn)) == 1
    assert len(store.list_categories(conn)) == 11  # 7 支出 + 4 收入


def test_add_and_list_transaction(conn):
    tx = store.add_transaction(
        conn, type="expense", amount_cents=1250, category="餐饮",
        description="午饭", date="2026-12-09",
    )
    assert tx.category == "餐饮"
    assert tx.account == "现金"
    assert len(store.list_transactions(conn)) == 1


def test_add_requires_category(conn):
    with pytest.raises(ValueError):
        store.add_transaction(conn, type="expense", amount_cents=100, date="2026-12-09")


def test_category_kind_mismatch(conn):
    with pytest.raises(ValueError):
        store.add_transaction(
            conn, type="income", amount_cents=100, category="餐饮", date="2026-12-09"
        )


def test_transfer(conn):
    store.add_account(conn, "支付宝")
    tx = store.add_transaction(
        conn, type="transfer", amount_cents=20000,
        account="现金", to_account="支付宝", date="2026-12-09",
    )
    assert tx.to_account == "支付宝"
    assert tx.category is None


def test_transfer_same_account_rejected(conn):
    with pytest.raises(ValueError):
        store.add_transaction(
            conn, type="transfer", amount_cents=100,
            account="现金", to_account="现金", date="2026-12-09",
        )


def test_delete_account_in_use_rejected(conn):
    store.add_transaction(
        conn, type="expense", amount_cents=100, category="餐饮", date="2026-12-09"
    )
    with pytest.raises(ValueError):
        store.delete_account(conn, "现金")


def test_update_transaction(conn):
    tx = store.add_transaction(
        conn, type="expense", amount_cents=1000, category="餐饮",
        description="午饭", date="2026-12-09",
    )
    updated = store.update_transaction(conn, tx.id, amount_cents=2000, description="晚饭")
    assert updated.amount_cents == 2000
    assert updated.description == "晚饭"


def test_delete_transaction(conn):
    tx = store.add_transaction(
        conn, type="expense", amount_cents=1000, category="餐饮", date="2026-12-09"
    )
    store.delete_transaction(conn, tx.id)
    assert store.list_transactions(conn) == []
