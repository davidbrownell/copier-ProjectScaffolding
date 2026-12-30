---
type: Change
title: Augment package __init__.py
description: Generated python-uv projects merge template-provided content, including a __version__ attribute, into the package __init__.py created by uv init.
tags:
  - python-uv
  - project-types
  - package-init
  - ast
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-30T17:25:05Z
sources:
  - id: initialize-script
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/initialize.py.jinja"
  - id: init-additions
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/init_additions.py.jinja"
  - id: tests
    resource: tests/template_test.py
  - id: snapshots
    resource: tests/__snapshots__/template_test.ambr
---

# Summary

The python-uv initialization script merges `init_additions.py` into the package's `__init__.py` after `pyproject.toml` is augmented [^initialize-script]. The additions provide file-level lint directives and a `__version__` attribute derived from the installed package metadata [^init-additions].

# What changed

- Added `init_additions.py.jinja`, which defines `__version__` via `importlib.metadata.version` [^init-additions].
- Added `_AugmentPackageInit` to the initialization script. It uses `ast` to split the existing file and the additions into statements, replacing statements that bind the same name (or identical imports) instead of duplicating them so that the merge can be repeated on `copier update` [^initialize-script].
- New imports are placed after the docstring and existing imports; other additions are appended. Comments in a file without statements, such as a license header, remain at the top [^initialize-script].
- Comments directly above a statement move with it. Comments in the additions separated from the first statement by a blank line apply to the file; any other unattached comment raises an error instead of being lost [^initialize-script].
- The sample code produced by `uv init` is wrapped in `BEGIN`/`END` markers so that it is easily identified and removed [^initialize-script].
- The package `__init__.py` is created when absent, since `uv init` is skipped when `pyproject.toml` already exists, and a UTF-8 BOM is removed because `ast.parse` rejects it [^initialize-script].
- `_UpdatePyproject` in the tests was generalized to `_Update` so that update behavior is shared by `pyproject.toml` and `__init__.py` tests [^tests].
- Added `TestPackageInit` tests covering preservation of existing content, creation, comment-only files, import placement, boundary cases (statements sharing a line, attached file-level comments, BOM), unattached-comment errors, edits preserved across update, and update conflicts [^tests]. Snapshots were updated [^snapshots].

# Why

Generated packages should expose `__version__` without duplicating the version recorded in `pyproject.toml`. Merging template-provided content into `__init__.py`, rather than overwriting it, keeps the content that uv and the user add while allowing `copier update` to apply later template changes and surface conflicts with user edits, consistent with the existing `pyproject.toml` merge.

[^initialize-script]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/initialize.py.jinja
[^init-additions]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/init_additions.py.jinja
[^tests]: tests/template_test.py
[^snapshots]: tests/__snapshots__/template_test.ambr
