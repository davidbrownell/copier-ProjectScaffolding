---
type: Change
title: Use the default branch in python-uv workflows
description: The python-uv GitHub workflows and status check instructions render the default_branch answer instead of a hardcoded main branch.
tags:
  - template
  - python-uv
  - github-actions
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2027-01-01T04:03:29Z
sources:
  - id: cicd
    resource: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/template/.github/workflows/CICD.yml.jinja-p1
  - id: cicd_impl
    resource: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/template/.github/workflows/CICD_impl.yml
  - id: codeql
    resource: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/template/.github/workflows/codeql.yml.jinja-p1
  - id: instructions
    resource: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/post_generation_instructions/0605_require_status_check.yaml.jinja-p1
  - id: tests
    resource: tests/template_test.py
---

# Summary

Generated python-uv projects trigger their `CICD` and `CodeQL` workflows, release, and ruleset instructions on the branch given by the `default_branch` answer rather than on `main`.

# What changed

- `CICD.yml` filters `push` and `pull_request` events on the quoted `default_branch` value [^cicd].
- The `Release` step in `CICD_impl.yml` compares `github.ref` to the repository's default branch from `github.event.repository.default_branch` instead of `refs/heads/main`; the file is not rendered by Jinja, so it cannot use `default_branch` [^cicd_impl].
- `codeql.yml` became `codeql.yml.jinja-p1` so its branch filters render `default_branch`; the GitHub expressions in its jobs are wrapped in `{% raw %}` [^codeql].
- The status check post-generation instructions name the ruleset and target branch after `default_branch` [^instructions].
- `test_WorkflowBranchFilters` loads the rendered workflows with PyYAML (new dev dependency) and verifies that branch names YAML would otherwise load as a float or bool (`1.10`, `true`) survive as strings; the custom values generation snapshot sets `default_branch` to `release/v1.x` [^tests].

# Why

The `default_branch` question was asked and used elsewhere, but the python-uv workflows hardcoded `main`. Projects with a different default branch would never run CI on pull requests or pushes, and would never release. Quoting the rendered value prevents YAML from converting numeric or boolean-looking branch names into non-string values that GitHub Actions would not match.

[^cicd]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/template/.github/workflows/CICD.yml.jinja-p1
[^cicd_impl]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/template/.github/workflows/CICD_impl.yml
[^codeql]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/template/.github/workflows/codeql.yml.jinja-p1
[^instructions]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/post_generation_instructions/0605_require_status_check.yaml.jinja-p1
[^tests]: tests/template_test.py
