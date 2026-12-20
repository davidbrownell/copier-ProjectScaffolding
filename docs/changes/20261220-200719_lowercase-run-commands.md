---
type: Change
title: Use lowercase names for run.py commands
description: Renames the `scripts/run.py` commands from `Copy`, `Recopy`, and `Update` to `copy`, `recopy`, and `update`, matching the copier subcommands they invoke.
tags:
  - copier
  - cli
  - scripts
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-20T20:07:19Z
sources:
  - id: run
    resource: scripts/run.py
  - id: run-test
    resource: tests/run_test.py
  - id: template-test
    resource: tests/template_test.py
---

# Summary

The commands exposed by `scripts/run.py` [^run] are now lowercase, so they are invoked the same way as the underlying `copier` subcommands.

# What changed

- `scripts/run.py` [^run]: the typer command names changed from `Copy`, `Recopy`, and `Update` to `copy`, `recopy`, and `update`. The Python function names are unchanged.
- `tests/run_test.py` [^run-test]: invocations and parametrized command names use the lowercase names; the expected `copier` arguments use the command name directly instead of `command.lower()`.
- `tests/template_test.py` [^template-test]: the end-to-end test invokes `run.py copy`.

# Why

Each command forwards to the `copier` subcommand of the same name, and `copier` uses lowercase subcommands. Matching that convention makes `run.py` usage interchangeable with `copier` usage and removes the case translation previously needed in the tests.

[^run]: scripts/run.py
[^run-test]: tests/run_test.py
[^template-test]: tests/template_test.py
