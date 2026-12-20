---
type: Change
title: Initialize project
description: Started the copier-projectscaffolding Python project with uv, pinning Python 3.15 and declaring copier as its only runtime dependency.
tags:
  - project-setup
  - uv
  - copier
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-20T15:45:35Z
sources:
  - id: pyproject
    resource: pyproject.toml
  - id: python-version
    resource: .python-version
  - id: lockfile
    resource: uv.lock
---

# Summary

Created the initial project metadata for `copier-projectscaffolding` using `uv` (0.14.0).

# What changed

- `pyproject.toml` [^pyproject]: declares the `copier-projectscaffolding` package at version `0.1.0`, requires Python `>=3.15`, depends on `copier>=9.19.1`, and builds with the `uv_build` backend (`>=0.14.0,<0.15.0`).
- `.python-version` [^python-version]: pins the interpreter used by `uv` to Python 3.15.
- `uv.lock` [^lockfile]: records the resolved dependency set for reproducible installs.

# Why

The repository is intended to host project scaffolding built on [copier](https://copier.readthedocs.io/). This change establishes the Python packaging and dependency baseline so that template and tooling work can be added on top of it.

# Notes

- The `description` field in `pyproject.toml` still holds the `uv init` placeholder text.

[^pyproject]: pyproject.toml
[^python-version]: .python-version
[^lockfile]: uv.lock
