---
type: Change
title: Document required fragments
description: Documents the fragments every project type must define and strips trailing whitespace from fragment content.
tags:
  - project-types
  - fragments
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-28T12:16:08Z
sources:
  - id: project-types
    resource: PROJECT_TYPES.md
  - id: initialize
    resource: template/__tools/initialize.py.jinja
---

# Summary

`PROJECT_TYPES.md` now lists the fragments every project type must define, along with the expected format of each fragment's value [^project-types]. Fragment content has trailing whitespace removed before it is substituted into shared template files [^initialize].

# What changed

- The "Current fragments" table is now a "Required Fragments" section stating that every project type must define each listed fragment [^project-types].
- The table's "Purpose" column is now "Value", describing the format of the content: for `bug_report_environment`, Markdown list items of the form `- <Name>: [e.g. <example>]` appended after the shared `- OS:` item, or an empty file when no additional details are needed [^project-types].
- Step 3 of "Adding a Project Type" links to the new "Required Fragments" section [^project-types].
- `initialize.py` calls `rstrip()` on each fragment's content [^initialize].

# Why

The previous table described each fragment's purpose but not the format of its content, so authors of new project types could not determine what a fragment file must contain or that every fragment is mandatory. Stripping trailing whitespace keeps rendered output independent of whether a fragment file ends with a newline, which editors commonly add, so fragments do not introduce extra blank lines into the generated files.

[^project-types]: PROJECT_TYPES.md
[^initialize]: template/__tools/initialize.py.jinja
