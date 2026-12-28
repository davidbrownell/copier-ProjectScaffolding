---
type: Change
title: Initialize uv project
description: The python-uv initialize hook creates the uv package project and adds the standard dev dependencies.
tags:
  - python-uv
  - uv
  - hooks
  - tests
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-28T21:34:34Z
sources:
  - id: initialize
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/initialize.py.jinja"
  - id: tests
    resource: tests/template_test.py
  - id: snapshots
    resource: tests/__snapshots__/template_test.ambr
---

# Summary

The `python-uv` `initialize.py` hook now runs `uv init` to create a library package and `uv add --dev` to add the standard development dependencies, so generated projects include `pyproject.toml`, `.python-version`, `uv.lock` and a `src/<package>` layout [^initialize]. Tests and snapshots were updated to cover the new output [^tests] [^snapshots].

# What changed

- The hook is split into `Main`, `_VerifyUv`, `_InitializeUvProject`, `_AddDevDependencies` and `_CreateMinisignKeyPair`, with subprocess execution and error reporting shared through `_Run` [^initialize].
- `_InitializeUvProject` skips when `pyproject.toml` exists. Otherwise it runs `uv init --package --lib --vcs none` with the `python_package_name` answer and the highest selected Python version. Author name and email answers are supplied through `GIT_CONFIG_*` environment variables with `--author-from git`, because `uv init` has no author arguments [^initialize].
- `_AddDevDependencies` adds `autogitsemver`, `pre-commit`, `pytest`, `pytest-cov` and `ruff`, plus `py-minisign` when `sign_artifacts` is set and `ty` when `install_ty` is set [^initialize].
- An autouse fixture sets `UV_NO_SYNC=1` in both `os.environ` and plumbum's `local.env`, because installing dependencies in every generated project exhausts disk space and Copier runs tasks with plumbum's environment [^tests].
- Snapshot normalization replaces `uv_build` and dev dependency version specifiers with `<version>`, and treats `uv.lock` as `<generated>` [^tests].
- The subdirectory test no longer requires `pyproject.toml` to be absent; it requires that any generated `pyproject.toml` differ from the template repository's own [^tests].

# Why

Generated python-uv projects should be immediately usable with uv, with a consistent package layout and the tooling the template's other files (pre-commit, tests, coverage, signing, type checking) depend on. Adding dependencies without explicit versions applies the latest releases at generation time.

[^initialize]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/initialize.py.jinja
[^tests]: tests/template_test.py
[^snapshots]: tests/__snapshots__/template_test.ambr
