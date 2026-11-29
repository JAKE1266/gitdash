"""gitdash —— 零依赖的 Git 仓库终端仪表盘。

给任意 git 仓库一条命令生成:提交热力图 / 贡献者排行 / 语言构成 / 编码作息::

    from gitdash import collect_commits, overview

    commits = collect_commits(".")
    print(overview(commits))
"""

from gitdash.core.gitio import Commit, collect_commits, is_git_repo, list_files
from gitdash.core.stats import heatmap_grid, language_stats, normalize_authors, overview, rhythm

__version__ = "1.0.0"

__all__ = [
    "Commit",
    "collect_commits",
    "heatmap_grid",
    "is_git_repo",
    "language_stats",
    "list_files",
    "normalize_authors",
    "overview",
    "rhythm",
    "__version__",
]
