"""Command-line interface."""

from typing import Annotated

import typer

from copier_projectscaffolding import __version__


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
# ----------------------------------------------------------------------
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
