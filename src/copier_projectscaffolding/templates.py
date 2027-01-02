"""Templates that Shared Content and Options supply."""

from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from pydantic import ConfigDict

from copier_projectscaffolding.content_error import ContentError, NameInErrors


FILE_SUFFIX = ".jinja"


# ----------------------------------------------------------------------
@dataclass(frozen=True)
class Template:
    """Text to render, and where to place the result.

    The path of a file is relative to the Generated Project, and is itself a template. The path of content
    for an Extension Point is `<Extension Point>/<name>`, where the name determines the order. Paths use `/`
    on every system, and the result is HTML if the path ends with `.html`.
    """

    # Without this, pydantic accepts an instance without checking its fields.
    __pydantic_config__: ClassVar[ConfigDict] = ConfigDict(revalidate_instances="always", strict=True)

    path: str
    text: str
    source: str = ""
    """Location to name in errors. The composer supplies one if this is empty."""


# ----------------------------------------------------------------------
def FindTemplates(directory: Path, suffix: str = "", *, is_required: bool = False) -> list[Template]:
    """Read every file in a directory, in the same order on every system, and remove the suffix from paths."""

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

    templates: list[Template] = []

    for relative_path, path in files:
        if not path.name.endswith(suffix):
            msg = f"{path}: name does not end with '{suffix}'"
            raise ContentError(msg)

        with NameInErrors(path):
            text = path.read_text(encoding="utf-8")

        templates.append(Template(relative_path.removesuffix(suffix), text, str(path)))

    return templates
