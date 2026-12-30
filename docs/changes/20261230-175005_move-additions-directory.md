---
type: Change
title: Move python-uv additions into a directory
description: The python-uv template files merged into pyproject.toml and the package __init__.py now live in an additions directory and are named after the files they augment.
tags:
  - python-uv
  - project-types
  - refactor
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-30T17:50:05Z
sources:
  - id: initialize-script
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/initialize.py.jinja"
  - id: pyproject-additions
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/additions/pyproject.toml.jinja"
  - id: init-additions
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/additions/__init__.py.jinja"
  - id: tests
    resource: tests/template_test.py
---

# Summary

The content merged into generated python-uv projects moved from `pyproject_additions.toml` and `init_additions.py` to `additions/pyproject.toml` [^pyproject-additions] and `additions/__init__.py` [^init-additions]. Behavior is unchanged.

# What changed

- Renamed `pyproject_additions.toml.jinja` to `additions/pyproject.toml.jinja` and `init_additions.py.jinja` to `additions/__init__.py.jinja`; contents are identical [^pyproject-additions] [^init-additions].
- `_AugmentPyproject` and `_AugmentPackageInit` read the additions from the new locations [^initialize-script].
- Test constants referencing the additions templates were updated to the new paths [^tests].

# Why

Grouping the additions in one directory, with each file named after the file it augments, makes the mapping between an addition and its target explicit and keeps the customizations directory organized as more merged files are added.

[^initialize-script]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/initialize.py.jinja
[^pyproject-additions]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/additions/pyproject.toml.jinja
[^init-additions]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/additions/__init__.py.jinja
[^tests]: tests/template_test.py
