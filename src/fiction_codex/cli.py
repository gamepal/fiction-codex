from pathlib import Path

from click import ClickException
import typer

from fiction_codex.io.files import read_json
from fiction_codex.models.pipeline import TaskConfig
from fiction_codex.orchestrator import run_configured_pipeline
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.assembly import assemble_final_text, validate_final_state

app = typer.Typer(no_args_is_help=True)


@app.command()
def run(
    task_dir: Path = typer.Option(..., "--task-dir"),
    source: Path = typer.Option(..., "--source"),
    book_title: str = typer.Option(..., "--book-title"),
    backend: str = typer.Option("deterministic", "--backend"),
    llm_model: str | None = typer.Option(None, "--llm-model"),
    llm_base_url: str | None = typer.Option(None, "--llm-base-url"),
    llm_api_key_env: str | None = typer.Option(None, "--llm-api-key-env"),
    llm_temperature: float | None = typer.Option(None, "--llm-temperature"),
    max_completion_tokens: int | None = typer.Option(None, "--max-completion-tokens"),
    llm_timeout_seconds: float = typer.Option(60.0, "--llm-timeout-seconds"),
    llm_max_retries: int = typer.Option(2, "--llm-max-retries"),
    llm_thinking: str | None = typer.Option(None, "--llm-thinking"),
    chapter_min_chars: int = typer.Option(1100, "--chapter-min-chars"),
    chapter_max_chars: int = typer.Option(2500, "--chapter-max-chars"),
    target_total_chars: int | None = typer.Option(None, "--target-total-chars"),
) -> None:
    try:
        config = TaskConfig(
            task_dir=str(task_dir),
            source_txt=str(source),
            book_title=book_title,
            backend=backend,
            llm_model=llm_model,
            llm_base_url=llm_base_url,
            llm_api_key_env=llm_api_key_env,
            llm_temperature=llm_temperature,
            max_completion_tokens=max_completion_tokens,
            llm_timeout_seconds=llm_timeout_seconds,
            llm_max_retries=llm_max_retries,
            llm_thinking=llm_thinking,
            chapter_min_chars=chapter_min_chars,
            chapter_max_chars=chapter_max_chars,
            target_total_chars=target_total_chars,
        )
        run_configured_pipeline(config=config)
    except RuntimeError as exc:
        raise ClickException(str(exc)) from exc
    typer.echo("pipeline complete")


@app.command()
def validate(
    task_dir: Path = typer.Option(..., "--task-dir"),
    chapter_target: int = typer.Option(60, "--chapter-target"),
) -> None:
    task_paths = TaskPaths.from_root(task_dir)
    validate_final_state(task_paths=task_paths, chapter_target=chapter_target)
    typer.echo("validation complete")


@app.command()
def assemble(
    task_dir: Path = typer.Option(..., "--task-dir"),
) -> None:
    task_paths = TaskPaths.from_root(task_dir)
    config = TaskConfig.model_validate(read_json(task_paths.config_path))
    assemble_final_text(config=config, task_paths=task_paths)
    typer.echo("assembly complete")


def main() -> None:
    app()


if __name__ == "__main__":
    main()
