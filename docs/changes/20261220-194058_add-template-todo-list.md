---
type: Change
title: Track template files that remain to be added
description: Adds `docs/TODO.md`, listing the files the template does not yet generate, grouped into general files and files specific to the `python` project type.
tags:
  - copier
  - template
  - documentation
  - planning
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-20T19:40:58Z
sources:
  - id: todo
    resource: docs/TODO.md
  - id: template
    resource: template/
  - id: python-project-type
    resource: template/__project_types/python/copier.yml
---

# Summary

A TODO list records the files that the template does not yet produce, so that the remaining scaffolding work is visible in the repository.

# What changed

- `docs/TODO.md` [^todo] added with two sections:
  - General: `.github/ISSUE_TEMPLATE/bug_report.md`, `README.md`, `DEVELOPMENT.md`, and `post_generation_instructions.md`, none of which exist under `template/` [^template].
  - Python: CI/CD and release workflows and actions, CodeQL workflow, `release_sources.yaml`, sample source and test files under `src/{{ python_package_name }}/` and `tests/`, `AutoGitSemVer.yaml`, `.gitignore` and `pyproject` fragments, and Python-specific updates to the general files. These are the files the `python` project type [^python-project-type] has yet to generate.

# Why

The template currently generates only community health files, GitHub issue and pull request templates, and licenses. Listing the missing general and Python-specific files makes the outstanding work explicit and gives later changes a checklist to work through.

[^todo]: docs/TODO.md
[^template]: template/
[^python-project-type]: template/__project_types/python/copier.yml
