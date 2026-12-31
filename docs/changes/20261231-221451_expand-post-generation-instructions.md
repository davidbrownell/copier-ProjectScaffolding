---
type: Change
title: Expand post-generation instructions
description: Post-generation instructions now give step-by-step guidance for resolving TODO items, add steps to create AGENTS.md and to remove uv init sample content, and point to project.description in pyproject.toml.
tags:
  - post-generation
  - instructions
  - python-uv
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-31T22:14:51Z
sources:
  - id: readme
    resource: template/__post_generation_instructions/0300_resolve_readme_todos.yaml
  - id: development
    resource: "template/__project_types/{% if project_type == 'none' %}customizations{% endif %}/post_generation_instructions/0301_resolve_development_todos.yaml"
  - id: agents-none
    resource: "template/__project_types/{% if project_type == 'none' %}customizations{% endif %}/post_generation_instructions/0350_add_agents_md.yaml"
  - id: pyproject
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/post_generation_instructions/0301_update_pyproject.yaml"
  - id: uv-init
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/post_generation_instructions/0302_remove_uv_init_content.yaml.jinja"
  - id: agents-python-uv
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/post_generation_instructions/0350_add_agents_md.yaml"
  - id: snapshots
    resource: tests/__snapshots__/template_test.ambr
  - id: todo
    resource: docs/TODO.md
---

# Summary

Post-generation instructions are more actionable: TODO resolution steps match the `pyproject.toml` step's format, and new steps cover creating `AGENTS.md` and removing `uv init` sample content.

# What changed

- The README and DEVELOPMENT TODO steps now state what replaces the TODO items and list the steps to do so, matching the format of the `pyproject.toml` step [^readme] [^development].
- The `pyproject.toml` step names `project.description` as an example value to update and drops the note about `copier update` conflicts [^pyproject].
- python-uv projects gain a step to delete the `uv init` sample block from `src/<package>/__init__.py` [^uv-init].
- Both project types gain a step to render `AGENTS.md` with `uvx robotter render`, using a project-type-specific instruction source [^agents-none] [^agents-python-uv].
- Snapshots reflect the new instructions [^snapshots]; the completed items are removed from the TODO list [^todo].

# Why

The previous instructions stated what to do without saying how, were inconsistent in format, and omitted cleanup and setup steps that every generated project needs. Covering these steps reduces the manual work left undiscovered after generation.

[^readme]: template/__post_generation_instructions/0300_resolve_readme_todos.yaml
[^development]: template/__project_types/{% if project_type == 'none' %}customizations{% endif %}/post_generation_instructions/0301_resolve_development_todos.yaml
[^agents-none]: template/__project_types/{% if project_type == 'none' %}customizations{% endif %}/post_generation_instructions/0350_add_agents_md.yaml
[^pyproject]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/post_generation_instructions/0301_update_pyproject.yaml
[^uv-init]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/post_generation_instructions/0302_remove_uv_init_content.yaml.jinja
[^agents-python-uv]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/post_generation_instructions/0350_add_agents_md.yaml
[^snapshots]: tests/__snapshots__/template_test.ambr
[^todo]: docs/TODO.md
