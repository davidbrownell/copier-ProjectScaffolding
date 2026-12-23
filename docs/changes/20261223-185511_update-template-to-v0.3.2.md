---
type: Change
title: Update repository files from template v0.3.2
description: Re-applies the template to this repository at `v0.3.2`, adding the bug report issue template and picking up the "skill sets" typo fix.
tags:
  - copier
  - template
  - community-files
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-23T18:55:11Z
sources:
  - id: answers
    resource: .copier-answers.yml
  - id: bug-report
    resource: .github/ISSUE_TEMPLATE/bug_report.md
  - id: code-of-conduct
    resource: CODE_OF_CONDUCT.md
---

# Summary

The repository's own generated files now match template version `v0.3.2` [^answers] instead of `v0.1.0`.

# What changed

- `.copier-answers.yml` [^answers]: `_commit` changed from `v0.1.0` to `v0.3.2`.
- `.github/ISSUE_TEMPLATE/bug_report.md` [^bug-report]: added. It is rendered from `template/.github/ISSUE_TEMPLATE/bug_report.md.jinja.jinja` with the `none` project type's empty `bug_report_environment` fragment.
- `CODE_OF_CONDUCT.md` [^code-of-conduct]: corrected "skillsets" to "skill sets".

# Why

The repository applies the template to itself so its community files stay consistent with what the template generates. Template changes made since `v0.1.0` were not reflected in the repository until the template was re-applied.

[^answers]: .copier-answers.yml
[^bug-report]: .github/ISSUE_TEMPLATE/bug_report.md
[^code-of-conduct]: CODE_OF_CONDUCT.md
