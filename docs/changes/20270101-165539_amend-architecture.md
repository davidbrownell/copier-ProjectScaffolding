---
type: Change
title: Amend the architecture and add an implementation plan
description: Updates the architecture to v0.2.0 with four amendments to interfaces that become permanent, and adds a plan that divides it into 21 pull requests.
tags: [architecture, planning, documentation]
status: stable
generated:
  by: claude-code/claude-opus-5-6
  at: 2027-01-01T16:55:39-05:00
sources:
  - id: architecture
    resource: ../ARCHITECTURE.md
    title: copier-ProjectScaffolding architecture
  - id: plan
    resource: ../IMPLEMENTATION_PLAN.md
    title: copier-ProjectScaffolding implementation plan
---

# Summary

Updated [docs/ARCHITECTURE.md](../ARCHITECTURE.md) from version 0.1.0 to 0.2.0 and added [docs/IMPLEMENTATION_PLAN.md](../IMPLEMENTATION_PLAN.md) (status Accepted). Only documentation changed.

# What changed

The architecture has four amendments [^architecture]:

| Amendment | Reason |
|---|---|
| Every file under `files/` requires the suffix `.jinja`, which the composer removes | Files intended for generated projects would otherwise affect this repository |
| Paths under `files/` are rendered as templates | The Python package directory is named after the project |
| `release.published` prints `true` or `false`; anything else, or a failing exit code, fails the release | An unhandled Python error exits with 1, so an exit code cannot distinguish "not published" from "could not find out" |
| `--source` and `--ref` select the template; an unreleased command requires `--source` | No tag matches the command's version before the first release |

The plan defines [^plan]:

- 21 pull requests, each with its dependencies, size, completion criteria, and status. Each pull request sets its own status to "Done".
- The pull request that completes each requirement.
- The point at which this repository adopts its own template (PR 12), and how it is updated afterward.

# Why

The first published version makes the directory format and other interfaces permanent, so faults in them are corrected before any code depends on them.

Notable decisions:

- The `.jinja` suffix corrects a fault found in a test: AutoGitSemVer ignores changes to files beside a nested `AutoGitSemVer.yaml`, so changes to the Python sample code would never have been released.
- Python and GitHub are implemented before the other options because this repository uses them and can then adopt the template early.
- The first version waits for GitLab, the only included check that the contract between languages and forges is neutral.

[^architecture]: copier-ProjectScaffolding architecture
[^plan]: copier-ProjectScaffolding implementation plan
