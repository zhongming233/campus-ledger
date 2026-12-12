"""通用工具：金额解析/格式化、终端对齐、日期校验。"""

import unicodedata
from datetime import datetime
from decimal import Decimal, InvalidOperation


def yuan_to_cents(value) -> int:
    """把「元」字符串解析为整数「分」。金额必须是非负、最多两位小数。"""
    s = str(value).strip()
    try:
        d = Decimal(s)
    except InvalidOperation:
        raise ValueError(f"无效金额：{value!r}")
    if not d.is_finite() or d < 0:
        raise ValueError(f"金额必须是非负数：{value!r}")
    cents = d * 100
    if cents != cents.to_integral_value():
        raise ValueError("金额最多两位小数")
    return int(cents)


def cents_to_yuan(cents: int) -> str:
    """把整数「分」格式化为两位小数的「元」字符串。"""
    sign = "-" if cents < 0 else ""
    cents = abs(int(cents))
    return f"{sign}{cents // 100}.{cents % 100:02d}"


def fmt_amount(cents: int) -> str:
    """金额展示，如 `￥12.50` / `-￥1.23`。"""
    s = cents_to_yuan(cents)
    if s.startswith("-"):
        return f"-￥{s[1:]}"
    return f"￥{s}"


def display_width(s) -> int:
    """计算字符串在终端中的显示宽度（中日韩全角按 2 计）。"""
    return sum(
        2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
        for ch in str(s)
    )


def pad(s, width: int) -> str:
    """按显示宽度在右侧补空格到指定宽度。"""
    s = str(s)
    return s + " " * max(0, width - display_width(s))


def check_date(value: str) -> None:
    """校验日期是否为 YYYY-MM-DD，否则抛 ValueError。"""
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except (ValueError, TypeError):
        raise ValueError(f"日期格式应为 YYYY-MM-DD：{value!r}")
