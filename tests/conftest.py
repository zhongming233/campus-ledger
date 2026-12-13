import pytest

from ledger import store


@pytest.fixture
def conn(tmp_path):
    """每个测试使用独立的临时数据库，不碰真实数据。"""
    c = store.connect(tmp_path / "test.db")
    store.init_db(c)
    yield c
    c.close()
