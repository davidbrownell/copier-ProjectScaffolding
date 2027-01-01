# noqa: INP001
"""Formats the generated content."""

import subprocess

lazy from dbrownell_Common.Streams.DoneManager import DoneManager


#  ----------------------------------------------------------------------
def Cleanup(dm: DoneManager) -> None:
    """Format the generated content."""

    # Run once fragments have been applied, so that every generated file (including shared content such as
    # README.md) passes the formatting check in `vp check`.
    with dm.Nested("Formatting content...") as nested_dm:
        _Run(nested_dm, ["vp", "fmt"])


#  ----------------------------------------------------------------------
#  ----------------------------------------------------------------------
#  ----------------------------------------------------------------------
def _Run(dm: DoneManager, args: list[str]) -> None:
    result = subprocess.run(  # noqa: S603
        args,
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )

    if result.returncode != 0:
        dm.WriteError(result.stdout)
