---
type: Change
title: Conditionally render project type directories
description: Moves the project type condition from the fragments directory to the project type directory, which renders as __project_types/customizations, and renders fragments in generation directories.
tags:
  - project-types
  - fragments
  - hooks
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-28T13:02:30Z
sources:
  - id: project-types
    resource: PROJECT_TYPES.md
  - id: initialize
    resource: template/__tools/initialize.py.jinja
  - id: cleanup
    resource: template/__tools/cleanup.py.jinja
  - id: tests
    resource: tests/template_test.py
---

# Summary

Each project type directory is now named `{% if project_type == '<project_type>' %}customizations{% endif %}`, so copier renders only the selected type's directory, and always as `__project_types/customizations` [^project-types]. The generation scripts locate the selected type at that fixed path, and the fragment pass now renders `.jinja` files in `__project_types` and `__tools` [^initialize] [^cleanup].

# What changed

- `none` and `python-uv` moved from `__project_types/<project_type>/` to `__project_types/{% if project_type == '<project_type>' %}customizations{% endif %}/`; the `fragments` directory inside each is no longer conditional [^project-types].
- `initialize.py` and `cleanup.py` resolve the project type root as `__project_types/customizations` instead of `__project_types/{{project_type}}` [^initialize] [^cleanup].
- The fragment pass excludes only `.git`; `__project_types` and `__tools` are walked so that files a hook moves into place can use fragments [^initialize].
- `PROJECT_TYPES.md` documents the new directory naming convention, the updated steps for adding a project type, and the updated exclusion rules [^project-types].
- Tests derive project types from the condition in each directory name, and new tests verify that every directory follows the naming convention, that only the selected type's files are rendered, that a missing project type root raises an error, and that fragments render in generation directories [^tests].

# Why

Previously only the `fragments` directory was conditional, so copier rendered every other file in every project type's directory, including files that use answers only the selected type defines. Making the whole directory conditional limits rendering to the selected type, and a fixed rendered name removes the need for the generation scripts to know the type's directory name. Walking the generation directories allows hook-provided files to use fragments before being moved into the generated project.

[^project-types]: PROJECT_TYPES.md
[^initialize]: template/__tools/initialize.py.jinja
[^cleanup]: template/__tools/cleanup.py.jinja
[^tests]: tests/template_test.py
