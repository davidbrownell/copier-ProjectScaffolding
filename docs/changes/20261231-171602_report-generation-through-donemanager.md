---
type: Change
title: Report generation progress and errors through DoneManager
description: The shared initialize and cleanup tasks now run as DoneManager steps, and project type hooks are called with the DoneManager of their step instead of running at import and exiting the process on error.
tags:
  - generation
  - project-types
  - python-uv
  - error-handling
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-31T17:16:02Z
sources:
  - id: tools-initialize
    resource: template/__tools/initialize.py.jinja
  - id: tools-cleanup
    resource: template/__tools/cleanup.py.jinja
  - id: python-uv-initialize
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/initialize.py.jinja"
  - id: project-types-doc
    resource: PROJECT_TYPES.md
  - id: tests
    resource: tests/template_test.py
---

# Summary

Generation output is now produced by a single DoneManager per task, with each stage nested beneath it [^tools-initialize] [^tools-cleanup]. Project type hooks define `Initialize(dm)` and `Cleanup(dm)` and report through the DoneManager they receive rather than calling `sys.exit` [^python-uv-initialize] [^project-types-doc].

# What changed

- `__tools/initialize.py` was restructured into a `Main` that runs `_CopyProjectTypeTemplate`, `_RunProjectTypeInitialize`, and `_PopulateContent` as nested steps, stopping at the first step that reports an error [^tools-initialize].
- `__tools/cleanup.py` was restructured the same way, running `_RunProjectTypeCleanup` and `_RemoveGenerationDirectories`; the ACTION REQUIRED banner is written only after cleanup succeeds [^tools-cleanup].
- Both tasks exit with the DoneManager's result only when it is an error, so warnings do not fail copier [^tools-initialize] [^tools-cleanup].
- Exceptions raised during generation are now reported as `ERROR:` lines instead of tracebacks [^tests].
- The python-uv `initialize.py` exposes `Initialize(dm)` instead of running `Main()` at import, and `_Run` reports failures (`report_errors`) without exiting the process [^python-uv-initialize].
- `PROJECT_TYPES.md` documents the required `Initialize` and `Cleanup` signatures [^project-types-doc].
- Tests cover missing hook functions, hook errors and warnings, and uv command failures; a `_WriteHook` helper replaces repeated hook setup [^tests].

# Why

Hooks previously ran at import time and called `sys.exit` on failure, which bypassed the caller's output nesting and prevented the shared tasks from knowing whether a hook had succeeded. Passing the step's DoneManager to the hook keeps hook output nested within generation output, lets errors stop subsequent steps, and lets warnings be surfaced without failing generation.

[^tools-initialize]: template/__tools/initialize.py.jinja
[^tools-cleanup]: template/__tools/cleanup.py.jinja
[^python-uv-initialize]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/initialize.py.jinja
[^project-types-doc]: PROJECT_TYPES.md
[^tests]: tests/template_test.py
