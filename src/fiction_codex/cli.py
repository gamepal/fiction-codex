import typer

app = typer.Typer()


@app.callback()
def main_callback() -> None:
    """CLI entrypoint group."""


@app.command()
def run(task_dir: str, source_txt: str) -> None:
    typer.echo(f"task_dir={task_dir}")
    typer.echo(f"source_txt={source_txt}")


def main() -> None:
    app()


if __name__ == "__main__":
    main()
