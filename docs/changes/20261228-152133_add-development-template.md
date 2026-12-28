---
type: Change
title: Add DEVELOPMENT template
description: Renders DEVELOPMENT.md for generated projects, with project type fragments that supply enlistment steps and development activities, and adds a default_branch question.
tags:
  - development
  - project-types
  - fragments
  - questions
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-28T15:21:33Z
sources:
  - id: development
    resource: template/DEVELOPMENT.md.jinja.jinja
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

Generated projects now include a `DEVELOPMENT.md` with Enlistment, Development Activities, and Contributing Changes sections [^development]. Project types contribute content through two new required fragments, `development_enlistment_steps` and `development_activities` [^project-types]. A new `default_branch` question names the branch that pull requests target [^copier].

# What changed

- `template/DEVELOPMENT.md.jinja.jinja` renders the shared clone step and contribution guidance, and inserts the `development_enlistment_steps` and `development_activities` fragments during the `initialize.py` pass [^development].
- The `none` project type provides placeholder enlistment step and development activity fragments [^none-fragments].
- The `python-uv` project type lists `uv` installation, dependency sync, and pre-commit hook enlistment steps, and a table of formatting, linting, testing, versioning, packaging, and publishing activities. The `ty` and artifact signing rows render only when those answers are set [^python-uv-fragments].
- `PROJECT_TYPES.md` documents the `development_enlistment_steps` and `development_activities` fragments [^project-types].
- `copier.yml` adds a `default_branch` question, defaulting to `main` and restricted to branch name characters [^copier]. `README.md` uses this answer in place of its hardcoded `main` [^readme].
- `docs/TODO.md` no longer lists `DEVELOPMENT.md`.
- Tests snapshot every generated file for each project type, the MIT license, and `python-uv` with options disabled or with coverage and signing answers, replacing the README-only snapshots. License copyright years are normalized. `default_branch` validation is covered for valid names, invalid names, and Jinja expressions [^tests].

# Why

`DEVELOPMENT.md` was the first remaining general entry in the template TODO list. Enlistment steps and development activities depend on the project type, so they are supplied by fragments rather than conditionals in the shared template. The default branch was previously hardcoded in the README; making it an answer lets both files reference the branch the repository actually uses. Because both files are rendered a second time by `initialize.py`, the `default_branch` validator prevents an answer from injecting Jinja expressions into that second pass. Snapshotting all files per scenario ensures that new templates such as `DEVELOPMENT.md` are covered without adding per-file tests.

[^development]: template/DEVELOPMENT.md.jinja.jinja
[^readme]: template/README.md.jinja.jinja
[^none-fragments]: template/__project_types/{% if project_type == 'none' %}customizations{% endif %}/fragments
[^python-uv-fragments]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/fragments
[^project-types]: PROJECT_TYPES.md
[^copier]: copier.yml
[^tests]: tests/template_test.py
