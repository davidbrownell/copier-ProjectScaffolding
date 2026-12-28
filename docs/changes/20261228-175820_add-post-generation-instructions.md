---
type: Change
title: Add post generation instructions
description: Generates post_generation_instructions.html, a checklist of shared and project type steps to complete after generation, and displays a message that links to it.
tags:
  - post-generation
  - project-types
  - hooks
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-28T17:58:20Z
sources:
  - id: page
    resource: template/post_generation_instructions.html.jinja.jinja
  - id: shared-steps
    resource: template/__post_generation_instructions
  - id: none-steps
    resource: "template/__project_types/{% if project_type == 'none' %}customizations{% endif %}/post_generation_instructions"
  - id: python-uv-steps
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/post_generation_instructions"
  - id: initialize
    resource: template/__tools/initialize.py.jinja
  - id: cleanup
    resource: template/__tools/cleanup.py.jinja
  - id: gitignore
    resource: template/.gitignore
  - id: project-types
    resource: PROJECT_TYPES.md
  - id: tests
    resource: tests/template_test.py
---

# Summary

Generated projects now include `post_generation_instructions.html`, a page that lists the manual steps to complete after generation [^page]. Steps are YAML files supplied by the template and by the selected project type, ordered together by number [^initialize]. When generation finishes, a highlighted message links to the page [^cleanup].

# What changed

- `template/post_generation_instructions.html.jinja.jinja` renders each step as a numbered, collapsible item with a checkbox. Check marks are saved in the browser's local storage, keyed by the repository URL, and a progress line counts completed steps. `<pre>` blocks and `<code>` elements outside titles get copy buttons [^page].
- Shared steps resolve README TODO items, commit the files, and delete the instructions page [^shared-steps].
- The `none` project type adds a step to resolve DEVELOPMENT TODO items [^none-steps].
- The `python-uv` project type adds steps to update `pyproject.toml`, create and save a temporary PyPI token, initialize dependencies, install pre-commit hooks, verify the GitHub Actions workflow, and replace the temporary token with a project-scoped token. Gist token steps render only when `coverage_badge_gist_id` is set, and Minisign private key steps render only when `sign_artifacts` is set [^python-uv-steps].
- `initialize.py` collects steps named `<number>_<name>.yaml`, sorts them numerically, rejects invalid file names and duplicate names, and passes them to the `.jinja` rendering pass as `post_generation_steps` [^initialize].
- `cleanup.py` deletes `__post_generation_instructions` and writes an "ACTION REQUIRED" banner with the page's URI. In a terminal, the banner is highlighted and the URI is an OSC 8 hyperlink [^cleanup].
- The generated `.gitignore` excludes `post_generation_instructions.html` [^gitignore].
- `PROJECT_TYPES.md` documents the step file format, numbering, and the updated generation order [^project-types].
- `docs/TODO.md` no longer lists the post generation instructions, and notes that `CICD_impl.yml` must grant `contents: write` only to the job that creates tags.
- Tests cover step ordering, missing and nested step directories, rendered step content, invalid and duplicate step names, missing titles, and the banner with and without a terminal. `python-uv` snapshots cover every combination of `install_ty`, `sign_artifacts`, a public key, and coverage badges [^tests].

# Why

Generated repositories require manual setup, such as creating tokens and saving GitHub Actions secrets, that copier cannot perform. A checklist page with saved progress lets the user track these steps across sessions, and the banner ensures the page is not missed in copier's output. Steps are separate files rather than conditionals in one template so that each project type can contribute and order its own steps. The step id excludes the number so that renumbering a step does not discard its saved check mark.

[^page]: template/post_generation_instructions.html.jinja.jinja
[^shared-steps]: template/__post_generation_instructions
[^none-steps]: template/__project_types/{% if project_type == 'none' %}customizations{% endif %}/post_generation_instructions
[^python-uv-steps]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/post_generation_instructions
[^initialize]: template/__tools/initialize.py.jinja
[^cleanup]: template/__tools/cleanup.py.jinja
[^gitignore]: template/.gitignore
[^project-types]: PROJECT_TYPES.md
[^tests]: tests/template_test.py
