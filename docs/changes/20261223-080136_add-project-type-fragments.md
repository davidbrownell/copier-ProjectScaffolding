---
type: Change
title: Add project type fragments and Python project questions
description: Adds a second rendering pass that inserts project-type-specific fragments into shared template files, uses it to render the GitHub bug report template, and adds the questions asked for the `python` project type.
tags:
  - copier
  - template
  - project-types
  - fragments
  - python
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-23T08:01:36Z
sources:
  - id: copier
    resource: copier.yml
  - id: initialize
    resource: template/__tools/initialize.py.jinja
  - id: bug-report
    resource: template/.github/ISSUE_TEMPLATE/bug_report.md.jinja.jinja
  - id: none-fragment
    resource: "template/__project_types/none/{% if project_type == 'none' %}fragments{% endif %}/bug_report_environment"
  - id: python-fragment
    resource: "template/__project_types/python/{% if project_type == 'python' %}fragments{% endif %}/bug_report_environment.jinja"
  - id: python-copier
    resource: template/__project_types/python/copier.yml
  - id: python-excluded
    resource: template/__project_types/python/excluded_directories
  - id: sort-extension
    resource: extensions/sort_python_versions.py
  - id: extensions-init
    resource: extensions/__init__.py
  - id: custom-project-types
    resource: CUSTOM_PROJECT_TYPES.md
  - id: template-test
    resource: tests/template_test.py
  - id: sort-test
    resource: tests/sort_python_versions_test.py
  - id: snapshot
    resource: tests/__snapshots__/template_test.ambr
  - id: todo
    resource: docs/TODO.md
---

# Summary

Shared template files can now contain content supplied by the selected project type ("fragments"). The first use is `.github/ISSUE_TEMPLATE/bug_report.md` [^bug-report], whose environment section is filled in per project type. The `python` project type now asks its own questions [^python-copier].

# What changed

- `template/__tools/initialize.py.jinja` [^initialize]: after the project type's `initialize.py` runs, every file in the project type's `fragments` directory is loaded, and every `.jinja` file in the generated project is rendered with those fragments and then renamed without the suffix.
  - The pass uses `{{{ }}}` as its variable delimiter so copier-rendered files can carry expressions through to this pass, and uses `StrictUndefined` so a missing fragment is an error.
  - `__project_types`, `__tools`, `.git`, and any directories listed in the project type's `excluded_directories` file are pruned from the walk.
  - A missing fragments directory raises an error.
- `template/.github/ISSUE_TEMPLATE/bug_report.md.jinja.jinja` [^bug-report]: new bug report template that inserts the `bug_report_environment` fragment.
- Fragments: `none` provides an empty `bug_report_environment` [^none-fragment]; `python` provides Python version and package version lines [^python-fragment].
- `template/__project_types/python/copier.yml` [^python-copier]: added `python_package_name`, `python_versions`, `coverage_badge_gist_id`, `coverage_badge_gist_username`, `sign_artifacts`, `sign_artifacts_public_key` (hidden), and `install_ty`, all conditioned on `project_type == 'python'`.
- `template/__project_types/python/excluded_directories` [^python-excluded]: excludes `.venv`.
- `extensions/sort_python_versions.py` [^sort-extension]: new `sortpythonversions` Jinja filter that parses the comma-delimited `python_versions` answer and sorts it numerically, newest first, preserving original spelling. Registered in `copier.yml` [^copier].
- `extensions/__init__.py` [^extensions-init]: makes `extensions` a package so the filter can be imported by tests; the `INP001` suppression in `extensions/slugify.py` was removed accordingly.
- `CUSTOM_PROJECT_TYPES.md` [^custom-project-types]: new guide describing how to add a project type, its questions, fragments, hooks, and excluded directories.
- `docs/TODO.md` [^todo]: removed the bug report item.
- Tests [^template-test] [^sort-test] [^snapshot]:
  - Generation tests are parametrized over every directory in `template/__project_types`, so new project types are covered automatically.
  - Added tests for the Python questions (defaults, validation, visibility), the fragment pass (exclusions, missing fragments root, undefined fragment, nested directories ignored), and the version sort filter.
  - Snapshots updated for the bug report and per-project-type output.

# Why

Some generated files are shared by all project types but need details that only a specific project type knows (for example, the Python versions to list in a bug report). Copier alone renders every file with a single set of answers and has no mechanism for a project type to contribute content to a shared file. A second rendering pass driven by per-project-type fragment files keeps shared templates in one place while letting each project type supply its own content.

Excluded directories exist because the pass walks the entire generated project; on `copier update` that can include large trees such as `.venv`, which are slow to walk and may contain unrelated `.jinja` files that must not be rendered.

The Python questions collect the values that later Python-specific template content (package layout, CI, coverage badges, artifact signing, type checking) will need.

[^copier]: copier.yml
[^initialize]: template/__tools/initialize.py.jinja
[^bug-report]: template/.github/ISSUE_TEMPLATE/bug_report.md.jinja.jinja
[^none-fragment]: template/__project_types/none/{% if project_type == 'none' %}fragments{% endif %}/bug_report_environment
[^python-fragment]: template/__project_types/python/{% if project_type == 'python' %}fragments{% endif %}/bug_report_environment.jinja
[^python-copier]: template/__project_types/python/copier.yml
[^python-excluded]: template/__project_types/python/excluded_directories
[^sort-extension]: extensions/sort_python_versions.py
[^extensions-init]: extensions/__init__.py
[^custom-project-types]: CUSTOM_PROJECT_TYPES.md
[^template-test]: tests/template_test.py
[^sort-test]: tests/sort_python_versions_test.py
[^snapshot]: tests/__snapshots__/template_test.ambr
[^todo]: docs/TODO.md
