"""Tests that verify the copier template generates the expected output."""

import datetime
import itertools
import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
import threading

from collections.abc import Mapping
from pathlib import Path

import copier
import pytest
import yaml

from plumbum import local


# ----------------------------------------------------------------------
_REPO_ROOT = Path(__file__).parent.parent

_REQUIRED_DATA = {
    "author_name": "Jane Doe",
    "author_email": "jane@example.com",
    "github_username": "jdoe",
}

_PROJECT_TYPES_ROOT = _REPO_ROOT / "template" / "__project_types"

_MINISIGN_KEY_FILENAMES = ["minisign_key.pub", "minisign_key.pri"]

_GENERATED_FILENAMES = [*_MINISIGN_KEY_FILENAMES, "uv.lock", "pnpm-lock.yaml"]

_PYPROJECT_ADDITIONS = "additions/pyproject.toml.jinja-p1"

_PACKAGE_INIT_ADDITIONS = "additions/__init__.py.jinja-p1"

_PACKAGE_JSON_ADDITIONS = "additions/package.json.jinja-p1"

_PACKAGE_INIT_FILENAME = "src/myproject/__init__.py"

_PYTHON_DATA = {"project_type": "python-uv", "sign_artifacts": True}

_TYPESCRIPT_DATA = {"project_type": "typescript-viteplus"}

# Derived from the template so that new project types are covered automatically. Directories that do not
# follow the naming convention are reported by `TestProjectType.test_DirectoryNames` rather than failing
# collection.
_PROJECT_TYPES = sorted(
    match.group(1) for path in _PROJECT_TYPES_ROOT.iterdir() if (match := re.search(r"'([^']+)'", path.name))
)

# The template is generated from the working tree, which may contain uncommitted changes during development
pytestmark = pytest.mark.filterwarnings("ignore::copier.errors.DirtyLocalWarning")


# ----------------------------------------------------------------------
@pytest.fixture(autouse=True)
def _DisableUvSync(monkeypatch) -> None:
    # Dependencies are still resolved and locked, but installing them in every generated project exhausts disk
    # space.
    _SetTaskEnv(monkeypatch, "UV_NO_SYNC", "1")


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
                pytest.param(
                    {"project_type": "none", "license": license_name}, id=f"none-license-{license_name}"
                )
                for license_name in ["None", "MIT"]
            ),
            # Every combination of the values that are conditionally rendered for python-uv projects. License
            # content does not vary by project type, so it is covered by the "none" project type only.
            *(
                pytest.param(
                    {
                        "project_type": "python-uv",
                        "license": "None",
                        "install_ty": install_ty,
                        "sign_artifacts": sign_artifacts,
                        **(
                            {"coverage_badge_gist_id": "abc123", "coverage_badge_gist_username": "other"}
                            if coverage
                            else {}
                        ),
                    },
                    id=f"python-uv-ty-{install_ty}-sign-{sign_artifacts}-coverage-{coverage}",
                )
                for install_ty, sign_artifacts, coverage in itertools.product(*([[False, True]] * 3))
            ),
            pytest.param(
                {
                    "project_type": "python-uv",
                    "license": "None",
                    "python_package_name": "My_Package",
                    "python_versions": "3.13, 3.12",
                    "default_branch": "release/v1.x",
                },
                id="python-uv-custom-values",
            ),
            # python-uv projects also render the license in pyproject.toml
            pytest.param({"project_type": "python-uv", "license": "MIT"}, id="python-uv-license-MIT"),
            pytest.param(
                {"project_type": "typescript-viteplus", "license": "None"}, id="typescript-viteplus"
            ),
            pytest.param(
                {
                    "project_type": "typescript-viteplus",
                    "license": "None",
                    "npm_package_name": "@my-org/my.package",
                    "node_versions": "24, 22",
                    "default_branch": "release/v1.x",
                },
                id="typescript-viteplus-custom-values",
            ),
            # typescript-viteplus projects also render the license in package.json
            pytest.param(
                {"project_type": "typescript-viteplus", "license": "MIT"},
                id="typescript-viteplus-license-MIT",
            ),
        ],
    )
    def test_Files(self, tmp_path, snapshot, data):
        output_dir = _Generate(tmp_path / "output", project_name="MyProject", **data)

        assert _ReadFiles(output_dir) == snapshot

    def test_ConfigurationNotCopied(self, tmp_path, project_type):
        # `_subdirectory` must restrict output to the template directory
        output_dir = _Generate(tmp_path / "output", project_name="MyProject", project_type=project_type)

        # python-uv projects create their own `tests` directory
        for name in ["copier.yml", "scripts", "tests/template_test.py", "template", "extensions"]:
            assert not (output_dir / name).exists(), name

        # python-uv projects create their own pyproject.toml
        pyproject_filename = output_dir / "pyproject.toml"

        assert not pyproject_filename.exists() or pyproject_filename.read_text(encoding="utf-8") != (
            _REPO_ROOT / "pyproject.toml"
        ).read_text(encoding="utf-8")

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
            _Generate(output_dir, _REPO_ROOT, name, project_name="MyProject")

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
            (_REPO_ROOT / "template" / "__licenses" / f"{license_name}_LICENSE.txt.jinja-p1")
            .read_text(encoding="utf-8")
            .replace("{{ '%Y' | strftime }}", str(datetime.datetime.now(tz=datetime.UTC).astimezone().year))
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
        for name in ["__licenses", "__post_generation_instructions", "__project_types", "__tools"]:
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

        _WriteHook(
            template_dir,
            project_type,
            "initialize.py",
            """\
            from pathlib import Path

            def Initialize(dm):
                Path("rendered_project_types.txt").write_text(
                    " ".join(
                        sorted(path.name for path in Path("__project_types").rglob("*") if path.name.startswith("marker_"))
                    ),
                    encoding="utf-8",
                )
            """,
        )

        output_dir = _GenerateWithTemplate(tmp_path, template_dir, project_type)

        assert (output_dir / "rendered_project_types.txt").read_text(
            encoding="utf-8"
        ) == f"marker_{project_type}"

    def test_MissingInitialize(self, tmp_path, capfd, project_type):
        template_dir = _CopyTemplate(tmp_path)
        _WriteHook(template_dir, project_type, "initialize.py", "")

        assert _GenerateError(capfd, tmp_path / "output", template_dir, project_type=project_type) == (
            "ERROR: module 'project_type_initialize' has no attribute 'Initialize'"
        )

    def test_InitializeError(self, tmp_path, capfd, project_type):
        template_dir = _CopyTemplate(tmp_path)
        _WriteHook(
            template_dir,
            project_type,
            "initialize.py",
            'def Initialize(dm):\n    dm.WriteError("hook error")\n',
        )

        output = _GenerateErrorOutput(capfd, tmp_path / "output", template_dir, project_type=project_type)

        assert _FindOutputLine(output, "ERROR: ") == "ERROR: hook error"
        # An error reported without raising still stops the steps that follow the hook
        assert "Populating content..." not in output

    def test_InitializeWarning(self, tmp_path, capfd, project_type):
        template_dir = _CopyTemplate(tmp_path)
        _WriteHook(
            template_dir,
            project_type,
            "initialize.py",
            'def Initialize(dm):\n    dm.WriteWarning("hook warning")\n',
        )

        capfd.readouterr()
        output_dir = _GenerateWithTemplate(tmp_path, template_dir, project_type)

        assert _FindOutputLine(capfd.readouterr().out, "WARNING: ") == "WARNING: hook warning"
        # Content is still populated, as generation continues after a warning
        assert (output_dir / "README.md").is_file()

    def test_MissingCleanup(self, tmp_path, capfd, project_type):
        template_dir = _CopyTemplate(tmp_path)
        _WriteHook(template_dir, project_type, "cleanup.py", "")

        assert _GenerateError(capfd, tmp_path / "output", template_dir, project_type=project_type) == (
            "ERROR: module 'project_type_cleanup' has no attribute 'Cleanup'"
        )

    def test_CleanupError(self, tmp_path, capfd, project_type):
        template_dir = _CopyTemplate(tmp_path)
        _WriteHook(
            template_dir, project_type, "cleanup.py", 'def Cleanup(dm):\n    dm.WriteError("hook error")\n'
        )

        output = _GenerateErrorOutput(capfd, tmp_path / "output", template_dir, project_type=project_type)

        assert _FindOutputLine(output, "ERROR: ") == "ERROR: hook error"
        assert "Removing temporary content..." not in output
        assert "ACTION REQUIRED" not in output

    def test_CleanupWarning(self, tmp_path, capfd, project_type):
        template_dir = _CopyTemplate(tmp_path)
        _WriteHook(
            template_dir,
            project_type,
            "cleanup.py",
            'def Cleanup(dm):\n    dm.WriteWarning("hook warning")\n',
        )

        capfd.readouterr()
        output_dir = _GenerateWithTemplate(tmp_path, template_dir, project_type)
        output = capfd.readouterr().out

        # The project type's own Initialize hook may also warn (e.g. uv cannot self-update in CI)
        assert "WARNING: hook warning" in (line.strip() for line in output.splitlines())
        # Cleanup continues after a warning
        assert "Removing temporary content..." in output
        assert not (output_dir / "__project_types").exists()
        assert "ACTION REQUIRED" in output

    def test_MissingProjectTypeRoot(self, tmp_path, capfd, project_type):
        template_dir = _CopyTemplate(tmp_path)
        shutil.rmtree(_GetProjectTypeRoot(template_dir, project_type))

        output_dir = tmp_path / "output"

        assert _GenerateError(capfd, output_dir, template_dir, project_type=project_type) == (
            f"ERROR: Project type root '{output_dir / '__project_types' / 'customizations'}' does not exist."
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
            ("coverage_badge_gist_id", "4c10281ff1ABC26cafcb9a5f9a8a443e"),
            ("coverage_badge_gist_username", "j-doe-1"),
        ],
    )
    def test_Valid(self, tmp_path, name, value):
        output_dir = _Generate(
            tmp_path / "output",
            project_name="MyProject",
            project_type="python-uv",
            # Enables coverage_badge_gist_username, which is only asked when a gist ID is provided
            **{"coverage_badge_gist_id": "abc123", name: value},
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
            ("coverage_badge_gist_id", 'abc"123'),
            ("coverage_badge_gist_id", "abc123\nfoo: bar"),
            ("coverage_badge_gist_id", "xyz"),
            ("coverage_badge_gist_username", "-jdoe"),
            ("coverage_badge_gist_username", 'j"doe'),
            ("coverage_badge_gist_username", "jdoe\n"),
        ],
    )
    def test_Invalid(self, tmp_path, name, value):
        output_dir = tmp_path / "output"

        with pytest.raises(ValueError, match=f"Validation error for question '{name}'"):
            _Generate(
                output_dir,
                project_name="MyProject",
                project_type="python-uv",
                # Enables coverage_badge_gist_username, which is only asked when a gist ID is provided
                **{"coverage_badge_gist_id": "abc123", name: value},
            )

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

    # Valid branch names that YAML would otherwise load as a float or a bool
    @pytest.mark.parametrize("default_branch", ["1.10", "true"])
    def test_WorkflowBranchFilters(self, tmp_path, default_branch):
        output_dir = _Generate(
            tmp_path / "output",
            project_name="MyProject",
            project_type="python-uv",
            default_branch=default_branch,
        )

        for filename in ["CICD.yml", "codeql.yml"]:
            workflow = yaml.safe_load(
                (output_dir / ".github" / "workflows" / filename).read_text(encoding="utf-8")
            )

            # PyYAML implements YAML 1.1, which loads the `on` key as a bool
            triggers = workflow[True]

            assert triggers["push"]["branches"] == [default_branch], filename
            assert triggers["pull_request"]["branches"] == [default_branch], filename


# ----------------------------------------------------------------------
class TestTypeScriptQuestions:
    def test_NotAskedForOtherProjectTypes(self, tmp_path):
        output_dir = _Generate(tmp_path / "output", project_name="MyProject", project_type="none")

        answers = (output_dir / ".copier-answers.yml").read_text(encoding="utf-8")

        for name in ["npm_package_name", "node_versions", "node_versions_list"]:
            assert f"\n{name}:" not in answers, name

    @pytest.mark.parametrize(
        ("project_name", "expected"),
        [("MyProject", "myproject"), ("My--Project_Name", "my-project_name")],
    )
    def test_PackageNameDefault(self, tmp_path, project_name, expected):
        output_dir = _Generate(tmp_path / "output", project_name=project_name, **_TYPESCRIPT_DATA)

        assert f"\nnpm_package_name: {expected}\n" in (output_dir / ".copier-answers.yml").read_text(
            encoding="utf-8"
        )

    @pytest.mark.parametrize(
        ("name", "value"),
        [
            ("npm_package_name", "my.package_1-x"),
            ("npm_package_name", "@my-org/my-package"),
            ("npm_package_name", "a" * 214),
            ("node_versions", "26"),
            ("node_versions", "26,22 ,  24"),
            ("node_versions", "24, 26,"),
        ],
    )
    def test_Valid(self, tmp_path, name, value):
        output_dir = _Generate(
            tmp_path / "output", project_name="MyProject", **_TYPESCRIPT_DATA, **{name: value}
        )

        # Parsed because YAML quotes some of these values (such as scoped package names)
        assert yaml.safe_load((output_dir / ".copier-answers.yml").read_text(encoding="utf-8"))[name] == value

    @pytest.mark.parametrize(
        ("name", "value"),
        [
            ("npm_package_name", ""),
            ("npm_package_name", "My-Package"),
            ("npm_package_name", "my package"),
            ("npm_package_name", "-package"),
            ("npm_package_name", "@my-org"),
            ("npm_package_name", "@my-org/"),
            ("npm_package_name", "my-package\n"),
            ("npm_package_name", "a" * 215),
            ("node_versions", ""),
            ("node_versions", "v24"),
            ("node_versions", "24.1"),
            ("node_versions", "24; 26"),
            ("node_versions", ",24"),
            # Vite+ requires Node.js 22 or later
            ("node_versions", "20, 24"),
        ],
    )
    def test_Invalid(self, tmp_path, name, value):
        output_dir = tmp_path / "output"

        with pytest.raises(ValueError, match=f"Validation error for question '{name}'"):
            _Generate(output_dir, project_name="MyProject", **_TYPESCRIPT_DATA, **{name: value})

        assert not output_dir.exists()


# ----------------------------------------------------------------------
class TestPyproject:
    def test_ExistingContentPreserved(self, tmp_path, snapshot):
        content = _GenerateWithPyproject(
            tmp_path,
            """\
            [project]
            name = "myproject"
            # Describes name
            version = "1.2.3"  # Preserved
            requires-python = ">=3.11"

            [tool.custom]
            # Preserved
            value = 1
            """,
        )

        assert content == snapshot

    def test_OutOfOrderTablesMerged(self, tmp_path, snapshot):
        # tomlkit exposes tables split around another table as copies, so additions to them were once lost
        content = _GenerateWithPyproject(
            tmp_path,
            """\
            [tool.custom]
            value = 1

            [project]
            name = "myproject"
            version = "1.2.3"

            [[tool.entries]]
            name = "entry"

            [tool.ruff]
            line-length = 100
            """,
        )

        assert content == snapshot

    def test_TrailingCommentPreserved(self, tmp_path, snapshot):
        template_dir = _CopyTemplate(tmp_path)
        _ReplaceAdditions(
            template_dir, "max-complexity = 15", "max-complexity = 15\n# Describes max-complexity"
        )

        assert _ReadPyproject(_GeneratePython(tmp_path / "output", template_dir=template_dir)) == snapshot

    def test_LeadingCommentError(self, tmp_path, capfd):
        template_dir = _CopyTemplate(tmp_path)
        _ReplaceAdditions(template_dir, "[tool.ruff]\n", "[tool.ruff]\n# Leading\n")

        assert _GenerateError(capfd, tmp_path / "output", template_dir, **_PYTHON_DATA) == (
            "ERROR: The comment '# Leading' must follow the item that it describes."
        )

    def test_UpdatePreservesEdits(self, tmp_path, snapshot):
        # Both the edit (line-length) and the template change (max-complexity) are present
        assert (
            _Update(
                tmp_path,
                "pyproject.toml",
                _PYPROJECT_ADDITIONS,
                ("line-length = 110", "line-length = 120"),
                ("max-complexity = 15", "max-complexity = 20"),
            )
            == snapshot
        )

    def test_UpdateConflict(self, tmp_path, snapshot):
        assert (
            _Update(
                tmp_path,
                "pyproject.toml",
                _PYPROJECT_ADDITIONS,
                ("line-length = 110", "line-length = 120"),
                ("line-length = 110", "line-length = 130"),
            )
            == snapshot
        )


# ----------------------------------------------------------------------
class TestPackageInit:
    def test_ExistingContentPreserved(self, tmp_path, snapshot):
        content = _GenerateWithPackageInit(
            tmp_path,
            """\
            \"\"\"Preserved docstring.\"\"\"

            import os
            # Replaced
            from importlib.metadata import version


            # Replaced
            __version__ = "existing"

            # Preserved
            def hello() -> str:
                return os.sep
            # Trailing
            """,
        )

        assert content == snapshot

    def test_Created(self, tmp_path):
        assert _GenerateWithPackageInit(tmp_path, None) == textwrap.dedent(
            """\
            # noqa: CPY001, D104

            from importlib.metadata import version


            __version__ = version("myproject")
            """
        )

    def test_CommentsWithoutStatementsRemainAtTop(self, tmp_path):
        assert _GenerateWithPackageInit(tmp_path, "# License header\n") == textwrap.dedent(
            """\
            # noqa: CPY001, D104

            # License header

            from importlib.metadata import version


            __version__ = version("myproject")
            """
        )

    @pytest.mark.parametrize(
        ("header", "expected_header"),
        [
            pytest.param(
                '"""Docstring."""\n',
                '"""Docstring."""\n\nfrom importlib.metadata import version\n',
                id="docstring",
            ),
            pytest.param(
                "import os\n",
                "import os\nfrom importlib.metadata import version\n",
                id="import",
            ),
        ],
    )
    def test_ImportsAfterHeader(self, tmp_path, header, expected_header):
        assert _GenerateWithPackageInit(tmp_path, f"{header}def hello():\n    pass\n") == (
            f"# noqa: CPY001, D104\n\n{expected_header}\n\ndef hello():\n    pass\n\n\n"
            '__version__ = version("myproject")\n'
        )

    @pytest.mark.parametrize(
        ("content", "expected"),
        [
            pytest.param(
                "import os; import sys\n",
                "# noqa: CPY001, D104\n\nimport os; import sys\nfrom importlib.metadata import version\n",
                id="statements_on_one_line",
            ),
            pytest.param(
                '# noqa: CPY001, D104\n"""Docstring."""\n',
                '# noqa: CPY001, D104\n"""Docstring."""\n\nfrom importlib.metadata import version\n',
                id="file_level_comment_attached",
            ),
            pytest.param(
                "\ufeffimport os\n",
                "# noqa: CPY001, D104\n\nimport os\nfrom importlib.metadata import version\n",
                id="bom",
            ),
        ],
    )
    def test_Boundary(self, tmp_path, content, expected):
        assert (
            _GenerateWithPackageInit(tmp_path, content)
            == f'{expected}\n\n__version__ = version("myproject")\n'
        )

    @pytest.mark.parametrize(
        ("old", "new", "comment"),
        [
            pytest.param(
                'version("{{ python_package_name }}")',
                'version("{{ python_package_name }}")\n\n# Trailing\n',
                "# Trailing",
                id="trailing",
            ),
            pytest.param("__version__ =", "# Separated\n\n__version__ =", "# Separated", id="separated"),
        ],
    )
    def test_UnattachedCommentError(self, tmp_path, capfd, old, new, comment):
        template_dir = _CopyTemplate(tmp_path)
        _ReplaceAdditions(template_dir, old, new, _PACKAGE_INIT_ADDITIONS)

        assert _GenerateError(capfd, tmp_path / "output", template_dir, **_PYTHON_DATA) == (
            f"ERROR: The comment '{comment}' must immediately precede the statement that it describes."
        )

    def test_UpdatePreservesEdits(self, tmp_path, snapshot):
        # Both the edit (hello) and the template change (__version__) are present
        assert (
            _Update(
                tmp_path,
                _PACKAGE_INIT_FILENAME,
                _PACKAGE_INIT_ADDITIONS,
                ("Hello from", "Greetings from"),
                ('version("{{ python_package_name }}")', 'version("{{ python_package_name }}-updated")'),
            )
            == snapshot
        )

    def test_UpdateConflict(self, tmp_path, snapshot):
        assert (
            _Update(
                tmp_path,
                _PACKAGE_INIT_FILENAME,
                _PACKAGE_INIT_ADDITIONS,
                ('__version__ = version("myproject")', '__version__ = "1.0.0"'),
                ('version("{{ python_package_name }}")', 'version("{{ python_package_name }}-updated")'),
            )
            == snapshot
        )


# ----------------------------------------------------------------------
class TestMinisignKey:
    def test_Generated(self, tmp_path):
        output_dir = _GeneratePython(tmp_path / "output")

        assert (
            (output_dir / "minisign_key.pub")
            .read_text(encoding="utf-8")
            .startswith("untrusted comment: minisign public key ")
        )
        assert (
            (output_dir / "minisign_key.pri")
            .read_text(encoding="utf-8")
            .startswith("untrusted comment: minisign secret key\n")
        )

    @pytest.mark.parametrize("filename", _MINISIGN_KEY_FILENAMES)
    def test_ExistingKeyPreserved(self, tmp_path, filename):
        output_dir = tmp_path / "output"
        output_dir.mkdir()
        (output_dir / filename).write_text("existing", encoding="utf-8")

        _GeneratePython(output_dir)

        assert {
            name: (output_dir / name).read_text(encoding="utf-8")
            for name in _MINISIGN_KEY_FILENAMES
            if (output_dir / name).exists()
        } == {filename: "existing"}

    def test_Update(self, tmp_path):
        # Update resolves the commit recorded in the answers, so the template must be committed
        template_dir = _CopyTemplate(tmp_path)
        _GitCommit(template_dir)

        output_dir = _GeneratePython(tmp_path / "output", template_dir=template_dir)

        # As directed by the post generation instructions, the private key is moved out of the repository
        (output_dir / "minisign_key.pri").unlink()
        public_key = (output_dir / "minisign_key.pub").read_text(encoding="utf-8")

        _GitCommit(output_dir)

        copier.run_update(output_dir, vcs_ref="HEAD", defaults=True, overwrite=True, unsafe=True, quiet=True)

        assert (output_dir / "minisign_key.pub").read_text(encoding="utf-8") == public_key
        assert not (output_dir / "minisign_key.pri").exists()
        assert _Git(output_dir, "status", "--porcelain") == ""


# ----------------------------------------------------------------------
class TestUvErrors:
    def test_VerifyError(self, tmp_path, capfd, monkeypatch):
        # An invalid setting causes every uv command to fail, starting with the version check
        _SetTaskEnv(monkeypatch, "UV_CONCURRENT_DOWNLOADS", "invalid")

        output = _GenerateErrorOutput(capfd, tmp_path / "output", _REPO_ROOT, **_PYTHON_DATA)

        assert _FindOutputLine(output, "ERROR: ") == (
            "ERROR: error: Failed to parse environment variable `UV_CONCURRENT_DOWNLOADS` with invalid value "
            "`invalid`: invalid digit found in string"
        )
        assert "Initializing uv project..." not in output

    def test_InitError(self, tmp_path, capfd):
        output_dir = tmp_path / "output"

        # uv init cannot replace a directory with the file it writes
        (output_dir / ".python-version").mkdir(parents=True)

        output = _GenerateErrorOutput(capfd, output_dir, _REPO_ROOT, **_PYTHON_DATA)

        assert _FindOutputLine(output, "ERROR: ") == (
            f"ERROR: error: Cannot atomically replace `{output_dir / '.python-version'}`: not a regular file"
        )
        # uv init writes the package before failing, so the delimiters would be added if processing continued
        assert "# BEGIN: Generated by `uv init`" not in (output_dir / _PACKAGE_INIT_FILENAME).read_text(
            encoding="utf-8"
        )
        assert "Adding dev dependencies..." not in output

    def test_CommandError(self, tmp_path, capfd):
        output_dir = tmp_path / "output"
        output_dir.mkdir()
        (output_dir / "pyproject.toml").write_text(
            textwrap.dedent(
                """\
                [project]
                name = "myproject"
                version = "0.0.0"
                requires-python = ">=3.11"
                dependencies = ["missing @ file:///nonexistent"]
                """
            ),
            encoding="utf-8",
        )

        output = _GenerateErrorOutput(capfd, output_dir, _REPO_ROOT, **_PYTHON_DATA)

        # uv add writes its own progress before the error, so the line is not the one prefixed by ERROR
        assert "error: Failed to add dependencies" in [line.strip() for line in output.splitlines()]
        assert "Augmenting pyproject.toml..." not in output


# ----------------------------------------------------------------------
class TestPackageJson:
    def test_ExistingContentPreserved(self, tmp_path, snapshot):
        # An existing package.json prevents `vp create` from running, so only the additions change it
        output_dir = tmp_path / "output"
        output_dir.mkdir()
        (output_dir / "package.json").write_text(
            json.dumps(
                {
                    "name": "other",
                    "description": "Preserved",
                    "license": "MIT",
                    "repository": {"type": "git", "directory": "preserved"},
                    "scripts": {"custom": "preserved", "prepare": "replaced"},
                }
            ),
            encoding="utf-8",
        )

        _Generate(output_dir, project_name="MyProject", license="None", **_TYPESCRIPT_DATA)

        assert _Normalize((output_dir / "package.json").read_text(encoding="utf-8")) == snapshot

    def test_UpdatePreservesEdits(self, tmp_path, snapshot):
        # Both the edit (description) and the template change (engines) are present
        assert (
            _Update(
                tmp_path,
                "package.json",
                _PACKAGE_JSON_ADDITIONS,
                ('"description": "A starter for creating a TypeScript package."', '"description": "Edited"'),
                ('"node": ">=', '"node": ">=0.'),
                _TYPESCRIPT_DATA,
            )
            == snapshot
        )


# ----------------------------------------------------------------------
class TestVpErrors:
    def test_VerifyError(self, tmp_path, capfd, monkeypatch):
        # The version check is the first command that requires the registry
        _SetTaskEnv(monkeypatch, "HTTPS_PROXY", "http://127.0.0.1:9")

        output = _GenerateErrorOutput(capfd, tmp_path / "output", _REPO_ROOT, **_TYPESCRIPT_DATA)

        assert (
            "error: Setup error: Failed to fetch package metadata from https://registry.npmjs.org/vite-plus/latest: "
            in output
        )
        assert "Creating Vite+ project..." not in output

    def test_CreateError(self, tmp_path, capfd):
        output_dir = tmp_path / "output"

        # vp create cannot replace a directory with the file it writes
        (output_dir / "pnpm-workspace.yaml").mkdir(parents=True)

        output = _GenerateErrorOutput(capfd, output_dir, _REPO_ROOT, **_TYPESCRIPT_DATA)

        assert "Failed to generate code: " in output
        assert "Adding dev dependencies..." not in output

    def test_CommandError(self, tmp_path, capfd):
        output_dir = tmp_path / "output"
        output_dir.mkdir()
        (output_dir / "package.json").write_text(
            json.dumps({"name": "myproject", "dependencies": {"missing": "file:/nonexistent"}}),
            encoding="utf-8",
        )

        output = _GenerateErrorOutput(capfd, output_dir, _REPO_ROOT, **_TYPESCRIPT_DATA)

        assert 'Could not install from "/nonexistent" as it does not exist.' in output
        assert "Augmenting package.json..." not in output


# ----------------------------------------------------------------------
class TestGitRepository:
    def test_Initialized(self, tmp_path, project_type):
        output_dir = _Generate(
            tmp_path / "output", project_name="MyProject", project_type=project_type, default_branch="develop"
        )

        assert _Git(output_dir, "symbolic-ref", "--short", "HEAD") == "develop\n"

    def test_InitializedWithinRepository(self, tmp_path):
        _Git(tmp_path, "init")

        output_dir = _Generate(tmp_path / "output", project_name="MyProject")

        assert Path(_Git(output_dir, "rev-parse", "--show-toplevel").strip()) == output_dir

    def test_ExistingRepository(self, tmp_path, capfd):
        output_dir = tmp_path / "output"
        output_dir.mkdir()
        _Git(output_dir, "init")

        capfd.readouterr()
        _Generate(output_dir, project_name="MyProject")

        output = capfd.readouterr().out

        assert _FindOutputLine(output, "INFO: ") == "INFO: The git repository already exists."
        assert "Initializing git repository..." not in output

    def test_GitFile(self, tmp_path, capfd):
        git_dir = tmp_path / "other"
        git_dir.mkdir()
        _Git(git_dir, "init")

        output_dir = tmp_path / "output"
        output_dir.mkdir()
        (output_dir / ".git").write_text(f"gitdir: {git_dir / '.git'}\n", encoding="utf-8")

        capfd.readouterr()
        _Generate(output_dir, project_name="MyProject")

        output = capfd.readouterr().out

        assert _FindOutputLine(output, "INFO: ") == "INFO: The git repository already exists."
        assert "Initializing git repository..." not in output

    def test_Error(self, tmp_path, capfd):
        # Accepted by the `default_branch` validator but rejected by git
        output = _GenerateErrorOutput(
            capfd, tmp_path / "output", _REPO_ROOT, default_branch="invalid..branch"
        )

        assert (
            _FindOutputLine(output, "ERROR: ")
            == "ERROR: fatal: invalid initial branch name: 'invalid..branch'"
        )
        assert "Populating content..." not in output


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
        (template_generation_dir / "sample.txt.jinja-p2.jinja-p1").write_text(
            "{% raw %}{{{ frag_sample }}}{% endraw %}", encoding="utf-8"
        )

        # Generation directories are deleted, so the rendered file must be moved out to be observed
        _WriteHook(
            template_dir,
            project_type,
            "cleanup.py",
            f'import shutil\n\ndef Cleanup(dm):\n    shutil.copy("{generation_dir}/sample.txt", "sample.txt")\n',
        )

        output_dir = _GenerateWithTemplate(tmp_path, template_dir, project_type)

        assert (output_dir / "sample.txt").read_text(encoding="utf-8") == "content"

    def test_PythonExcludedDirectory(self, tmp_path):
        _AssertExcluded(tmp_path, ".venv", project_type="python-uv")

    def test_TypeScriptExcludedDirectory(self, tmp_path):
        _AssertExcluded(tmp_path, "node_modules", project_type="typescript-viteplus")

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
            f"ERROR: Fragments root '{output_dir / '__project_types' / 'customizations' / 'fragments'}' does not exist."
        )

    def test_UndefinedFragment(self, tmp_path, capfd, project_type):
        template_dir = _CopyTemplate(tmp_path)
        (template_dir / "template" / "undefined.txt.jinja-p2.jinja-p1").write_text(
            "{% raw %}{{{ undefined_fragment }}}{% endraw %}\n", encoding="utf-8"
        )

        output_dir = tmp_path / "output"

        assert _GenerateError(capfd, output_dir, template_dir, project_type=project_type) == (
            f"ERROR: Error processing template '{output_dir / 'undefined.txt.jinja-p2'}': 'undefined_fragment' is undefined"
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
class TestTemplateFiles:
    def test_Copied(self, tmp_path, project_type):
        output_dir = _GenerateWithTemplateFiles(
            tmp_path,
            project_type,
            {"foo.py": "foo\n", "dir1/dir2/bar.py.jinja-p1": "{{ project_name }}\n"},
        )

        assert (output_dir / "foo.py").read_text(encoding="utf-8") == "foo\n"
        assert (output_dir / "dir1" / "dir2" / "bar.py").read_text(encoding="utf-8") == "MyProject\n"

    def test_JinjaFileCopied(self, tmp_path, project_type):
        # Content that either rendering pass would change or reject
        content = "{{ project_name }} {{{ undefined_fragment }}}\n"

        output_dir = _GenerateWithTemplateFiles(tmp_path, project_type, {"sample.txt.jinja": content})

        assert (output_dir / "sample.txt.jinja").read_text(encoding="utf-8") == content

    # `post_generation_steps` is also passed to the fragment pass, so it would collide without the prefix
    @pytest.mark.parametrize("fragment_name", ["sample", "post_generation_steps"])
    def test_FragmentsApplied(self, tmp_path, project_type, fragment_name):
        template_dir = _CopyTemplate(tmp_path)
        (_GetFragmentsRoot(template_dir, project_type) / fragment_name).write_text(
            "content", encoding="utf-8"
        )

        output_dir = _GenerateWithTemplateFiles(
            tmp_path,
            project_type,
            {
                "dir1/sample.txt.jinja-p2.jinja-p1": f"{{% raw %}}{{{{{{ frag_{fragment_name} }}}}}}{{% endraw %}}"
            },
            template_dir=template_dir,
        )

        assert (output_dir / "dir1" / "sample.txt").read_text(encoding="utf-8") == "content"

    def test_ExistingFileOverwritten(self, tmp_path, project_type):
        output_dir = _GenerateWithTemplateFiles(tmp_path, project_type, {"CODE_OF_CONDUCT.md": "replaced\n"})

        assert (output_dir / "CODE_OF_CONDUCT.md").read_text(encoding="utf-8") == "replaced\n"

    def test_AvailableToHook(self, tmp_path, project_type):
        template_dir = _CopyTemplate(tmp_path)

        _WriteHook(
            template_dir,
            project_type,
            "initialize.py",
            'import shutil\n\ndef Initialize(dm):\n    shutil.copy("foo.txt", "hook_output.txt")\n',
        )

        output_dir = _GenerateWithTemplateFiles(
            tmp_path, project_type, {"foo.txt": "foo\n"}, template_dir=template_dir
        )

        assert (output_dir / "hook_output.txt").read_text(encoding="utf-8") == "foo\n"


# ----------------------------------------------------------------------
# The page's script (check marks and copy buttons) runs only in a browser, which these tests do not drive;
# the script's content is verified by the `test_Files` snapshots.
class TestPostGenerationInstructions:
    def test_ProjectTypeStepsOrdered(self, tmp_path, project_type):
        template_dir = _CopyTemplate(tmp_path)

        # "450" sorts after "0600" as text, so this also verifies that numbers are compared numerically
        for filename in ["0050_first.yaml", "450_middle.yaml", "9999_last.yaml"]:
            _WriteStep(template_dir, project_type, filename)

        # Project types may define their own steps, so the expected order is relative to the unmodified steps
        step_ids = _ReadStepIds(
            _Generate(tmp_path / "expected", project_name="MyProject", project_type=project_type)
        )
        middle_index = step_ids.index("commit_files")

        assert _ReadStepIds(_GenerateWithTemplate(tmp_path, template_dir, project_type)) == [
            "first",
            *step_ids[:middle_index],
            "middle",
            *step_ids[middle_index:],
            "last",
        ]

    def test_MissingProjectTypeSteps(self, tmp_path, project_type):
        template_dir = _CopyTemplate(tmp_path)
        shutil.rmtree(_GetStepsRoot(template_dir, project_type))

        assert _ReadStepIds(_GenerateWithTemplate(tmp_path, template_dir, project_type)) == [
            "resolve_readme_todos",
            "add_agents_md",
            "commit_files",
            "delete_instructions",
        ]

    def test_StepDirectoryIgnored(self, tmp_path, project_type):
        template_dir = _CopyTemplate(tmp_path)
        _WriteStep(template_dir, project_type, "0050_nested.yaml/0050_first.yaml")

        assert _ReadStepIds(_GenerateWithTemplate(tmp_path, template_dir, project_type)) == _ReadStepIds(
            _Generate(tmp_path / "expected", project_name="MyProject", project_type=project_type)
        )

    def test_StepContent(self, tmp_path, project_type):
        template_dir = _CopyTemplate(tmp_path)
        _WriteStep(
            template_dir,
            project_type,
            "0050_sample.yaml.jinja-p1",
            "title: Sample <code>{{ project_name }}</code>\ncontent: |\n  <p>First</p>\n  <p>Second</p>\n",
        )

        content = (
            _GenerateWithTemplate(tmp_path, template_dir, project_type) / "post_generation_instructions.html"
        ).read_text(encoding="utf-8")

        assert (
            textwrap.dedent(
                """\
                    <li id="sample">
                      <details open>
                        <summary><h2>Sample <code>MyProject</code></h2></summary>
                <p>First</p>
                <p>Second</p>
                      </details>
                    </li>
                """
            )
            in content
        )

    @pytest.mark.parametrize(
        ("filename", "expected"),
        [
            ("first.yaml", "must be named '<number>_<name>.yaml'."),
            ("0050_first.yml", "must be named '<number>_<name>.yaml'."),
            ("0350_resolve_readme_todos.yaml", "has a name that is not unique."),
        ],
    )
    def test_InvalidFilename(self, tmp_path, capfd, project_type, filename, expected):
        template_dir = _CopyTemplate(tmp_path)
        _WriteStep(template_dir, project_type, filename)

        output_dir = tmp_path / "output"
        step_filename = _GetGeneratedStepFilename(output_dir, filename)

        assert _GenerateError(capfd, output_dir, template_dir, project_type=project_type) == (
            f"ERROR: Post generation step '{step_filename}' {expected}"
        )

    def test_MissingTitle(self, tmp_path, capfd, project_type):
        template_dir = _CopyTemplate(tmp_path)
        _WriteStep(template_dir, project_type, "0050_sample.yaml", "content: Content\n")

        output_dir = tmp_path / "output"
        step_filename = _GetGeneratedStepFilename(output_dir, "0050_sample.yaml")

        assert _GenerateError(capfd, output_dir, template_dir, project_type=project_type) == (
            f"ERROR: Error processing post generation step '{step_filename}': 'title'"
        )

    def test_ActionRequiredMessage(self, tmp_path, capfd):
        output_dir = _Generate(tmp_path / "output", project_name="MyProject")

        assert (
            _FormatActionRequiredMessage(_GetInstructionsUri(output_dir))
            # Windows translates newlines written to stdout
            in capfd.readouterr().out.replace("\r\n", "\n")
        )

    def test_ActionRequiredMessageInTerminal(self, tmp_path):
        pty = pytest.importorskip("pty")

        output_dir = tmp_path / "output"
        instructions_uri = _GetInstructionsUri(output_dir)

        master_fd, terminal_fd = pty.openpty()
        stdout_fd = os.dup(1)
        output = bytearray()

        # Read while generating so that generation cannot block on a full terminal buffer
        reader = threading.Thread(target=_ReadTerminal, args=(master_fd, output))
        reader.start()

        try:
            # Copier's tasks inherit file descriptor 1
            os.dup2(terminal_fd, 1)
            _Generate(output_dir, project_name="MyProject")
        finally:
            os.dup2(stdout_fd, 1)
            os.close(stdout_fd)
            os.close(terminal_fd)

        reader.join()
        os.close(master_fd)

        assert (
            _FormatActionRequiredMessage(
                f"\033]8;;{instructions_uri}\033\\{instructions_uri}\033]8;;\033\\",
                highlight="\033[1;33m",
                reset="\033[0m",
            )
            # The terminal translates newlines
            in output.decode("utf-8").replace("\r\n", "\n")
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
# `template_dir` and `omit` are positional-only so that unpacked answer dicts cannot bind to them
def _Generate(output_dir: Path, template_dir: Path = _REPO_ROOT, omit: str | None = None, /, **data) -> Path:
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


def _GeneratePython(output_dir: Path, template_dir: Path = _REPO_ROOT) -> Path:
    return _Generate(output_dir, template_dir, project_name="MyProject", **_PYTHON_DATA)


def _Git(repo_dir: Path, *args: str) -> str:
    return subprocess.run(
        # Template paths exceed MAX_PATH when copied beneath the Windows temp directory
        [
            "git",
            "-c",
            "core.longpaths=true",
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.com",
            *args,
        ],
        cwd=repo_dir,
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def _GitCommit(repo_dir: Path) -> None:
    _Git(repo_dir, "init")
    _Git(repo_dir, "add", ".")
    _Git(repo_dir, "commit", "-m", "Initial commit")


def _ReadFiles(output_dir: Path) -> dict[str, str]:
    # Keys are random, the lock file varies with dependency releases, and the remaining normalized values vary
    # by machine, commit, year, and uv version.
    return {
        path.relative_to(output_dir).as_posix(): "<generated>"
        if path.name in _GENERATED_FILENAMES
        else _Normalize(path.read_text(encoding="utf-8"))
        for path in sorted(output_dir.rglob("*"))
        # Installed dependencies are generated by the package manager rather than the template
        if path.is_file() and not {".git", "node_modules"}.intersection(path.relative_to(output_dir).parts)
    }


def _Normalize(content: str) -> str:
    for pattern, replacement in [
        (r"^(_commit|_src_path): .*$", r"\1: <normalized>"),
        (r"^(Copyright(?: \([cC]\))?) \d{4} ", r"\1 <year> "),
        (r'^(requires = \["uv_build)[^"]+', r"\1<version>"),
        (r'^(\s+"[\w.-]+>=)[^"]+', r"\1<version>"),
        (r'^(\s+"(?:[@\w./-]+": "\^|version": "))\d[^"]*', r"\1<version>"),
        (r"^(\s+vite(?:-plus)?: (?:npm:@?[^@\s]+@)?)\S+", r"\1<version>"),
    ]:
        content = re.sub(pattern, replacement, content, flags=re.MULTILINE)

    return content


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


def _ReadPyproject(output_dir: Path) -> str:
    return _Normalize((output_dir / "pyproject.toml").read_text(encoding="utf-8"))


def _GenerateWithPyproject(tmp_path: Path, content: str) -> str:
    output_dir = tmp_path / "output"
    output_dir.mkdir()
    (output_dir / "pyproject.toml").write_text(textwrap.dedent(content), encoding="utf-8")

    return _ReadPyproject(_GeneratePython(output_dir))


def _GenerateWithPackageInit(tmp_path: Path, content: str | None) -> str:
    # An existing pyproject.toml prevents uv init from creating the package
    output_dir = tmp_path / "output"
    init_filename = output_dir / _PACKAGE_INIT_FILENAME

    init_filename.parent.mkdir(parents=True)

    if content is not None:
        init_filename.write_text(textwrap.dedent(content), encoding="utf-8")

    (output_dir / "pyproject.toml").write_text(
        '[project]\nname = "myproject"\nversion = "0.0.0"\nrequires-python = ">=3.11"\n', encoding="utf-8"
    )

    _GeneratePython(output_dir)

    return init_filename.read_text(encoding="utf-8")


def _ReplaceAdditions(
    template_dir: Path,
    old: str,
    new: str,
    additions_name: str = _PYPROJECT_ADDITIONS,
    project_type: str = "python-uv",
) -> None:
    additions_filename = _GetProjectTypeRoot(template_dir, project_type) / additions_name
    content = additions_filename.read_text(encoding="utf-8")

    assert old in content
    additions_filename.write_text(content.replace(old, new), encoding="utf-8")


def _Update(
    tmp_path: Path,
    filename: str,
    additions_name: str,
    project_edit: tuple[str, str],
    template_edit: tuple[str, str],
    data: Mapping[str, str | bool] = _PYTHON_DATA,
) -> str:
    # Update resolves the commit recorded in the answers, so the template must be committed
    template_dir = _CopyTemplate(tmp_path)
    _GitCommit(template_dir)

    output_dir = _Generate(tmp_path / "output", template_dir, project_name="MyProject", **data)

    project_filename = output_dir / filename
    project_filename.write_text(
        project_filename.read_text(encoding="utf-8").replace(*project_edit),
        encoding="utf-8",
    )
    _GitCommit(output_dir)

    _ReplaceAdditions(template_dir, *template_edit, additions_name, str(data["project_type"]))
    _GitCommit(template_dir)

    copier.run_update(output_dir, vcs_ref="HEAD", defaults=True, overwrite=True, unsafe=True, quiet=True)

    return _Normalize(project_filename.read_text(encoding="utf-8"))


def _GetFragmentsRoot(template_dir: Path, project_type: str) -> Path:
    return _GetProjectTypeRoot(template_dir, project_type) / "fragments"


def _GenerateError(capfd, output_dir: Path, template_dir: Path, **data) -> str:
    return _FindOutputLine(_GenerateErrorOutput(capfd, output_dir, template_dir, **data), "ERROR: ")


def _GenerateErrorOutput(capfd, output_dir: Path, template_dir: Path, **data) -> str:
    capfd.readouterr()

    with pytest.raises(copier.errors.TaskError):
        _Generate(output_dir, template_dir, project_name="MyProject", **data)

    return capfd.readouterr().out


def _FindOutputLine(output: str, prefix: str) -> str:
    # The tools script reports errors and warnings through DoneManager on stdout rather than as a traceback
    return next(line.strip() for line in output.splitlines() if line.strip().startswith(prefix))


def _WriteHook(template_dir: Path, project_type: str, filename: str, content: str) -> None:
    project_type_root = _GetProjectTypeRoot(template_dir, project_type)

    # Replaces the project type's own hook, which would otherwise render to the same file
    (project_type_root / f"{filename}.jinja-p1").unlink(missing_ok=True)

    # A project type's cleanup may rely on content that its initialize hook creates (such as the Vite+ project
    # that typescript-viteplus formats)
    if filename == "initialize.py":
        (project_type_root / "cleanup.py").unlink(missing_ok=True)
    (project_type_root / filename).write_text(textwrap.dedent(content), encoding="utf-8")


def _SetTaskEnv(monkeypatch, name: str, value: str) -> None:
    # Copier runs tasks with plumbum's environment, which does not observe later changes to os.environ
    for env in [os.environ, local.env]:
        monkeypatch.setitem(env, name, value)


def _AssertExcluded(tmp_path: Path, name: str, template_dir: Path = _REPO_ROOT, **kwargs) -> None:
    content = "{{{ undefined_fragment }}}"

    template_filename = tmp_path / "output" / name / "sample.txt.jinja-p2"
    template_filename.parent.mkdir(parents=True)
    template_filename.write_text(content, encoding="utf-8")

    _Generate(tmp_path / "output", template_dir, project_name="MyProject", **kwargs)

    assert template_filename.read_text(encoding="utf-8") == content


def _GetStepsRoot(template_dir: Path, project_type: str) -> Path:
    return _GetProjectTypeRoot(template_dir, project_type) / "post_generation_instructions"


def _WriteStep(
    template_dir: Path, project_type: str, filename: str, content: str = "title: Title\ncontent: Content\n"
) -> None:
    step_filename = _GetStepsRoot(template_dir, project_type) / filename
    step_filename.parent.mkdir(parents=True, exist_ok=True)

    step_filename.write_text(content, encoding="utf-8")


def _GetGeneratedStepFilename(output_dir: Path, filename: str) -> Path:
    return output_dir / "__project_types" / "customizations" / "post_generation_instructions" / filename


def _GenerateWithTemplate(tmp_path: Path, template_dir: Path, project_type: str) -> Path:
    return _Generate(tmp_path / "output", template_dir, project_name="MyProject", project_type=project_type)


def _GenerateWithTemplateFiles(
    tmp_path: Path, project_type: str, files: dict[str, str], template_dir: Path | None = None
) -> Path:
    if template_dir is None:
        template_dir = _CopyTemplate(tmp_path)

    for relative_path, content in files.items():
        filename = _GetProjectTypeRoot(template_dir, project_type) / "template" / relative_path
        filename.parent.mkdir(parents=True, exist_ok=True)
        filename.write_text(content, encoding="utf-8")

    return _GenerateWithTemplate(tmp_path, template_dir, project_type)


def _ReadStepIds(output_dir: Path) -> list[str]:
    return re.findall(
        r'<li id="([^"]+)">', (output_dir / "post_generation_instructions.html").read_text(encoding="utf-8")
    )


def _GetInstructionsUri(output_dir: Path) -> str:
    return (output_dir / "post_generation_instructions.html").resolve().as_uri()


def _FormatActionRequiredMessage(instructions_link: str, highlight: str = "", reset: str = "") -> str:
    banner = "=" * 80

    return textwrap.dedent(
        f"""\
        {highlight}{banner}
        {banner}

            ACTION REQUIRED: Generation is not complete.

            Open '{instructions_link}' in a browser
            and complete the steps it lists.

        {banner}
        {banner}{reset}
        """
    )


def _ReadTerminal(fd: int, output: bytearray) -> None:
    while True:
        try:
            content = os.read(fd, 4096)
        except OSError:
            # Linux raises rather than returning EOF once the terminal is closed
            return

        if not content:
            return

        output += content


def _ReadBugReportEnvironment(output_dir: Path) -> str:
    content = (output_dir / ".github" / "ISSUE_TEMPLATE" / "bug_report.md").read_text(encoding="utf-8")

    return content[content.index("- OS: ") : content.index("## Additional context")]
