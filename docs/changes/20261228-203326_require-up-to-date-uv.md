---
type: Change
title: Require up-to-date uv
description: The python-uv initialize hook stops project generation when a newer uv release is available, and reports when a minisign key pair already exists.
tags:
  - python-uv
  - uv
  - hooks
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-28T20:33:26Z
sources:
  - id: initialize
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/initialize.py.jinja"
---

# Summary

The `python-uv` `initialize.py` hook now verifies that uv is up to date before any other initialization and stops generation when it is not [^initialize]. When a minisign key pair already exists during `copier copy`, the hook reports that instead of skipping silently [^initialize].

# What changed

- A new "Verifying that uv is up-to-date..." step runs `uv self update --dry-run`. If uv was installed by a package manager (pip, brew, `setup-uv` in CI, etc.) and cannot self-update, the output is displayed as a warning and generation continues. If the command otherwise fails, its output is displayed and the hook exits with its return code. If the output contains `Would update`, the output is displayed with instructions to run `uv self update`, and the hook exits with `1` [^initialize].
- The minisign condition is split: `sign_artifacts` and `COPIER_OPERATION == "copy"` gate the step, and an existing `minisign_key.pub` or `minisign_key.pri` now writes "The minisign key pair already exists." instead of skipping without output. Key generation is unchanged [^initialize].

# Why

Generated projects should start from the latest uv so that version-dependent differences, such as lock file format, do not vary between projects or contributors. Checking at generation time surfaces an outdated uv before it affects generated files.

Reporting an existing key pair makes it visible that generation was skipped on purpose.

[^initialize]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/initialize.py.jinja
