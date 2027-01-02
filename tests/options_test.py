import shutil

from dataclasses import FrozenInstanceError
from pathlib import Path
lazy from collections.abc import Callable

import pytest

from pydantic import ValidationError

from copier_projectscaffolding.content_error import ContentError
from copier_projectscaffolding.options import FindOptions, FindValidCombinations
from copier_projectscaffolding.plugin_api import Context, Kind, Template
from tests.option_package import Append, GetCombination, Override
lazy from copier_projectscaffolding.options import Combination


OPTIONS = Path(__file__).parent / "options"

PACKAGES = {Kind.SCM: "alpha", Kind.FORGE: "hosted", Kind.LANGUAGE: "typed"}


@pytest.fixture
def copy_package(tmp_path: Path) -> Callable[[Kind], Path]:
    """Create a root that contains a copy of one Option package, which a test can change."""

    def Copy(kind: Kind) -> Path:
        return Path(shutil.copytree(OPTIONS / kind / PACKAGES[kind], tmp_path / kind / "test"))

    return Copy


def test_FindOptions() -> None:
    works_with = {Kind.SCM: ["alpha", "beta"], Kind.FORGE: ["hosted", "none"]}

    assert [
        (option.source, option.description.kind, option.description.model_dump())
        for option in FindOptions(OPTIONS)
    ] == [
        (
            str(OPTIONS / "scm" / "alpha"),
            Kind.SCM,
            {
                "id": "alpha",
                "label": "Alpha",
                "works_with": {Kind.FORGE: ["none"]},
                "markers": [".alpha"],
                "initialize_command": ["alpha", "init"],
            },
        ),
        (
            str(OPTIONS / "scm" / "beta"),
            Kind.SCM,
            {
                "id": "beta",
                "label": "Beta",
                "works_with": {Kind.FORGE: ["none"]},
                "markers": [".beta", "_beta"],
                "initialize_command": ["beta", "init"],
            },
        ),
        (
            str(OPTIONS / "forge" / "hosted"),
            Kind.FORGE,
            {
                "id": "hosted",
                "label": "Hosted",
                "works_with": {Kind.SCM: ["alpha"]},
                "development_file": "DEVELOPMENT.md",
                "identity": {"workflow": ".hosted/validation.yml"},
            },
        ),
        (
            str(OPTIONS / "forge" / "none"),
            Kind.FORGE,
            {
                "id": "none",
                "label": "None",
                "works_with": {},
                "development_file": "DEVELOPMENT.md",
                "identity": {},
            },
        ),
        (
            str(OPTIONS / "language" / "none"),
            Kind.LANGUAGE,
            {"id": "none", "label": "None", "works_with": works_with},
        ),
        (
            str(OPTIONS / "language" / "typed"),
            Kind.LANGUAGE,
            {"id": "typed", "label": "Typed", "works_with": works_with},
        ),
    ]


def test_DuplicateOption(tmp_path: Path) -> None:
    # NTFS lists `_` after letters, so the error names these in the wrong order if they are not sorted.
    for name in ("_first", "second"):
        shutil.copytree(OPTIONS / "scm" / "alpha", tmp_path / "scm" / name)

    assert _GetError(tmp_path) == (
        f"{tmp_path / 'scm' / 'second'}: AlphaPlugin: GetId: 'alpha' is already the id of the scm Option in "
        f"{tmp_path / 'scm' / '_first'}"
    )


def test_RootIsNotADirectory(tmp_path: Path) -> None:
    root = tmp_path / "missing"

    assert _GetError(root) == f"{root}: not a directory"


def test_KindIsNotADirectory(tmp_path: Path) -> None:
    path = tmp_path / "scm"
    path.touch()

    # The text of the error depends on the operating system.
    with pytest.raises(NotADirectoryError) as exc_info:
        list(path.iterdir())

    assert _GetError(tmp_path) == f"{path}: {exc_info.value}"


def test_StrayFileIsIgnored(tmp_path: Path) -> None:
    (tmp_path / "scm").mkdir()
    (tmp_path / "scm" / "README.md").touch()

    assert FindOptions(tmp_path) == []


@pytest.mark.parametrize(
    ("kind", "method", "expression", "expected"),
    [
        (Kind.SCM, "GetId", "None", ": Input should be a valid string"),
        (Kind.SCM, "GetId", "'Test'", ": String should match pattern '^[a-z][a-z0-9-]*$'"),
        (Kind.SCM, "GetId", "'1test'", ": String should match pattern '^[a-z][a-z0-9-]*$'"),
        (Kind.SCM, "GetLabel", "''", ": String should have at least 1 character"),
        (Kind.SCM, "GetMarkers", "[]", ": List should have at least 1 item after validation, not 0"),
        (Kind.SCM, "GetMarkers", "['']", ".0: String should have at least 1 character"),
        # A set is rejected because its order can differ each time.
        (Kind.SCM, "GetMarkers", "{'.a', '.b'}", ": Input should be a valid list"),
        (Kind.SCM, "GetInitializeCommand", "'test init'", ": Input should be a valid list"),
        (
            Kind.SCM,
            "GetInitializeCommand",
            "[]",
            ": List should have at least 1 item after validation, not 0",
        ),
        (Kind.SCM, "GetInitializeCommand", "['test', '']", ".1: String should have at least 1 character"),
        (Kind.FORGE, "GetDevelopmentFile", "''", ": String should have at least 1 character"),
        (Kind.FORGE, "GetIdentity", "{'workflow': 1}", ".workflow: Input should be a valid string"),
        (Kind.FORGE, "GetIdentity", "{1: 'value'}", ".1.[key]: Input should be a valid string"),
        (Kind.FORGE, "GetIdentity", "{'': 'value'}", "..[key]: String should have at least 1 character"),
        (Kind.FORGE, "GetIdentity", "{'workflow': ''}", ".workflow: String should have at least 1 character"),
        (
            Kind.LANGUAGE,
            "GetWorksWith",
            "{Kind.SCM: ['Alpha']}",
            ".scm.0: String should match pattern '^[a-z][a-z0-9-]*$'",
        ),
        (
            Kind.LANGUAGE,
            "GetWorksWith",
            "{Kind.SCM: []}",
            ".scm: List should have at least 1 item after validation, not 0",
        ),
        (
            Kind.LANGUAGE,
            "GetWorksWith",
            "{'other': ['alpha']}",
            ".other.[key]: Input should be an instance of Kind",
        ),
        (
            Kind.LANGUAGE,
            "GetWorksWith",
            "{Kind.LANGUAGE: ['alpha']}",
            ": Value error, 'language' is the kind of this Option; name only Options of the other kinds",
        ),
        (Kind.LANGUAGE, "GetLabel", "{}['key']", ": KeyError: 'key'"),
    ],
)
def test_InvalidResult(
    copy_package: Callable[[Kind], Path], kind: Kind, method: str, expression: str, expected: str
) -> None:
    package = copy_package(kind)
    source = Override(package, method, expression)

    assert _GetError(package.parents[1]) == f"{source}{expected}"


def test_EveryInvalidResultIsReported(copy_package: Callable[[Kind], Path]) -> None:
    package = copy_package(Kind.LANGUAGE)
    sources = [Override(package, method, "''") for method in ("GetId", "GetLabel")]

    assert _GetError(package.parents[1]) == (
        f"{sources[0]}: String should match pattern '^[a-z][a-z0-9-]*$'\n"
        f"{sources[1]}: String should have at least 1 character"
    )


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        ("import missing_module", "ModuleNotFoundError: No module named 'missing_module'"),
        ("del GetPlugin", "must implement the hook 'GetPlugin' once, not 0 times"),
        ("GetPlugin = lambda: None", "must implement the hook 'GetPlugin' once, not 0 times"),
        (
            "@hookimpl\ndef GetPlugin():\n    return None",
            "GetPlugin: result is not an instance of ScmPlugin",
        ),
        (
            "@hookimpl(specname='GetPlugin')\ndef GetOther():\n    return AlphaPlugin()",
            "must implement the hook 'GetPlugin' once, not 2 times",
        ),
        (
            "AlphaPlugin.GetId = property(lambda self: 1 / 0)",
            "AlphaPlugin: GetId: ZeroDivisionError: division by zero",
        ),
    ],
    ids=["import", "no hook", "hook is not marked", "no instance", "two hooks", "property raises"],
)
def test_PackageCannotBeLoaded(copy_package: Callable[[Kind], Path], code: str, expected: str) -> None:
    package = copy_package(Kind.SCM)
    Append(package, code)

    assert _GetError(package.parents[1]) == f"{package}: {expected}"


@pytest.mark.parametrize(
    ("kind", "method"),
    [
        (Kind.SCM, "GetId"),
        (Kind.SCM, "GetLabel"),
        (Kind.SCM, "GetMarkers"),
        (Kind.SCM, "GetInitializeCommand"),
        (Kind.FORGE, "GetDevelopmentFile"),
    ],
)
def test_RequiredMethodIsMissing(copy_package: Callable[[Kind], Path], kind: Kind, method: str) -> None:
    package = copy_package(kind)
    Append(
        package,
        "class Incomplete(type(GetPlugin())):\n"
        f"    {method} = {kind.title()}Plugin.{method}\n\n"
        "@hookimpl\ndef GetPlugin():\n    return Incomplete()",
    )

    assert _GetError(package.parents[1]) == (
        f"{package}: GetPlugin: TypeError: Can't instantiate abstract class Incomplete without an "
        f"implementation for abstract method '{method}'"
    )


def test_HookHasUnknownParameter(copy_package: Callable[[Kind], Path]) -> None:
    package = copy_package(Kind.SCM)
    Append(package, "@hookimpl\ndef GetPlugin(other):\n    return AlphaPlugin()")

    # pluggy's message contains the address of the function.
    assert _GetError(package.parents[1]).startswith(f"{package}: PluginValidationError: ")


def test_DirectoryIsNotAPackage(tmp_path: Path) -> None:
    package = tmp_path / "scm" / "test"
    package.mkdir(parents=True)
    path = str(package / "__init__.py")

    assert _GetError(tmp_path) == (
        f"{package}: FileNotFoundError: [Errno 2] No such file or directory: {path!r}"
    )


def test_KindDiffersFromDirectory(tmp_path: Path) -> None:
    package = shutil.copytree(OPTIONS / "scm" / "alpha", tmp_path / "forge" / "alpha")

    assert _GetError(tmp_path) == f"{package}: GetPlugin: result is not an instance of ForgePlugin"


def test_TwoVersionsAreLoadedTogether(tmp_path: Path) -> None:
    options = []

    for version in ("1", "2"):
        package = tmp_path / version / "scm" / "alpha"
        shutil.copytree(OPTIONS / "scm" / "alpha", package)
        (package / "version.py").write_text(f"VERSION = '{version}'\n", encoding="utf-8")
        (package / "files" / ".alphaignore.jinja").write_text(version, encoding="utf-8")

        # The import runs when the method is called, which is after both versions are loaded.
        Append(
            package,
            "def GetExtensions(self, context):\n"
            "    from .version import VERSION\n"
            "    return [Template('guide.steps/1.md', VERSION)]\n\n"
            "from copier_projectscaffolding.plugin_api import Template\n"
            "AlphaPlugin.GetExtensions = GetExtensions\n",
        )
        options += FindOptions(tmp_path / version)

    context = Context({}, "alpha", "none", "none")

    assert [
        [template.text for template in option.GetTemplates(method, context)]
        for option in options
        for method in ("GetFiles", "GetExtensions")
    ] == [["1"], ["1"], ["2"], ["2"]]


def test_IdWithDigitAndHyphen(copy_package: Callable[[Kind], Path]) -> None:
    package = copy_package(Kind.LANGUAGE)
    Override(package, "GetId", "'test-1'")

    assert [option.description.id for option in FindOptions(package.parents[1])] == ["test-1"]


@pytest.mark.parametrize("name", ["description", "option", "combination", "context", "template"])
def test_Immutable(name: str) -> None:
    combination = FindValidCombinations(FindOptions(OPTIONS))[0]
    value, attribute = {
        "description": (combination.scm.description, "label"),
        "option": (combination.scm, "source"),
        "combination": (combination, "scm"),
        "context": (Context({}, "alpha", "none", "none"), "scm"),
        "template": (Template("a.txt", ""), "text"),
    }[name]

    with pytest.raises((FrozenInstanceError, ValidationError)):
        setattr(value, attribute, getattr(value, attribute))


def test_FindValidCombinations() -> None:
    assert [_GetIds(combination) for combination in FindValidCombinations(FindOptions(OPTIONS))] == [
        ("alpha", "hosted", "none"),
        ("alpha", "hosted", "typed"),
        ("alpha", "none", "none"),
        ("alpha", "none", "typed"),
        ("beta", "none", "none"),
        ("beta", "none", "typed"),
    ]


def test_NoValidCombinationsWhenKindIsMissing() -> None:
    options = [option for option in FindOptions(OPTIONS) if option.description.kind != Kind.LANGUAGE]

    assert FindValidCombinations(options) == []


def test_FindConflictsNamesUndeclaredPair() -> None:
    combination = GetCombination(OPTIONS, "beta", "hosted", "typed")

    assert combination.FindConflicts() == [(combination.scm, combination.forge)]


def test_DeclarationAppliesOnlyToItsKind(tmp_path: Path) -> None:
    root = Path(shutil.copytree(OPTIONS, tmp_path / "options"))
    Override(root / "language" / "none", "GetWorksWith", "{}")

    combination = GetCombination(root, "alpha", "none", "none")

    assert combination.FindConflicts() == [
        (combination.scm, combination.language),
        (combination.forge, combination.language),
    ]


def _GetIds(combination: Combination) -> tuple[str, ...]:
    return tuple(option.description.id for option in combination.options)


def _GetError(root: Path) -> str:
    with pytest.raises(ContentError) as exc_info:
        FindOptions(root)

    return str(exc_info.value)
