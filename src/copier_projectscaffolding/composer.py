"""Combines Shared Content and the chosen Options into the files of a Generated Project."""

import re

from contextlib import contextmanager
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import PurePosixPath
from types import MappingProxyType
from typing import Annotated
lazy from collections.abc import Callable, Generator, Iterator, Mapping
lazy from pathlib import Path

from jinja2 import StrictUndefined, TemplateSyntaxError
from jinja2.sandbox import ImmutableSandboxedEnvironment
from markupsafe import Markup, escape
from pydantic import BaseModel, ConfigDict, StringConstraints, TypeAdapter

from copier_projectscaffolding.content_error import ContentError, NameInErrors
from copier_projectscaffolding.options import Text
from copier_projectscaffolding.plugin_api import Context, Kind
from copier_projectscaffolding.templates import FILE_SUFFIX, FindTemplates
from copier_projectscaffolding.yaml_file import LoadYaml
lazy from copier_projectscaffolding.options import Combination
lazy from copier_projectscaffolding.templates import Template


# Delimiters in templates. Jinja's defaults would conflict with Forge syntax such as `${{ }}`, and `[[ ]]`
# with TOML. File names are also templates, so these cannot contain characters that Windows rejects, such
# as `<`.
VARIABLE_START = "[[="
VARIABLE_END = "=]]"
BLOCK_START = "[[=%"
BLOCK_END = "%=]]"
COMMENT_START = "[[=#"
COMMENT_END = "#=]]"


# ----------------------------------------------------------------------
@dataclass(frozen=True)
class File:
    """A file to create, with a path relative to the Generated Project that uses `/` on every system."""

    path: str
    content: str


# ----------------------------------------------------------------------
def Compose(shared: Path, combination: Combination, answers: Mapping[str, object]) -> list[File]:
    """Create the content of every file, without writing any of them."""

    context = Context(
        MappingProxyType(answers),
        **{kind: getattr(combination, kind).description.id for kind in Kind},
    )
    line_endings = LoadYaml(shared / "line-endings.yml", _LINE_ENDINGS_SCHEMA)
    variables = {**answers, "crlf_patterns": list(line_endings)}
    extension_content = _ExtensionContent(shared, combination, context, variables)

    files: list[File] = []
    sources: dict[PurePosixPath, str] = {}

    for template in _GetFiles(shared, combination, context):
        with _NameTemplateInErrors(template):
            path = _Render(template.path, variables)

            if not all(_PATH_SEGMENT.fullmatch(segment) for segment in path.split("/")):
                msg = f"'{path}' contains '\\', ':', NUL, or a name that is empty or ends with '.' or a space"
                raise ContentError(msg)

            # Windows and macOS treat names that differ only in case as the same file.
            folded_path = PurePosixPath(path.casefold())
            if folded_path in sources:
                msg = f"'{path}' is also created by {sources[folded_path]}"
                raise ContentError(msg)

            sources[folded_path] = template.source

            is_html = _IsHtml(path)
            content = _Render(
                template.text,
                {
                    **variables,
                    "extension_point": extension_content.CreateExtensionPointFunction(is_html=is_html),
                },
                is_html=is_html,
            )

        if any(fnmatchcase(PurePosixPath(path).name, pattern) for pattern in line_endings):
            content = content.replace("\n", "\r\n")

        files.append(File(path, str(content)))

    for folded_path, source in sources.items():
        for parent in folded_path.parents:
            if parent in sources:
                msg = f"{source}: '{parent}' is a directory here, but a file in {sources[parent]}"
                raise ContentError(msg)

    extension_content.CheckAllPlaced()

    return files


# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
# Keeps a file inside the Generated Project, and gives it only one spelling. Windows treats `\` as a
# separator and `:` as a drive, and ignores a final `.` or space. No system allows NUL.
_PATH_SEGMENT = re.compile(r"[^\\:\0]*[^\\:\0. ]")

# The sandbox catches mistakes, such as changing an answer. It is not a security measure, because Option
# classes can run any code.
_ENVIRONMENT = ImmutableSandboxedEnvironment(
    variable_start_string=VARIABLE_START,
    variable_end_string=VARIABLE_END,
    block_start_string=BLOCK_START,
    block_end_string=BLOCK_END,
    comment_start_string=COMMENT_START,
    comment_end_string=COMMENT_END,
    keep_trailing_newline=True,
    undefined=StrictUndefined,
)


# ----------------------------------------------------------------------
class _ExtensionPointEntry(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    location: Text
    purpose: Text


_EXTENSION_POINTS_SCHEMA = TypeAdapter(dict[Text, _ExtensionPointEntry])

# Maps a pattern to the reason for it. A pattern that contains `/` or a space would have a different
# meaning in `.gitattributes`, which is created from the same list.
_LINE_ENDINGS_SCHEMA = TypeAdapter(dict[Annotated[str, StringConstraints(pattern=r"^[^/\s]+$")], Text])


# ----------------------------------------------------------------------
class _ExtensionContent:
    """Content that the chosen Options add to files they do not own."""

    # ----------------------------------------------------------------------
    def __init__(
        self, shared: Path, combination: Combination, context: Context, variables: Mapping[str, object]
    ) -> None:
        self._content: dict[str, list[str]] = {
            name: [] for name in LoadYaml(shared / "extension-points.yml", _EXTENSION_POINTS_SCHEMA)
        }
        self._placed: set[str] = set()

        for option in combination.options:
            # Sorted here because a class can return templates in any order.
            for template in sorted(
                option.GetTemplates("GetExtensions", context), key=lambda template: template.path
            ):
                with _NameTemplateInErrors(template):
                    extension_point, _, name = template.path.partition("/")
                    if not name:
                        msg = f"'{template.path}' is not '<Extension Point>/<name>'"
                        raise ContentError(msg)

                    content = self._Get(extension_point)
                    text = _Render(template.text, variables, is_html=_IsHtml(template.path))

                # The file that contains the Extension Point supplies the final newline.
                text = text.removesuffix("\n")
                if text:
                    content.append(text)

    # ----------------------------------------------------------------------
    def CreateExtensionPointFunction(self, *, is_html: bool) -> Callable[[str], str]:
        """Create the function that a file calls to place the content of an Extension Point."""

        separator = Markup("\n") if is_html else "\n"

        def PlaceContent(name: str) -> str:
            content = self._Get(name)
            self._placed.add(name)
            return separator.join(content)

        return PlaceContent

    # ----------------------------------------------------------------------
    def CheckAllPlaced(self) -> None:
        """Reject content that would otherwise be silently omitted."""

        for name, content in self._content.items():
            if content and name not in self._placed:
                msg = f"Extension Point '{name}' has content, but no file in this Combination contains it"
                raise ContentError(msg)

    # ----------------------------------------------------------------------
    def _Get(self, name: str) -> list[str]:
        if name not in self._content:
            msg = f"Extension Point '{name}' does not exist"
            raise ContentError(msg)

        return self._content[name]


# ----------------------------------------------------------------------
def _GetFiles(shared: Path, combination: Combination, context: Context) -> Iterator[Template]:
    yield from FindTemplates(shared / "files", FILE_SUFFIX, is_required=True)

    for option in combination.options:
        yield from option.GetTemplates("GetFiles", context)


# ----------------------------------------------------------------------
def _IsHtml(name: str) -> bool:
    return name.endswith(".html")


# ----------------------------------------------------------------------
def _Render(template: str, variables: Mapping[str, object], *, is_html: bool = False) -> str:
    result = _ENVIRONMENT.overlay(autoescape=is_html).from_string(template).make_module(dict(variables))

    # Marks HTML as already escaped, so that it is not escaped again when placed at an Extension Point.
    text = escape(result) if is_html else str(result)

    # Jinja converts the line endings of a template, but not those of an answer.
    return text.replace("\r\n", "\n").replace("\r", "\n")


# ----------------------------------------------------------------------
@contextmanager
def _NameTemplateInErrors(template: Template) -> Generator[None]:
    with NameInErrors(template.source):
        try:
            yield
        except TemplateSyntaxError as ex:
            msg = f"line {ex.lineno}: {ex.message}"
            raise ContentError(msg) from ex
