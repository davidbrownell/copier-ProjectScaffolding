---
type: Change
title: Add project type template files
description: Project types can provide a template directory whose files are copied into the generated project; python-uv uses it to add CI/CD workflows, pre-commit configuration, versioning settings, and sample code.
tags:
  - python-uv
  - project-types
  - ci-cd
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-30T18:57:12Z
sources:
  - id: initialize-tool
    resource: template/__tools/initialize.py.jinja
  - id: python-uv-copier
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/copier.yml"
  - id: python-uv-template
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/template/"
  - id: project-types-guide
    resource: PROJECT_TYPES.md
  - id: tests
    resource: tests/template_test.py
---

# Summary

A project type may now include a `template/` directory whose files are copied to the root of the generated project [^initialize-tool]. The python-uv project type uses it to provide the files previously tracked in `docs/TODO.md` [^python-uv-template].

# What changed

- Generation copies the project type's `template/` content into the destination before the project type's `initialize.py` runs and before fragments are applied, overwriting existing files [^initialize-tool].
- python-uv adds [^python-uv-template]:
  - `.github/workflows/CICD.yml` and `CICD_impl.yml`, which validate, build, and release the package.
  - `.github/actions/release_impl/` (`action.yml`, `retry.sh`), which signs artifacts, publishes to PyPI, and updates the coverage badge.
  - `.github/workflows/codeql.yml`.
  - `.github/release_sources.yaml` and `src/AutoGitSemVer.yaml`, which define the files that trigger a release and contribute to the semantic version.
  - `.pre-commit-config.yaml`, which runs `uv sync`, `ruff format`, `ruff check`, and `ty check` when ty is installed.
  - A sample source file and its test.
- `coverage_badge_gist_id` and `coverage_badge_gist_username` are validated because their values are rendered into a quoted YAML string in the generated workflow [^python-uv-copier].
- `PROJECT_TYPES.md` documents template files and the updated generation order [^project-types-guide].
- `docs/TODO.md` was removed; its items are complete.
- Tests cover copying, rendering, fragment application, overwriting, and availability to the initialize hook, as well as the new validators [^tests].

# Why

Generated python-uv projects lacked CI/CD, release, and linting configuration. A generic `template/` directory lets each project type ship whole files without custom hook code, and copying them before the hook and fragment steps lets those files build on both.

[^initialize-tool]: template/__tools/initialize.py.jinja
[^python-uv-copier]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/copier.yml
[^python-uv-template]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/template/
[^project-types-guide]: PROJECT_TYPES.md
[^tests]: tests/template_test.py
