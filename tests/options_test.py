import shutil
import sys

from dataclasses import FrozenInstanceError
from pathlib import Path
from textwrap import dedent
lazy from collections.abc import Callable

import pytest

from pydantic import ValidationError

from copier_projectscaffolding.content_error import ContentError
from copier_projectscaffolding.options import (
    Combination,
    FindOptions,
    FindValidCombinations,
    ForgeManifest,
    Kind,
    LanguageManifest,
    LoadOption,
    Option,
    ScmManifest,
)


OPTIONS = Path(__file__).parent / "options"

MANIFESTS = {
    Kind.SCM: "format: 1\nid: test\nlabel: Test\nmarkers: [.test]\ninitialize: [test, init]\n",
    Kind.FORGE: "format: 1\nid: test\nlabel: Test\ndevelopment_file: DEVELOPMENT.md\n",
    Kind.LANGUAGE: "format: 1\nid: test\nlabel: Test\n",
}


def test_FindOptions() -> None:
    works_with = {Kind.SCM: ["alpha", "beta"], Kind.FORGE: ["hosted", "none"]}

    assert FindOptions(OPTIONS) == [
        Option(
            OPTIONS / "scm" / "alpha",
            ScmManifest(
                format=1,
                id="alpha",
                label="Alpha",
                works_with={Kind.FORGE: ["none"]},
                markers=[".alpha"],
                initialize=["alpha", "init"],
            ),
        ),
        Option(
            OPTIONS / "scm" / "beta",
            ScmManifest(
                format=1,
                id="beta",
                label="Beta",
                works_with={Kind.FORGE: ["none"]},
                markers=[".beta", "_beta"],
                initialize=["beta", "init"],
            ),
        ),
        Option(
            OPTIONS / "forge" / "hosted",
            ForgeManifest(
                format=1,
                id="hosted",
                label="Hosted",
                works_with={Kind.SCM: ["alpha"]},
                development_file="DEVELOPMENT.md",
                identity={"workflow": ".hosted/validation.yml"},
            ),
        ),
        Option(
            OPTIONS / "forge" / "none",
            ForgeManifest(format=1, id="none", label="None", development_file="DEVELOPMENT.md"),
        ),
        Option(
            OPTIONS / "language" / "none",
            LanguageManifest(format=1, id="none", label="None", works_with=works_with),
        ),
        Option(
            OPTIONS / "language" / "typed",
            LanguageManifest(
                format=1,
                id="typed",
                label="Typed",
                works_with=works_with,
                files_when={"src/version.txt.jinja": {Kind.SCM: ["alpha"]}},
            ),
        ),
    ]


def test_DuplicateOption(tmp_path: Path) -> None:
    # NTFS lists `_` after letters, so the error names these in the wrong order if they are not sorted.
    for name in ("_first", "second"):
        shutil.copytree(OPTIONS / "scm" / "alpha", tmp_path / "scm" / name)

    assert _GetError(FindOptions, tmp_path) == (
        f"{tmp_path / 'scm' / 'second' / 'option.yml'}: id: 'alpha' is already the id of the scm Option in "
        f"{tmp_path / 'scm' / '_first'}"
    )


def test_RootIsNotADirectory(tmp_path: Path) -> None:
    root = tmp_path / "missing"

    assert _GetError(FindOptions, root) == f"{root}: not a directory"


def test_KindIsNotADirectory(tmp_path: Path) -> None:
    path = tmp_path / "scm"
    path.touch()

    # The text of the error depends on the operating system.
    with pytest.raises(NotADirectoryError) as exc_info:
        list(path.iterdir())

    assert _GetError(FindOptions, tmp_path) == f"{path}: {exc_info.value}"


def test_StrayFileIsIgnored(tmp_path: Path) -> None:
    (tmp_path / "scm").mkdir()
    (tmp_path / "scm" / "README.md").touch()

    assert FindOptions(tmp_path) == []


@pytest.mark.parametrize(
    ("kind", "old", "new", "expected"),
    [
        (Kind.SCM, "format: 1\n", "", "format: Field required"),
        (Kind.SCM, "format: 1", "format: 0", "format: Input should be greater than or equal to 1"),
        (Kind.SCM, "format: 1", "format: 2", "format: Input should be less than or equal to 1"),
        (Kind.SCM, "format: 1", "format: true", "format: Input should be a valid integer"),
        (Kind.SCM, "id: test\n", "", "id: Field required"),
        (Kind.SCM, "id: test", "id: Test", "id: String should match pattern '^[a-z][a-z0-9-]*$'"),
        (Kind.SCM, "id: test", "id: 1test", "id: String should match pattern '^[a-z][a-z0-9-]*$'"),
        (Kind.SCM, "label: Test\n", "", "label: Field required"),
        (Kind.SCM, "label: Test", "label: ''", "label: String should have at least 1 character"),
        (Kind.SCM, "markers: [.test]\n", "", "markers: Field required"),
        (
            Kind.SCM,
            "[.test]",
            "[]",
            "markers: List should have at least 1 item after validation, not 0",
        ),
        (Kind.SCM, "initialize: [test, init]\n", "", "initialize: Field required"),
        (Kind.SCM, "[test, init]", "test init", "initialize: Input should be a valid list"),
        (
            Kind.SCM,
            "[test, init]",
            "[]",
            "initialize: List should have at least 1 item after validation, not 0",
        ),
        (Kind.SCM, "[.test]", "['']", "markers.0: String should have at least 1 character"),
        (Kind.SCM, "[test, init]", "[test, '']", "initialize.1: String should have at least 1 character"),
        (
            Kind.SCM,
            "label: Test",
            "label: Test\ndevelopment_file: DEVELOPMENT.md",
            "development_file: Extra inputs are not permitted",
        ),
        (Kind.FORGE, "development_file: DEVELOPMENT.md\n", "", "development_file: Field required"),
        (
            Kind.FORGE,
            "label: Test",
            "label: Test\nidentity: {workflow: 1}",
            "identity.workflow: Input should be a valid string",
        ),
        (
            # The keys differ in type, so they are not repeated.
            Kind.FORGE,
            "label: Test",
            "label: Test\nidentity: {1: first, '1': second}",
            "identity.1.[key]: Input should be a valid string",
        ),
        (
            Kind.FORGE,
            "DEVELOPMENT.md",
            "''",
            "development_file: String should have at least 1 character",
        ),
        (
            Kind.FORGE,
            "label: Test",
            "label: Test\nidentity: {'': value}",
            "identity..[key]: String should have at least 1 character",
        ),
        (
            Kind.FORGE,
            "label: Test",
            "label: Test\nidentity: {workflow: ''}",
            "identity.workflow: String should have at least 1 character",
        ),
        (
            Kind.LANGUAGE,
            "label: Test",
            "label: Test\nworks_with: {scm: [Alpha]}",
            "works_with.scm.0: String should match pattern '^[a-z][a-z0-9-]*$'",
        ),
        (
            Kind.LANGUAGE,
            "label: Test",
            "label: Test\nworks_with: {scm: []}",
            "works_with.scm: List should have at least 1 item after validation, not 0",
        ),
        (
            Kind.LANGUAGE,
            "label: Test",
            "label: Test\nfiles_when: {'': {scm: [alpha]}}",
            "files_when..[key]: String should have at least 1 character",
        ),
        (
            Kind.LANGUAGE,
            "label: Test",
            "label: Test\nworks_with: {other: [alpha]}",
            "works_with.other.[key]: Input should be 'scm', 'forge' or 'language'",
        ),
        (
            Kind.LANGUAGE,
            "label: Test",
            "label: Test\nworks_with: {language: [alpha]}",
            (
                "works_with: Value error, 'language' is the kind of this Option; "
                "name only Options of the other kinds"
            ),
        ),
        (
            Kind.LANGUAGE,
            "label: Test",
            "label: Test\nfiles_when: {file.jinja: {scm: []}}",
            "files_when.file.jinja.scm: List should have at least 1 item after validation, not 0",
        ),
        (
            Kind.LANGUAGE,
            "label: Test",
            "label: Test\nfiles_when: {file.jinja: {}}",
            "files_when.file.jinja: Dictionary should have at least 1 item after validation, not 0",
        ),
    ],
)
def test_InvalidKey(tmp_path: Path, kind: Kind, old: str, new: str, expected: str) -> None:
    _CheckLoadErrors(kind, tmp_path, MANIFESTS[kind].replace(old, new, 1), expected)


def test_IdWithDigitAndHyphen(tmp_path: Path) -> None:
    _WriteManifest(tmp_path, "format: 1\nid: test-1\nlabel: Test\n")

    assert LoadOption(Kind.LANGUAGE, tmp_path).manifest.id == "test-1"


@pytest.mark.parametrize("name", ["manifest", "option", "combination"])
def test_Immutable(name: str) -> None:
    combination = FindValidCombinations(FindOptions(OPTIONS))[0]
    value, attribute = {
        "manifest": (combination.scm.manifest, "label"),
        "option": (combination.scm, "directory"),
        "combination": (combination, "scm"),
    }[name]

    with pytest.raises((FrozenInstanceError, ValidationError)):
        setattr(value, attribute, getattr(value, attribute))


def test_EveryErrorIsReported(tmp_path: Path) -> None:
    _CheckLoadErrors(
        Kind.LANGUAGE,
        tmp_path,
        "format: 1\nextra: 1\n",
        "id: Field required",
        "label: Field required",
        "extra: Extra inputs are not permitted",
    )


def test_ManifestIsNotAMapping(tmp_path: Path) -> None:
    _CheckLoadErrors(
        Kind.LANGUAGE,
        tmp_path,
        "text",
        "Input should be a valid dictionary or instance of LanguageManifest",
    )


def test_InvalidYaml(tmp_path: Path) -> None:
    _CheckLoadErrors(
        Kind.LANGUAGE,
        tmp_path,
        "id: [",
        dedent("""\
            while parsing a flow node
            expected the node content, but found '<stream end>'
              in "<byte string>", line 1, column 6:
                id: [
                     ^"""),
    )


def test_RepeatedKey(tmp_path: Path) -> None:
    _CheckLoadErrors(
        Kind.LANGUAGE,
        tmp_path,
        "works_with: {scm: [alpha]}\nworks_with: {forge: [none]}\n",
        dedent("""\
            repeated key: works_with
              in "<byte string>", line 2, column 1:
                works_with: {forge: [none]}
                ^"""),
    )


def test_EscapeIsNotACharacter(tmp_path: Path) -> None:
    _CheckLoadErrors(Kind.LANGUAGE, tmp_path, r'label: "\U00110000"', "chr() arg not in range(0x110000)")


def test_NestedTooDeeply(tmp_path: Path) -> None:
    _CheckLoadErrors(Kind.LANGUAGE, tmp_path, "[" * sys.getrecursionlimit(), "values are nested too deeply")


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("2026-13-01", "month must be in 1..12, not 13"),
        ("!!bool text", "'text'"),
        ("!!timestamp text", "'NoneType' object has no attribute 'groupdict'"),
    ],
)
def test_InvalidValue(tmp_path: Path, value: str, expected: str) -> None:
    _CheckLoadErrors(
        Kind.LANGUAGE,
        tmp_path,
        f"label: {value}",
        dedent(f"""\
            invalid value: {expected}
              in "<byte string>", line 1, column 8:
                label: {value}
                       ^"""),
    )


def test_NumberIsTooLarge(tmp_path: Path) -> None:
    _CheckLoadErrors(
        Kind.LANGUAGE,
        tmp_path,
        f"label:\n  {'1:' * 200}1.5",
        dedent("""\
            invalid value: int too large to convert to float
              in "<byte string>", line 2, column 3:
                  1:1:1:1:1:1:1:1:1:1:1:1:1:1:1:1: ...\x20
                  ^"""),
    )


def test_MissingManifest(tmp_path: Path) -> None:
    path = tmp_path / "option.yml"

    assert (
        _GetError(LoadOption, Kind.SCM, tmp_path)
        == f"{path}: [Errno 2] No such file or directory: {str(path)!r}"
    )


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
    options = [option for option in FindOptions(OPTIONS) if option.manifest.kind != Kind.LANGUAGE]

    assert FindValidCombinations(options) == []


def test_FindConflictsNamesUndeclaredPair() -> None:
    scm = LoadOption(Kind.SCM, OPTIONS / "scm" / "beta")
    forge = LoadOption(Kind.FORGE, OPTIONS / "forge" / "hosted")
    language = LoadOption(Kind.LANGUAGE, OPTIONS / "language" / "typed")

    assert Combination(scm, forge, language).FindConflicts() == [(scm, forge)]


def test_DeclarationAppliesOnlyToItsKind(tmp_path: Path) -> None:
    _WriteManifest(tmp_path, "format: 1\nid: none\nlabel: None\n")

    scm = LoadOption(Kind.SCM, OPTIONS / "scm" / "alpha")
    forge = LoadOption(Kind.FORGE, OPTIONS / "forge" / "none")
    language = LoadOption(Kind.LANGUAGE, tmp_path)

    assert Combination(scm, forge, language).FindConflicts() == [(scm, language), (forge, language)]


def _GetIds(combination: Combination) -> tuple[str, ...]:
    return tuple(option.manifest.id for option in combination.options)


def _GetError(function: Callable[..., object], *args: object) -> str:
    with pytest.raises(ContentError) as exc_info:
        function(*args)

    return str(exc_info.value)


def _WriteManifest(directory: Path, content: str) -> Path:
    path = directory / "option.yml"
    path.write_text(content, encoding="utf-8")

    return path


def _CheckLoadErrors(kind: Kind, directory: Path, content: str, *expected: str) -> None:
    path = _WriteManifest(directory, content)

    assert _GetError(LoadOption, kind, directory) == "\n".join(f"{path}: {error}" for error in expected)
