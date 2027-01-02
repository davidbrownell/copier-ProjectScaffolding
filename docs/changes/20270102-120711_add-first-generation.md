---
type: Change
title: Generate the first project
description: Adds the `new` command, which uses Copier to create a minimal project from the first included Options (git, no Forge, no Language).
tags: [generation, cli, copier, options]
status: stable
generated:
  by: claude-code/claude-opus-5-6
  at: 2027-01-02T12:07:11-05:00
sources:
  - id: plan
    resource: ../IMPLEMENTATION_PLAN.md
    title: copier-ProjectScaffolding implementation plan
  - id: architecture
    resource: ../ARCHITECTURE.md
    title: copier-ProjectScaffolding architecture
  - id: command
    resource: ../../src/copier_projectscaffolding/__main__.py
    title: Command-line module
  - id: generation
    resource: ../../src/copier_projectscaffolding/generation.py
    title: Generation module
  - id: extension
    resource: ../../src/copier_projectscaffolding/copier_extension.py
    title: Copier extension module
  - id: questions
    resource: ../../src/copier_projectscaffolding/copier.yml
    title: Copier questions
  - id: pyproject
    resource: ../../pyproject.toml
    title: Package configuration
  - id: tests
    resource: ../../tests/generation_test.py
    title: Generation tests
---

# Summary

Completed PR 5 of the [implementation plan](../IMPLEMENTATION_PLAN.md). `copier-ProjectScaffolding new <directory>` creates a project that contains `README.md`, `.gitattributes`, and the Copier answers file. Version 0.6.0 of the [architecture](../ARCHITECTURE.md) records the decisions made along the way.

# What changed

| Area | Change |
|---|---|
| Command | Added `new`, with `--data NAME=VALUE` and the hidden options `--source` and `--ref` [^command] |
| Generation | Runs Copier once to ask and check, and again to write. Expected problems are reported without a traceback [^generation] |
| Template source | Uses the checkout that the command runs from, or the tag that matches a published version [^generation] |
| Questions | Asks for the SCM, Forge, Language, and Project name [^questions] |
| Copier extension | Supplies `options` and `files` to the template, which connects the composer to Copier [^extension] |
| Options | Added the git, no Forge, and no Language classes |
| Line endings | Templates receive `crlf_patterns`, which `.gitattributes` uses to list the files that need `\r\n` |
| Package | Excludes the template and content [^pyproject] |
| Dependencies | Added `copier`, and `plumbum` and `prompt-toolkit` for development [^pyproject] |
| Tests | Compare each Valid Combination with the files in `tests/expected`, which `--update-expected` replaces [^tests] |

# Why

This is the first version that produces a project, and later PRs add Options and questions to it [^plan].

Notable decisions:

- Everything is asked and checked before anything is written, so an error in an Option leaves the destination unchanged [^generation].
- Conflicting Options are disabled in the list of choices, because Copier does not use the `validator` of a question when the Developer selects from a list [^architecture].
- A command that runs from a checkout uses that checkout, including changes that are not committed, so `--source` is not needed during development [^architecture].
- The package omits the template and content because the command reads them from a checkout of the matching version, and a packaged copy could be read by mistake [^pyproject].
- Names that no question uses are rejected, because Copier ignores them and would hide a misspelling [^extension].
- `--source` cannot contain credentials, because Copier writes it to the answers file [^architecture].
- git is required for every SCM, because Copier uses it to read the template and record its version [^architecture].

# Remaining steps

- PR 6 adds the remaining project details, licenses, and questions from Option classes [^plan].
- PR 7 adds repository detection and initialization [^plan].

[^plan]: copier-ProjectScaffolding implementation plan
[^architecture]: copier-ProjectScaffolding architecture
[^command]: Command-line module
[^generation]: Generation module
[^extension]: Copier extension module
[^questions]: Copier questions
[^pyproject]: Package configuration
[^tests]: Generation tests
