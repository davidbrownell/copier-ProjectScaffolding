---
type: Change
title: Compare template tests by snapshot
description: Switched the copier template generation tests to compare the full generated output against a syrupy snapshot, and decoupled the remaining tests from individual template files.
tags:
  - copier
  - template
  - testing
  - snapshot
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-20T16:56:18Z
sources:
  - id: template-tests
    resource: tests/template_test.py
  - id: snapshot
    resource: tests/__snapshots__/template_test.ambr
  - id: pyproject
    resource: pyproject.toml
---

# Summary

Template generation tests now verify output by comparing every generated file against a stored snapshot instead of asserting on individual file names and contents.

# What changed

- `pyproject.toml` [^pyproject]: added `syrupy` to the `dev` dependency group.
- `tests/template_test.py` [^template-tests]:
  - `_GetGeneratedFiles` replaced by `_ReadFiles`, which returns a `{relative path: content}` map of all generated files.
  - `test_Files` compares that map against a syrupy snapshot.
  - `test_ExistingDirectory` and `test_RunScriptCopy` compare their output against a direct `copier.run_copy` generation rather than hardcoded expectations, so the snapshot is stored once.
  - `test_Valid` asserts that generation produced output; `test_Invalid` and `test_Required` assert that the output directory was not created. None reference `hello.py`.
- `tests/__snapshots__/template_test.ambr` [^snapshot]: snapshot of the output generated for `project_name=MyProject`.

# Why

The template will eventually generate many files. Per-file assertions would grow with every template addition and duplicate expected content across tests. A snapshot captures the complete output in one reviewable file, detects unexpected additions or removals, and is regenerated with `uv run pytest --snapshot-update` when the template changes intentionally.

# Notes

- Project name substitution remains covered by the snapshot and by `test_GeneratedScriptRuns`.

[^template-tests]: tests/template_test.py
[^snapshot]: tests/__snapshots__/template_test.ambr
[^pyproject]: pyproject.toml
