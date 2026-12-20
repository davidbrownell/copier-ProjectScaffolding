---
type: Change
title: Add project metadata questions and community files
description: The template asks for project type, author, GitHub, and license information, and uses the answers to generate community health files, a license, and project type-specific content.
tags:
  - copier
  - template
  - license
  - testing
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-20T18:35:18Z
sources:
  - id: copier-config
    resource: copier.yml
  - id: slugify
    resource: extensions/slugify.py
  - id: licenses
    resource: template/__licenses/
  - id: project-types
    resource: template/__project_types/
  - id: tools
    resource: template/__tools/
  - id: community-files
    resource: template/
  - id: template-tests
    resource: tests/template_test.py
  - id: slugify-tests
    resource: tests/slugify_test.py
---

# Summary

Generated projects now contain community health files, GitHub issue and pull request templates, and an optional license, populated from new questions about the project type, author, GitHub repository, and license. The placeholder `hello.py` is removed.

# What changed

- `copier.yml` [^copier-config]:
  - New questions: `project_type` (`none`, `python`), `author_name`, `author_email`, `github_host`, `github_username`, `github_repo_name` (defaults to the slugified project name), and `license` (`Apache-2.0`, `BSD-3-Clause-Clear`, `BSL-1.0`, `GPL-3.0-or-later`, `MIT`, or none; defaults to `MIT`). Each free-form question has a validator.
  - Hidden computed value `github_url`, built from the host, user name, and repository name.
  - Project type-specific questions are included from `template/__project_types/*/copier.yml` after the common questions.
  - `_tasks` run initialization, license post-processing, and cleanup after generation, then delete `__tools`.
  - `_jinja_extensions` registers `copier_templates_extensions` and the `slugify`, `pythonpackageify`, and `strictpythonpackageify` filters.
- `extensions/slugify.py` [^slugify]: Jinja filters derived from Django's `slugify`, differing in separator and case handling.
- `template/__licenses/` [^licenses]: license texts rendered with the author name and current year; `postprocess.py` moves the selected license to `LICENSE` and writes nothing when no license is selected.
- `template/__project_types/` [^project-types]: one directory per project type, holding optional `copier.yml`, `initialize.py`, and `cleanup.py` extension points.
- `template/__tools/` [^tools]: `initialize.py` and `cleanup.py` run the selected project type's hooks when present; `cleanup.py` then removes `__licenses` and `__project_types`.
- Community files [^community-files]: `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, `GOVERNANCE.md`, `MAINTAINERS.md`, `SECURITY.md`, and `.github` issue and pull request templates. `CONTRIBUTING.md` and `SECURITY.md` link to the repository through `github_url`.
- `template/hello.py.jinja`: removed.
- `pyproject.toml`: adds the `copier-templates-extensions` dependency.
- Tests [^template-tests] [^slugify-tests]: cover required questions, validator acceptance and rejection, `github_url` composition, each license, project type selection and removal of generation-only directories, and the slugify filters. The snapshot test selects no license, because license text contains the current year.

# Why

The template previously generated only a placeholder script. Collecting author, repository, and license information once at generation time allows the standard files expected of an open source GitHub repository to be produced already filled in. The project type questions and hook directories establish where language-specific scaffolding, beginning with Python, will be added without changing the common template.

[^copier-config]: copier.yml
[^slugify]: extensions/slugify.py
[^licenses]: template/__licenses/
[^project-types]: template/__project_types/
[^tools]: template/__tools/
[^community-files]: template/
[^template-tests]: tests/template_test.py
[^slugify-tests]: tests/slugify_test.py
