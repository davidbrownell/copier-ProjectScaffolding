---
type: Change
title: Generate copier answers file
description: The template now writes a copier answers file into generated projects, and template tests normalize the machine- and commit-specific answers before snapshot comparison.
tags:
  - copier
  - template
  - testing
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-20T17:04:12Z
sources:
  - id: answers-template
    resource: template/{{_copier_conf.answers_file}}.jinja
  - id: template-tests
    resource: tests/template_test.py
  - id: snapshot
    resource: tests/__snapshots__/template_test.ambr
---

# Summary

Generated projects now include `.copier-answers.yml`, recording the template source, commit, and answers used to generate them.

# What changed

- `template/{{_copier_conf.answers_file}}.jinja` [^answers-template]: new template file that writes a header comment identifying the template, followed by `_copier_answers` rendered as YAML. The file name follows `_copier_conf.answers_file`, so it honors a custom answers file name.
- `tests/template_test.py` [^template-tests]: `_ReadFiles` replaces the values of `_commit` and `_src_path` with `<normalized>`.
- `tests/__snapshots__/template_test.ambr` [^snapshot]: snapshot includes the generated `.copier-answers.yml`.

# Why

Copier requires an answers file in the generated project to support `copier update`, which applies later template changes to existing projects while preserving the original answers. `_commit` and `_src_path` depend on the template checkout location and its current commit, so they are normalized to keep the snapshot stable across machines and commits.

[^answers-template]: template/{{_copier_conf.answers_file}}.jinja
[^template-tests]: tests/template_test.py
[^snapshot]: tests/__snapshots__/template_test.ambr
