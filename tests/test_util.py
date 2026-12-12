import pytest

from campus_ledger.util import cents_to_yuan, fmt_amount, yuan_to_cents


def test_yuan_to_cents():
    assert yuan_to_cents("12.5") == 1250
    assert yuan_to_cents("12.50") == 1250
    assert yuan_to_cents("12") == 1200
    assert yuan_to_cents("0.01") == 1


@pytest.mark.parametrize("bad", ["abc", "-1", "1.234", "", "1.2.3"])
def test_yuan_to_cents_invalid(bad):
    with pytest.raises(ValueError):
        yuan_to_cents(bad)


def test_cents_to_yuan():
    assert cents_to_yuan(1250) == "12.50"
    assert cents_to_yuan(1) == "0.01"
    assert cents_to_yuan(-123) == "-1.23"


def test_fmt_amount():
    assert fmt_amount(1250) == "￥12.50"
    assert fmt_amount(-123) == "-￥1.23"
