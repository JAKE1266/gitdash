"""统计计算:全部是纯函数,输入 Commit/文件列表,输出可直接 JSON 化的数据。"""

from __future__ import annotations

from collections import Counter
from datetime import date, timedelta

WEEKDAYS = ("周一", "周二", "周三", "周四", "周五", "周六", "周日")

#: 常见扩展名 -> 语言名(未收录的显示 .ext)
LANG_NAMES = {
    "py": "Python", "js": "JavaScript", "ts": "TypeScript", "jsx": "React JSX",
    "tsx": "React TSX", "html": "HTML", "css": "CSS", "scss": "SCSS",
    "go": "Go", "rs": "Rust", "java": "Java", "kt": "Kotlin", "swift": "Swift",
    "c": "C", "h": "C 头文件", "cpp": "C++", "cs": "C#", "php": "PHP", "rb": "Ruby",
    "md": "Markdown", "json": "JSON", "yaml": "YAML", "yml": "YAML", "toml": "TOML",
    "xml": "XML", "sql": "SQL", "sh": "Shell", "bat": "Batch", "ps1": "PowerShell",
    "txt": "Text", "csv": "CSV", "ini": "INI", "cfg": "Config",
}


def normalize_authors(commits) -> list:
    """按邮箱聚合作者,返回提交数降序的列表。"""
    authors: dict = {}
    for commit in commits:
        key = commit.author_email or commit.author_name
        info = authors.setdefault(key, {"name": commit.author_name, "commits": 0,
                                        "first": None, "last": None})
        info["commits"] += 1
        if info["first"] is None or commit.date < info["first"]:
            info["first"] = commit.date
        if info["last"] is None or commit.date > info["last"]:
            info["last"] = commit.date
    ranked = sorted(authors.values(), key=lambda a: a["commits"], reverse=True)
    return [{
        "name": a["name"],
        "commits": a["commits"],
        "first_commit": a["first"].date().isoformat(),
        "last_commit": a["last"].date().isoformat(),
    } for a in ranked]


def heatmap_grid(commits, days: int = 365):
    """最近 ``days`` 天的按日提交计数与周对齐网格。

    返回 ``(counts, weeks)``:``counts`` 是 ``{date: n}``;``weeks`` 为列=周、
    行=周一..周日的矩阵,未来的日期格为 ``None``。起始列对齐到周一。
    """
    if days < 1:
        raise ValueError("days 至少为 1")
    today = date.today()
    start = today - timedelta(days=days - 1)
    start -= timedelta(days=start.weekday())  # 向前对齐到周一
    counts: Counter = Counter()
    for commit in commits:
        day = commit.date.date()
        if start <= day <= today:
            counts[day] += 1
    weeks = []
    cursor = start
    while cursor <= today:
        week = []
        for i in range(7):
            day = cursor + timedelta(days=i)
            week.append(counts.get(day, 0) if day <= today else None)
        weeks.append(week)
        cursor += timedelta(days=7)
    return counts, weeks


def heat_level(count: int, max_count: int) -> int:
    """0-4 五档热力级别(0 表示无提交)。"""
    if count <= 0 or max_count <= 0:
        return 0
    return max(1, min(4, -(-4 * count // max_count)))  # 向上取整除


def rhythm(commits) -> dict:
    """编码作息:星期分布、小时分布、星期×小时矩阵(使用提交自身的本地时区)。"""
    by_weekday = [0] * 7
    by_hour = [0] * 24
    matrix = [[0] * 24 for _ in range(7)]
    for commit in commits:
        local = commit.date
        by_weekday[local.weekday()] += 1
        by_hour[local.hour] += 1
        matrix[local.weekday()][local.hour] += 1
    return {"by_weekday": by_weekday, "by_hour": by_hour, "matrix": matrix}


def overview(commits) -> dict:
    """总览指标:总数、跨度、日均、最高产的一天等。"""
    if not commits:
        return {"total_commits": 0}
    dates = [commit.date.date() for commit in commits]
    per_day = Counter(dates)
    busiest, busiest_n = per_day.most_common(1)[0]
    first, last = min(dates), max(dates)
    span = max(1, (last - first).days + 1)
    return {
        "total_commits": len(commits),
        "first_commit": first.isoformat(),
        "last_commit": last.isoformat(),
        "span_days": span,
        "active_days": len(per_day),
        "avg_per_day": round(len(commits) / span, 2),
        "avg_per_active_day": round(len(commits) / len(per_day), 2),
        "busiest_day": busiest.isoformat(),
        "busiest_day_commits": busiest_n,
    }


def language_stats(files) -> list:
    """按扩展名统计 tracked 文件,数量降序,返回语言名/数量/占比。"""
    counter: Counter = Counter()
    names: dict = {}
    for path in files:
        base = path.replace("\\", "/").rsplit("/", 1)[-1]
        if base.startswith(".") and "." not in base[1:]:
            key = "无扩展名"
        elif "." in base:
            key = base.rsplit(".", 1)[-1].lower()
        else:
            key = "无扩展名"
        counter[key] += 1
        names[key] = LANG_NAMES.get(key, "无扩展名" if key == "无扩展名" else f".{key}")
    total = sum(counter.values()) or 1
    return [{"language": names[key], "files": n,
             "percent": round(n / total * 100, 1)}
            for key, n in counter.most_common()]
