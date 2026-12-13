"""金额在「元」文本和「分」整数之间转换、格式化。"""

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
