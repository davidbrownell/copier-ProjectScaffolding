---
type: Change
title: Prefix fragment variables with frag_
description: Fragments are exposed to the second rendering pass as frag_<name>, so a fragment name cannot collide with other variables passed to that pass.
tags:
  - template
  - fragments
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2027-01-01T00:55:27Z
sources:
  - id: initialize
    resource: template/__tools/initialize.py.jinja-p1
  - id: templates
    resource: template/
  - id: docs
    resource: PROJECT_TYPES.md
  - id: tests
    resource: tests/template_test.py
---

# Summary

The fragment pass exposes each fragment as `frag_<name>` instead of `<name>`, so fragment names no longer share a namespace with the other variables the pass provides.

# What changed

- `initialize.py` stores each fragment under the key `frag_<fragment file name>` [^initialize].
- Shared template files reference `frag_bug_report_environment`, `frag_gitignore`, `frag_development_enlistment_steps`, `frag_development_activities`, `frag_readme_badges`, and `frag_readme_installation` [^templates].
- `PROJECT_TYPES.md` documents the `frag_` prefix and the reason for it [^docs].
- `test_FragmentsApplied` is parametrized with a fragment named `post_generation_steps` to verify that it no longer collides [^tests].

# Why

The fragment pass renders with `template.render(**fragments, post_generation_steps=...)`. A fragment named `post_generation_steps`, or any name matching a future variable of that pass, raised a duplicate keyword argument error or replaced the variable. A prefix keeps the fragment namespace separate.

[^initialize]: template/__tools/initialize.py.jinja-p1
[^templates]: template/
[^docs]: PROJECT_TYPES.md
[^tests]: tests/template_test.py
