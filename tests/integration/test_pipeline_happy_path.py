from typer.testing import CliRunner

from fiction_codex.cli import app


def test_cli_has_run_command() -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "run" in result.stdout
