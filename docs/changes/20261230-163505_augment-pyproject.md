---
type: Change
title: Augment pyproject.toml
description: Generated python-uv projects merge template-provided settings into the pyproject.toml created by uv init.
tags:
  - pyproject
  - python-uv
  - project-types
  - tomlkit
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-30T16:35:05Z
sources:
  - id: initialize-script
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/initialize.py.jinja"
  - id: pyproject-additions
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/pyproject_additions.toml.jinja"
  - id: update-instructions
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/post_generation_instructions/0301_update_pyproject.yaml"
  - id: tests
    resource: tests/template_test.py
  - id: snapshots
    resource: tests/__snapshots__/template_test.ambr
  - id: dependencies
    resource: pyproject.toml
  - id: agents
    resource: AGENTS.md
---

# Summary

The python-uv initialization script merges `pyproject_additions.toml` into the project's `pyproject.toml` after `uv init` and dev dependencies are applied, then runs `uv lock` [^initialize-script]. The additions provide version, Python requirements, classifiers, license, project URLs, pytest, ruff and uv build-backend settings [^pyproject-additions].

# What changed

- Added `pyproject_additions.toml.jinja`, rendered from the selected Python versions, license, GitHub URL and package name [^pyproject-additions].
- Added `_AugmentPyproject` to the initialization script. It uses `tomlkit` to merge the additions, replacing existing values instead of duplicating them so that the merge can be repeated on `copier update` [^initialize-script].
- Tables and attributes are normalized into sorted order, and out-of-order tables (such as `[tool.a]`, `[project]`, `[tool.b]`) are combined first because `tomlkit` exposes them as copies that cannot be updated [^initialize-script].
- Comments in the additions describe the item above them and move with it; a comment with no preceding item raises an error instead of being lost [^initialize-script].
- `uv lock` runs after the merge so that values recorded in `uv.lock` (such as `requires-python`) do not appear as changes after `copier update` [^initialize-script].
- The post-generation instructions note that `copier update` keeps manual edits to `pyproject.toml` and reports a conflict when the template changes the same value [^update-instructions].
- Added `tomlkit` as a dependency [^dependencies].
- Added `TestPyproject` tests covering preservation of existing content and comments, out-of-order tables, the leading-comment error, edits preserved across update, and update conflicts, plus a license-rendering generation case [^tests]. Snapshots were updated [^snapshots].
- Removed the `.pyproject.fragment` item from `docs/TODO.md`, as the work is complete.
- Updated `AGENTS.md` to python_development guidelines version 0.12.0, which replaces the private-functionality rule with a Code Organization section [^agents].

# Why

`uv init` produces a minimal `pyproject.toml` that lacks the metadata and tool configuration expected of generated projects. Merging template-provided settings, rather than overwriting the file, keeps the content that uv and the user add while allowing `copier update` to apply later template changes and surface conflicts with user edits.

[^initialize-script]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/initialize.py.jinja
[^pyproject-additions]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/pyproject_additions.toml.jinja
[^update-instructions]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/post_generation_instructions/0301_update_pyproject.yaml
[^tests]: tests/template_test.py
[^snapshots]: tests/__snapshots__/template_test.ambr
[^dependencies]: pyproject.toml
[^agents]: AGENTS.md
