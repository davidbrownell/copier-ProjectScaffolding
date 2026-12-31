# noqa: INP001
"""Run copier commands against this template."""

import shlex
import subprocess
import sys

from pathlib import Path
from typing import Annotated, NoReturn, override

import typer

from typer.core import TyperGroup


# ----------------------------------------------------------------------
class NaturalOrderGrouper(TyperGroup):
    """Lists commands in the order they were defined rather than alphabetically."""

    # ----------------------------------------------------------------------
    @override
    def list_commands(self, *args, **kwargs) -> list[str]:
        return list(self.commands.keys())


# ----------------------------------------------------------------------
app = typer.Typer(
    cls=NaturalOrderGrouper,
    help=__doc__,
    no_args_is_help=True,
    pretty_exceptions_show_locals=False,
    pretty_exceptions_enable=False,
)


# ----------------------------------------------------------------------
@app.command("copy", no_args_is_help=True)
def Copy(
    output_directory: Annotated[
        Path,
        typer.Argument(
            exists=False,
            file_okay=False,
            help="Output directory for the copied project.",
        ),
    ],
    additional_args: _AdditionalArgs = None,
) -> None:
    """Run copier copy."""

    _Execute("copy", ".", output_directory, additional_args=additional_args)


# ----------------------------------------------------------------------
@app.command("recopy", no_args_is_help=True)
def Recopy(
    project_directory: _ProjectDirectory,
    additional_args: _AdditionalArgs = None,
) -> None:
    """Run copier recopy."""

    _Execute("recopy", project_directory, additional_args=additional_args)


# ----------------------------------------------------------------------
@app.command("update", no_args_is_help=True)
def Update(
    project_directory: _ProjectDirectory,
    additional_args: _AdditionalArgs = None,
) -> None:
    """Run copier update."""

    _Execute("update", project_directory, additional_args=additional_args)


# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
_ProjectDirectory = Annotated[
    Path,
    typer.Argument(
        exists=True,
        file_okay=False,
        help="Directory for the previously copied project.",
    ),
]

_AdditionalArgs = Annotated[
    list[str] | None,
    typer.Argument(help="Additional arguments to pass to copier."),
]


# ----------------------------------------------------------------------
def _Execute(command: str, *paths: str | Path, additional_args: list[str] | None) -> NoReturn:
    args = [
        "uv",
        "run",
        "copier",
        command,
        # Path arguments are resolved because copier runs from the repository root; strings are passed verbatim.
        *(str(path.resolve()) if isinstance(path, Path) else path for path in paths),
        "--trust",
        *(additional_args or []),
    ]

    sys.stdout.write(f"Running: {shlex.join(args)}...\n\n")

    sys.exit(
        subprocess.run(  # noqa: S603
            args,
            cwd=Path(__file__).parent.parent,
            stderr=subprocess.STDOUT,
            stdout=sys.stdout,
            check=False,
        ).returncode,
    )


# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
if __name__ == "__main__":
    app()  # pragma: no cover
