**Project:**
[![License](https://img.shields.io/github/license/davidbrownell/copier-ProjectScaffolding?color=dark-green)](https://github.com/davidbrownell/copier-ProjectScaffolding/blob/main/LICENSE)
[![GitHub commit activity](https://img.shields.io/github/commit-activity/y/davidbrownell/copier-ProjectScaffolding?color=dark-green)](https://github.com/davidbrownell/copier-ProjectScaffolding/commits/main/)

## Contents
- [Overview](#overview)
- [Installation](#installation)
- [Development](#development)
- [Additional Information](#additional-information)
- [License](#license)

## Overview
`copier-ProjectScaffolding` is a [copier](https://copier.readthedocs.io/) template that creates the files common to open source projects hosted on GitHub. Every generated project includes:

- A `LICENSE` file (Apache-2.0, BSD-3-Clause-Clear, BSL-1.0, GPL-3.0-or-later, MIT, or none).
- `README.md` and `DEVELOPMENT.md`.
- Community files: `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, `GOVERNANCE.md`, `MAINTAINERS.md`, and `SECURITY.md`.
- GitHub issue and pull request templates.
- `.gitignore` and `.copier-answers.yml` (used by `copier update`).
- `post_generation_instructions.html`, which lists the manual steps required to complete setup.

A project type adds questions and content for a specific kind of project:

| Project Type | Description |
| --- | --- |
| `none` | Generic project without language-specific content. |
| `python-uv` | Python package managed with [uv](https://github.com/astral-sh/uv). Adds `pyproject.toml`, `src` and `tests` directories, [pre-commit](https://pre-commit.com/) hooks, and GitHub workflows that validate, version, build, and publish the package to [PyPi](https://pypi.org/), with optional coverage badges and [minisign](https://jedisct1.github.io/minisign/) artifact signing. |
| `typescript-viteplus` | TypeScript package managed with [Vite+](https://viteplus.dev) and [pnpm](https://pnpm.io/). Adds `package.json`, `vite.config.ts`, `tsconfig.json`, `src` and `tests` directories, git hooks, and GitHub workflows that format, lint, type check, and test the package with [Oxfmt](https://oxc.rs/docs/guide/usage/formatter), [Oxlint](https://oxc.rs/docs/guide/usage/linter), and [Vitest](https://vitest.dev/), then build it, version it with [Changesets](https://github.com/changesets/changesets), and publish it to [npm](https://www.npmjs.com/) with provenance using trusted publishing. |

See [PROJECT_TYPES.md](https://github.com/davidbrownell/copier-ProjectScaffolding/blob/main/PROJECT_TYPES.md) for information on adding a project type.

### How to use `copier-ProjectScaffolding`
1. Enlist in the repository and install its dependencies (see [Installation](#installation) for prerequisites):

    ```shell
    git clone https://github.com/davidbrownell/copier-ProjectScaffolding
    cd copier-ProjectScaffolding
    uv sync
    ```

2. From the root of the repository, generate a project, replacing `<output_directory>` with the directory to create:

    ```shell
    uv run scripts/run.py copy <output_directory>
    ```

3. Answer the questions.
4. Open `<output_directory>/post_generation_instructions.html` in a browser and complete the steps it lists.

To apply changes from a newer version of the template to an existing project, pull the latest changes into the repository and run this command from its root:

```shell
uv run scripts/run.py update <project_directory>
```

`scripts/run.py` passes `--trust` to copier, which is required because the template runs tasks and loads Jinja extensions during generation. `recopy` is also available; run `uv run scripts/run.py --help` for more information.

## Installation
These dependencies are required:

| Dependency | Installation |
| --- | --- |
| [uv](https://github.com/astral-sh/uv) | https://docs.astral.sh/uv/getting-started/installation/ |
| [git](https://git-scm.com/) | https://git-scm.com/downloads |
| [Vite+](https://viteplus.dev) (only to generate `typescript-viteplus` projects) | https://viteplus.dev/guide/ |

## Development
Please visit [Contributing](https://github.com/davidbrownell/copier-ProjectScaffolding/blob/main/CONTRIBUTING.md) and [Development](https://github.com/davidbrownell/copier-ProjectScaffolding/blob/main/DEVELOPMENT.md) for information on contributing to this project.

## Additional Information
Additional information can be found at these locations.

| Title | Document | Description |
| --- | --- | --- |
| Code of Conduct | [CODE_OF_CONDUCT.md](https://github.com/davidbrownell/copier-ProjectScaffolding/blob/main/CODE_OF_CONDUCT.md) | Information about the norms, rules, and responsibilities we adhere to when participating in this open source community. |
| Contributing | [CONTRIBUTING.md](https://github.com/davidbrownell/copier-ProjectScaffolding/blob/main/CONTRIBUTING.md) | Information about contributing to this project. |
| Development | [DEVELOPMENT.md](https://github.com/davidbrownell/copier-ProjectScaffolding/blob/main/DEVELOPMENT.md) | Information about development activities involved in making changes to this project. |
| Governance | [GOVERNANCE.md](https://github.com/davidbrownell/copier-ProjectScaffolding/blob/main/GOVERNANCE.md) | Information about how this project is governed. |
| Maintainers | [MAINTAINERS.md](https://github.com/davidbrownell/copier-ProjectScaffolding/blob/main/MAINTAINERS.md) | Information about individuals who maintain this project. |
| Security | [SECURITY.md](https://github.com/davidbrownell/copier-ProjectScaffolding/blob/main/SECURITY.md) | Information about how to privately report security issues associated with this project. |

## License
`copier-ProjectScaffolding` is licensed under the <a href="https://choosealicense.com/licenses/MIT/" target="_blank">MIT</a> license.
