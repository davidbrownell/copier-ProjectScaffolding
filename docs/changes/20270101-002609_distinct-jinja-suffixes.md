---
type: Change
title: Use distinct suffixes for both rendering passes
description: copier renders files ending in .jinja-p1 and the fragment pass renders files ending in .jinja-p2, so .jinja files that belong to the generated project are copied verbatim.
tags:
  - copier
  - template
  - fragments
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2027-01-01T00:26:09Z
sources:
  - id: copier
    resource: copier.yml
  - id: initialize
    resource: template/__tools/initialize.py.jinja-p1
  - id: docs
    resource: PROJECT_TYPES.md
  - id: tests
    resource: tests/template_test.py
---

# Summary

The copier pass and the fragment pass each use their own template suffix (`.jinja-p1` and `.jinja-p2`) instead of sharing `.jinja`, so neither pass renders `.jinja` files that the generated project owns.

# What changed

- `copier.yml` sets `_templates_suffix: .jinja-p1` [^copier].
- Template files are renamed: `.jinja` becomes `.jinja-p1`, and `.jinja.jinja` becomes `.jinja-p2.jinja-p1` [^copier].
- The fragment pass in `initialize.py` renders only files ending in `.jinja-p2` [^initialize].
- `PROJECT_TYPES.md` documents the new suffixes for fragments, post generation steps, template files, hooks, and excluded directories [^docs].
- Tests use the new suffixes, and `test_JinjaFileCopied` verifies that a `.jinja` file containing expressions for both passes is copied unchanged [^tests].

# Why

Both passes previously treated every `.jinja` file as a template. A generated project that contains its own `.jinja` files, such as this template's source when the template is applied to itself, had those files rendered or rejected with undefined-variable errors. Distinct suffixes limit each pass to files the template owns.

[^copier]: copier.yml
[^initialize]: template/__tools/initialize.py.jinja-p1
[^docs]: PROJECT_TYPES.md
[^tests]: tests/template_test.py
