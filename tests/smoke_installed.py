import importlib.metadata as metadata
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from gitdash import __version__, collect_commits, list_files

dist = metadata.distribution("gitdash")
assert dist.version == "1.0.0" == __version__
assert dist.metadata["Requires-Python"] == ">=3.9"
assert dist.metadata.get_all("Requires-Dist") is None
files = {str(item) for item in dist.files or []}
top_levels = {
    name.split("/", 1)[0] for name in files
    if not name.split("/", 1)[0].endswith(".dist-info")
    and not name.startswith("../")
}
assert top_levels == {"cjktable", "gitdash"}, top_levels
entry_name = next(name for name in files if name.endswith("entry_points.txt"))
entry_points = dist.locate_file(entry_name).read_text(encoding="utf-8")
assert "gitdash = gitdash.cli:main" in entry_points

executable_name = "gitdash.exe" if os.name == "nt" else "gitdash"
root = Path(sys.executable).parent
candidates = [root / executable_name, root / "Scripts" / executable_name]
executable = next((path for path in candidates if path.is_file()), None)
assert executable is not None, candidates

env = os.environ.copy()
env["PYTHONIOENCODING"] = "cp1252:strict"
env["PYTHONUTF8"] = "0"
env["PYTHONPATH"] = ""


def run(*args):
    result = subprocess.run(
        args, env=env, capture_output=True, text=True, encoding="utf-8",
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


assert run(sys.executable, "-m", "gitdash", "--version").strip() == "gitdash 1.0.0"
assert run(str(executable), "--version").strip() == "gitdash 1.0.0"
assert "仪表盘" in run(sys.executable, "-m", "gitdash", "--help")

with tempfile.TemporaryDirectory() as tmp:
    directory = Path(tmp) / "repo"
    directory.mkdir()
    subprocess.run(["git", "init", "-b", "main", "."], cwd=directory, check=True,
                   capture_output=True)
    subprocess.run(["git", "config", "user.name", "张三"], cwd=directory, check=True)
    subprocess.run(["git", "config", "user.email", "zhang@example.com"],
                   cwd=directory, check=True)
    filename = "separator\u2028.py"
    (directory / filename).write_text("print('x')\n", encoding="utf-8")
    subject = "line\u2028separator\x1fsubject"
    subprocess.run(["git", "add", "--", filename], cwd=directory, check=True)
    subprocess.run(["git", "commit", "-m", subject], cwd=directory, check=True,
                   capture_output=True)
    commits = collect_commits(directory)
    assert len(commits) == 1
    assert commits[0].subject == subject
    assert filename in list_files(directory)
    payload = json.loads(run(
        sys.executable, "-m", "gitdash", str(directory), "--json",
    ))
    assert payload["overview"]["total_commits"] == 1
    assert payload["languages"] == [{"language": "Python", "files": 1, "percent": 100.0}]

print("gitdash installed smoke: OK")
