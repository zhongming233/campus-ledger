import pytest

from campus_ledger import repository as repo


def test_add_and_list_transaction(conn):
    tx = repo.add_transaction(
        conn, type="expense", amount_cents=1250, category="餐饮",
        description="午饭", date="2026-12-09",
    )
    assert tx.category == "餐饮"
    assert tx.account == "现金"
    assert len(repo.list_transactions(conn)) == 1


def test_add_requires_category(conn):
    with pytest.raises(ValueError):
        repo.add_transaction(conn, type="expense", amount_cents=100, date="2026-12-09")


def test_category_kind_mismatch(conn):
    with pytest.raises(ValueError):
        repo.add_transaction(
            conn, type="income", amount_cents=100, category="餐饮", date="2026-12-09"
        )


def test_transfer(conn):
    repo.add_account(conn, "支付宝")
    tx = repo.add_transaction(
        conn, type="transfer", amount_cents=20000,
        account="现金", to_account="支付宝", date="2026-12-09",
    )
    assert tx.to_account == "支付宝"
    assert tx.category is None


def test_transfer_same_account_rejected(conn):
    with pytest.raises(ValueError):
        repo.add_transaction(
            conn, type="transfer", amount_cents=100,
            account="现金", to_account="现金", date="2026-12-09",
        )


def test_delete_account_in_use_rejected(conn):
    repo.add_transaction(
        conn, type="expense", amount_cents=100, category="餐饮", date="2026-12-09"
    )
    with pytest.raises(ValueError):
        repo.delete_account(conn, "现金")


def test_update_transaction(conn):
    tx = repo.add_transaction(
        conn, type="expense", amount_cents=1000, category="餐饮",
        description="午饭", date="2026-12-09",
    )
    updated = repo.update_transaction(conn, tx.id, amount_cents=2000, description="晚饭")
    assert updated.amount_cents == 2000
    assert updated.description == "晚饭"


def test_delete_transaction(conn):
    tx = repo.add_transaction(
        conn, type="expense", amount_cents=1000, category="餐饮", date="2026-12-09"
    )
    repo.delete_transaction(conn, tx.id)
    assert repo.list_transactions(conn) == []
