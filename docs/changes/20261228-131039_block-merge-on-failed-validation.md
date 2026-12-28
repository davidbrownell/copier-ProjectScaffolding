---
type: Change
title: Block merge on failed validation
description: Runs the release job even when validation fails so that a failed validation fails the required check, and normalizes Windows newlines in a post generation test.
tags:
  - ci
  - tests
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-28T18:10:39Z
sources:
  - id: workflow
    resource: .github/workflows/CICD_impl.yml
  - id: tests
    resource: tests/template_test.py
---

# Summary

The `release` job now always runs and fails when the `validate` job did not succeed [^workflow]. The post generation banner test now passes on Windows [^tests].

# What changed

- The `release` job in `CICD_impl.yml` runs with `if: ${{ always() }}` and begins with a "Validation Succeeded?" step that exits with an error when `needs.validate.result` is not `success` [^workflow].
- `test_ActionRequiredMessage` replaces `\r\n` with `\n` in captured stdout before searching for the expected banner [^tests].

# Why

GitHub treats a skipped required check as passing. When `validate` failed, the dependent `release` job was skipped, so a pull request with failing validation could still be merged. Running `release` unconditionally and failing it explicitly turns a failed validation into a failed required check.

Windows translates `\n` to `\r\n` when writing to stdout, so the multi-line banner never matched the expected string and the test failed in the Windows validation job.

[^workflow]: .github/workflows/CICD_impl.yml
[^tests]: tests/template_test.py
