---
type: Change
title: Generate minisign key pair
description: The python-uv project type generates a minisign key pair during copy when sign_artifacts is set, replacing the never-populated sign_artifacts_public_key question.
tags:
  - python-uv
  - minisign
  - hooks
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-28T20:00:31Z
sources:
  - id: initialize
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/initialize.py.jinja"
  - id: copier
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/copier.yml"
  - id: readme-installation
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/fragments/readme_installation.jinja"
  - id: project-types
    resource: PROJECT_TYPES.md
  - id: pyproject
    resource: pyproject.toml
  - id: tests
    resource: tests/template_test.py
---

# Summary

When `sign_artifacts` is set, `python-uv` projects now receive `minisign_key.pub` and `minisign_key.pri` during `copier copy` [^initialize]. The hidden `sign_artifacts_public_key` question is removed, and the README's signed artifact section depends on `sign_artifacts` instead [^copier] [^readme-installation].

# What changed

- A new `python-uv` `initialize.py` hook generates the key pair with `py-minisign` through `uvx`. It runs only when `COPIER_OPERATION` is `copy` and neither key file exists. Output is reported through `DoneManager`, and when generation fails, `uvx` output is displayed and the hook exits with its return code so that copier stops [^initialize].
- `sign_artifacts_public_key` is removed from the `python-uv` questions [^copier].
- The "Verifying Signed Artifacts" README section renders when `sign_artifacts` is set [^readme-installation].
- `PROJECT_TYPES.md` explains that hooks also run in temporary renders during `copier update`, and that hooks that create non-deterministic files must check `COPIER_OPERATION`. The example of a hidden computed question now refers to `github_url` [^project-types].
- `dbrownell-common` is added as a dependency [^pyproject].
- `docs/TODO.md` no longer lists README, DEVELOPMENT, and post generation instruction updates.
- Tests cover key generation, preservation of an existing public or private key, and an update after the private key is moved out of the repository that leaves the public key and working tree unchanged. Key contents are normalized in snapshots, and the `python-uv` snapshot matrix drops the public key dimension [^tests].

# Why

`sign_artifacts_public_key` was never populated, so the README's verification section never rendered and users had to create keys manually. Generating keys in a hook produces them at generation time. The hook is limited to `copy` because `copier update` also runs hooks in temporary renders of the old and new template versions; a key generated there would differ from the project's key and be applied as a diff. The private key is checked as well because the public key may not have been committed yet.

`DoneManager` keeps the hook's output consistent with other generation steps. `dbrownell-common` is available to hooks because the template is run through `uv run scripts/run.py`, which uses this repository's environment.

[^initialize]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/initialize.py.jinja
[^copier]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/copier.yml
[^readme-installation]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/fragments/readme_installation.jinja
[^project-types]: PROJECT_TYPES.md
[^pyproject]: pyproject.toml
[^tests]: tests/template_test.py
