import os
import subprocess
import sys
from pathlib import Path

from typer.testing import CliRunner

from fiction_codex.cli import app
from fiction_codex.orchestrator import run_pipeline
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.writer import write_batch


def test_cli_has_run_command() -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "run" in result.stdout


def test_cli_run_command_smoke(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[2]
    env = os.environ.copy()
    pythonpath_parts = [str(repo_root / "src")]
    if existing_pythonpath := env.get("PYTHONPATH"):
        pythonpath_parts.append(existing_pythonpath)
    env["PYTHONPATH"] = os.pathsep.join(pythonpath_parts)
    source_txt = tmp_path / "source.txt"
    source_txt.write_text("第一章 起风了\n正文A", encoding="utf-8")
    task_dir = tmp_path / "sample-task"

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "fiction_codex.cli",
            "run",
            str(task_dir),
            str(source_txt),
            "修罗剑神",
        ],
        capture_output=True,
        text=True,
        check=False,
        cwd=repo_root,
        env=env,
    )

    assert result.returncode == 0, result.stderr
    assert "pipeline complete" in result.stdout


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


def test_run_pipeline_creates_final_artifacts(tmp_path: Path) -> None:
    source_txt = tmp_path / "source.txt"
    source_txt.write_text("第一章 起风了\n正文A\n\n第二章 夜雨\n正文B", encoding="utf-8")

    run_pipeline(task_root=tmp_path / "修罗剑神", source_txt=source_txt, book_title="修罗剑神")

    assert (tmp_path / "修罗剑神" / "plan.md").exists()
    assert (tmp_path / "修罗剑神" / "documents" / "修罗剑神.characters.md").exists()
    assert (tmp_path / "修罗剑神" / "assembly" / "修罗剑神_复写版.final.md").exists()
    assert (tmp_path / "修罗剑神" / "assembly" / "修罗剑神_复写版.docx").exists()
