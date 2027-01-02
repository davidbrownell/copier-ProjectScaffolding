import subprocess
import sys

from importlib.metadata import entry_points
from textwrap import dedent

import pytest

from typer.testing import CliRunner

from copier_projectscaffolding.__main__ import app


USAGE_ERROR = 2


@pytest.mark.parametrize("name", ["copier-ProjectScaffolding", "copier-projectscaffolding"])
def test_VersionUnderBothNames(name: str) -> None:
    (entry_point,) = entry_points(group="console_scripts", name=name)

    result = CliRunner().invoke(entry_point.load(), ["--version"])

    assert result.exit_code == 0
    assert result.output == "0.0.0\n"


def test_Help() -> None:
    result = CliRunner().invoke(app, ["--help"], prog_name="copier-ProjectScaffolding")

    assert result.exit_code == 0
    assert result.output == dedent("""\
        Usage: copier-ProjectScaffolding [OPTIONS] COMMAND [ARGS]...

          Create the initial files for a project, for a chosen SCM, forge, and
          programming language.

        Options:
          --version  Show the version and exit.
          --help     Show this message and exit.

        Commands:
          new  Create a project.
        """)


def test_HelpForNew() -> None:
    result = CliRunner().invoke(app, ["new", "--help"], prog_name="copier-ProjectScaffolding")

    assert result.exit_code == 0
    assert result.output == dedent("""\
        Usage: copier-ProjectScaffolding new [OPTIONS] {destination}

          Create a project.

        Arguments:
          destination <path>  Directory to create the project in.  [required]

        Options:
          --data NAME=VALUE  Answer a question in advance. Can be repeated. Without a
                             terminal, every question that has no default needs an
                             answer.
          --help             Show this message and exit.
        """)


def test_UnknownCommand() -> None:
    result = CliRunner().invoke(app, ["unknown"], prog_name="copier-ProjectScaffolding")

    assert result.exit_code == USAGE_ERROR
    assert result.output == dedent("""\
        Usage: copier-ProjectScaffolding [OPTIONS] COMMAND [ARGS]...
        Try 'copier-ProjectScaffolding --help' for help.

        Error: No such command 'unknown'.
        """)


def test_RunAsModule() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "copier_projectscaffolding", "--version"],
        capture_output=True,
        check=True,
        text=True,
    )

    assert result.stdout == "0.0.0\n"
