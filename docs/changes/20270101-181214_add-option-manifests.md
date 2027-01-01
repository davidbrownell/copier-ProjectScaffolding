---
type: Change
title: Load Option manifests and find Valid Combinations
description: Adds the code that loads and checks each Option's manifest, finds the Options in a directory, and decides which Combinations of them are valid.
tags: [options, manifests, validation]
status: stable
generated:
  by: claude-code/claude-opus-5-6
  at: 2027-01-01T18:12:14-05:00
sources:
  - id: plan
    resource: ../IMPLEMENTATION_PLAN.md
    title: copier-ProjectScaffolding implementation plan
  - id: architecture
    resource: ../ARCHITECTURE.md
    title: copier-ProjectScaffolding architecture
  - id: options
    resource: ../../src/copier_projectscaffolding/options.py
    title: Options module
  - id: tests
    resource: ../../tests/options_test.py
    title: Options tests
---

# Summary

Completed PR 3 of the [implementation plan](../IMPLEMENTATION_PLAN.md). The package can read Options (SCMs, Forges, and Languages) and determine which can be used together. The command does not use this code yet, and the package does not contain any Options.

# What changed

| Area | Change |
|---|---|
| Manifests | `LoadOption` checks `option.yml` against the schema for its kind. Errors name the file, and the key or the position in the file where there is one [^options] |
| Discovery | `FindOptions` loads every `<root>/<kind>/<name>/` and rejects two Options with the same kind and id [^options] |
| Combinations | `FindValidCombinations` lists the Valid Combinations. `Combination.FindConflicts` names the pairs that cannot be used together [^options] |
| Dependencies | Added `pydantic` and `pyyaml` |
| Architecture | Version 0.3.0 defines the characters allowed in an id, gives examples of `works_with` and `files_when`, and states that the kind comes from the directory [^architecture] |
| Tests | Small Option directories under `tests/options/`, and a test for each manifest error [^tests] |

# Why

The Composer and every later part of the plan depend on knowing which Options exist and which can be combined [^plan].

Notable decisions:

- One declaration in `works_with`, by either Option, makes a pair compatible, so a new Option never requires an edit to an existing one [^architecture].
- Mistakes that would otherwise be silent are errors: unknown keys, repeated keys (PyYAML keeps only the last), and directories that cannot be read [^options].

# Remaining steps

- The `validation` and `release` keys are rejected as unknown until PRs 10 and 14 add them [^plan].

[^plan]: copier-ProjectScaffolding implementation plan
[^architecture]: copier-ProjectScaffolding architecture
[^options]: Options module
[^tests]: Options tests
