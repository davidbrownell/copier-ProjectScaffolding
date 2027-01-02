lazy from collections.abc import Generator

import pytest

from plumbum import local


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--update-expected", action="store_true", help="Replace the stored copies of Generated Projects."
    )


@pytest.fixture(scope="session", autouse=True)
def _isolate_git(tmp_path_factory: pytest.TempPathFactory) -> Generator[None]:
    """Ignore the git settings of the person who runs the tests, such as one that signs commits."""

    directory = tmp_path_factory.mktemp("git")
    config = directory / "config"
    config.write_text(
        "[user]\n\tname = Test\n\temail = test@example.com\n[core]\n\tautocrlf = true\n", encoding="utf-8"
    )

    environment = {
        "GIT_CONFIG_GLOBAL": str(config),
        "GIT_CONFIG_NOSYSTEM": "1",
        "COPIER_CACHE_DIR": str(directory / "cache"),  # Processes that share a cache fail with lock errors
    }

    # Copier runs git with plumbum, which copies the environment when it is imported.
    with pytest.MonkeyPatch.context() as monkeypatch, local.env(**environment):
        for name, value in environment.items():
            monkeypatch.setenv(name, value)

        yield
