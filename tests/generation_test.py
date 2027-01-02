import io
import re
import shutil
import sys

from fnmatch import fnmatchcase
from importlib.metadata import version
from pathlib import Path
from zipfile import ZipFile

import pytest

from plumbum import local
from prompt_toolkit.application import create_app_session
from prompt_toolkit.input import create_pipe_input
from prompt_toolkit.output import DummyOutput
from pydantic import TypeAdapter
from typer.testing import CliRunner
from yaml import YAMLError, safe_load

from copier_projectscaffolding.__main__ import app
from copier_projectscaffolding.content_error import ContentError
from copier_projectscaffolding.generation import FindTemplateSource, Generate, GenerationError
from copier_projectscaffolding.options import Combination, FindOptions, FindValidCombinations, ScmDescription
from copier_projectscaffolding.plugin_api import Context
from copier_projectscaffolding.yaml_file import LoadYaml
from tests.option_package import Append, Override


TESTS = Path(__file__).parent
ROOT = TESTS.parent
PACKAGE = Path("src") / "copier_projectscaffolding"
SHARED = ROOT / PACKAGE / "content" / "shared"
OPTIONS = ROOT / PACKAGE / "content" / "options"

NO_FORGE_OR_LANGUAGE = {"scm": "git", "forge": "none", "language": "none"}
PROJECT_NAME_ERROR = (
    "Validation error for question 'project_name': Enter a letter followed by zero or more letters, digits, "
    "'-', or '_'."
)
USAGE_ERROR = 2
INTERRUPT_ERROR = 130


@pytest.fixture(
    scope="module",
    params=FindValidCombinations(FindOptions(OPTIONS)),
    ids=lambda combination: "-".join(_GetIds(combination).values()),
)
def combination(request: pytest.FixtureRequest) -> Combination:
    return request.param


@pytest.fixture(scope="module")
def project(combination: Combination, tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Project generated from this checkout, which the command finds without `--source`."""

    path = tmp_path_factory.mktemp("generated") / "demo"
    _Generate(path, **_GetIds(combination))

    return path


@pytest.fixture
def source(tmp_path: Path) -> Path:
    """Copy of the template and content that a test can change."""

    path = tmp_path / "source"
    shutil.copytree(
        ROOT / PACKAGE, path / PACKAGE, ignore=shutil.ignore_patterns("*.pyc", "__pycache__", "*.typed")
    )
    shutil.copy(ROOT / "copier.yml", path)

    return path


@pytest.fixture
def conflicting_options(source: Path) -> Path:
    """Options of the source, replaced with test Options that conflict with each other."""

    options = source / PACKAGE / "content" / "options"
    shutil.rmtree(options)
    shutil.copytree(TESTS / "options", options)

    return options


def test_ExpectedFiles(combination: Combination, project: Path, pytestconfig: pytest.Config) -> None:
    # The suffix prevents files such as `.gitattributes` from affecting this repository.
    suffix = ".txt"
    directory = TESTS / "expected" / "-".join(_GetIds(combination).values())

    files = _ReadFiles(project)
    answers = ".copier-answers.yml"
    files[answers] = re.sub(r"(?m)^(_commit|_src_path): .*$", r"\1: <\1>", files[answers])

    if pytestconfig.getoption("--update-expected"):
        shutil.rmtree(directory, ignore_errors=True)

        for name, text in files.items():
            path = directory / f"{name}{suffix}"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")

    assert files == {name.removesuffix(suffix): text for name, text in _ReadFiles(directory).items()}


def test_OutputRules(combination: Combination, project: Path) -> None:
    unchosen = [
        option.description.label
        for option in FindOptions(OPTIONS)
        if option.description.id not in {"none", *_GetIds(combination).values()}
    ]

    for path in _FindFiles(project):
        content = path.read_bytes()
        needs_crlf = any(fnmatchcase(path.name, pattern) for pattern in ("*.bat", "*.cmd"))

        assert content.count(b"\r\n") == (content.count(b"\n") if needs_crlf else 0), path
        assert not re.search(r"\[\[=|=\]\]|<<REPLACE", content.decode()), path
        assert _FindWords(unchosen, content.decode()) == [], path


def test_SharedContentDoesNotNameOptions() -> None:
    labels = [option.description.label for option in FindOptions(OPTIONS) if option.description.id != "none"]

    for path in _FindFiles(SHARED):
        assert _FindWords(labels, path.read_text(encoding="utf-8")) == [], path


def test_IncludedDescriptions() -> None:
    # test_GitRepository covers the excluded fields by using them.
    descriptions = {
        (option.description.kind, option.description.id): option.description.model_dump(
            exclude={"id", "markers", "initialize_command"}
        )
        for option in FindOptions(OPTIONS)
    }

    assert descriptions == {
        ("scm", "git"): {"label": "git", "works_with": {"forge": ["none"]}},
        ("forge", "none"): {
            "label": "None",
            "works_with": {},
            "development_file": "DEVELOPMENT.md",
            "identity": {},
        },
        ("language", "none"): {
            "label": "None",
            "works_with": {"scm": ["git", "mercurial"], "forge": ["github", "gitlab", "none"]},
        },
    }


def test_IncludedClassesAreRepeatable(combination: Combination) -> None:
    ids = _GetIds(combination)
    context = Context({"project_name": "demo", **ids}, **ids)

    reloaded_options = {option.source: option for option in FindOptions(OPTIONS)}

    for option in combination.options:
        reloaded = reloaded_options[option.source]
        assert reloaded.description == option.description

        for method in ("GetFiles", "GetExtensions"):
            templates = option.GetTemplates(method, context)
            assert option.GetTemplates(method, context) == templates
            assert reloaded.GetTemplates(method, context) == templates


def test_GitRepository(tmp_path: Path) -> None:
    project = tmp_path / "demo"
    _Generate(project, **NO_FORGE_OR_LANGUAGE)
    names = ("run.bat", "run.cmd", "run.sh")

    for name in names:
        (project / name).write_bytes(b"1\n2\n")

    (git,) = (option for option in FindOptions(OPTIONS) if option.description.id == "git")
    assert isinstance(git.description, ScmDescription)
    program, *args = git.description.initialize_command
    with local.cwd(project):
        local[program](*args)

    assert all((project / marker).exists() for marker in git.description.markers)
    assert _RunGit(project, "branch", "--show-current") == "main\n"

    _Commit(project)

    for name in names:
        (project / name).unlink()

    _RunGit(project, "checkout", "--", ".")

    assert [(project / name).read_bytes() for name in names] == [b"1\r\n2\r\n", b"1\r\n2\r\n", b"1\n2\n"]


def test_Ref(source: Path, tmp_path: Path) -> None:
    readme = source / PACKAGE / "content" / "shared" / "files" / "README.md.jinja"
    readme.write_text("first\n", encoding="utf-8")
    _RunGit(source, "init", "--quiet")
    _Commit(source)
    _RunGit(source, "tag", "first")
    readme.write_text("second\n", encoding="utf-8")
    _Commit(source)

    _Generate(tmp_path / "demo", "--source", str(source), "--ref", "first", **NO_FORGE_OR_LANGUAGE)

    assert (tmp_path / "demo" / "README.md").read_text(encoding="utf-8") == "first\n"


@pytest.mark.parametrize("is_existing", [False, True])
def test_ErrorInOptionLeavesDestinationUnchanged(source: Path, tmp_path: Path, *, is_existing: bool) -> None:
    destination = tmp_path / "demo"
    if is_existing:
        destination.mkdir()
        (destination / "existing.txt").write_text("text", encoding="utf-8")

    # The command reads the source directly, because it is not a repository.
    method = Override(source / PACKAGE / "content" / "options" / "scm" / "git", "GetFiles", "1 / 0")
    _CheckError(
        destination,
        f"Error: {method}: ZeroDivisionError: division by zero\n",
        "--source",
        str(source),
        **NO_FORGE_OR_LANGUAGE,
    )

    assert destination.exists() == is_existing
    if is_existing:
        assert _ReadFiles(destination) == {"existing.txt": "text"}


@pytest.mark.parametrize(
    ("answers", "expected"),
    [
        ({"scm": "missing"}, "Invalid choice for 'scm': 'missing' is not in ['alpha', 'beta']"),
        ({"scm": "alpha"}, 'Question "forge" is required'),
        (
            {"scm": "beta", "forge": "hosted"},
            "Invalid choice for 'forge': Hosted cannot be used with Beta",
        ),
        *(
            (
                {"scm": "beta", "forge": "none", "language": "none", "project_name": name},
                PROJECT_NAME_ERROR,
            )
            for name in ("", "1demo", "a b", "demo\n", "d\u00e9mo")
        ),
        (
            {"scm": "beta", "forge": "none", "language": "typed"},
            "Invalid choice for 'language': Typed cannot be used with Beta or None",
        ),
    ],
)
def test_InvalidAnswer(
    source: Path, conflicting_options: Path, tmp_path: Path, answers: dict[str, str], expected: str
) -> None:
    Override(
        conflicting_options / "language" / "typed",
        "GetWorksWith",
        "{Kind.SCM: ['alpha'], Kind.FORGE: ['hosted']}",
    )
    destination = tmp_path / "demo"

    _CheckError(destination, f"Error: {expected}\n", "--source", str(source), **answers)

    assert not destination.exists()


@pytest.mark.parametrize("data", ["scm", "=git"])
def test_MalformedData(tmp_path: Path, data: str) -> None:
    result = CliRunner().invoke(app, ["new", str(tmp_path / "demo"), "--data", data])

    assert result.exit_code == USAGE_ERROR
    assert result.stderr.splitlines()[-1] == f"Error: Invalid value for '--data': '{data}' is not NAME=VALUE"


def test_UnknownAnswerNames(source: Path, tmp_path: Path) -> None:
    destination = tmp_path / "demo"

    _CheckError(
        destination,
        "Error: No question is named 'projectname' or 'license'; "
        "the names are scm, forge, language, project_name\n",
        "--source",
        str(source),
        projectname="intended",
        license="MIT",
        **NO_FORGE_OR_LANGUAGE,
    )

    assert not destination.exists()


@pytest.mark.parametrize("name", ["_copier_conf", "files", "options"])
def test_ReservedAnswerName(tmp_path: Path, name: str) -> None:
    _CheckError(tmp_path / "demo", f"Error: No question is named '{name}'\n", **{name: "value"})


def test_AnswerContainsEqualsSign(tmp_path: Path) -> None:
    _CheckError(tmp_path / "demo", "Error: Invalid choice for 'scm': 'a=b' is not in ['git']\n", scm="a=b")


@pytest.mark.parametrize("name", ["a", "Demo-1_b"])
def test_ValidProjectName(tmp_path: Path, name: str) -> None:
    _Generate(tmp_path / "demo", project_name=name, **NO_FORGE_OR_LANGUAGE)

    assert (tmp_path / "demo" / "README.md").read_text(encoding="utf-8") == f"# {name}\n"


def test_OptionsReceiveOnlyAnswers(source: Path, tmp_path: Path) -> None:
    Override(
        source / PACKAGE / "content" / "options" / "scm" / "git",
        "GetFiles",
        "[Template('names.txt', ' '.join(context.answers))]",
    )

    _Generate(tmp_path / "demo", "--source", str(source), **NO_FORGE_OR_LANGUAGE)

    names = (tmp_path / "demo" / "names.txt").read_text(encoding="utf-8")
    assert names == "scm forge language project_name"


def test_OptionsAreLoadedAndComposedOnceInEachRun(source: Path, tmp_path: Path) -> None:
    log = tmp_path / "log.txt"
    log_writer = f"open({str(log)!r}, 'a', encoding='utf-8').write"
    package = source / PACKAGE / "content" / "options" / "scm" / "git"
    Override(package, "GetFiles", f"{log_writer}('composed ') and []")
    Append(package, f"{log_writer}('loaded ')\n")

    _Generate(tmp_path / "demo", "--source", str(source), **NO_FORGE_OR_LANGUAGE)

    # Copier runs once to ask, and again to write.
    assert log.read_text(encoding="utf-8") == "loaded composed " * 2


@pytest.mark.parametrize(
    ("terminals", "expected"),
    [({"stdin", "stdout"}, "# demo2\n"), ({"stdin"}, "# demo\n"), ({"stdout"}, "# demo\n")],
)
def test_AsksOnlyInTerminal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, terminals: set[str], expected: str
) -> None:
    code = _RunInTerminal(monkeypatch, tmp_path / "demo", "2\r", terminals)

    assert code == 0
    assert (tmp_path / "demo" / "README.md").read_text(encoding="utf-8") == expected


def test_AsksOnceToOverwrite(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "README.md").write_text("existing", encoding="utf-8")

    # The name is already supplied. The second key would approve a repeated question.
    code = _RunInTerminal(monkeypatch, tmp_path, "ny", {"stdin", "stdout"}, "--data", "project_name=demo")

    assert code == 0
    assert (tmp_path / "README.md").read_text(encoding="utf-8") == "existing"


def test_InterruptedQuestion(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    code = _RunInTerminal(monkeypatch, tmp_path / "demo", "\x03", {"stdin", "stdout"})

    assert code == INTERRUPT_ERROR
    assert "Error" not in capsys.readouterr().err
    assert not (tmp_path / "demo").exists()


def test_DestinationCreatedDuringInterruptedQuestion(
    source: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    destination = tmp_path / "demo"
    Override(
        source / PACKAGE / "content" / "options" / "scm" / "git",
        "GetLabel",
        f"__import__('os').makedirs({str(destination)!r}, exist_ok=True) or 'git'",
    )

    code = _RunInTerminal(monkeypatch, destination, "\x03", {"stdin", "stdout"}, "--source", str(source))

    assert code == INTERRUPT_ERROR
    assert destination.exists()


@pytest.mark.parametrize(
    ("suffix", "existing"),
    [("", {}), ("", {"existing.txt": "text"}), ("missing/..", {"existing.txt": "text"})],
)
def test_InterruptedWriting(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, suffix: str, existing: dict[str, str]
) -> None:
    destination = tmp_path / "demo"
    for name, text in existing.items():
        destination.mkdir()
        (destination / name).write_text(text, encoding="utf-8")

    written: list[str] = []

    class InterruptingStream(io.StringIO):
        """Copier reports each file, which gives a point at which some of them exist."""

        def write(self, text: str) -> int:
            if not written and (files := _ReadFiles(destination).keys() - existing.keys()):
                written.extend(files)
                raise KeyboardInterrupt

            return super().write(text)

    monkeypatch.setattr(sys, "stderr", InterruptingStream())

    with pytest.raises(SystemExit) as result:
        app(["new", str(destination / suffix), *_CreateArguments(NO_FORGE_OR_LANGUAGE)])

    assert result.value.code == INTERRUPT_ERROR
    assert written
    assert destination.exists() == bool(existing)
    assert existing.items() <= _ReadFiles(destination).items()


@pytest.mark.parametrize("text", ["", "- item\n", "name: [\n"])
def test_InvalidAnswersFile(tmp_path: Path, text: str) -> None:
    destination = tmp_path / "demo"
    destination.mkdir()
    path = destination / ".copier-answers.yml"
    path.write_text(text, encoding="utf-8")

    with pytest.raises(ContentError) as error:
        LoadYaml(path, TypeAdapter(dict[str, object]))

    with pytest.raises(GenerationError) as result:
        Generate(str(ROOT), "HEAD", destination, NO_FORGE_OR_LANGUAGE)

    assert str(result.value) == str(error.value)
    assert _ReadFiles(destination) == {path.name: text}


@pytest.mark.parametrize("name", ["_copier_conf", "files", "options"])
def test_ReservedNameInAnswersFile(tmp_path: Path, name: str) -> None:
    path = tmp_path / ".copier-answers.yml"
    path.write_text(f"{name}: value\n", encoding="utf-8")

    _CheckError(tmp_path, f"Error: {path}: No question is named '{name}'\n", **NO_FORGE_OR_LANGUAGE)


def test_AnswersFileIsADirectory(tmp_path: Path) -> None:
    path = tmp_path / ".copier-answers.yml"
    path.mkdir()

    with pytest.raises(OSError, match=re.escape(path.name)) as error:
        path.read_bytes()

    _CheckError(tmp_path, f"Error: {path}: {error.value}\n", **NO_FORGE_OR_LANGUAGE)


def test_ExistingAnswersFile(tmp_path: Path) -> None:
    (tmp_path / ".copier-answers.yml").write_text(
        "_commit: v0.1.0\n_src_path: source\nproject_name: recorded\n", encoding="utf-8"
    )

    _Generate(tmp_path, **NO_FORGE_OR_LANGUAGE)

    assert (tmp_path / "README.md").read_text(encoding="utf-8") == "# recorded\n"


@pytest.mark.parametrize("name", ["my project", "1demo", "demo.app"])
def test_FolderNameIsNotAProjectName(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    _CheckError(tmp_path / name, 'Error: Question "project_name" is required\n', **NO_FORGE_OR_LANGUAGE)

    code = _RunInTerminal(monkeypatch, tmp_path / name, "demo\r", {"stdin", "stdout"})

    assert code == 0
    assert (tmp_path / name / "README.md").read_text(encoding="utf-8") == "# demo\n"


@pytest.mark.parametrize("is_existing", [False, True])
@pytest.mark.parametrize("files", [[], ["unrelated.txt"]])
def test_SourceWithoutTemplate(tmp_path: Path, files: list[str], *, is_existing: bool) -> None:
    destination = tmp_path / "demo"
    if is_existing:
        destination.mkdir()

    source = tmp_path / "source"
    source.mkdir()
    for name in files:
        (source / name).write_text("text", encoding="utf-8")

    result = CliRunner().invoke(app, ["new", str(destination), "--source", str(source)])

    assert result.exit_code == 1
    assert result.stderr.splitlines()[-1] == f"Error: '{source}' does not contain the template at 'HEAD'"
    assert destination.exists() == is_existing
    assert _ReadFiles(destination) == {}


def test_MalformedTemplate(source: Path, tmp_path: Path) -> None:
    (source / PACKAGE / "template" / "file.jinja").write_text("{% if %}", encoding="utf-8")

    _CheckError(
        tmp_path / "demo",
        "Error: Expected an expression, got 'end of statement block'\n",
        "--source",
        str(source),
        **NO_FORGE_OR_LANGUAGE,
    )


def test_MalformedCopierSettings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    settings = tmp_path / "settings.yml"
    settings.write_text("[", encoding="utf-8")
    monkeypatch.setenv("COPIER_SETTINGS_PATH", str(settings))

    with pytest.raises(YAMLError) as error:
        safe_load(settings.read_bytes())

    _CheckError(tmp_path / "demo", f"Error: {error.value}\n", **NO_FORGE_OR_LANGUAGE)


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        (("--ref", "missing"), "Unknown revision: 'missing'"),
        (("--source", "missing"), "Local template must be a directory."),
    ],
)
def test_MissingSourceOrRef(tmp_path: Path, args: tuple[str, str], expected: str) -> None:
    _CheckError(tmp_path / "demo", f"Error: {expected}\n", *args, **NO_FORGE_OR_LANGUAGE)


def test_KindWithoutOptions(source: Path, tmp_path: Path) -> None:
    directory = source / PACKAGE / "content" / "options" / "language"
    shutil.rmtree(directory)

    _CheckError(
        tmp_path / "demo",
        f"Error: {directory}: contains no Options\n",
        "--source",
        str(source),
        **NO_FORGE_OR_LANGUAGE,
    )


def test_AnswersFileIsNotWrittenBeforeOptionError(source: Path, tmp_path: Path) -> None:
    # Copier can render the two files in either order. Removing the other one makes this file the first.
    (composed_files,) = (source / PACKAGE / "template").glob("*yield*")
    composed_files.unlink()
    method = Override(source / PACKAGE / "content" / "options" / "scm" / "git", "GetFiles", "1 / 0")

    _CheckError(
        tmp_path / "demo",
        f"Error: {method}: ZeroDivisionError: division by zero\n",
        "--source",
        str(source),
        **NO_FORGE_OR_LANGUAGE,
    )


def test_UnsupportedCopierVersion(source: Path, tmp_path: Path) -> None:
    config = source / PACKAGE / "copier.yml"
    config.write_text(f"_min_copier_version: '999'\n{config.read_text(encoding='utf-8')}", encoding="utf-8")

    _CheckError(
        tmp_path / "demo",
        f"Error: This template requires Copier version >= 999, while your version of Copier is "
        f"{version('copier')}.\n",
        "--source",
        str(source),
        **NO_FORGE_OR_LANGUAGE,
    )


def test_DestinationIsAFile(tmp_path: Path) -> None:
    destination = tmp_path / "demo"
    destination.write_text("text", encoding="utf-8")

    result = CliRunner().invoke(app, ["new", str(destination), *_CreateArguments(NO_FORGE_OR_LANGUAGE)])

    assert result.exit_code == 1
    assert result.stderr.splitlines()[-1] == f"Error: [Errno 17] File exists: {str(destination)!r}"
    assert destination.read_text(encoding="utf-8") == "text"


def test_GitIsMissing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PATH", "")

    _CheckError(
        tmp_path / "demo",
        "Error: git is required to read the template, but was not found\n",
        **NO_FORGE_OR_LANGUAGE,
    )


@pytest.mark.parametrize(
    ("source", "ref", "expected"), [(None, None, "v1.2.3"), ("", "", "v1.2.3"), (None, "main", "main")]
)
def test_ReleasedVersion(tmp_path: Path, source: str | None, ref: str | None, expected: str) -> None:
    assert FindTemplateSource(tmp_path, "1.2.3", source, ref) == (
        "https://github.com/davidbrownell/copier-ProjectScaffolding.git",
        expected,
    )


@pytest.mark.parametrize(
    "source",
    [
        "https://user:token@host/a.git",
        "HTTP://token@host/a.git",
        "git+https://token@host/a",
        "ftp://user:password@host/a.git",
        "ssh://user:password@host:22/a.git",
    ],
)
def test_SourceWithCredentials(tmp_path: Path, source: str) -> None:
    with pytest.raises(GenerationError) as error:
        FindTemplateSource(tmp_path, "1.2.3", source, None)

    assert str(error.value) == (
        "'--source' must not contain credentials; use a git credential helper or an SSH key instead"
    )


@pytest.mark.parametrize("source", ["ssh://git@host:22/a.git", "git@host:a.git", "https://host/a@b.git"])
def test_SourceWithoutCredentials(tmp_path: Path, source: str) -> None:
    assert FindTemplateSource(tmp_path, "1.2.3", source, None) == (source, "HEAD")


@pytest.mark.parametrize("source", [None, ""])
def test_SourceIsCheckout(source: str | None) -> None:
    assert FindTemplateSource(ROOT / PACKAGE, "1.2.3", source, None) == (str(ROOT), "HEAD")


def test_BuiltPackage(tmp_path: Path) -> None:
    local["uv"]("build", "--quiet", "--out-dir", tmp_path, ROOT)
    (wheel,) = tmp_path.glob("*.whl")
    installed = tmp_path / "installed"

    with ZipFile(wheel) as file:
        names = {name for name in file.namelist() if ".dist-info/" not in name and not name.endswith("/")}
        file.extractall(installed)

    package = ROOT / PACKAGE
    assert names == {f"{package.name}/{path.name}" for path in (*package.glob("*.py"), package / "py.typed")}

    command = local[sys.executable]["-c", _INSTALLED_COMMAND_SCRIPT, installed, "new", tmp_path / "demo"]

    code, _, error = command.run(retcode=None)
    assert code == 1
    assert error.splitlines() == [
        "Error: This version is not released and is not in a checkout, so '--source' is required"
    ]

    command("--source", ROOT, *_CreateArguments(NO_FORGE_OR_LANGUAGE))
    assert (tmp_path / "demo" / "README.md").read_text(encoding="utf-8") == "# demo\n"


# Placed first in `sys.path` so that it is used instead of this checkout, which is also installed.
_INSTALLED_COMMAND_SCRIPT = """
import sys

sys.path.insert(0, sys.argv.pop(1))

from copier_projectscaffolding.__main__ import app

app()
"""


def _GetIds(combination: Combination) -> dict[str, str]:
    return {option.description.kind: option.description.id for option in combination.options}


def _Generate(destination: Path, *args: str, **answers: str) -> None:
    result = CliRunner().invoke(app, ["new", str(destination), *args, *_CreateArguments(answers)])

    assert result.exit_code == 0, result.output


def _CheckError(destination: Path, expected: str, *args: str, **answers: str) -> None:
    result = CliRunner().invoke(app, ["new", str(destination), *args, *_CreateArguments(answers)])

    assert result.exit_code == 1
    assert result.stderr == expected


def _RunInTerminal(
    monkeypatch: pytest.MonkeyPatch, destination: Path, keys: str, terminals: set[str], *args: str
) -> object:
    """Run the command while the keys are typed, and return its exit code."""

    # CliRunner replaces the standard streams with ones that are not terminals.
    for name in ("stdin", "stdout"):
        stream = io.StringIO()
        monkeypatch.setattr(stream, "isatty", lambda name=name: name in terminals)
        monkeypatch.setattr(sys, name, stream)

    with create_pipe_input() as pipe, create_app_session(input=pipe, output=DummyOutput()):
        pipe.send_text(keys)

        with pytest.raises(SystemExit) as result:
            app(["new", str(destination), *args, *_CreateArguments(NO_FORGE_OR_LANGUAGE)])

    return result.value.code


def _CreateArguments(answers: dict[str, str]) -> list[str]:
    return [argument for name, value in answers.items() for argument in ("--data", f"{name}={value}")]


def _FindFiles(directory: Path) -> list[Path]:
    return sorted(path for path in directory.rglob("*") if path.is_file())


def _ReadFiles(directory: Path) -> dict[str, str]:
    return {
        path.relative_to(directory).as_posix(): path.read_text(encoding="utf-8")
        for path in _FindFiles(directory)
    }


def _FindWords(words: list[str], text: str) -> list[str]:
    return [word for word in words if re.search(rf"\b{re.escape(word)}\b", text, re.IGNORECASE)]


def _RunGit(directory: Path, *args: str) -> str:
    return local["git"]("-C", directory, *args)


def _Commit(directory: Path) -> None:
    _RunGit(directory, "add", "--all")
    _RunGit(directory, "commit", "--quiet", "--message", "Test")
