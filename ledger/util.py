"""通用工具：终端对齐、日期校验。"""

import unicodedata
from datetime import datetime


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
