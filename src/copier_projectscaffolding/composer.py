"""Combines Shared Content and the chosen Options into the files of a Generated Project."""

import re

from contextlib import contextmanager
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path, PurePosixPath
from typing import Annotated
lazy from collections.abc import Callable, Generator, Iterator, Mapping

from jinja2 import StrictUndefined, TemplateSyntaxError
from jinja2.sandbox import ImmutableSandboxedEnvironment
from markupsafe import Markup, escape
from pydantic import BaseModel, ConfigDict, StringConstraints, TypeAdapter

from copier_projectscaffolding.content_error import ContentError
from copier_projectscaffolding.options import MANIFEST_NAME, Text
from copier_projectscaffolding.yaml_file import LoadYaml
lazy from copier_projectscaffolding.options import Combination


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

    extension_content = _ExtensionContent(shared, combination, answers)
    line_endings = LoadYaml(shared / "line-endings.yml", _LINE_ENDINGS_SCHEMA)

    files: list[File] = []
    sources: dict[PurePosixPath, Path] = {}

    for relative_path, source in _FindTemplates(shared, combination):
        with _NameInErrors(source):
            path = _Render(relative_path.removesuffix(_TEMPLATE_SUFFIX), answers)

            if not all(_PATH_SEGMENT.fullmatch(segment) for segment in path.split("/")):
                msg = f"'{path}' contains '\\', ':', or a name that is empty or ends with '.' or a space"
                raise ContentError(msg)

            # Windows and macOS treat names that differ only in case as the same file.
            existing = sources.setdefault(PurePosixPath(path.casefold()), source)
            if existing is not source:
                msg = f"'{path}' is also created by {existing}"
                raise ContentError(msg)

            is_html = _IsHtml(path)
            content = _Render(
                source.read_text(encoding="utf-8"),
                {
                    **answers,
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
_TEMPLATE_SUFFIX = ".jinja"

# Keeps a file inside the Generated Project, and gives it only one spelling. Windows treats `\` as a
# separator and `:` as a drive, and ignores a final `.` or space.
_PATH_SEGMENT = re.compile(r"[^\\:]*[^\\:. ]")

# The sandbox keeps the content of a Plugin from running code.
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
    def __init__(self, shared: Path, combination: Combination, answers: Mapping[str, object]) -> None:
        self._content: dict[str, list[str]] = {
            name: [] for name in LoadYaml(shared / "extension-points.yml", _EXTENSION_POINTS_SCHEMA)
        }
        self._placed: set[str] = set()

        for option in combination.options:
            for relative_path, source in _FindFiles(option.directory / "extensions"):
                with _NameInErrors(source):
                    content = self._Get(relative_path.split("/")[0])
                    is_html = _IsHtml(source.name)
                    text = _Render(source.read_text(encoding="utf-8"), answers, is_html=is_html)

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
def _FindTemplates(shared: Path, combination: Combination) -> Iterator[tuple[str, Path]]:
    yield from _FindFiles(shared / "files", _TEMPLATE_SUFFIX, is_required=True)

    for option in combination.options:
        files = dict(_FindFiles(option.directory / "files", _TEMPLATE_SUFFIX))
        conditions = option.manifest.files_when

        for relative_path in conditions:
            if relative_path not in files:
                msg = f"{option.directory / MANIFEST_NAME}: files_when.{relative_path}: file does not exist"
                raise ContentError(msg)

        for relative_path, source in files.items():
            if all(
                getattr(combination, kind).manifest.id in ids
                for kind, ids in conditions.get(relative_path, {}).items()
            ):
                yield relative_path, source


# ----------------------------------------------------------------------
def _FindFiles(
    directory: Path, required_suffix: str = "", *, is_required: bool = False
) -> list[tuple[str, Path]]:
    """Return relative and full paths, in the same order on every system."""

    def OnError(ex: OSError) -> None:
        # An Option can omit `files` and `extensions`; other errors would silently hide content.
        is_missing = isinstance(ex, FileNotFoundError) and Path(ex.filename) == directory

        if is_required or not is_missing:
            msg = f"{directory}: {ex}"
            raise ContentError(msg) from ex

    files = sorted(
        ((root / name).relative_to(directory).as_posix(), root / name)
        for root, _, names in directory.walk(on_error=OnError)
        for name in names
    )

    for _, path in files:
        if not path.name.endswith(required_suffix):
            msg = f"{path}: name does not end with '{required_suffix}'"
            raise ContentError(msg)

    return files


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
def _NameInErrors(path: Path) -> Generator[None]:
    try:
        yield
    except TemplateSyntaxError as ex:
        msg = f"{path}: line {ex.lineno}: {ex.message}"
        raise ContentError(msg) from ex
    except Exception as ex:  # A template can raise any exception, such as ZeroDivisionError
        msg = f"{path}: {ex}"
        raise ContentError(msg) from ex
