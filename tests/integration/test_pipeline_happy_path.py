from pathlib import Path

from typer.testing import CliRunner

from fiction_codex.cli import app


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


def test_cli_assemble_requires_source_and_book_title(tmp_path: Path) -> None:
    runner = CliRunner()
    task_dir = tmp_path / "task"

    missing_option_result = runner.invoke(app, ["assemble", "--task-dir", str(task_dir)])
    help_result = runner.invoke(app, ["assemble", "--help"])

    assert missing_option_result.exit_code != 0
    assert "--source" in missing_option_result.output
    assert help_result.exit_code == 0
    assert "--source" in help_result.output
    assert "--book-title" in help_result.output
    assert help_result.output.count("[required]") >= 3
