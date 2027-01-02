---
type: Change
title: Reference GitHub Actions by version tag
description: Replaces the commit SHAs of the actions in the Tests workflow with version tags, which are more readable.
tags: [ci, github-actions]
status: stable
generated:
  by: claude-code/claude-opus-5-6
  at: 2027-01-02T12:21:30-05:00
sources:
  - id: workflow
    resource: ../../.github/workflows/tests.yml
    title: Tests workflow
  - id: setup-uv-tags
    resource: https://github.com/astral-sh/setup-uv/tags
    title: setup-uv tags
---

# Summary

The [Tests workflow](../../.github/workflows/tests.yml) references its actions by version tag instead of commit SHA.

# What changed

| Action | Before | After |
|---|---|---|
| `actions/checkout` | SHA of v7.0.1 | `v7` |
| `astral-sh/setup-uv` | SHA of v10.4.2 | `v10.4.2` |

Each tag referred to the same commit as the SHA it replaced when this change was made.

# Why

Tags are more readable than SHAs, which needed a comment to show the version.

Notable decisions:

- `setup-uv` uses a full version because it does not publish a `v10` tag [^setup-uv-tags].
- A tag can be moved to different code, while a SHA cannot. This was accepted in exchange for readability, including in the `tag` job, which can write to the repository [^workflow].

[^workflow]: Tests workflow
[^setup-uv-tags]: setup-uv tags
