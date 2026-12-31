---
type: Change
title: Initialize a git repository when generating projects
description: Project generation now runs `git init` with the configured default branch when the output directory is not already a git repository.
tags:
  - git
  - initialize
  - generation
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-31T19:50:25Z
sources:
  - id: initialize
    resource: template/__tools/initialize.py.jinja
  - id: cleanup
    resource: template/__tools/cleanup.py.jinja
  - id: tests
    resource: tests/template_test.py
  - id: todo
    resource: docs/TODO.md
---

# Summary

Generated projects are now git repositories whose initial branch is the configured `default_branch` [^initialize].

# What changed

- `initialize.py.jinja` adds `_InitializeGitRepository` as the first generation step; it runs `git init --initial-branch <default_branch>` in the output root and reports git's output as an error on failure, which stops the remaining steps [^initialize].
- The step is skipped when `.git` already exists in the output root, whether as a directory or as a file (worktrees, submodules) [^initialize].
- `TestGitRepository` covers initialization with a custom default branch, generation inside an enclosing repository, existing repositories, `.git` files, and a branch name that the template validator accepts but git rejects [^tests].
- `_ReadFiles` in the tests excludes `.git` contents so snapshots are unaffected [^tests].
- `_RemoveGeneratedDirectories` in `cleanup.py.jinja` was renamed to `_RemoveTemporaryContent`, and its output now reads `Removing temporary content...`, to describe the removed template-only content rather than its form [^cleanup].
- The corresponding item was removed from `docs/TODO.md` [^todo].

# Why

The generated CI/CD workflows and default-branch settings assume a git repository, so a freshly generated project previously required a manual `git init` with the correct branch name before it was usable. The check looks for `.git` in the output root rather than using `git rev-parse` so that a project generated inside another repository still becomes its own repository.

[^initialize]: template/__tools/initialize.py.jinja
[^cleanup]: template/__tools/cleanup.py.jinja
[^tests]: tests/template_test.py
[^todo]: docs/TODO.md
