---
type: Change
title: Fail merge status checks when upstream jobs fail
description: The gating steps in the repository's and the python-uv template's CICD workflows now always run and evaluate upstream results in the shell, so a failed upstream job fails the required status check instead of skipping the step.
tags:
  - ci-cd
  - github-actions
  - python-uv
  - generation
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-31T17:51:29Z
sources:
  - id: repo-cicd
    resource: .github/workflows/CICD_impl.yml
  - id: python-uv-cicd
    resource: "template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/template/.github/workflows/CICD_impl.yml"
  - id: tools-cleanup
    resource: template/__tools/cleanup.py.jinja
  - id: tests
    resource: tests/template_test.py
  - id: snapshots
    resource: tests/__snapshots__/template_test.ambr
  - id: todo
    resource: docs/TODO.md
---

# Summary

The steps that gate merging on upstream job results no longer use a step-level `if:` to decide whether to fail; they always run and test the upstream result in the shell [^repo-cicd] [^python-uv-cicd].

# What changed

- In the repository's `CICD_impl.yml`, the `Validation Succeeded?` step passes `needs.validate.result != 'success'` through the `VALIDATION_FAILED` environment variable and fails unless it is `false` [^repo-cicd].
- In the python-uv template's `CICD_impl.yml`, the `Upstream Jobs Succeeded?` step does the same with `UPSTREAM_FAILED`, and the `release` job's `needs` list was wrapped onto its own line [^python-uv-cicd] [^snapshots].
- `_RemoveGenerationDirectories` in `__tools/cleanup.py` was renamed to `_RemoveGeneratedDirectories`, and its output now reads `Removing generated directories...` [^tools-cleanup].
- `test_CleanupWarning` now asserts that directory removal still runs after a hook warning [^tests].
- `docs/TODO.md` was added to track outstanding template work [^todo].

# Why

A step-level `if:` without a status function is implicitly combined with `success()`, which evaluates to false once an upstream job has failed. The step that was meant to fail the job was therefore skipped, the job reported success, and the required status check passed despite the failure. Evaluating the condition inside `run:` removes the implicit `success()` so the job fails whenever an upstream job did not succeed.

[^repo-cicd]: .github/workflows/CICD_impl.yml
[^python-uv-cicd]: template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/template/.github/workflows/CICD_impl.yml
[^tools-cleanup]: template/__tools/cleanup.py.jinja
[^tests]: tests/template_test.py
[^snapshots]: tests/__snapshots__/template_test.ambr
[^todo]: docs/TODO.md
