"""端到端集成测试:用真实的 git 命令搭建临时仓库再跑仪表盘。"""

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from gitdash.cli import main
from gitdash.core.gitio import collect_commits, is_git_repo, list_files


def iso(days_ago: int, hour: int = 10, tz: str = "+08:00") -> str:
    day = date.today() - timedelta(days=days_ago)
    return f"{day.isoformat()}T{hour:02d}:00:00{tz}"


class TempRepo:
    """用真实 git 命令逐步搭建的临时仓库。"""

    def __init__(self, root: Path):
        self.root = root
        root.mkdir(parents=True, exist_ok=True)
        self._git("init", "-b", "main", ".")

    def _git(self, *args: str) -> None:
        proc = subprocess.run(["git", "-C", str(self.root), *args],
                              capture_output=True, text=True, encoding="utf-8")
        if proc.returncode != 0:
            raise AssertionError(f"git {' '.join(args)} 失败:{proc.stderr}")

    def commit(self, filename: str, content: str, message: str,
               author=("张三", "zhang@example.com"), when: str = iso(0)):
        name, email = author
        path = self.root / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        env = {**os.environ,
               "GIT_AUTHOR_NAME": name, "GIT_AUTHOR_EMAIL": email,
               "GIT_COMMITTER_NAME": name, "GIT_COMMITTER_EMAIL": email,
               "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when}
        self._git("add", filename)
        proc = subprocess.run(["git", "-C", str(self.root), "commit", "-m", message,
                               f"--author={name} <{email}>"],
                              env=env, capture_output=True, text=True, encoding="utf-8")
        if proc.returncode != 0:
            raise AssertionError(f"git commit 失败:{proc.stderr}")


class IntegrationTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name) / "demo-repo"
        self.fixture = TempRepo(self.repo)
        # 两位作者、多种文件类型、日期分布在近几天
        self.fixture.commit("src/main.py", "print('hi')", "init project",
                            when=iso(6, hour=9))
        self.fixture.commit("src/utils.py", "def f(): pass", "add utils",
                            when=iso(3, hour=10))
        self.fixture.commit("README.md", "# demo", "docs",
                            author=("李四", "Li@example.com"), when=iso(1, hour=14))
        self.fixture.commit("src/main.py", "print('hi v2')", "update",
                            when=iso(0, hour=11))
        self.fixture.commit("web/app.js", "console.log(1)", "feat web",
                            author=("李四", "li@example.com"), when=iso(0, hour=16))

    def run_cli(self, *args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = main(list(args))
        return code, stdout.getvalue(), stderr.getvalue()

    def test_is_git_repo(self):
        self.assertTrue(is_git_repo(self.repo))
        self.assertFalse(is_git_repo(self.repo.parent))

    def test_collect_commits(self):
        commits = collect_commits(self.repo)
        self.assertEqual(len(commits), 5)
        subjects = {c.subject for c in commits}
        self.assertIn("init project", subjects)
        emails = {c.author_email for c in commits}
        self.assertEqual(emails, {"zhang@example.com", "li@example.com"})

    def test_collect_commits_preserves_unusual_subject(self):
        subject = "line\u2028separator\x1fsubject"
        self.fixture.commit("subject.txt", "content", subject)
        commits = collect_commits(self.repo)
        self.assertEqual(len(commits), 6)
        self.assertIn(subject, {commit.subject for commit in commits})

    def test_list_files_preserves_unusual_paths(self):
        paths = {"separator\u2028.py"}
        if os.name != "nt":
            paths.update({"odd\nname.py", "carriage\rreturn.py"})
        for path in paths:
            self.fixture.commit(path, "content", f"add {path}")
        self.assertTrue(paths <= set(list_files(self.repo)))

    def test_help_under_cp1252_strict(self):
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "cp1252:strict"
        env["PYTHONUTF8"] = "0"
        result = subprocess.run(
            [sys.executable, "-m", "gitdash", "--help"],
            env=env, capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("仪表盘", result.stdout)

    def test_cli_json(self):
        code, out, _ = self.run_cli(str(self.repo), "--json")
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["overview"]["total_commits"], 5)
        self.assertEqual(len(data["authors"]), 2)
        self.assertEqual(data["authors"][0]["name"], "张三")  # 3 次 > 李四 2 次
        languages = {e["language"] for e in data["languages"]}
        self.assertIn("Python", languages)
        self.assertIn("Markdown", languages)
        self.assertGreater(data["overview"]["active_days"], 1)
        self.assertIn(str(date.today().isoformat()), data["by_day"])

    def test_cli_human_dashboard(self):
        code, out, _ = self.run_cli(str(self.repo))
        self.assertEqual(code, 0)
        for marker in ("提交热力图", "贡献者", "语言构成", "编码作息", "张三", "李四"):
            self.assertIn(marker, out)

    def test_cli_on_non_repo(self):
        code, _, err = self.run_cli(str(self.repo.parent), "--json")
        self.assertEqual(code, 1)
        self.assertIn("不是 git 仓库", err)

    def test_empty_repo(self):
        empty_root = Path(tempfile.mkdtemp()) / "empty"
        TempRepo(empty_root)  # 只 init 不提交
        code, _, err = self.run_cli(str(empty_root))
        self.assertEqual(code, 1)
        self.assertIn("没有任何提交", err)

    def test_custom_days_window(self):
        code, out, _ = self.run_cli(str(self.repo), "--days", "7", "--json")
        self.assertEqual(code, 0)
        data = json.loads(out)
        # 6 天前的提交仍在 7 天窗口内
        self.assertEqual(data["overview"]["total_commits"], 5)


if __name__ == "__main__":
    unittest.main()
