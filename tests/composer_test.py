import errno
import os
import shutil
import sys

from pathlib import Path
from textwrap import dedent

import pytest

from copier_projectscaffolding.composer import Compose, File
from copier_projectscaffolding.content_error import ContentError
from tests.option_package import Append, GetCombination, Override


@pytest.fixture
def content(tmp_path: Path) -> Path:
    """Copy of the test content that a test can change."""

    for name in ("shared", "options"):
        shutil.copytree(Path(__file__).parent / name, tmp_path / name)

    return tmp_path


def test_EveryKindContributes(content: Path) -> None:
    assert _Compose(content, "alpha", "hosted", "typed") == [
        File("SETUP.html", "<h1>demo</h1>\n\n"),
        File(
            "guide.md",
            dedent("""\
                # demo

                ${{ secrets.TOKEN }} {% raw %}

                - alpha init
                - alpha commit
                - hosted push demo
                - typed check

                End
                """),
        ),
        File(".alphaignore", "build\n"),
        File("src/demo/main.txt", "demo\n"),
        File("src/version.txt", "0.0.0\n"),
    ]


def test_FileIsOmittedWhenConditionIsNotMet(content: Path) -> None:
    paths = [file.path for file in _Compose(content, "beta", "none", "typed")]

    assert paths == ["SETUP.html", "guide.md", "src/demo/main.txt"]


def test_ClassReceivesContext(content: Path) -> None:
    Override(
        content / "options" / "scm" / "beta",
        "GetFiles",
        "[Template('a.txt', ' '.join("
        "[context.answers['project_name'], context.scm, context.forge, context.language]))]",
    )

    assert _Compose(content, "beta", "none", "typed")[2] == File("a.txt", "demo beta none typed")


def test_ContentMethodsOfUnchosenOptionAreNotCalled(content: Path) -> None:
    expected = _Compose(content, "beta", "none", "none")

    for directory in ("scm/alpha", "forge/hosted", "language/typed"):
        for method in ("GetFiles", "GetExtensions"):
            Override(content / "options" / directory, method, "1 / 0")

    assert _Compose(content, "beta", "none", "none") == expected


@pytest.mark.parametrize(
    ("method", "expression", "expected"),
    [
        ("GetFiles", "1 / 0", "ZeroDivisionError: division by zero"),
        ("GetExtensions", "None", "Input should be a valid list"),
        # A set is rejected because its order can differ each time.
        ("GetFiles", "{Template('a.txt', '')}", "Input should be a valid list"),
        ("GetFiles", "[Template('a.txt', b'')]", "0.text: Input should be a valid string"),
        ("GetFiles", "[Template('a.txt', '[[= missing =]]')]", "a.txt: 'missing' is undefined"),
        (
            "GetExtensions",
            "[Template('missing/1.md', '')]",
            "missing/1.md: Extension Point 'missing' does not exist",
        ),
        *(
            (
                "GetExtensions",
                f"[Template('{path}', '')]",
                f"{path}: '{path}' is not '<Extension Point>/<name>'",
            )
            for path in ("guide.steps", "guide.steps/")
        ),
        (
            "GetFiles",
            "context.answers.update(project_name='')",
            "AttributeError: 'mappingproxy' object has no attribute 'update'",
        ),
    ],
)
def test_InvalidContentMethod(content: Path, method: str, expression: str, expected: str) -> None:
    source = Override(content / "options" / "scm" / "beta", method, expression)

    _CheckError(content, f"{source}: {expected}")


def test_ContentMethodIsAPropertyThatRaises(content: Path) -> None:
    beta = content / "options" / "scm" / "beta"
    Append(beta, "BetaPlugin.GetFiles = property(lambda self: 1 / 0)")

    _CheckError(content, f"{beta}: BetaPlugin: GetFiles: ZeroDivisionError: division by zero")


def test_ExtensionContentIsSorted(content: Path) -> None:
    Override(
        content / "options" / "scm" / "beta",
        "GetExtensions",
        "[Template('setup.steps/2.txt', '2'), Template('setup.steps/1.txt', '1')]",
    )

    assert _Compose(content, "beta", "none", "none")[0] == File("SETUP.html", "<h1>demo</h1>\n1\n2\n")


def test_LineEndingPatternsInPathAndExtensionContent(content: Path) -> None:
    beta = content / "options" / "scm" / "beta"
    Override(beta, "GetFiles", "[Template('[[= crlf_patterns | length =]].txt', '')]")
    Override(beta, "GetExtensions", "[Template('setup.steps/1.txt', '[[= crlf_patterns | join(\" \") =]]')]")

    files = _Compose(content, "beta", "none", "none")

    assert files[0] == File("SETUP.html", "<h1>demo</h1>\n*.cmd run.bat\n")
    assert files[2] == File("2.txt", "")


def test_AnswersAreEscapedOnlyInHtml(content: Path) -> None:
    extensions = content / "options" / "scm" / "beta" / "extensions"
    _Write(extensions / "setup.steps" / "1.html", "<p>[[= project_name =]]</p>\n")
    _Write(extensions / "setup.steps" / "2.txt", "<[[= project_name =]]>\n")
    _Write(extensions / "guide.steps" / "20.html", "<p>[[= project_name =]]</p>\n")
    _Write(extensions / "guide.steps" / "30.md", "<[[= project_name =]]>\n")

    assert _Compose(content, "beta", "none", "none", project_name="a & b") == [
        File("SETUP.html", "<h1>a &amp; b</h1>\n<p>a &amp; b</p>\n&lt;a &amp; b&gt;\n"),
        File(
            "guide.md",
            dedent("""\
                # a & b

                ${{ secrets.TOKEN }} {% raw %}

                - beta init
                <p>a &amp; b</p>
                <a & b>

                End
                """),
        ),
    ]


@pytest.mark.parametrize("name", ["a.HTML", "a_html"])
def test_OnlyExactHtmlSuffixIsEscaped(content: Path, name: str) -> None:
    _Write(content / "shared" / "files" / f"{name}.jinja", "[[= project_name =]]")

    assert File(name, "a & b") in _Compose(content, "beta", "none", "none", project_name="a & b")


@pytest.mark.parametrize(("name", "newline"), [("run.sh", "\n"), ("run.cmd", "\r\n"), ("run.bat", "\r\n")])
def test_LineEndings(content: Path, name: str, newline: str) -> None:
    path = content / "shared" / "files" / "scripts" / f"{name}.jinja"
    path.parent.mkdir()
    path.write_bytes(b"1\r\n2\n[[= description =]]\n")

    files = _Compose(content, "beta", "none", "none", description="3\r\n4\r5\n6")

    assert files[-1] == File(f"scripts/{name}", "".join(f"{line}{newline}" for line in range(1, 7)))


def test_TomlIsNotChanged(content: Path) -> None:
    toml = dedent("""\
        [[tool.uv.index]]
        name = "test"

        [[ tool.mypy.overrides ]]
        module = [# Comment
            "a",
        ]
        matrix = [["a", "b"], [1, 2]]

        [tool.pytest.ini_options]
        log_cli_format = "[%(levelname)s] %(message)s"
        """)
    _Write(content / "shared" / "files" / "pyproject.toml.jinja", toml)

    assert File("pyproject.toml", toml) in _Compose(content, "beta", "none", "none")


@pytest.mark.parametrize(
    "text",
    ["[[=% if project_name == '' %=]]-[[=% endif %=]]\n", "[[= description =]]"],
    ids=["condition", "CRLF answer"],
)
def test_EmptyExtensionContentIsIgnored(content: Path, text: str) -> None:
    expected = _Compose(content, "beta", "none", "none")
    _Write(content / "options/scm/beta/extensions/guide.steps/05.md", text)

    assert _Compose(content, "beta", "none", "none", description="\r\n") == expected


@pytest.mark.parametrize(
    ("name", "text", "expected"),
    [
        ("20.md", "- caf\u00e9\n", "- caf\u00e9\n"),
        ("20.md", "- a\n\n", "- a\n\n"),
        ("directory/20.md", "- a\n", "- a\n"),
    ],
    ids=["not ASCII", "only one newline is removed", "subdirectory"],
)
def test_ExtensionContent(content: Path, name: str, text: str, expected: str) -> None:
    _Write(content / "options/scm/beta/extensions/guide.steps" / name, text)

    guide = f"# demo\n\n${{{{ secrets.TOKEN }}}} {{% raw %}}\n\n- beta init\n{expected}\nEnd\n"

    assert _Compose(content, "beta", "none", "none")[1] == File("guide.md", guide)


def test_OptionFileContainsExtensionPoint(content: Path) -> None:
    beta = content / "options" / "scm" / "beta"
    _Write(beta / "files" / "a.txt.jinja", '[[= extension_point("setup.steps") =]]')
    _Write(beta / "extensions" / "setup.steps" / "1.txt", "text")

    assert _Compose(content, "beta", "none", "none")[-1] == File("a.txt", "text")


def test_ExtensionPointWithoutContentCanBeUnused(content: Path) -> None:
    (content / "shared" / "files" / "SETUP.html.jinja").unlink()

    assert [file.path for file in _Compose(content, "beta", "none", "none")] == ["guide.md"]


def test_FileThatIsNotAscii(content: Path) -> None:
    _Write(content / "shared" / "files" / "a.txt.jinja", "caf\u00e9")

    assert File("a.txt", "caf\u00e9") in _Compose(content, "beta", "none", "none")


def test_FileThatIsNotUtf8(content: Path) -> None:
    path = content / "shared" / "files" / "a.txt.jinja"
    path.write_bytes(b"\xff")

    _CheckError(content, f"{path}: 'utf-8' codec can't decode byte 0xff in position 0: invalid start byte")


@pytest.mark.parametrize("directory", ["", ".", "..", "a/../..", "a\\b", "C:", "a.", "a ", "a\0b"])
def test_InvalidPath(content: Path, directory: str) -> None:
    path = _Write(content / "shared" / "files" / "[[= directory =]]" / "a.txt.jinja", "")

    _CheckError(
        content,
        f"{path}: '{directory}/a.txt' contains '\\', ':', NUL, or a name that is empty or ends with '.' "
        "or a space",
        directory=directory,
    )


def test_NameRendersToNothing(content: Path) -> None:
    path = _Write(content / "shared" / "files" / "[[= name =]].jinja", "")

    _CheckError(
        content,
        f"{path}: '' contains '\\', ':', NUL, or a name that is empty or ends with '.' or a space",
        name="",
    )


# The sources are in both orders, because Shared Content is read first.
@pytest.mark.parametrize(
    ("shared_name", "option_name", "is_shared_file"),
    [("a.jinja", "A/b/c.txt.jinja", True), ("a/b/c.txt.jinja", "A.jinja", False)],
)
def test_FileIsAlsoADirectory(
    content: Path, shared_name: str, option_name: str, *, is_shared_file: bool
) -> None:
    shared = _Write(content / "shared" / "files" / shared_name, "")
    option = _Write(content / "options" / "scm" / "beta" / "files" / option_name, "")
    file, nested = (shared, option) if is_shared_file else (option, shared)

    _CheckError(content, f"{nested}: 'a' is a directory here, but a file in {file}")


@pytest.mark.parametrize("name", ["guide.md.jinja", "GUIDE.md.jinja"])
def test_TwoSourcesCreateOnePath(content: Path, name: str) -> None:
    path = _Write(content / "options" / "scm" / "beta" / "files" / name, "")

    _CheckError(
        content,
        f"{path}: '{name.removesuffix('.jinja')}' is also created by "
        f"{content / 'shared' / 'files' / 'guide.md.jinja'}",
    )


def test_OneSourceCreatesOnePathTwice(content: Path) -> None:
    Override(content / "options" / "scm" / "beta", "GetFiles", "[Template('a.txt', '', 'source')] * 2")

    _CheckError(content, "source: 'a.txt' is also created by source")


def test_ContentForMissingExtensionPoint(content: Path) -> None:
    path = _Write(content / "options" / "scm" / "beta" / "extensions" / "missing" / "1.md", "text")

    _CheckError(content, f"{path}: Extension Point 'missing' does not exist")


def test_FileContainsMissingExtensionPoint(content: Path) -> None:
    path = _Write(content / "shared" / "files" / "a.txt.jinja", '[[= extension_point("missing") =]]')

    _CheckError(content, f"{path}: Extension Point 'missing' does not exist")


def test_ContentContainsExtensionPoint(content: Path) -> None:
    path = _Write(
        content / "options" / "scm" / "beta" / "extensions" / "guide.steps" / "1.md",
        '[[= extension_point("setup.steps") =]]',
    )

    _CheckError(content, f"{path}: 'extension_point' is undefined")


def test_ContentIsNotPlaced(content: Path) -> None:
    (content / "shared" / "files" / "guide.md.jinja").unlink()

    _CheckError(
        content, "Extension Point 'guide.steps' has content, but no file in this Combination contains it"
    )


def test_FileWithoutSuffix(content: Path) -> None:
    path = _Write(content / "shared" / "files" / "a.txt", "")

    _CheckError(content, f"{path}: name does not end with '.jinja'")


@pytest.mark.parametrize(
    ("template", "expected"),
    [
        ("[[= missing =]]", "'missing' is undefined"),
        ("[[= 1 / 0 =]]", "division by zero"),
        ("\n[[=% if %=]]", "line 2: Expected an expression, got 'end of statement block'"),
        (
            "[[= project_name.__class__.__mro__ =]]",
            "access to attribute '__class__' of 'str' object is unsafe.",
        ),
        ("[[= [].append(1) =]]", "access to attribute 'append' of 'list' object is unsafe."),
    ],
)
def test_InvalidTemplate(content: Path, template: str, expected: str) -> None:
    path = _Write(content / "shared" / "files" / "a.txt.jinja", template)

    _CheckError(content, f"{path}: {expected}")


def test_FilesIsNotADirectory(content: Path) -> None:
    beta = content / "options" / "scm" / "beta"
    path = _Write(beta / "files", "")

    # The text of the error depends on the operating system.
    with pytest.raises(NotADirectoryError) as exc_info:
        list(path.iterdir())

    _CheckError(content, f"{beta}: BetaPlugin: GetFiles: {path}: {exc_info.value}")


def test_SharedFilesIsMissing(content: Path) -> None:
    path = content / "shared" / "files"
    shutil.rmtree(path)

    # The text of the error depends on the operating system.
    with pytest.raises(FileNotFoundError) as exc_info:
        os.scandir(path)

    _CheckError(content, f"{path}: {exc_info.value}")


def test_DirectoryDisappears(content: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    beta = content / "options" / "scm" / "beta"
    files = beta / "files"
    missing = _Write(files / "a" / "b.txt.jinja", "").parent
    error = FileNotFoundError(errno.ENOENT, "missing", str(missing))
    scandir = os.scandir

    def ScanDir(path: str) -> object:
        if Path(path) == missing:
            raise error

        return scandir(path)

    monkeypatch.setattr(os, "scandir", ScanDir)

    _CheckError(content, f"{beta}: BetaPlugin: GetFiles: {files}: {error}")


@pytest.mark.parametrize(
    ("name", "text", "expected"),
    [
        ("extension-points.yml", "a: {location: b}", "a.purpose: Field required"),
        (
            "extension-points.yml",
            "a: {location: b, purpose: c, other: d}",
            "a.other: Extra inputs are not permitted",
        ),
        ("line-endings.yml", "a.cmd: ''", "a.cmd: String should have at least 1 character"),
        (
            "line-endings.yml",
            "a b.cmd: reason",
            r"a b.cmd.[key]: String should match pattern '^[^/\s]+$'",
        ),
        (
            "line-endings.yml",
            "docs/*.cmd: reason",
            r"docs/*.cmd.[key]: String should match pattern '^[^/\s]+$'",
        ),
    ],
)
def test_InvalidSharedList(content: Path, name: str, text: str, expected: str) -> None:
    path = _Write(content / "shared" / name, text)

    _CheckError(content, f"{path}: {expected}")


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("text", "Input should be a valid dictionary"),
        (
            "a: [",
            dedent("""\
                while parsing a flow node
                expected the node content, but found '<stream end>'
                  in "<byte string>", line 1, column 5:
                    a: [
                        ^"""),
        ),
        (
            "a.cmd: first\na.cmd: second\n",
            dedent("""\
                repeated key: a.cmd
                  in "<byte string>", line 2, column 1:
                    a.cmd: second
                    ^"""),
        ),
        ("{1: first, '1': second}", "1.[key]: Input should be a valid string"),
        (r'a: "\U00110000"', "chr() arg not in range(0x110000)"),
        ("[" * sys.getrecursionlimit(), "values are nested too deeply"),
        (
            f"a:\n  {'1:' * 200}1.5",
            dedent("""\
                invalid value: int too large to convert to float
                  in "<byte string>", line 2, column 3:
                      1:1:1:1:1:1:1:1:1:1:1:1:1:1:1:1: ...\x20
                      ^"""),
        ),
        *(
            (
                f"label: {value}",
                dedent(f"""\
                    invalid value: {expected}
                      in "<byte string>", line 1, column 8:
                        label: {value}
                               ^"""),
            )
            for value, expected in (
                ("2026-13-01", "month must be in 1..12, not 13"),
                ("!!bool text", "'text'"),
                ("!!timestamp text", "'NoneType' object has no attribute 'groupdict'"),
            )
        ),
    ],
    ids=[
        "not a mapping",
        "syntax",
        "repeated key",
        "keys that differ only in type are not repeated",
        "escape is not a character",
        "nested too deeply",
        "number is too large",
        "date",
        "bool",
        "timestamp",
    ],
)
def test_InvalidYaml(content: Path, text: str, expected: str) -> None:
    path = _Write(content / "shared" / "line-endings.yml", text)

    _CheckError(content, f"{path}: {expected}")


def test_MissingYaml(content: Path) -> None:
    path = content / "shared" / "line-endings.yml"
    path.unlink()

    _CheckError(content, f"{path}: [Errno 2] No such file or directory: {str(path)!r}")


def _Compose(content: Path, scm: str, forge: str, language: str, **answers: str) -> list[File]:
    combination = GetCombination(content / "options", scm, forge, language)

    return Compose(content / "shared", combination, {"project_name": "demo", **answers})


def _CheckError(content: Path, expected: str, **answers: str) -> None:
    with pytest.raises(ContentError) as exc_info:
        _Compose(content, "beta", "none", "none", **answers)

    assert str(exc_info.value) == expected


def _Write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")

    return path
