"""Options, and the Combinations of them that can be used together."""

from dataclasses import dataclass
from enum import StrEnum
from itertools import combinations, product
from typing import Annotated, ClassVar, override
lazy from pathlib import Path

import yaml

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError, field_validator
from yaml.composer import ComposerError
from yaml.constructor import ConstructorError


# ----------------------------------------------------------------------
class OptionError(Exception):
    """A mistake in the definition of an Option."""


# ----------------------------------------------------------------------
class Kind(StrEnum):
    """Kind of an Option, which is also the name of the directory that contains Options of that kind."""

    SCM = "scm"
    FORGE = "forge"
    LANGUAGE = "language"


# ----------------------------------------------------------------------
type Id = Annotated[str, StringConstraints(pattern="^[a-z][a-z0-9-]*$")]
type Text = Annotated[str, StringConstraints(min_length=1)]
type NonEmptyList[T] = Annotated[list[T], Field(min_length=1)]
type OptionIds = dict[Kind, NonEmptyList[Id]]


# ----------------------------------------------------------------------
class Manifest(BaseModel):
    """Keys of `option.yml` that apply to every kind."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: ClassVar[Kind]

    format: Annotated[int, Field(strict=True, ge=1, le=1)]
    id: Id
    label: Text
    works_with: OptionIds = {}
    files_when: dict[Text, Annotated[OptionIds, Field(min_length=1)]] = {}

    # ----------------------------------------------------------------------
    @field_validator("works_with")
    @classmethod
    def _RejectOwnKind(cls, value: OptionIds) -> OptionIds:
        if cls.kind in value:
            msg = f"'{cls.kind}' is the kind of this Option; name only Options of the other kinds"
            raise ValueError(msg)

        return value


# ----------------------------------------------------------------------
class ScmManifest(Manifest):
    """Keys of `option.yml` for an SCM."""

    kind = Kind.SCM

    markers: NonEmptyList[Text]
    initialize: NonEmptyList[Text]


# ----------------------------------------------------------------------
class ForgeManifest(Manifest):
    """Keys of `option.yml` for a Forge."""

    kind = Kind.FORGE

    development_file: Text
    identity: dict[Text, Text] = {}


# ----------------------------------------------------------------------
class LanguageManifest(Manifest):
    """Keys of `option.yml` for a Language."""

    kind = Kind.LANGUAGE


# ----------------------------------------------------------------------
@dataclass(frozen=True)
class Option:
    """A manifest and the directory that contains it."""

    directory: Path
    manifest: Manifest

    # ----------------------------------------------------------------------
    def DeclaresWorksWith(self, other: Option) -> bool:
        """Return True if this Option declares that it works with the other."""
        return other.manifest.id in self.manifest.works_with.get(other.manifest.kind, [])


# ----------------------------------------------------------------------
@dataclass(frozen=True)
class Combination:
    """One Option of each kind, in a field named after the kind."""

    scm: Option
    forge: Option
    language: Option

    # ----------------------------------------------------------------------
    @property
    def options(self) -> tuple[Option, ...]:
        """The Options, in the order of their kinds."""
        return tuple(getattr(self, kind) for kind in Kind)

    # ----------------------------------------------------------------------
    def FindConflicts(self) -> list[tuple[Option, Option]]:
        """Return the pairs that cannot be used together; a Valid Combination has none."""
        # One declaration is enough, so that a new Option never requires an edit to an existing one.
        return [
            (a, b)
            for a, b in combinations(self.options, 2)
            if not (a.DeclaresWorksWith(b) or b.DeclaresWorksWith(a))
        ]


# ----------------------------------------------------------------------
def LoadOption(kind: Kind, directory: Path) -> Option:
    """Load and check the manifest in a directory."""
    path = directory / _MANIFEST_NAME

    try:
        content = _ManifestLoader(path.read_bytes()).get_single_data()
        return Option(directory, _MANIFEST_TYPES[kind].model_validate(content))
    except ValidationError as ex:
        msg = "\n".join(
            ": ".join([str(path), *filter(None, [".".join(map(str, error["loc"]))]), error["msg"]])
            for error in ex.errors()
        )
        raise OptionError(msg) from ex
    except RecursionError as ex:
        msg = f"{path}: values are nested too deeply"
        raise OptionError(msg) from ex
    except (OSError, ValueError, yaml.YAMLError) as ex:
        # PyYAML raises ValueError for an escape that is not a character, such as `"\U00110000"`.
        msg = f"{path}: {ex}"
        raise OptionError(msg) from ex


# ----------------------------------------------------------------------
def FindOptions(root: Path) -> list[Option]:
    """Load every Option in `<root>/<kind>/<name>/`."""
    if not root.is_dir():
        msg = f"{root}: not a directory"
        raise OptionError(msg)

    options: dict[tuple[Kind, str], Option] = {}

    for kind in Kind:
        kind_directory = root / kind

        # `glob` and `Path.is_dir` discard errors, which would silently hide Options.
        try:
            directories = sorted(path for path in kind_directory.iterdir() if path.info.is_dir())
        except FileNotFoundError:
            continue
        except OSError as ex:
            msg = f"{kind_directory}: {ex}"
            raise OptionError(msg) from ex

        for directory in directories:
            option = LoadOption(kind, directory)
            existing = options.setdefault((kind, option.manifest.id), option)

            if existing is not option:
                msg = (
                    f"{directory / _MANIFEST_NAME}: id: '{option.manifest.id}' is already the id of the "
                    f"{kind} Option in {existing.directory}"
                )
                raise OptionError(msg)

    return list(options.values())


# ----------------------------------------------------------------------
def FindValidCombinations(options: list[Option]) -> list[Combination]:
    """Return every Valid Combination of the Options."""
    by_kind = ([option for option in options if option.manifest.kind == kind] for kind in Kind)

    return [
        combination
        for combination in (
            Combination(**dict(zip(Kind, chosen, strict=True))) for chosen in product(*by_kind)
        )
        if not combination.FindConflicts()
    ]


# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
_MANIFEST_NAME = "option.yml"

_MANIFEST_TYPES: dict[Kind, type[Manifest]] = {
    manifest_type.kind: manifest_type for manifest_type in (ScmManifest, ForgeManifest, LanguageManifest)
}


# ----------------------------------------------------------------------
class _ManifestLoader(yaml.SafeLoader):
    """Safe loader that rejects repeated keys, and reports the location of a value it cannot construct."""

    # ----------------------------------------------------------------------
    @override
    def compose_mapping_node(self, anchor: str | None) -> yaml.MappingNode:
        # PyYAML keeps only the last value of a repeated key, which would silently discard the others.
        node = super().compose_mapping_node(anchor)
        keys = []

        for key, _ in node.value:
            if (key.tag, key.value) in keys:
                raise ComposerError(None, None, f"repeated key: {key.value}", key.start_mark)

            keys.append((key.tag, key.value))

        return node

    # ----------------------------------------------------------------------
    @override
    def construct_object(self, node: yaml.Node, deep: bool = False) -> object:
        # PyYAML lets built-in exceptions escape for values such as the date `2026-13-01`.
        try:
            return super().construct_object(node, deep)
        except (ArithmeticError, AttributeError, LookupError, ValueError) as ex:
            raise ConstructorError(None, None, f"invalid value: {ex}", node.start_mark) from ex
