from pathlib import Path

import typer

from fiction_codex.orchestrator import run_pipeline

app = typer.Typer()


@app.callback()
def main_callback() -> None:
    """CLI entrypoint group."""


@app.command()
def run(task_dir: str, source_txt: str, book_title: str) -> None:
    run_pipeline(task_root=Path(task_dir), source_txt=Path(source_txt), book_title=book_title)
    typer.echo("pipeline complete")


def main() -> None:
    app()


if __name__ == "__main__":
    main()
