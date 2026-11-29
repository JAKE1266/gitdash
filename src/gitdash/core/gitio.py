"""git 命令采集与解析:唯一的外部依赖是 git 可执行文件本身。

提交字段与记录均用 NUL 分隔,避免 Unicode 行分隔符和特殊文件名破坏解析。
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

_FIELD_SEP = "\0"


@dataclass
class Commit:
    """一条提交记录(date 保留作者当时所在时区)。"""

    hash: str
    author_name: str
    author_email: str
    date: datetime
    subject: str


def _run_git(repo, *args: str) -> str:
    repo = Path(repo)
    if not repo.is_dir():
        raise NotADirectoryError(f"目录不存在:{repo}")
    cmd = ["git", "-C", str(repo), *args]
    try:
        proc = subprocess.run(cmd, capture_output=True, check=True)
    except FileNotFoundError as exc:
        raise RuntimeError("未找到 git 命令,请确认已安装 Git 并加入 PATH") from exc
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or b"").decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"git 执行失败:{' '.join(args)}\n{detail}") from exc
    return proc.stdout.decode("utf-8", errors="replace")


def is_git_repo(repo) -> bool:
    """判断目录是否为一个 git 工作区。"""
    try:
        out = _run_git(repo, "rev-parse", "--is-inside-work-tree")
    except (RuntimeError, NotADirectoryError):
        return False
    return out.strip() == "true"


def parse_git_date(text: str) -> datetime:
    """解析 git 的 iso-strict 日期(兼容 Python 3.9 不认识 Z 后缀的问题)。"""
    text = text.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    return datetime.fromisoformat(text)


def collect_commits(repo) -> list:
    """读取全部提交(按 git 默认的时间倒序)。空仓库抛 RuntimeError。"""
    fmt = f"%H%x00%an%x00%aE%x00%ad%x00%s"
    out = _run_git(repo, "log", "-z", f"--pretty=format:{fmt}", "--date=iso-strict")
    commits = []
    fields = out.split(_FIELD_SEP)
    for offset in range(0, len(fields), 5):
        parts = fields[offset:offset + 5]
        if len(parts) != 5:
            continue
        commit_hash, name, email, when, subject = parts
        try:
            commits.append(Commit(commit_hash[:8], name, email.lower(),
                                  parse_git_date(when), subject))
        except ValueError:
            continue
    return commits


def list_files(repo) -> list:
    """列出当前 tracked 的全部文件路径。"""
    out = _run_git(repo, "ls-files", "-z")
    return [path for path in out.split("\0") if path]
