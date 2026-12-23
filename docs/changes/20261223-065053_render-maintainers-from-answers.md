---
type: Change
title: Render MAINTAINERS.md from template answers
description: Converts `template/MAINTAINERS.md` into a Jinja template whose maintainer table is populated from the `author_name` and `github_username` answers, and rejects author names containing line breaks.
tags:
  - copier
  - template
  - maintainers
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-23T06:50:53Z
sources:
  - id: copier
    resource: copier.yml
  - id: maintainers
    resource: template/MAINTAINERS.md.jinja
  - id: code-of-conduct
    resource: template/CODE_OF_CONDUCT.md
  - id: template-test
    resource: tests/template_test.py
  - id: snapshot
    resource: tests/__snapshots__/template_test.ambr
---

# Summary

Generated projects now list the actual author as the maintainer in `MAINTAINERS.md` [^maintainers] instead of the placeholder Alice/Bob/Carol entries.

# What changed

- `template/MAINTAINERS.md` was renamed to `template/MAINTAINERS.md.jinja` [^maintainers]. The maintainer table contains a single row built from `author_name` and `github_username`; `|` characters in `author_name` are escaped as `\|` so they do not split the Markdown table cell.
- `copier.yml` [^copier]: the `author_name` validator also rejects values containing `\r` or `\n`, since a line break would break the table row.
- `template/CODE_OF_CONDUCT.md` [^code-of-conduct]: corrected "skillsets" to "skill sets".
- `tests/template_test.py` [^template-test]:
  - Added a test verifying a `|` in `author_name` is escaped in the maintainer table.
  - Added invalid `author_name` cases containing `\n` and `\r`.
  - Template generation (both the `copier` API call and the `run.py copy` end-to-end test) passes `vcs_ref="HEAD"`.
- `tests/__snapshots__/template_test.ambr` [^snapshot]: updated for the rendered maintainer table and the typo fix.

# Why

The placeholder maintainer list was copied verbatim into every generated project and had to be edited by hand. Rendering it from answers already collected by the template produces a correct file at generation time.

The tests needed `vcs_ref="HEAD"` because, without an explicit ref, `copier` renders the template from the latest git tag rather than the working tree, so template changes such as the new `.jinja` file were not exercised by the tests.

[^copier]: copier.yml
[^maintainers]: template/MAINTAINERS.md.jinja
[^code-of-conduct]: template/CODE_OF_CONDUCT.md
[^template-test]: tests/template_test.py
[^snapshot]: tests/__snapshots__/template_test.ambr
