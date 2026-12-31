---
type: Change
title: Ignore python build artifacts in generated python-uv projects
description: The python-uv gitignore fragment now ignores build/, dist/, wheels/, and *.egg-info/, and the README signed-artifacts sentence is no longer split across two lines.
tags:
  - python-uv
  - gitignore
  - readme
  - generation
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-31T19:38:14Z
sources:
  - id: gitignore
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/fragments/gitignore"
  - id: readme
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/fragments/readme_installation.jinja"
  - id: snapshots
    resource: tests/__snapshots__/template_test.ambr
  - id: todo
    resource: docs/TODO.md
---

# Summary

Generated python-uv projects now ignore the directories produced by building packages, and the README's signed-artifacts paragraph renders as a single line [^gitignore] [^readme].

# What changed

- The python-uv `gitignore` fragment adds `build/`, `dist/`, `wheels/`, and `*.egg-info/` [^gitignore].
- The `Verifying Signed Artifacts` sentence in `readme_installation.jinja` was joined onto one line [^readme].
- Snapshots were updated to reflect both changes [^snapshots].
- The two corresponding items were removed from `docs/TODO.md` [^todo].

# Why

Building a python-uv project (`uv build`, setuptools) writes `build/`, `dist/`, `wheels/`, and `*.egg-info/` into the working tree; without ignore rules these artifacts appear as untracked files and can be committed by accident. The README sentence contained a hard line break that is inconsistent with the other single-line paragraphs in the template and can render as a break in some Markdown viewers.

[^gitignore]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/fragments/gitignore
[^readme]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/fragments/readme_installation.jinja
[^snapshots]: tests/__snapshots__/template_test.ambr
[^todo]: docs/TODO.md
