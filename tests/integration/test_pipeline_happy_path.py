import os
import shutil
import subprocess
import sysconfig
from pathlib import Path

from typer.testing import CliRunner

from fiction_codex.cli import app
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.writer import write_batch


def test_cli_has_run_command() -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "run" in result.stdout


def _find_cli_executable() -> str:
    script_name = "fiction-codex.exe" if os.name == "nt" else "fiction-codex"
    found = shutil.which("fiction-codex")
    if found is not None:
        return found

    fallback = Path(sysconfig.get_path("scripts")) / script_name
    return str(fallback)


def test_cli_run_command_smoke() -> None:
    result = subprocess.run(
        [_find_cli_executable(), "run", "sample-task", "chapter1.txt"],
        capture_output=True,
        text=True,
        check=False,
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

    chapter = task_paths.chapters_dir / "修罗剑神.ch01.md"
    assert chapter.exists()
    assert "status: draft" in chapter.read_text(encoding="utf-8")
