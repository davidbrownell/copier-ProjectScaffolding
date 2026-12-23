"""Tests that verify the copier template generates the expected output."""

import datetime
import re
import subprocess
import sys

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

# The template is generated from the working tree, which may contain uncommitted changes during development
pytestmark = pytest.mark.filterwarnings("ignore::copier.errors.DirtyLocalWarning")


# ----------------------------------------------------------------------
class TestGeneration:
    def test_Files(self, tmp_path, snapshot):
        # No license, as license content varies by year
        output_dir = _Generate(tmp_path / "output", project_name="MyProject", license="None")

        assert _ReadFiles(output_dir) == snapshot

    def test_ConfigurationNotCopied(self, tmp_path):
        # `_subdirectory` must restrict output to the template directory
        output_dir = _Generate(tmp_path / "output", project_name="MyProject")

        for name in ["copier.yml", "pyproject.toml", "scripts", "tests", "template", "extensions"]:
            assert not (output_dir / name).exists(), name

    def test_ExistingDirectory(self, tmp_path):
        output_dir = tmp_path / "output"
        output_dir.mkdir()
        (output_dir / "existing.txt").write_text("content")

        _Generate(output_dir, project_name="MyProject")

        assert _ReadFiles(output_dir) == {
            "existing.txt": "content",
            **_ReadFiles(_Generate(tmp_path / "expected", project_name="MyProject")),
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
            *((name, "") for name in [*_REQUIRED_DATA, "github_host", "github_repo_name"]),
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
            ("github_username", "-jdoe"),
            ("github_username", "jdoe-"),
            ("github_username", "j--doe"),
            ("github_username", "j doe"),
            ("github_repo_name", "my repo"),
            ("github_repo_name", "jdoe/repo"),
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
    @pytest.mark.parametrize("project_type", ["none", "python"])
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


# ----------------------------------------------------------------------
def test_RunScriptCopy(tmp_path):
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
            *(arg for name, value in _REQUIRED_DATA.items() for arg in ["--data", f"{name}={value}"]),
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert _ReadFiles(output_dir) == _ReadFiles(_Generate(tmp_path / "expected", project_name="MyProject"))


# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
def _Generate(output_dir: Path, *, omit: str | None = None, **data) -> Path:
    data = {**_REQUIRED_DATA, **data}
    data.pop(omit, None)

    copier.run_copy(
        str(_REPO_ROOT),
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
    # These answers vary by machine and by commit
    return {
        path.relative_to(output_dir).as_posix(): re.sub(
            r"^(_commit|_src_path): .*$",
            r"\1: <normalized>",
            path.read_text(encoding="utf-8"),
            flags=re.MULTILINE,
        )
        for path in sorted(output_dir.rglob("*"))
        if path.is_file()
    }
