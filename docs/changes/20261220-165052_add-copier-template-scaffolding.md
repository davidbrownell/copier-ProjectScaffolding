---
type: Change
title: Add copier template scaffolding
description: Added a minimal copier template with a validated project_name question, a typer CLI that wraps copier copy/recopy/update, test coverage for both, and ruff/ty/pre-commit tooling.
tags:
  - copier
  - template
  - cli
  - testing
  - tooling
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-20T16:50:52Z
sources:
  - id: copier-config
    resource: copier.yml
  - id: template
    resource: template/hello.py.jinja
  - id: run-script
    resource: scripts/run.py
  - id: run-tests
    resource: tests/run_test.py
  - id: template-tests
    resource: tests/template_test.py
  - id: pyproject
    resource: pyproject.toml
  - id: pre-commit
    resource: .pre-commit-config.yaml
  - id: agents
    resource: AGENTS.md
  - id: gitignore
    resource: .gitignore
---

# Summary

Turned the empty `uv` project into a working copier template repository: a template with one validated question, a CLI for driving copier against it, tests for both, and static-analysis tooling.

# What changed

- `copier.yml` [^copier-config]: defines a required `project_name` question validated against `^[a-zA-Z][a-zA-Z0-9_-]*(?!\n)$` (must start with a letter; letters, digits, `_`, `-` only; a trailing newline is rejected). `_subdirectory: template` restricts generated output to the `template/` directory.
- `template/hello.py.jinja` [^template]: placeholder template file that renders `print("Hello, {{project_name}}!")`.
- `scripts/run.py` [^run-script]: typer CLI with `Copy`, `Recopy`, and `Update` commands, listed in definition order. Each invokes `uv run copier <command> ... --trust`, forwards extra arguments after `--`, and exits with copier's return code. `Copy` targets this repository as the template source.
- `tests/run_test.py` [^run-tests]: unit tests for `scripts/run.py` with `subprocess.run` mocked; cover argument construction, extra-argument forwarding, path validation, help output, and return-code propagation.
- `tests/template_test.py` [^template-tests]: generation tests using `copier.run_copy` against the working tree; cover generated file set, exclusion of repository configuration from output, execution of the generated script, generation into an existing directory, valid/invalid/missing `project_name` values, and an end-to-end run through `scripts/run.py`.
- `pyproject.toml` [^pyproject]: added `typer` as a runtime dependency; added a `dev` dependency group (`coverage`, `pre-commit`, `pytest`, `pytest-cov`, `ruff`, `ty`); configured pytest (coverage of `scripts`, 95% minimum), ruff (`select = ["ALL"]` with a curated ignore list, tests excluded), and ty. Removed the `[build-system]` table.
- `.pre-commit-config.yaml` [^pre-commit]: local hooks for `uv sync --frozen`, `ruff format --check`, `ruff check`, and `ty check`.
- `AGENTS.md` [^agents]: agent coding conventions (python_development version 0.11.0).
- `.gitignore` [^gitignore]: ignores coverage output, `__pycache__`, `.vscode`, `.DS_Store`, and snapshot reports.

# Why

The repository exists to host project scaffolding built on copier. This change establishes the template structure and the development loop around it, so that real template content can be added with tests that verify generated output.

- `scripts/run.py` gives a single entry point for exercising the template locally. `--trust` is always passed because the template is local and trusted, which allows future copier tasks and extensions to run without prompts.
- `_subdirectory` keeps repository tooling (`pyproject.toml`, `scripts`, `tests`) out of generated projects.
- The `[build-system]` table was removed because the repository is a template source, not a distributable package.
- The pre-commit hooks and strict ruff configuration enforce formatting, linting, and type checking before commits.

# Notes

- `template/hello.py.jinja` is a placeholder to validate the pipeline; it is expected to be replaced by real scaffolding content.
- `tests/template_test.py` suppresses copier's `DirtyLocalWarning` because tests generate from an uncommitted working tree during development.

[^copier-config]: copier.yml
[^template]: template/hello.py.jinja
[^run-script]: scripts/run.py
[^run-tests]: tests/run_test.py
[^template-tests]: tests/template_test.py
[^pyproject]: pyproject.toml
[^pre-commit]: .pre-commit-config.yaml
[^agents]: AGENTS.md
[^gitignore]: .gitignore
