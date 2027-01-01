---
type: Change
title: Add the package, and tests for each change
description: Adds an installable Python package with a minimal command, a workflow that checks every change on three operating systems, and automatic version tags.
tags: [package, ci, testing, versioning]
status: stable
generated:
  by: claude-code/claude-opus-5-6
  at: 2027-01-01T17:19:03-05:00
sources:
  - id: plan
    resource: ../IMPLEMENTATION_PLAN.md
    title: copier-ProjectScaffolding implementation plan
  - id: workflow
    resource: ../../.github/workflows/tests.yml
    title: Tests workflow
  - id: pyproject
    resource: ../../pyproject.toml
    title: Package and tool configuration
  - id: versioning
    resource: ../../src/AutoGitSemVer.yaml
    title: AutoGitSemVer configuration
---

# Summary

Completed PR 2 of the [implementation plan](../IMPLEMENTATION_PLAN.md): the first code in the repository. The command supports only `--version` and `--help`; it cannot create a project yet, and nothing is published.

# What changed

| Area | Change |
|---|---|
| Package | `src/copier_projectscaffolding/` requires Python 3.15 or later. Its command is installed in mixed case and lowercase, each with hyphens or underscores [^pyproject] |
| Local checks | Ruff with every rule selected, ty, and pytest with at least 95% coverage. Pre-commit hooks run Ruff and ty [^pyproject] |
| Workflow | Runs the checks and builds the package on Linux, macOS, and Windows, for pull requests and pushes to `main` [^workflow] |
| Version tags | After the checks pass on `main`, AutoGitSemVer calculates the version and the workflow creates the tag `v<version>` if it does not exist [^workflow] |
| Line endings | `.gitattributes` requires `\n`. `AGENTS.md` is converted from `\r\n`; its text is unchanged |
| Repository name | The documents, including earlier change files, use `copier-ProjectScaffolding` instead of `copier-ProjectScaffolding2` |

The plan now describes the tagging job, and states that a tag alone is not a release [^plan].

# Why

Every later pull request adds code, so the checks that protect `main` have to exist first [^plan].

Notable decisions:

- A single final job, `All checks`, depends on the others, so the branch ruleset does not change as jobs are added. It always runs, because GitHub accepts a skipped check as successful [^workflow].
- The command has several names because Linux file names are case-sensitive [^pyproject].
- `LICENSE`, `README.md`, `pyproject.toml`, and `uv.lock` are outside `src/` but affect the package, so changes to them also produce a new version [^versioning].
- The repository's address is recorded in every generated project, so the name is settled before the first published version [^plan].

# Remaining steps

- Rename the repository. Until then, links to `copier-ProjectScaffolding` lead to a different repository that has that name.
- Add a branch ruleset for `main` that requires `All checks`. Until then, the checks run but do not prevent a merge [^plan].
- Confirm that a deliberate failure on one operating system fails `All checks`, as the plan requires [^plan].

[^plan]: copier-ProjectScaffolding implementation plan
[^workflow]: Tests workflow
[^pyproject]: Package and tool configuration
[^versioning]: AutoGitSemVer configuration
