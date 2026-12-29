---
type: Change
title: Add gitignore fragment
description: The generated .gitignore is built from a shared entry plus a project-type-specific gitignore fragment.
tags:
  - fragments
  - gitignore
  - python-uv
  - project-types
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-29T14:07:23Z
sources:
  - id: gitignore-template
    resource: template/.gitignore.jinja.jinja
  - id: none-fragment
    resource: "template/__project_types/{% if project_type == 'none' %}customizations{% endif %}/fragments/gitignore"
  - id: python-uv-fragment
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/fragments/gitignore"
  - id: project-types
    resource: PROJECT_TYPES.md
  - id: snapshots
    resource: tests/__snapshots__/template_test.ambr
---

# Summary

The static `template/.gitignore` was replaced by `template/.gitignore.jinja.jinja`, which keeps the shared `post_generation_instructions.html` entry and appends the new required `gitignore` fragment [^gitignore-template]. The `python-uv` project type uses the fragment to ignore its build, coverage, editor and signing-key artifacts [^python-uv-fragment].

# What changed

- `template/.gitignore` was removed and `template/.gitignore.jinja.jinja` added. The fragment is emitted only when non-empty, so project types without extra entries produce the same `.gitignore` as before [^gitignore-template].
- The `none` project type provides an empty `gitignore` fragment [^none-fragment].
- The `python-uv` project type ignores `.coverage`, `.DS_Store`, `.vscode`, `__pycache__`, `coverage.xml` and `minisign_key.pri` [^python-uv-fragment].
- `gitignore` was added to the required fragments table [^project-types].
- The `.gitignore.fragment` item was removed from `docs/TODO.md`, as the work is complete.
- Snapshots were updated for the new `.gitignore` content [^snapshots].

# Why

Generated python-uv projects produce files that must not be committed, notably the minisign private key created during generation, along with coverage output and Python caches. A fragment lets each project type contribute its own entries without duplicating the shared ones.

[^gitignore-template]: template/.gitignore.jinja.jinja
[^none-fragment]: template/__project_types/{% if project_type == 'none' %}customizations{% endif %}/fragments/gitignore
[^python-uv-fragment]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/fragments/gitignore
[^project-types]: PROJECT_TYPES.md
[^snapshots]: tests/__snapshots__/template_test.ambr
