---
type: Change
title: Rename project type additions and template directories
description: The python-uv additions directory is now augmentations, and the project type template directory is now templates.
tags:
  - python-uv
  - project-types
  - refactor
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2027-01-01T19:46:37Z
sources:
  - id: tools-initialize
    resource: template/__tools/initialize.py.jinja-p1
  - id: python-uv-initialize
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/initialize.py.jinja-p1"
  - id: augmentations
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/augmentations/"
  - id: templates
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/templates/"
  - id: project-types
    resource: PROJECT_TYPES.md
  - id: tests
    resource: tests/template_test.py
---

# Summary

Project type template files are read from `templates/` instead of `template/` [^tools-initialize], and the python-uv content merged into `pyproject.toml` and the package `__init__.py` is read from `augmentations/` instead of `additions/` [^python-uv-initialize]. Generated output is unchanged.

# What changed

- Moved the python-uv `additions/` files to `augmentations/` with identical contents [^augmentations].
- Moved the python-uv `template/` files to `templates/` with identical contents [^templates].
- `_CopyProjectTypeTemplate` became `_CopyProjectTypeTemplates` and copies from `templates/` [^tools-initialize].
- `_AugmentPyproject`, `_AugmentPackageInit`, `_MergePythonContent`, and `_MergeTomlContainer` read from `augmentations/` and use matching variable names and comments [^python-uv-initialize].
- `PROJECT_TYPES.md` documents the `templates/` directory [^project-types].
- Test constants and helpers (`_PYPROJECT_AUGMENTATIONS`, `_PACKAGE_INIT_AUGMENTATIONS`, `_ReplaceAugmentations`) and the template files helper use the new names [^tests].

# Why

`augmentations` matches the `_Augment*` functions that consume the files and describes what they do: they are merged into existing files rather than added as new ones. `templates` distinguishes the project type directory from the repository's top-level copier `template/` directory, which the old name shadowed.

[^tools-initialize]: template/__tools/initialize.py.jinja-p1
[^python-uv-initialize]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/initialize.py.jinja-p1
[^augmentations]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/augmentations/
[^templates]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/templates/
[^project-types]: PROJECT_TYPES.md
[^tests]: tests/template_test.py
