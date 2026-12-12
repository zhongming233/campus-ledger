import pytest

from campus_ledger import db


@pytest.fixture
def conn(tmp_path):
    """每个测试使用独立的临时数据库，不碰真实数据。"""
    c = db.connect(tmp_path / "test.db")
    db.init_db(c)
    yield c
    c.close()
