from pathlib import Path

from typer.testing import CliRunner

from fiction_codex.cli import app
from fiction_codex.io.files import write_json
from fiction_codex.models.pipeline import ChapterStatus, TaskConfig
from fiction_codex.paths import TaskPaths


def test_cli_has_run_validate_and_assemble_commands() -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "run" in result.stdout
    assert "validate" in result.stdout
    assert "assemble" in result.stdout


def test_cli_run_creates_final_text(tmp_path: Path) -> None:
    runner = CliRunner()
    source = tmp_path / "source.txt"
    task_dir = tmp_path / "task"
    source.write_text("第一章 起风了\n正文A", encoding="utf-8")

    result = runner.invoke(
        app,
        [
            "run",
            "--task-dir",
            str(task_dir),
            "--source",
            str(source),
            "--book-title",
            "演示小说",
        ],
    )

    assert result.exit_code == 0, result.output
    assert "pipeline complete" in result.stdout
    assert (task_dir / "novel_final.txt").exists()


def test_cli_run_with_kimi_missing_key_fails_before_output(
    tmp_path: Path,
    monkeypatch,
) -> None:
    monkeypatch.delenv("MOONSHOT_API_KEY", raising=False)
    runner = CliRunner()
    source = tmp_path / "source.txt"
    task_dir = tmp_path / "task"
    source.write_text("第一章 起风了\n正文", encoding="utf-8")

    result = runner.invoke(
        app,
        [
            "run",
            "--task-dir",
            str(task_dir),
            "--source",
            str(source),
            "--book-title",
            "演示小说",
            "--backend",
            "kimi",
            "--llm-thinking",
            "disabled",
        ],
    )

    assert result.exit_code != 0
    assert "MOONSHOT_API_KEY" in result.output


def test_cli_run_help_lists_llm_and_size_flags() -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["run", "--help"])

    assert result.exit_code == 0
    assert "--backend" in result.output
    assert "--llm-model" in result.output
    assert "--chapter-min-chars" in result.output
    assert "--chapter-max-chars" in result.output


def test_cli_assemble_uses_existing_task_config(tmp_path: Path) -> None:
    runner = CliRunner()
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    config = TaskConfig(
        task_dir=str(paths.root),
        source_txt=str(tmp_path / "source.txt"),
        book_title="演示小说",
        chapter_target=1,
        target_min_chars=1,
        target_max_chars=10_000,
    )
    write_json(paths.config_path, config.model_dump(mode="json"))
    write_json(
        paths.completed_chapters_path,
        {
            "chapters": [
                {
                    "chapter_number": 1,
                    "status": ChapterStatus.ARCHIVED.value,
                    "actual_chars": 4,
                    "deps": [],
                }
            ]
        },
    )
    write_json(
        paths.rhythm_log_path,
        {
            "chapters": [
                {
                    "chapter_number": 1,
                    "batch": 1,
                    "status": ChapterStatus.ARCHIVED.value,
                    "actual_chars": 4,
                }
            ]
        },
    )
    paths.chapter_path(1).write_text("正文\n", encoding="utf-8")

    result = runner.invoke(app, ["assemble", "--task-dir", str(paths.root)])
    help_result = runner.invoke(app, ["assemble", "--help"])

    assert result.exit_code == 0, result.output
    assert (paths.root / "novel_final.txt").exists()
    assert help_result.exit_code == 0
    assert "--source" not in help_result.output
    assert "--book-title" not in help_result.output
