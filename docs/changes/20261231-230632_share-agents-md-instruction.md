---
type: Change
title: Share a tool-agnostic AGENTS.md instruction
description: The AGENTS.md post-generation step moved from per-project-type customizations to the shared instructions and no longer prescribes a specific command for creating the file.
tags:
  - post-generation
  - instructions
  - agents
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-31T23:06:32Z
sources:
  - id: agents
    resource: template/__post_generation_instructions/0350_add_agents_md.yaml
  - id: tests
    resource: tests/template_test.py
  - id: snapshots
    resource: tests/__snapshots__/template_test.ambr
---

# Summary

Every generated project receives a single, shared instruction to add `AGENTS.md`, without a prescribed command for creating it.

# What changed

- The `add_agents_md` step lives in the shared post-generation instructions instead of being duplicated in the `none` and `python-uv` customizations [^agents].
- The step no longer instructs users to run `uvx robotter render` against a project-type-specific source [^agents].
- The test covering projects without project-type steps now expects `add_agents_md` [^tests]; snapshots drop the removed command [^snapshots].

# Why

Users create `AGENTS.md` with whatever tool and content they prefer, so the instruction is tool-agnostic. Without a project-type-specific command, the per-type copies were identical, so a single shared step removes the duplication.

[^agents]: template/__post_generation_instructions/0350_add_agents_md.yaml
[^tests]: tests/template_test.py
[^snapshots]: tests/__snapshots__/template_test.ambr
