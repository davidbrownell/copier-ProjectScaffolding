"""Connects the composer to the Copier template."""

from pathlib import Path
from typing import cast

from jinja2 import pass_context
from jinja2.ext import Extension
lazy from jinja2 import Environment
lazy from jinja2.runtime import Context

from copier_projectscaffolding.composer import Compose
from copier_projectscaffolding.content_error import ContentError
from copier_projectscaffolding.options import Combination, FindOptions
from copier_projectscaffolding.plugin_api import Kind
lazy from copier_projectscaffolding.composer import File
lazy from copier_projectscaffolding.options import Option


TEMPLATE_FUNCTIONS = ("options", "files")


# ----------------------------------------------------------------------
class ComposerExtension(Extension):
    """Functions that the template calls.

    Copier creates an instance for each rendering, so results can be reused: it calls `files` several times.
    """

    # ----------------------------------------------------------------------
    def __init__(self, environment: Environment) -> None:
        """Add the functions to the environment."""

        super().__init__(environment)

        self._options: list[Option] | None = None
        self._files: list[File] | None = None

        # Jinja accepts any value here, but type checkers infer a narrower type from its defaults.
        cast("dict[str, object]", environment.globals).update(
            zip(TEMPLATE_FUNCTIONS, (self.GetChoices, self.GetFiles), strict=True)
        )

    # ----------------------------------------------------------------------
    @pass_context
    def GetChoices(self, context: Context, kind: str) -> list[tuple[str, dict[str, str]]]:
        """Return the choices for a kind, disabling each one that conflicts with an earlier answer."""

        kinds = list(Kind)
        chosen = [self._GetChosen(context, earlier_kind) for earlier_kind in kinds[: kinds.index(Kind(kind))]]

        choices: list[tuple[str, dict[str, str]]] = []

        for option in self._GetOptions(context):
            if option.description.kind == kind:
                label = option.description.label
                conflicts = [other.description.label for other in chosen if not option.WorksWith(other)]
                error = f"{label} cannot be used with {' or '.join(conflicts)}" if conflicts else ""
                choices.append((label, {"value": option.description.id, "validator": error}))

        # Copier accepts any answer to a question that has no choices.
        if not choices:
            msg = f"{_GetContentDirectory(context) / 'options' / kind}: contains no Options"
            raise ContentError(msg)

        return choices

    # ----------------------------------------------------------------------
    @pass_context
    def GetFiles(self, context: Context) -> list[File]:
        """Return every file to create."""

        if self._files is None:
            # Names that begin with `_` are Copier's own, such as the location of the template.
            answers = {
                name: answer
                for name, answer in context["_copier_answers"].items()
                if not name.startswith("_")
            }

            # Copier ignores these, which would hide a misspelled name.
            unknown = [name for name in context["_copier_conf"]["data"] if name not in answers]
            if unknown:
                msg = f"No question is named '{"' or '".join(unknown)}'; the names are {', '.join(answers)}"
                raise ValueError(msg)

            self._files = Compose(
                _GetContentDirectory(context) / "shared",
                Combination(**{kind: self._GetChosen(context, kind) for kind in Kind}),
                answers,
            )

        return self._files

    # ----------------------------------------------------------------------
    def _GetOptions(self, context: Context) -> list[Option]:
        if self._options is None:
            self._options = FindOptions(_GetContentDirectory(context) / "options")

        return self._options

    # ----------------------------------------------------------------------
    def _GetChosen(self, context: Context, kind: Kind) -> Option:
        return next(
            option
            for option in self._GetOptions(context)
            if (option.description.kind, option.description.id) == (kind, context[kind])
        )


# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
def _GetContentDirectory(context: Context) -> Path:
    # Content comes from the version of the template that Copier is rendering, not from this package.
    return Path(context["_copier_conf"]["src_path"], "src", "copier_projectscaffolding", "content")
