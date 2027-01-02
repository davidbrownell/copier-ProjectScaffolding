"""Creates a Generated Project."""

import errno
import os
import re
import shutil
import sys

from functools import partial
lazy from collections.abc import Iterable, Mapping
lazy from pathlib import Path

from copier import run_copy
from copier.errors import CopierError
from jinja2 import TemplateError
from pydantic import TypeAdapter
from yaml import YAMLError

from copier_projectscaffolding.content_error import ContentError
from copier_projectscaffolding.copier_extension import TEMPLATE_FUNCTIONS
from copier_projectscaffolding.yaml_file import LoadYaml


REPOSITORY = "https://github.com/davidbrownell/copier-ProjectScaffolding.git"


# ----------------------------------------------------------------------
class GenerationError(Exception):
    """A problem that prevents Generation, other than a mistake in content."""


# ----------------------------------------------------------------------
def FindTemplateSource(package: Path, version: str, source: str | None, ref: str | None) -> tuple[str, str]:
    """Return the repository or checkout that contains the template, and the ref to use."""

    # Published packages do not contain this file, so the command is running from a checkout.
    if not source and (package / "copier.yml").is_file():
        source = str(package.parents[1])

    if source:
        # Copier writes the source to the answers file, and git's errors can contain it.
        # The user name in a URL such as `ssh://git@host` is not secret, but one for http can be a token.
        if re.match(r"(git\+)?https?://[^/]*@|[^/]*://[^/]*:[^/]*@", source, re.IGNORECASE):
            msg = "'--source' must not contain credentials; use a git credential helper or an SSH key instead"
            raise GenerationError(msg)

        return source, ref or "HEAD"

    if version == "0.0.0":
        msg = "This version is not released and is not in a checkout, so '--source' is required"
        raise GenerationError(msg)

    return REPOSITORY, ref or f"v{version}"


# ----------------------------------------------------------------------
def Generate(source: str, ref: str, destination: Path, answers: Mapping[str, str]) -> None:
    """Ask for the answers that were not supplied, and create the files."""

    # Without git, Copier omits the template's version from the answers file, or reports an unrelated error.
    if shutil.which("git") is None:
        msg = "git is required to read the template, but was not found"
        raise GenerationError(msg)

    _CheckNames(answers)

    # Otherwise, `missing/..` does not exist until `missing` is created, and then names an existing directory.
    destination = destination.resolve()

    # Copier reads this file if it exists, but does not check it.
    answers_file = destination / ".copier-answers.yml"
    if answers_file.exists():
        try:
            recorded = LoadYaml(answers_file, TypeAdapter(dict[str, object]))
        except ContentError as ex:
            raise GenerationError(str(ex)) from ex

        # Copier records these two itself.
        _CheckNames([name for name in recorded if name not in {"_commit", "_src_path"}], f"{answers_file}: ")

    copy = partial(
        run_copy,
        source,
        destination,
        vcs_ref=ref,
        # Windows reports that its null device is a terminal, so checking only the input is not enough.
        defaults=not (sys.stdin.isatty() and sys.stdout.isatty()),
        unsafe=True,  # Copier otherwise refuses templates that use a Jinja extension
    )

    try:
        # Copier reads each file before creating the destination, so its error would name a file inside it.
        if destination.exists() and not destination.is_dir():
            raise FileExistsError(errno.EEXIST, os.strerror(errno.EEXIST), str(destination))

        # Ask and check everything before writing. `overwrite` leaves questions about files to the second run.
        worker = copy(data=dict(answers), pretend=True, overwrite=True, quiet=True)
        _CheckQuestions(worker.template.questions_data, source, ref)

        # Something else can create the destination while a question is displayed.
        was_existing = destination.exists()

        try:
            copy(data=dict(worker.answers.user))
        except KeyboardInterrupt:
            # Copier does this only for other errors.
            if not was_existing:
                shutil.rmtree(destination, ignore_errors=True)
            raise
    except KeyboardInterrupt:  # An interrupted question raises an error that is also a CopierError
        raise
    except (CopierError, OSError, TemplateError, ValueError, YAMLError) as ex:
        raise GenerationError(str(ex)) from ex


# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
def _CheckNames(names: Iterable[str], prefix: str = "") -> None:
    # These would replace values that Copier and the template use, before the template can reject them.
    for name in names:
        if name.startswith("_") or name in TEMPLATE_FUNCTIONS:
            msg = f"{prefix}No question is named '{name}'"
            raise GenerationError(msg)


# ----------------------------------------------------------------------
def _CheckQuestions(questions: Mapping[str, object], source: str, ref: str) -> None:
    # Copier accepts any directory as a template.
    if not questions:
        msg = f"'{source}' does not contain the template at '{ref}'"
        raise GenerationError(msg)
