---
type: Change
title: Run copier from the repository root
description: scripts/run.py invokes copier with the repository root as its working directory and passes "." as the template source, so generated projects do not record a machine-specific absolute path.
tags:
  - scripts
  - copier
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-31T23:25:21Z
sources:
  - id: run
    resource: scripts/run.py
  - id: tests
    resource: tests/run_test.py
---

# Summary

`scripts/run.py copy` passes `.` as the template source and runs copier from the repository root, keeping `_src_path` in generated `.copier-answers.yml` files portable.

# What changed

- `copy` passes `.` instead of the absolute repository path as the template source [^run].
- copier runs with the repository root as its working directory [^run].
- `Path` arguments (output and project directories) are resolved to absolute paths so they remain correct after the working directory changes; string arguments pass through verbatim [^run].
- Tests expect `.` as the template source and the repository root as `cwd` [^tests].

# Why

copier records the template source as `_src_path` in the generated project's answers file. Passing the absolute repository path embedded a machine-specific location in every generated project; a relative source keeps that value independent of where the template is checked out.

[^run]: scripts/run.py
[^tests]: tests/run_test.py
