---
type: Change
title: Require the release job as a merge status check
description: The python-uv Release job now runs after every upstream job and fails when any of them did not succeed, and a new post-generation instruction directs users to require it via a GitHub ruleset.
tags:
  - python-uv
  - ci-cd
  - post-generation-instructions
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-30T19:22:05Z
sources:
  - id: cicd-impl
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/template/.github/workflows/CICD_impl.yml"
  - id: require-status-check
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/post_generation_instructions/0605_require_status_check.yaml.jinja"
  - id: snapshots
    resource: tests/__snapshots__/template_test.ambr
---

# Summary

The generated python-uv `Release` job aggregates the result of every upstream job, so requiring that single check blocks merging when any part of the workflow fails [^cicd-impl]. A new post-generation instruction walks users through creating the ruleset that requires it [^require-status-check].

# What changed

- `release` now depends on `validate` in addition to `postprocess_coverage`, `python_package`, and `validate_python_package` [^cicd-impl].
- `release` runs with `if: ${{ always() }}` and begins with an `Upstream Jobs Succeeded?` step that exits with an error when any dependency failed, was cancelled, or was skipped [^cicd-impl].
- `0605_require_status_check.yaml.jinja` instructs users to create an active `main` ruleset targeting the default branch that requires the `CI+CD Workflow / Release` check [^require-status-check].
- Snapshots were updated for the workflow and instruction changes [^snapshots].

# Why

GitHub treats a skipped required check as passing. Without `always()`, a failure in an upstream job skips `Release`, which would allow a pull request to merge despite the failure. Making `Release` fail explicitly on any unsuccessful dependency lets one required check represent the entire workflow, which keeps the ruleset configuration to a single entry.

[^cicd-impl]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/template/.github/workflows/CICD_impl.yml
[^require-status-check]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/post_generation_instructions/0605_require_status_check.yaml.jinja
[^snapshots]: tests/__snapshots__/template_test.ambr
