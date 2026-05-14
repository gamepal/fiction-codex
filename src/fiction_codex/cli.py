from pathlib import Path

import typer

from fiction_codex.models.pipeline import TaskConfig
from fiction_codex.orchestrator import run_pipeline
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.assembly import assemble_final_text, validate_final_state

app = typer.Typer(no_args_is_help=True)


@app.command()
def run(
    task_dir: Path = typer.Option(..., "--task-dir"),
    source: Path = typer.Option(..., "--source"),
    book_title: str = typer.Option(..., "--book-title"),
) -> None:
    run_pipeline(task_root=task_dir, source_txt=source, book_title=book_title)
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
    source: Path = typer.Option(Path("source.txt"), "--source"),
    book_title: str = typer.Option("novel", "--book-title"),
) -> None:
    config = TaskConfig(
        task_dir=str(task_dir),
        source_txt=str(source),
        book_title=book_title,
    )
    task_paths = TaskPaths.from_root(task_dir)
    assemble_final_text(config=config, task_paths=task_paths)
    typer.echo("assembly complete")


def main() -> None:
    app()


if __name__ == "__main__":
    main()
