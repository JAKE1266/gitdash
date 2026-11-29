"""gitdash 命令行入口。

::

    gitdash            # 当前目录仓库的仪表盘
    gitdash D:/work/api-server
    gitdash . --json   # 脚本化输出
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .core.gitio import collect_commits, is_git_repo, list_files
from .core.render import (author_table, heatmap_caption, hour_bars, language_bars,
                          render_heatmap, streak_info, terminal_safe, weekday_bars)
from .core.stats import heatmap_grid, language_stats, normalize_authors, overview, rhythm


def _print_json(data) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def cmd_report(args) -> int:
    repo = Path(args.repo).resolve() if args.repo else Path.cwd()
    if not is_git_repo(repo):
        print(f"错误:{repo} 不是 git 仓库(或未安装 git)。", file=sys.stderr)
        return 1
    try:
        commits = collect_commits(repo)
    except RuntimeError as exc:
        if "does not have any commits" in str(exc):
            print(f"仓库 {repo} 还没有任何提交,先 commit 几次再来吧。", file=sys.stderr)
        else:
            print(f"错误:{exc}", file=sys.stderr)
        return 1

    files = list_files(repo)
    counts, weeks = heatmap_grid(commits, days=args.days)
    data = {
        "repo": str(repo),
        "overview": overview(commits),
        "authors": normalize_authors(commits),
        "languages": language_stats(files),
        "rhythm": rhythm(commits),
        "by_day": {day.isoformat(): n for day, n in sorted(counts.items())},
    }
    if args.json:
        _print_json(data)
        return 0

    stats = data["overview"]
    print(f"gitdash · Git 仓库仪表盘 v{__version__}")
    print(f"仓库:{terminal_safe(data['repo'])}")
    print()
    print("◆ 总览")
    print(f"  提交总数 {stats['total_commits']} | 活跃 {stats['active_days']}/{stats['span_days']} 天"
          f" | 日均 {stats['avg_per_day']} 次 | 连续提交 {streak_info(counts)}")
    print(f"  首次提交 {stats['first_commit']} | 最近提交 {stats['last_commit']}")
    print(f"  最高产的一天:{stats['busiest_day']}({stats['busiest_day_commits']} 次)")
    print()
    print(f"◆ 提交热力图(近 {args.days} 天)")
    print(render_heatmap(weeks))
    print(f"  {heatmap_caption(counts, window_days=args.days)}")
    print()
    print("◆ 贡献者")
    print(author_table(data["authors"]))
    print()
    print(f"◆ 语言构成(tracked 文件 {sum(e['files'] for e in data['languages'])} 个)")
    for line in language_bars(data["languages"]):
        print(line)
    print()
    print("◆ 编码作息(按提交本地时间)")
    print("  按星期:")
    for line in weekday_bars(data["rhythm"]):
        print(line)
    print("  按小时(Top):")
    for line in hour_bars(data["rhythm"]):
        print(line)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gitdash",
        description="gitdash —— 零依赖的 Git 仓库终端仪表盘:热力图 / 贡献者 / 语言 / 作息",
    )
    parser.add_argument("--version", action="version", version=f"gitdash {__version__}")
    parser.add_argument("repo", nargs="?", default=None,
                        help="仓库路径(默认当前目录)")
    parser.add_argument("--days", type=int, default=365,
                        help="热力图统计窗口天数(默认 365)")
    parser.add_argument("--json", action="store_true", help="以 JSON 输出统计结果")
    parser.set_defaults(func=cmd_report)
    return parser


def _configure_standard_streams() -> None:
    """旧编码控制台(如 cp1252)下保证中文正常输出。"""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")


def main(argv=None) -> int:
    _configure_standard_streams()
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except KeyboardInterrupt:
        print("\n已取消。")
        return 130
    except BrokenPipeError:
        return 0
    except (RuntimeError, NotADirectoryError, ValueError, OSError) as exc:
        print(f"错误:{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
