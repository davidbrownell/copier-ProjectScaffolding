---
type: Change
title: Rename python project type to python-uv
description: Renames the `python` project type to `python-uv` and adds descriptions to the `project_type` choices.
tags:
  - project-types
  - python
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-23T18:39:53Z
sources:
  - id: copier
    resource: copier.yml
  - id: python-uv-copier
    resource: template/__project_types/python-uv/copier.yml
  - id: project-types
    resource: PROJECT_TYPES.md
  - id: tests
    resource: tests/template_test.py
---

# Summary

The `python` project type is now `python-uv` [^python-uv-copier], and each `project_type` choice displays a short description [^copier].

# What changed

- `template/__project_types/python/` renamed to `template/__project_types/python-uv/`, including its fragments directory condition.
- Every `when` condition in the project type's questions checks `project_type == 'python-uv'` [^python-uv-copier].
- `project_type` choices changed from a list to a label-to-value mapping, such as `"python-uv - Python package managed with uv": python-uv` [^copier].
- `PROJECT_TYPES.md` examples and the "Adding a Project Type" steps updated for the new name and choice format [^project-types].
- Tests, snapshots, and the `pyproject.toml` description updated for the new name [^tests].
- `docs/TODO.md` no longer lists `.github/ISSUE_TEMPLATE/bug_report.md` updates, which the project type's `bug_report_environment` fragment already provides.

# Why

The name identifies the tooling the project type generates content for, leaving room for Python project types built on other package managers. Copier does not support descriptions for choices, so descriptions are included in the displayed label to explain each option at selection time.

[^copier]: copier.yml
[^python-uv-copier]: template/__project_types/python-uv/copier.yml
[^project-types]: PROJECT_TYPES.md
[^tests]: tests/template_test.py
