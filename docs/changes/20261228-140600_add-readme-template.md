---
type: Change
title: Add README template
description: Renders README.md for generated projects, with project type fragments that supply additional badges and the Installation section, and restricts github_host to host characters.
tags:
  - readme
  - project-types
  - fragments
  - questions
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-28T14:06:00Z
sources:
  - id: readme
    resource: template/README.md.jinja.jinja
  - id: none-fragments
    resource: "template/__project_types/{% if project_type == 'none' %}customizations{% endif %}/fragments"
  - id: python-uv-fragments
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/fragments"
  - id: project-types
    resource: PROJECT_TYPES.md
  - id: copier
    resource: copier.yml
  - id: tests
    resource: tests/template_test.py
---

# Summary

Generated projects now include a `README.md` with project badges, a table of contents, Overview, Installation, Development, Additional Information, and License sections [^readme]. Project types contribute content through two new required fragments, `readme_badges` and `readme_installation` [^project-types].

# What changed

- `template/README.md.jinja.jinja` renders the shared README content and inserts the `readme_badges` and `readme_installation` fragments during the `initialize.py` pass. The License badge, table of contents entry, and section render only when a license is selected [^readme].
- The `none` project type provides an empty `readme_badges` fragment and a placeholder `readme_installation` fragment [^none-fragments].
- The `python-uv` project type provides PyPI, uv, ruff, pytest, and CI badges, plus `ty` and code coverage badges when those answers are set. Its Installation section lists `uv` and `pip` commands and, when a signing public key is provided, instructions for verifying signed artifacts [^python-uv-fragments].
- `PROJECT_TYPES.md` documents the `readme_badges` and `readme_installation` fragments [^project-types].
- The `github_host` validator accepts only scheme, host characters, and an optional port [^copier].
- `docs/TODO.md` no longer lists `README.md`.
- Tests snapshot the README for license, `python-uv` without `ty`, and `python-uv` with coverage and signing answers, and verify that `github_host` rejects Jinja expressions [^tests].

# Why

`README.md` was the first remaining entry in the template TODO list. Badges and installation instructions depend on the project type, so they are supplied by fragments rather than conditionals in the shared template. Because `README.md` is rendered a second time by `initialize.py`, answers embedded in it during the first pass would be evaluated as Jinja; restricting `github_host` to host characters prevents an answer from injecting template expressions into that second pass.

[^readme]: template/README.md.jinja.jinja
[^none-fragments]: template/__project_types/{% if project_type == 'none' %}customizations{% endif %}/fragments
[^python-uv-fragments]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/fragments
[^project-types]: PROJECT_TYPES.md
[^copier]: copier.yml
[^tests]: tests/template_test.py
