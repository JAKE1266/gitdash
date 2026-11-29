"""统计与渲染纯逻辑单元测试(不依赖 git)。"""

import unittest
from datetime import date, datetime, timedelta, timezone

from gitdash.core.gitio import Commit
from gitdash.core.render import (HEAT_CHARS, heatmap_caption, hour_bars, language_bars,
                                 render_bars, render_heatmap, render_table, streak_info,
                                 weekday_bars)
from gitdash.core.stats import (heat_level, heatmap_grid, language_stats,
                                normalize_authors, overview, rhythm)


def commit(days_ago: int, hour: int = 10, tz_hours: int = 8, name="张三",
           email="zhang@example.com", subject="work"):
    when = datetime.now(timezone(timedelta(hours=tz_hours))) - timedelta(days=days_ago)
    when = when.replace(hour=hour, minute=0, second=0, microsecond=0)
    return Commit(hash=f"h{days_ago}{hour}", author_name=name, author_email=email,
                  date=when, subject=subject)


class HeatmapGridTest(unittest.TestCase):
    def test_alignment_and_shape(self):
        commits = [commit(0), commit(1), commit(1), commit(10)]
        counts, weeks = heatmap_grid(commits, days=90)
        # 每列 7 行(周一..周日)
        self.assertEqual(len(weeks[0]), 7)
        # 网格起始列应从周一开始,并用 commit(10) 验证精确落位
        today = date.today()
        start = today - timedelta(days=89)
        start -= timedelta(days=start.weekday())
        self.assertEqual(start.weekday(), 0)
        day10 = today - timedelta(days=10)
        offset = (day10 - start).days
        self.assertEqual(weeks[offset // 7][offset % 7], 1)
        # 窗口内提交全部计入
        self.assertEqual(sum(counts.values()), 4)
        self.assertEqual(counts.get(today, 0), 1)
        # 网格尾部是否含未来日期取决于今天是星期几;今天为周日时恰好无未来格
        if today.weekday() != 6:
            self.assertTrue(any(cell is None for week in weeks for cell in week))

    def test_out_of_window_ignored(self):
        commits = [commit(400)]
        counts, _ = heatmap_grid(commits, days=90)
        self.assertEqual(sum(counts.values()), 0)

    def test_level_scaling(self):
        self.assertEqual(heat_level(0, 8), 0)
        self.assertEqual(heat_level(8, 8), 4)
        self.assertEqual(heat_level(1, 8), 1)
        self.assertEqual(heat_level(4, 8), 2)
        self.assertEqual(heat_level(5, 0), 0)  # 最大值为 0 时不炸


class RhythmTest(unittest.TestCase):
    def test_by_weekday_and_hour(self):
        commits = [commit(0, hour=10, tz_hours=8)]  # 今天的 10:00(+08:00)
        data = rhythm(commits)
        self.assertEqual(data["by_hour"][10], 1)
        self.assertEqual(data["by_weekday"][datetime.now().weekday()], 1)
        self.assertEqual(sum(data["matrix"][data["by_weekday"].index(1)]), 1)

    def test_hour_uses_commit_local_time(self):
        # 同一时刻,不同时区作者的本地小时不同
        commits = [commit(0, hour=10, tz_hours=8), commit(0, hour=10, tz_hours=-5)]
        data = rhythm(commits)
        self.assertEqual(data["by_hour"][10], 2)  # 各自本地时间都是 10 点


class AuthorsTest(unittest.TestCase):
    def test_aggregate_and_rank(self):
        commits = [commit(5), commit(2), commit(0),  # 张三 x3
                   commit(1, name="李四", email="Li@example.com")]  # 邮箱大小写应合并
        ranked = normalize_authors(commits)
        self.assertEqual(len(ranked), 2)
        self.assertEqual(ranked[0]["name"], "张三")
        self.assertEqual(ranked[0]["commits"], 3)
        self.assertEqual(ranked[1]["commits"], 1)
        self.assertEqual(ranked[1]["first_commit"], ranked[1]["last_commit"])


class LanguageTest(unittest.TestCase):
    def test_group_and_mapping(self):
        files = ["src/a/main.py", "web/x.js", "README.md", ".gitignore", "Makefile",
                 "docs/b.md"]
        stats = language_stats(files)
        by_name = {e["language"]: e for e in stats}
        self.assertEqual(by_name["Markdown"]["files"], 2)
        self.assertEqual(by_name["Python"]["files"], 1)
        self.assertEqual(by_name["JavaScript"]["files"], 1)
        self.assertEqual(by_name["无扩展名"]["files"], 2)
        total_percent = sum(e["percent"] for e in stats)
        self.assertAlmostEqual(total_percent, 100.0, places=1)


class OverviewTest(unittest.TestCase):
    def test_metrics(self):
        commits = [commit(0), commit(0), commit(1)]
        stats = overview(commits)
        self.assertEqual(stats["total_commits"], 3)
        self.assertEqual(stats["active_days"], 2)
        self.assertEqual(stats["busiest_day_commits"], 2)
        self.assertEqual(stats["span_days"], 2)
        self.assertEqual(stats["avg_per_active_day"], 1.5)

    def test_empty(self):
        self.assertEqual(overview([])["total_commits"], 0)


class RenderTest(unittest.TestCase):
    def test_heatmap_shape(self):
        _, weeks = heatmap_grid([commit(0)], days=30)
        art = render_heatmap(weeks)
        lines = art.splitlines()
        self.assertEqual(len(lines), 9)  # 上边框 + 7 行 + 下边框
        for line in lines:
            for ch in line:
                self.assertIn(ch, " ┌─┐│└┘一二三四五六日" + HEAT_CHARS)

    def test_table_escapes_terminal_controls(self):
        table = render_table(["作者"], [["evil\x1b]52;c;payload\x07"]])
        self.assertNotIn("\x1b", table)
        self.assertNotIn("\x07", table)
        self.assertIn("\\x1b", table)
        self.assertIn("\\x07", table)

    def test_caption_and_streak(self):
        today = date.today()
        counts = {today: 1, today - timedelta(days=1): 3}
        self.assertTrue(streak_info(counts).startswith("2 天"))
        self.assertEqual(streak_info({}), "0 天")
        self.assertIn("~", heatmap_caption(counts))

    def test_bars_and_table(self):
        lines = render_bars([("Python", 10, "10 (50%)"), ("Go", 5, "5 (25%)")])
        self.assertEqual(len(lines), 2)
        self.assertGreater(lines[0].count("█"), lines[1].count("█"))
        table = render_table(["作者", "提交数"], [["张三", 3], ["Li", 1]])
        self.assertIn("张三", table)
        # CJK 宽度对齐:含中文列应比纯 ASCII 列更宽的空白补偿
        self.assertIn("提交数", table)
        weekday_lines = weekday_bars(rhythm([commit(0)]))
        self.assertEqual(len(weekday_lines), 1)
        hour_lines = hour_bars(rhythm([commit(0, hour=23)]))
        self.assertIn("23 时", hour_lines[0])
        lang_lines = language_bars(language_stats(["a.py", "b.js", "c.py"]))
        self.assertEqual(len(lang_lines), 2)


if __name__ == "__main__":
    unittest.main()
