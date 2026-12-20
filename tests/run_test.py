"""Unit tests for scripts/run.py."""

import shlex

from pathlib import Path
from unittest import mock

import pytest

from typer.testing import CliRunner, Result

from scripts import run


# ----------------------------------------------------------------------
_REPO_ROOT = Path(__file__).parent.parent


# ----------------------------------------------------------------------
@pytest.fixture(name="mock_run")
def MockRun():
    with mock.patch.object(run.subprocess, "run") as mocked:
        mocked.return_value.returncode = 0
        yield mocked


# ----------------------------------------------------------------------
class TestCopy:
    def test_Standard(self, mock_run, tmp_path):
        output_dir = tmp_path / "output"

        result = _Invoke("Copy", str(output_dir))

        _VerifyExecuted(
            result,
            mock_run,
            ["uv", "run", "copier", "copy", str(_REPO_ROOT), str(output_dir), "--trust"],
        )

    def test_AdditionalArgs(self, mock_run, tmp_path):
        output_dir = tmp_path / "output"

        result = _Invoke("Copy", str(output_dir), "--", "--data", "project_name=Foo", "value with spaces")

        _VerifyExecuted(
            result,
            mock_run,
            [
                "uv",
                "run",
                "copier",
                "copy",
                str(_REPO_ROOT),
                str(output_dir),
                "--trust",
                "--data",
                "project_name=Foo",
                "value with spaces",
            ],
        )

    def test_ExistingDirectoryAllowed(self, mock_run, tmp_path):
        # `exists=False` means existence is not validated, not that the directory must be absent
        result = _Invoke("Copy", str(tmp_path))

        assert result.exit_code == 0, result.output
        mock_run.assert_called_once()


# ----------------------------------------------------------------------
@pytest.mark.parametrize("command", ["Recopy", "Update"])
class TestRecopyAndUpdate:
    def test_Standard(self, mock_run, tmp_path, command):
        result = _Invoke(command, str(tmp_path))

        _VerifyExecuted(
            result,
            mock_run,
            ["uv", "run", "copier", command.lower(), str(tmp_path), "--trust"],
        )

    def test_AdditionalArgs(self, mock_run, tmp_path, command):
        result = _Invoke(command, str(tmp_path), "--", "--defaults", "a b")

        _VerifyExecuted(
            result,
            mock_run,
            ["uv", "run", "copier", command.lower(), str(tmp_path), "--trust", "--defaults", "a b"],
        )

    def test_MissingDirectoryRejected(self, mock_run, tmp_path, command):
        result = _Invoke(command, str(tmp_path / "does_not_exist"))

        assert result.exit_code == 2
        mock_run.assert_not_called()


# ----------------------------------------------------------------------
@pytest.mark.parametrize("command", ["Copy", "Recopy", "Update"])
class TestAllCommands:
    def test_FileRejected(self, mock_run, tmp_path, command):
        filename = tmp_path / "file.txt"
        filename.write_text("content")

        result = _Invoke(command, str(filename))

        assert result.exit_code == 2
        mock_run.assert_not_called()

    def test_NoArgsShowsHelp(self, mock_run, command):
        result = _Invoke(command)

        assert "Usage" in result.output
        mock_run.assert_not_called()

    def test_ReturnCodePropagated(self, mock_run, tmp_path, command):
        mock_run.return_value.returncode = 7

        result = _Invoke(command, str(tmp_path))

        assert result.exit_code == 7


# ----------------------------------------------------------------------
def test_NoArgsShowsHelp():
    result = _Invoke()

    for command in ["Copy", "Recopy", "Update"]:
        assert command in result.output


# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
def _Invoke(*args: str) -> Result:
    return CliRunner().invoke(run.app, list(args))


def _VerifyExecuted(result: Result, mock_run: mock.MagicMock, expected_args: list[str]) -> None:
    assert result.exit_code == 0, result.output
    assert result.output == f"Running: {shlex.join(expected_args)}...\n\n"

    mock_run.assert_called_once_with(
        expected_args,
        stderr=run.subprocess.STDOUT,
        stdout=mock.ANY,
        check=False,
    )
