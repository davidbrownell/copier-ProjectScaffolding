"""Tests that verify the copier template generates the expected output."""

import datetime
import re
import shutil
import subprocess
import sys
import textwrap

from pathlib import Path

import copier
import pytest


# ----------------------------------------------------------------------
_REPO_ROOT = Path(__file__).parent.parent

_REQUIRED_DATA = {
    "author_name": "Jane Doe",
    "author_email": "jane@example.com",
    "github_username": "jdoe",
}

_PROJECT_TYPES_ROOT = _REPO_ROOT / "template" / "__project_types"

# Derived from the template so that new project types are covered automatically. Directories that do not
# follow the naming convention are reported by `TestProjectType.test_DirectoryNames` rather than failing
# collection.
_PROJECT_TYPES = sorted(
    match.group(1) for path in _PROJECT_TYPES_ROOT.iterdir() if (match := re.search(r"'([^']+)'", path.name))
)

# The template is generated from the working tree, which may contain uncommitted changes during development
pytestmark = pytest.mark.filterwarnings("ignore::copier.errors.DirtyLocalWarning")


# ----------------------------------------------------------------------
@pytest.fixture(params=_PROJECT_TYPES)
def project_type(request) -> str:
    return request.param


# ----------------------------------------------------------------------
class TestGeneration:
    @pytest.mark.parametrize(
        "data",
        [
            *(
                pytest.param({"project_type": project_type, "license": "None"}, id=project_type)
                for project_type in _PROJECT_TYPES
            ),
            # License content does not vary by project type
            pytest.param({"project_type": "none", "license": "MIT"}, id="license-MIT"),
            pytest.param(
                {
                    "project_type": "python-uv",
                    "license": "None",
                    "python_package_name": "My_Package",
                    "python_versions": "3.13, 3.12",
                    "sign_artifacts": False,
                    "install_ty": False,
                },
                id="python-uv-options-disabled",
            ),
            pytest.param(
                {
                    "project_type": "python-uv",
                    "license": "None",
                    "coverage_badge_gist_id": "abc123",
                    "coverage_badge_gist_username": "other",
                    "sign_artifacts_public_key": "public_key",
                },
                id="python-uv-coverage-and-signing",
            ),
        ],
    )
    def test_Files(self, tmp_path, snapshot, data):
        output_dir = _Generate(tmp_path / "output", project_name="MyProject", **data)

        assert _ReadFiles(output_dir) == snapshot

    def test_ConfigurationNotCopied(self, tmp_path, project_type):
        # `_subdirectory` must restrict output to the template directory
        output_dir = _Generate(tmp_path / "output", project_name="MyProject", project_type=project_type)

        for name in ["copier.yml", "pyproject.toml", "scripts", "tests", "template", "extensions"]:
            assert not (output_dir / name).exists(), name

    def test_ExistingDirectory(self, tmp_path, project_type):
        output_dir = tmp_path / "output"
        output_dir.mkdir()
        (output_dir / "existing.txt").write_text("content")

        _Generate(output_dir, project_name="MyProject", project_type=project_type)

        assert _ReadFiles(output_dir) == {
            "existing.txt": "content",
            **_ReadFiles(
                _Generate(tmp_path / "expected", project_name="MyProject", project_type=project_type)
            ),
        }


# ----------------------------------------------------------------------
class TestProjectNameValidation:
    @pytest.mark.parametrize(
        "project_name",
        ["a", "A", "MyProject", "my_project", "my-project", "Project123", "a_-1"],
    )
    def test_Valid(self, tmp_path, project_name):
        output_dir = _Generate(tmp_path / "output", project_name=project_name)

        assert any(output_dir.iterdir())

    @pytest.mark.parametrize(
        "project_name",
        [
            "",
            "1project",
            "_project",
            "-project",
            "my project",
            "my.project",
            "my/project",
            'my"project',
            "projé",
            " project",
            "project ",
            "project\n",
            "project\nother",
        ],
    )
    def test_Invalid(self, tmp_path, project_name):
        output_dir = tmp_path / "output"

        with pytest.raises(ValueError, match="Validation error for question 'project_name'"):
            _Generate(output_dir, project_name=project_name)

        assert not output_dir.exists()

    def test_Required(self, tmp_path):
        output_dir = tmp_path / "output"

        with pytest.raises(ValueError, match='Question "project_name" is required'):
            _Generate(output_dir)

        assert not output_dir.exists()


# ----------------------------------------------------------------------
class TestRequiredQuestions:
    @pytest.mark.parametrize("name", list(_REQUIRED_DATA))
    def test_Required(self, tmp_path, name):
        output_dir = tmp_path / "output"

        with pytest.raises(ValueError, match=f'Question "{name}" is required'):
            _Generate(output_dir, omit=name, project_name="MyProject")

        assert not output_dir.exists()

    @pytest.mark.parametrize(
        ("name", "value"),
        [
            ("author_name", "Jane Doe Inc."),
            ("author_email", "jane.doe+tag@mail.example.com"),
            ("github_host", "http://github.example.com:8080"),
            ("github_username", "j-doe-1"),
            ("github_repo_name", "My.Repo_1-x"),
            ("default_branch", "release/v1.x_2-a"),
        ],
    )
    def test_Valid(self, tmp_path, name, value):
        output_dir = _Generate(tmp_path / "output", project_name="MyProject", **{name: value})

        assert f"\n{name}: {value}\n" in (output_dir / ".copier-answers.yml").read_text(encoding="utf-8")

    def test_AuthorNameInMaintainersTable(self, tmp_path):
        output_dir = _Generate(tmp_path / "output", project_name="MyProject", author_name="Acme | Labs")

        content = (output_dir / "MAINTAINERS.md").read_text(encoding="utf-8")

        assert "\n| Acme \\| Labs | `@jdoe` |\n" in content

    @pytest.mark.parametrize(
        ("name", "value"),
        [
            *((name, "") for name in [*_REQUIRED_DATA, "github_host", "github_repo_name", "default_branch"]),
            ("author_name", " \t "),
            ("author_name", "Jane\nDoe"),
            ("author_name", "Jane Doe\r"),
            ("author_email", "jane"),
            ("author_email", "jane@example"),
            ("author_email", "jane doe@example.com"),
            ("author_email", "jane@example.com\n"),
            ("github_host", "github.com"),
            ("github_host", "https://github.com/"),
            ("github_host", "https://github.com/jdoe"),
            # Would be evaluated when initialize.py renders README.md a second time
            ("github_host", "https://{{{7*7}}}"),
            ("github_username", "-jdoe"),
            ("github_username", "jdoe-"),
            ("github_username", "j--doe"),
            ("github_username", "j doe"),
            ("github_repo_name", "my repo"),
            ("github_repo_name", "jdoe/repo"),
            ("default_branch", "-main"),
            ("default_branch", "my branch"),
            ("default_branch", "{{{7*7}}}"),
        ],
    )
    def test_Invalid(self, tmp_path, name, value):
        output_dir = tmp_path / "output"

        with pytest.raises(ValueError, match=f"Validation error for question '{name}'"):
            _Generate(output_dir, project_name="MyProject", **{name: value})

        assert not output_dir.exists()


# ----------------------------------------------------------------------
class TestGitHubUrl:
    @pytest.mark.parametrize(
        ("data", "expected_url"),
        [
            # `github_repo_name` defaults to the slugified project name
            ({"project_name": "my--project"}, "https://github.com/jdoe/my-project"),
            (
                {
                    "project_name": "MyProject",
                    "github_host": "https://github.example.com",
                    "github_repo_name": "OtherRepo",
                },
                "https://github.example.com/jdoe/OtherRepo",
            ),
        ],
    )
    def test_Url(self, tmp_path, data, expected_url):
        output_dir = _Generate(tmp_path / "output", **data)

        content = (output_dir / "SECURITY.md").read_text(encoding="utf-8")

        assert f"    1. Under [this repository's security tab]({expected_url}/security)...\n" in content


# ----------------------------------------------------------------------
class TestLicense:
    @pytest.mark.parametrize(
        "license_name", ["Apache-2.0", "BSD-3-Clause-Clear", "BSL-1.0", "GPL-3.0-or-later", "MIT"]
    )
    def test_License(self, tmp_path, license_name):
        output_dir = _Generate(tmp_path / "output", project_name="MyProject", license=license_name)

        expected = (
            (_REPO_ROOT / "template" / "__licenses" / f"{license_name}_LICENSE.txt.jinja")
            .read_text(encoding="utf-8")
            .replace("{{ '%Y' | strftime }}", str(datetime.datetime.now(tz=datetime.UTC).year))
            .replace("{{ author_name }}", _REQUIRED_DATA["author_name"])
        )

        assert (output_dir / "LICENSE").read_text(encoding="utf-8") == expected

    def test_Default(self, tmp_path):
        output_dir = _Generate(tmp_path / "output", project_name="MyProject")

        assert (output_dir / "LICENSE").read_text(encoding="utf-8").startswith("MIT LICENSE\n")

    def test_Invalid(self, tmp_path):
        output_dir = tmp_path / "output"

        with pytest.raises(ValueError, match="Invalid choice for 'license'"):
            _Generate(output_dir, project_name="MyProject", license="Unknown")

        assert not output_dir.exists()


# ----------------------------------------------------------------------
class TestProjectType:
    def test_Valid(self, tmp_path, project_type):
        output_dir = _Generate(tmp_path / "output", project_name="MyProject", project_type=project_type)

        # Directories used only while generating must be removed by the post-generation tasks
        for name in ["__licenses", "__project_types", "__tools"]:
            assert not (output_dir / name).exists(), name

        assert f"\nproject_type: {project_type}\n" in (output_dir / ".copier-answers.yml").read_text(
            encoding="utf-8"
        )

    def test_Invalid(self, tmp_path):
        output_dir = tmp_path / "output"

        with pytest.raises(ValueError, match="Invalid choice for 'project_type'"):
            _Generate(output_dir, project_name="MyProject", project_type="unknown")

        assert not output_dir.exists()

    def test_DirectoryNames(self):
        # A directory that does not render as `customizations` is not found during generation
        assert sorted(_PROJECT_TYPES_ROOT.iterdir()) == sorted(
            _GetProjectTypeRoot(_REPO_ROOT, project_type) for project_type in _PROJECT_TYPES
        )

    def test_OtherProjectTypesNotRendered(self, tmp_path, project_type):
        template_dir = _CopyTemplate(tmp_path)

        # Every type renders to the same directory, so markers identify which types contributed content
        for marked_project_type in _PROJECT_TYPES:
            (_GetProjectTypeRoot(template_dir, marked_project_type) / f"marker_{marked_project_type}").touch()

        (_GetProjectTypeRoot(template_dir, project_type) / "initialize.py").write_text(
            textwrap.dedent(
                """\
                from pathlib import Path

                Path("rendered_project_types.txt").write_text(
                    " ".join(
                        sorted(path.name for path in Path("__project_types").rglob("*") if path.name.startswith("marker_"))
                    ),
                    encoding="utf-8",
                )
                """
            ),
            encoding="utf-8",
        )

        output_dir = _Generate(
            tmp_path / "output",
            template_dir=template_dir,
            project_name="MyProject",
            project_type=project_type,
        )

        assert (output_dir / "rendered_project_types.txt").read_text(
            encoding="utf-8"
        ) == f"marker_{project_type}"

    def test_MissingProjectTypeRoot(self, tmp_path, capfd, project_type):
        template_dir = _CopyTemplate(tmp_path)
        shutil.rmtree(_GetProjectTypeRoot(template_dir, project_type))

        output_dir = tmp_path / "output"

        assert _GenerateError(capfd, output_dir, template_dir, project_type=project_type) == (
            f"Exception: Project type root '{output_dir / '__project_types' / 'customizations'}' does not exist."
        )


# ----------------------------------------------------------------------
class TestPythonQuestions:
    def test_NotAskedForOtherProjectTypes(self, tmp_path):
        output_dir = _Generate(tmp_path / "output", project_name="MyProject", project_type="none")

        answers = (output_dir / ".copier-answers.yml").read_text(encoding="utf-8")

        for name in [
            "python_package_name",
            "python_versions",
            "coverage_badge_gist_id",
            "sign_artifacts",
            "install_ty",
        ]:
            assert f"\n{name}:" not in answers, name

    @pytest.mark.parametrize(
        ("project_name", "expected"),
        [("MyProject", "myproject"), ("My-Project_Name", "my_project_name")],
    )
    def test_PackageNameDefault(self, tmp_path, project_name, expected):
        output_dir = _Generate(tmp_path / "output", project_name=project_name, project_type="python-uv")

        assert f"\npython_package_name: {expected}\n" in (output_dir / ".copier-answers.yml").read_text(
            encoding="utf-8"
        )

    @pytest.mark.parametrize(
        ("name", "value"),
        [
            ("python_package_name", "My_Package1"),
            ("python_versions", "3.13, 3.14"),
            ("python_versions", "3.10,3.9 ,  3.11"),
            ("python_versions", "3.11, 3.12,"),
        ],
    )
    def test_Valid(self, tmp_path, name, value):
        output_dir = _Generate(
            tmp_path / "output", project_name="MyProject", project_type="python-uv", **{name: value}
        )

        assert f"\n{name}: {value}\n" in (output_dir / ".copier-answers.yml").read_text(encoding="utf-8")

    @pytest.mark.parametrize(
        ("name", "value"),
        [
            ("python_package_name", ""),
            ("python_package_name", "my-package"),
            ("python_package_name", "my package"),
            ("python_package_name", "my.package"),
            ("python_versions", ""),
            ("python_versions", "3"),
            ("python_versions", "3.x"),
            ("python_versions", "3.11.1"),
            ("python_versions", "3.11; 3.12"),
            ("python_versions", ",3.11"),
        ],
    )
    def test_Invalid(self, tmp_path, name, value):
        output_dir = tmp_path / "output"

        with pytest.raises(ValueError, match=f"Validation error for question '{name}'"):
            _Generate(output_dir, project_name="MyProject", project_type="python-uv", **{name: value})

        assert not output_dir.exists()

    def test_VersionsInBugReport(self, tmp_path):
        output_dir = _Generate(
            tmp_path / "output",
            project_name="MyProject",
            project_type="python-uv",
            python_versions="3.9, 3.10",
        )

        assert "\n- Python Version: [e.g. 3.10, 3.9, etc.]\n" in _ReadBugReportEnvironment(output_dir)

    @pytest.mark.parametrize(
        ("data", "expected"),
        [
            ({}, None),
            ({"coverage_badge_gist_id": "abc123"}, "jdoe"),
            ({"coverage_badge_gist_id": "abc123", "coverage_badge_gist_username": "other"}, "other"),
        ],
    )
    def test_CoverageBadgeGistUsername(self, tmp_path, data, expected):
        output_dir = _Generate(
            tmp_path / "output", project_name="MyProject", project_type="python-uv", **data
        )

        answers = (output_dir / ".copier-answers.yml").read_text(encoding="utf-8")

        if expected is None:
            assert "\ncoverage_badge_gist_username:" not in answers
        else:
            assert f"\ncoverage_badge_gist_username: {expected}\n" in answers


# ----------------------------------------------------------------------
class TestPopulateContent:
    def test_ExcludedDirectory(self, tmp_path, project_type):
        _AssertExcluded(tmp_path, ".git", project_type=project_type)

    @pytest.mark.parametrize("generation_dir", ["__project_types/customizations", "__tools"])
    def test_GenerationDirectoryRendered(self, tmp_path, project_type, generation_dir):
        template_dir = _CopyTemplate(tmp_path)
        project_type_root = _GetProjectTypeRoot(template_dir, project_type)

        (_GetFragmentsRoot(template_dir, project_type) / "sample").write_text("content", encoding="utf-8")

        template_generation_dir = (
            project_type_root
            if generation_dir == "__project_types/customizations"
            else template_dir / "template" / generation_dir
        )
        (template_generation_dir / "sample.txt.jinja.jinja").write_text(
            "{% raw %}{{{ sample }}}{% endraw %}", encoding="utf-8"
        )

        # Generation directories are deleted, so the rendered file must be moved out to be observed
        (project_type_root / "cleanup.py").write_text(
            f'import shutil\n\nshutil.copy("{generation_dir}/sample.txt", "sample.txt")\n', encoding="utf-8"
        )

        output_dir = _Generate(
            tmp_path / "output",
            template_dir=template_dir,
            project_name="MyProject",
            project_type=project_type,
        )

        assert (output_dir / "sample.txt").read_text(encoding="utf-8") == "content"

    def test_PythonExcludedDirectory(self, tmp_path):
        _AssertExcluded(tmp_path, ".venv", project_type="python-uv")

    def test_ProjectTypeExcludedDirectories(self, tmp_path, project_type):
        template_dir = _CopyTemplate(tmp_path)
        (_GetProjectTypeRoot(template_dir, project_type) / "excluded_directories").write_text(
            "first\nsecond/nested\n", encoding="utf-8"
        )

        for name in ["first", "second/nested"]:
            _AssertExcluded(tmp_path / name, name, template_dir=template_dir, project_type=project_type)

    def test_MissingFragmentsRoot(self, tmp_path, capfd, project_type):
        template_dir = _CopyTemplate(tmp_path)
        shutil.rmtree(_GetFragmentsRoot(template_dir, project_type))

        output_dir = tmp_path / "output"

        assert _GenerateError(capfd, output_dir, template_dir, project_type=project_type) == (
            f"Exception: Fragments root '{output_dir / '__project_types' / 'customizations' / 'fragments'}' does not exist."
        )

    def test_UndefinedFragment(self, tmp_path, capfd, project_type):
        template_dir = _CopyTemplate(tmp_path)
        (template_dir / "template" / "undefined.txt.jinja.jinja").write_text(
            "{% raw %}{{{ undefined_fragment }}}{% endraw %}\n", encoding="utf-8"
        )

        output_dir = tmp_path / "output"

        assert _GenerateError(capfd, output_dir, template_dir, project_type=project_type) == (
            f"Exception: Error processing template '{output_dir / 'undefined.txt.jinja'}': 'undefined_fragment' is undefined"
        )

    def test_FragmentDirectoryIgnored(self, tmp_path, project_type):
        template_dir = _CopyTemplate(tmp_path / "actual")
        expected_template_dir = _CopyTemplate(tmp_path / "expected")

        nested_filename = _GetFragmentsRoot(template_dir, project_type) / "nested" / "fragment"
        nested_filename.parent.mkdir()
        nested_filename.write_text("content", encoding="utf-8")

        assert _ReadFiles(
            _Generate(
                tmp_path / "actual" / "output",
                template_dir=template_dir,
                project_name="MyProject",
                project_type=project_type,
            )
        ) == _ReadFiles(
            _Generate(
                tmp_path / "expected" / "output",
                template_dir=expected_template_dir,
                project_name="MyProject",
                project_type=project_type,
            )
        )


# ----------------------------------------------------------------------
def test_RunScriptCopy(tmp_path, project_type):
    """End-to-end test that generates the template through scripts/run.py."""

    output_dir = tmp_path / "output"

    result = subprocess.run(
        [
            sys.executable,
            str(_REPO_ROOT / "scripts" / "run.py"),
            "copy",
            str(output_dir),
            "--",
            "--defaults",
            "--vcs-ref",
            "HEAD",
            "--data",
            "project_name=MyProject",
            "--data",
            f"project_type={project_type}",
            *(arg for name, value in _REQUIRED_DATA.items() for arg in ["--data", f"{name}={value}"]),
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert _ReadFiles(output_dir) == _ReadFiles(
        _Generate(tmp_path / "expected", project_name="MyProject", project_type=project_type)
    )


# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
def _Generate(output_dir: Path, *, template_dir: Path = _REPO_ROOT, omit: str | None = None, **data) -> Path:
    data = {**_REQUIRED_DATA, **data}
    data.pop(omit, None)

    copier.run_copy(
        str(template_dir),
        output_dir,
        data=data,
        # Without an explicit ref, copier renders the latest tag rather than the working tree
        vcs_ref="HEAD",
        defaults=True,
        unsafe=True,
        quiet=True,
    )

    return output_dir


def _ReadFiles(output_dir: Path) -> dict[str, str]:
    # These answers vary by machine and by commit, and license copyrights vary by year
    return {
        path.relative_to(output_dir).as_posix(): re.sub(
            r"^(Copyright(?: \([cC]\))?) \d{4} ",
            r"\1 <year> ",
            re.sub(
                r"^(_commit|_src_path): .*$",
                r"\1: <normalized>",
                path.read_text(encoding="utf-8"),
                flags=re.MULTILINE,
            ),
            flags=re.MULTILINE,
        )
        for path in sorted(output_dir.rglob("*"))
        if path.is_file()
    }


def _CopyTemplate(tmp_path: Path) -> Path:
    # Tests that alter the template work on a copy so that the repository is never modified
    template_dir = tmp_path / "template_src"

    for name in ["copier.yml", "extensions", "template"]:
        source = _REPO_ROOT / name

        if source.is_dir():
            shutil.copytree(source, template_dir / name, ignore=shutil.ignore_patterns("__pycache__"))
        else:
            template_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy(source, template_dir / name)

    return template_dir


def _GetProjectTypeRoot(template_dir: Path, project_type: str) -> Path:
    return (
        template_dir
        / "template"
        / "__project_types"
        / f"{{% if project_type == '{project_type}' %}}customizations{{% endif %}}"
    )


def _GetFragmentsRoot(template_dir: Path, project_type: str) -> Path:
    return _GetProjectTypeRoot(template_dir, project_type) / "fragments"


def _GenerateError(capfd, output_dir: Path, template_dir: Path, **data) -> str:
    capfd.readouterr()

    with pytest.raises(copier.errors.TaskError):
        _Generate(output_dir, template_dir=template_dir, project_name="MyProject", **data)

    return capfd.readouterr().err.rstrip().splitlines()[-1]


def _AssertExcluded(tmp_path: Path, name: str, **kwargs) -> None:
    content = "{{{ undefined_fragment }}}"

    template_filename = tmp_path / "output" / name / "sample.txt.jinja"
    template_filename.parent.mkdir(parents=True)
    template_filename.write_text(content, encoding="utf-8")

    _Generate(tmp_path / "output", project_name="MyProject", **kwargs)

    assert template_filename.read_text(encoding="utf-8") == content


def _ReadBugReportEnvironment(output_dir: Path) -> str:
    content = (output_dir / ".github" / "ISSUE_TEMPLATE" / "bug_report.md").read_text(encoding="utf-8")

    return content[content.index("- OS: ") : content.index("## Additional context")]
