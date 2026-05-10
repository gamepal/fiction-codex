import subprocess
from pathlib import Path
import os
import sys

from typer.testing import CliRunner

from fiction_codex.cli import app
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.writer import write_batch


def test_cli_has_run_command() -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "run" in result.stdout
def test_cli_run_command_smoke() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    env = os.environ.copy()
    pythonpath_parts = [str(repo_root / "src")]
    if existing_pythonpath := env.get("PYTHONPATH"):
        pythonpath_parts.append(existing_pythonpath)
    env["PYTHONPATH"] = os.pathsep.join(pythonpath_parts)

    result = subprocess.run(
        [sys.executable, "-m", "fiction_codex.cli", "run", "sample-task", "chapter1.txt"],
        capture_output=True,
        text=True,
        check=False,
        cwd=repo_root,
        env=env,
    )

    assert result.returncode == 0, result.stderr
    assert "task_dir=sample-task" in result.stdout
    assert "source_txt=chapter1.txt" in result.stdout


def test_write_batch_creates_markdown_chapters(tmp_path: Path) -> None:
    task_paths = TaskPaths.from_root(tmp_path / "task")
    task_paths.ensure_dirs()

    write_batch(
        book_title="修罗剑神",
        batch_start=1,
        batch_end=3,
        task_paths=task_paths,
    )

    expected_names = [
        "修罗剑神.ch01.md",
        "修罗剑神.ch02.md",
        "修罗剑神.ch03.md",
    ]
    assert sorted(path.name for path in task_paths.chapters_dir.iterdir()) == expected_names

    chapter = task_paths.chapters_dir / "修罗剑神.ch01.md"
    assert chapter.exists()
    assert chapter.read_text(encoding="utf-8") == (
        "---\n"
        "chapter: 1\n"
        "volume: 1\n"
        "status: draft\n"
        "---\n\n"
        "# 第01章\n\n"
        "这里是自动生成章节占位正文。\n"
    )
