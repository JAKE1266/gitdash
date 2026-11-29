"""ASCII 渲染:热力图、条形图、表格(全角字符对齐)。

排版原语来自自研微库 cjktable(https://github.com/JAKE1266/cjktable)。
"""

from __future__ import annotations

from collections import Counter
from datetime import date, timedelta
import unicodedata

from cjktable import pad, truncate
from cjktable import width as display_width

from gitdash.core.stats import WEEKDAYS, heat_level

#: 热力等级字符:0 无提交 → 4 最多
HEAT_CHARS = " .oO#"
BAR_WIDTH = 28


def terminal_safe(value) -> str:
    text = str(value)
    escaped = []
    for char in text:
        code = ord(char)
        if unicodedata.category(char) not in {"Cc", "Zl", "Zp"}:
            escaped.append(char)
        elif code <= 0xFF:
            escaped.append(f"\\x{code:02x}")
        elif code <= 0xFFFF:
            escaped.append(f"\\u{code:04x}")
        else:
            escaped.append(f"\\U{code:08x}")
    return "".join(escaped)


def render_heatmap(weeks) -> str:
    """周对齐网格 → 带「周」标签与边框的字符画。"""
    flat = [count for week in weeks for count in week if count is not None]
    max_count = max(flat, default=0)
    top = f"   ┌{'─' * len(weeks)}┐"
    bottom = f"   └{'─' * len(weeks)}┘"
    lines = [top]
    for row in range(7):
        cells = []
        for week in weeks:
            count = week[row]
            cells.append(" " if count is None else HEAT_CHARS[heat_level(count, max_count)])
        lines.append(f"{WEEKDAYS[row][1]} │{''.join(cells)}│")
    lines.append(bottom)
    return "\n".join(lines)


def heatmap_caption(counts, window_days: int | None = None) -> str:
    """热力图下方的图例与统计窗口说明。"""
    if window_days is not None:
        today = date.today()
        start = today - timedelta(days=window_days - 1)
        return f"图例:空=无提交  {' '.join(HEAT_CHARS[1:])}=少 → 多  " \
               f"窗口:{start.isoformat()} ~ {today.isoformat()}"
    if counts:
        first, last = min(counts), max(counts)
        return f"图例:空=无提交  {' '.join(HEAT_CHARS[1:])}=少 → 多  " \
               f"有提交的日期:{first.isoformat()} ~ {last.isoformat()}"
    return "图例:空=无提交(统计窗口内没有提交)"


def render_bars(items, width: int = BAR_WIDTH, value_suffix: str = "") -> list:
    """横向条形图行:[(标签, 数值, 数量说明), ...],长度按最大值归一化。"""
    if not items:
        return ["  (无数据)"]
    largest = max(value for _, value, _ in items) or 1
    lines = []
    for label, value, note in items:
        safe_label = terminal_safe(label)
        blocks = max(1, round(value / largest * width))
        lines.append(f"  {pad(truncate(safe_label, 12), 14)} {'█' * blocks} {terminal_safe(note)}")
    return lines


def render_table(headers: list, rows: list) -> str:
    """渲染对齐表格(自动适应中文双宽字符)。"""
    safe_headers = [terminal_safe(header) for header in headers]
    safe_rows = [[terminal_safe(cell) for cell in row] for row in rows]
    widths = [display_width(header) for header in safe_headers]
    for row in safe_rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], display_width(cell))
    lines = ["  ".join(pad(header, widths[i]) for i, header in enumerate(safe_headers)),
             "  ".join("-" * widths[i] for i in range(len(widths)))]
    for row in safe_rows:
        lines.append("  ".join(pad(cell, widths[i]) for i, cell in enumerate(row)))
    return "\n".join(lines)


def weekday_bars(rhythm_data) -> list:
    """按星期的提交量条形图。"""
    items = [(WEEKDAYS[i], n, str(n)) for i, n in enumerate(rhythm_data["by_weekday"]) if n]
    return render_bars(items)


def hour_bars(rhythm_data, top: int = 12) -> list:
    """按小时的提交量条形图,取最活跃的前 ``top`` 个小时。"""
    counter = Counter(dict(enumerate(rhythm_data["by_hour"])))
    items = [(f"{hour:02d} 时", n, str(n))
             for hour, n in counter.most_common(top) if n]
    items.sort(key=lambda item: item[0])
    return render_bars(items)


def language_bars(lang_stats) -> list:
    """语言构成条形图。"""
    items = [(entry["language"], entry["files"], f"{entry['files']} ({entry['percent']}%)")
             for entry in lang_stats[:10]]
    return render_bars(items)


def author_table(author_stats) -> str:
    """贡献者排行表。"""
    rows = [[rank, a["name"], a["commits"], a["first_commit"], a["last_commit"]]
            for rank, a in enumerate(author_stats, start=1)]
    return render_table(["排名", "作者", "提交数", "首次提交", "最近提交"], rows)


def streak_info(counts) -> str:
    """连续提交天数(截至窗口内最后有提交的日子)。"""
    if not counts:
        return "0 天"
    streak, cursor = 0, max(counts)
    while cursor in counts:
        streak += 1
        cursor -= timedelta(days=1)
    return f"{streak} 天(截至 {max(counts).isoformat()})"
