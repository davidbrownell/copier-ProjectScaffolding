---
type: Change
title: Report an existing git repository during generation
description: The initialize task now writes an informational message when the output directory already contains a git repository, instead of skipping repository initialization silently.
tags:
  - git
  - generation
  - logging
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-31T20:53:10Z
sources:
  - id: initialize
    resource: template/__tools/initialize.py.jinja
  - id: tests
    resource: tests/template_test.py
---

# Summary

`_InitializeGitRepository` reports `The git repository already exists.` when `.git` is present at the output root [^initialize].

# What changed

- `initialize.py.jinja` calls `dm.WriteInfo` before returning early from `_InitializeGitRepository` when `.git` exists at the output root [^initialize].
- `TestGitRepository.test_ExistingRepository` and `TestGitRepository.test_GitFile` assert that the informational line is written, covering both a `.git` directory and a `.git` file [^tests].

# Why

Generating into a directory that already holds a repository skipped the `Initializing git repository...` step without any output, leaving no indication of whether the step ran, was skipped, or failed. Reporting the skip makes generation output account for every step.

[^initialize]: template/__tools/initialize.py.jinja
[^tests]: tests/template_test.py
