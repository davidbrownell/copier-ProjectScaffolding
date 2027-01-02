"""Options, and the Combinations of them that can be used together."""

import sys

from dataclasses import dataclass, replace
from importlib.machinery import ModuleSpec, SourceFileLoader
from importlib.util import module_from_spec
from itertools import combinations, count, product
from operator import methodcaller
from typing import Annotated, ClassVar, Literal
lazy from collections.abc import Callable
lazy from pathlib import Path
lazy from types import ModuleType

from pluggy import PluginManager
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, TypeAdapter, field_validator
from pydantic.alias_generators import to_pascal

from copier_projectscaffolding import plugin_api
from copier_projectscaffolding.content_error import ContentError, NameInErrors
from copier_projectscaffolding.plugin_api import ForgePlugin, Kind, LanguagePlugin, Plugin, ScmPlugin
from copier_projectscaffolding.templates import Template
lazy from copier_projectscaffolding.plugin_api import Context


# ----------------------------------------------------------------------
type Id = Annotated[str, StringConstraints(pattern="^[a-z][a-z0-9-]*$")]
type Text = Annotated[str, StringConstraints(min_length=1)]
type NonEmptyList[T] = Annotated[list[T], Field(min_length=1)]
type OptionIds = dict[Kind, NonEmptyList[Id]]


# ----------------------------------------------------------------------
def _GetMethodName(field_name: str) -> str:
    return f"Get{to_pascal(field_name)}"


# ----------------------------------------------------------------------
class Description(BaseModel):
    """Checked results of the methods that describe an Option of any kind.

    Each field is named after its method: `works_with` is the result of `GetWorksWith`.
    """

    model_config = ConfigDict(
        alias_generator=_GetMethodName,  # Errors name the method
        frozen=True,
        strict=True,
    )

    kind: ClassVar[Kind]
    plugin_type: ClassVar[type[Plugin]]

    id: Id
    label: Text
    works_with: OptionIds

    # ----------------------------------------------------------------------
    @field_validator("works_with")
    @classmethod
    def _RejectOwnKind(cls, value: OptionIds) -> OptionIds:
        if cls.kind in value:
            msg = f"'{cls.kind}' is the kind of this Option; name only Options of the other kinds"
            raise ValueError(msg)

        return value


# ----------------------------------------------------------------------
class ScmDescription(Description):
    """Checked results for an SCM."""

    kind = Kind.SCM
    plugin_type = ScmPlugin

    markers: NonEmptyList[Text]
    initialize_command: NonEmptyList[Text]


# ----------------------------------------------------------------------
class ForgeDescription(Description):
    """Checked results for a Forge."""

    kind = Kind.FORGE
    plugin_type = ForgePlugin

    development_file: Text
    identity: dict[Text, Text]


# ----------------------------------------------------------------------
class LanguageDescription(Description):
    """Checked results for a Language."""

    kind = Kind.LANGUAGE
    plugin_type = LanguagePlugin


# ----------------------------------------------------------------------
@dataclass(frozen=True)
class Option:
    """An instance of an Option class, where it was loaded from, and its description."""

    source: str
    plugin: Plugin
    description: Description

    # ----------------------------------------------------------------------
    def DeclaresWorksWith(self, other: Option) -> bool:
        """Return True if this Option declares that it works with the other."""

        return other.description.id in self.description.works_with.get(other.description.kind, [])

    # ----------------------------------------------------------------------
    def GetTemplates(self, method: Literal["GetFiles", "GetExtensions"], context: Context) -> list[Template]:
        """Call a method that supplies content, and check its result."""

        source = _GetMethodSource(self.source, self.plugin, method)
        result = _Call(source, methodcaller(method, context), self.plugin)

        with NameInErrors(source):
            templates = _TEMPLATES_SCHEMA.validate_python(result)

        return [
            replace(template, source=template.source or f"{source}: {template.path}")
            for template in templates
        ]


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
def FindOptions(root: Path) -> list[Option]:
    """Load the Option package in every `<root>/<kind>/<name>/`."""

    if not root.is_dir():
        msg = f"{root}: not a directory"
        raise ContentError(msg)

    manager = PluginManager(plugin_api.HOOK_PROJECT)
    manager.add_hookspecs(plugin_api)

    options: dict[tuple[Kind, str], Option] = {}

    for kind in Kind:
        kind_directory = root / kind

        # `glob` and `Path.is_dir` discard errors, which would silently hide Options.
        with NameInErrors(kind_directory):
            try:
                directories = sorted(path for path in kind_directory.iterdir() if path.info.is_dir())
            except FileNotFoundError:
                continue

        for directory in directories:
            source = str(directory)
            module = _Call(source, _ImportPackage, directory)
            option = _LoadOption(manager, kind, source, module)
            existing = options.setdefault((kind, option.description.id), option)

            if existing is not option:
                msg = (
                    f"{_GetMethodSource(source, option.plugin, 'GetId')}: '{option.description.id}' is "
                    f"already the id of the {kind} Option in {existing.source}"
                )
                raise ContentError(msg)

    return list(options.values())


# ----------------------------------------------------------------------
def FindValidCombinations(options: list[Option]) -> list[Combination]:
    """Return every Valid Combination of the Options."""

    by_kind = ([option for option in options if option.description.kind == kind] for kind in Kind)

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
_TEMPLATES_SCHEMA = TypeAdapter(list[Template], config=ConfigDict(strict=True))

_DESCRIPTION_TYPES: dict[Kind, type[Description]] = {
    description_type.kind: description_type
    for description_type in (ScmDescription, ForgeDescription, LanguageDescription)
}

_package_numbers = count()


# ----------------------------------------------------------------------
def _ImportPackage(directory: Path) -> ModuleType:
    # An Update loads two versions of one package, so neither can use the package's own name.
    name = f"{plugin_api.HOOK_PROJECT}_option_{next(_package_numbers)}"
    loader = SourceFileLoader(name, str(directory / "__init__.py"))
    spec = ModuleSpec(name, loader, origin=loader.path, is_package=True)
    spec.submodule_search_locations = [str(directory)]
    spec.has_location = True  # Sets `__file__`, which locates `files` and `extensions`

    module = module_from_spec(spec)
    sys.modules[name] = module  # Relative imports in the package need this
    loader.exec_module(module)

    return module


# ----------------------------------------------------------------------
def _LoadOption(manager: PluginManager, kind: Kind, source: str, module: ModuleType) -> Option:
    _Call(source, manager.register, module)

    # Calling the hook itself would not show which package supplied a result or raised an exception.
    hooks = [hook for hook in manager.hook.GetPlugin.get_hookimpls() if hook.plugin is module]
    if len(hooks) != 1:
        msg = f"{source}: must implement the hook 'GetPlugin' once, not {len(hooks)} times"
        raise ContentError(msg)

    plugin = _Call(f"{source}: GetPlugin", hooks[0].function)
    description_type = _DESCRIPTION_TYPES[kind]

    if not isinstance(plugin, description_type.plugin_type):
        msg = f"{source}: GetPlugin: result is not an instance of {description_type.plugin_type.__name__}"
        raise ContentError(msg)

    results = {
        method: _Call(_GetMethodSource(source, plugin, method), methodcaller(method), plugin)
        for method in map(_GetMethodName, description_type.model_fields)
    }

    with NameInErrors(f"{source}: {type(plugin).__name__}"):
        description = description_type.model_validate(results)

    return Option(source, plugin, description)


# ----------------------------------------------------------------------
def _GetMethodSource(source: str, plugin: Plugin, method: str) -> str:
    return f"{source}: {type(plugin).__name__}: {method}"


# ----------------------------------------------------------------------
def _Call[**P, T](source: str, function: Callable[P, T], *args: P.args, **kwargs: P.kwargs) -> T:
    """Call code that belongs to an Option, and name its source in any error."""

    try:
        return function(*args, **kwargs)
    except Exception as ex:
        # The text of some exceptions, such as KeyError, means little without the type.
        detail = ex if isinstance(ex, ContentError) else f"{type(ex).__name__}: {ex}"
        msg = f"{source}: {detail}"
        raise ContentError(msg) from ex
