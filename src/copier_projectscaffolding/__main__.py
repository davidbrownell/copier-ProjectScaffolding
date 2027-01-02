"""Command-line interface."""

from pathlib import Path
from typing import Annotated

import typer

from copier_projectscaffolding import __version__
from copier_projectscaffolding.content_error import ContentError
from copier_projectscaffolding.generation import FindTemplateSource, Generate, GenerationError


# ----------------------------------------------------------------------
app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    rich_markup_mode=None,  # Keeps the output identical in every terminal
)


# ----------------------------------------------------------------------
@app.callback()
def Main(
    *,
    _version: Annotated[
        bool,
        typer.Option(
            "--version",
            callback=lambda value: _DisplayVersion(value=value),
            is_eager=True,
            help="Show the version and exit.",
        ),
    ] = False,
) -> None:
    """Create the initial files for a project, for a chosen SCM, forge, and programming language."""


# ----------------------------------------------------------------------
@app.command("new")
def CreateProject(
    destination: Annotated[Path, typer.Argument(help="Directory to create the project in.")],
    *,
    data: Annotated[
        list[str] | None,
        typer.Option(
            metavar="NAME=VALUE",
            help="Answer a question in advance. Can be repeated. Without a terminal, every question that "
            "has no default needs an answer.",
        ),
    ] = None,
    source: Annotated[str | None, typer.Option(hidden=True)] = None,
    ref: Annotated[str | None, typer.Option(hidden=True)] = None,
) -> None:
    """Create a project."""

    answers = dict(_ParseAnswer(answer) for answer in data or [])

    try:
        source, ref = FindTemplateSource(Path(__file__).parent, __version__, source, ref)
        Generate(source, ref, destination, answers)
    except (ContentError, GenerationError) as ex:
        typer.echo(f"Error: {ex}", err=True)
        raise typer.Exit(1) from ex


# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
def _ParseAnswer(answer: str) -> tuple[str, str]:
    name, separator, value = answer.partition("=")
    if not (name and separator):
        msg = f"'{answer}' is not NAME=VALUE"
        raise typer.BadParameter(msg, param_hint="'--data'")

    return name, value


# ----------------------------------------------------------------------
def _DisplayVersion(*, value: bool) -> None:
    if value:
        typer.echo(__version__)
        raise typer.Exit


# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
if __name__ == "__main__":
    app()
