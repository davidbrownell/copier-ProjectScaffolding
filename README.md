# copier-ProjectScaffolding

Creates the initial files for a programming project, for a chosen source control system, forge (such as GitHub), and programming language, and explains the setup steps that remain.

**This project is under development.** Nothing has been published, and the command creates only a minimal project that uses git. The [implementation plan](https://github.com/davidbrownell/copier-ProjectScaffolding/blob/main/docs/IMPLEMENTATION_PLAN.md) shows what is complete.

## Documentation

- [Requirements](https://github.com/davidbrownell/copier-ProjectScaffolding/blob/main/docs/REQUIREMENTS.md)
- [Architecture](https://github.com/davidbrownell/copier-ProjectScaffolding/blob/main/docs/ARCHITECTURE.md)
- [Implementation plan](https://github.com/davidbrownell/copier-ProjectScaffolding/blob/main/docs/IMPLEMENTATION_PLAN.md)

## Development

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then run these commands from the root of the repository. uv downloads Python 3.15 if it is not installed.

| Activity | Command |
|---|---|
| Install the dependencies | `uv sync` |
| Create a project from this checkout, including changes that are not committed | `uv run copier-ProjectScaffolding new <directory>` |
| Format | `uv run ruff format` |
| Lint | `uv run ruff check` |
| Lint, and fix what can be fixed automatically | `uv run ruff check --fix` |
| Check types | `uv run ty check` |
| Test, with coverage | `uv run pytest` |
| Replace the expected files in `tests/expected` after changing what is generated | `uv run pytest --update-expected` |
| Build the package | `uv build` |
| Show the version of the current commit | `uv run autogitsemver --no-metadata --quiet src` |
| Add a dependency | `uv add <package>` |
| Add a development dependency | `uv add --dev <package>` |

Every change is checked on Linux, macOS, and Windows before it is accepted. These checks fail if a file is not formatted, if `uv.lock` does not match `pyproject.toml`, or if the tests cover less than 95% of the code.

### Versions

[AutoGitSemVer](https://github.com/davidbrownell/AutoGitSemVer) calculates the version from commits. When a change that affects the package is merged to `main` and passes every check, the commit is tagged `v<version>` automatically. Changes only to other files, such as `docs/` or `tests/`, do not create a tag.

Each such commit increases the patch number. To increase the minor or major number instead, include `+minor` or `+major` in the commit message. The version in `pyproject.toml` is always `0.0.0`; do not edit it.

## License

[MIT](https://github.com/davidbrownell/copier-ProjectScaffolding/blob/main/LICENSE)
