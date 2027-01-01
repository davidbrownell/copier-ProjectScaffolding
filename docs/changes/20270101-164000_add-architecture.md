---
type: Change
title: Add architecture
description: Defines the accepted v0.1.0 architecture, in which a command wraps Copier and combines directories of data into a generated project, and updates the requirements to v0.9.0.
tags: [architecture, requirements, documentation]
status: stable
generated:
  by: claude-code/claude-opus-5-6
  at: 2027-01-01T16:40:00-05:00
sources:
  - id: architecture
    resource: ../ARCHITECTURE.md
    title: copier-ProjectScaffolding architecture
  - id: requirements
    resource: ../REQUIREMENTS.md
    title: copier-ProjectScaffolding requirements
---

# Summary

Added [docs/ARCHITECTURE.md](../ARCHITECTURE.md) (status Accepted, version 0.1.0) and updated [docs/REQUIREMENTS.md](../REQUIREMENTS.md) from version 0.1.0 to 0.9.0 with the decisions made while designing it.

# What changed

The architecture defines [^architecture]:

- A published Python package, `copier-ProjectScaffolding`, whose command finds plugins, runs checks, calls Copier, and initializes the repository.
- One directory format, containing only data, for every SCM, forge, and language, whether included or supplied by a plugin.
- A composer that combines shared content with the chosen options while Copier renders.
- A neutral contract in which a language states what to run and a forge decides how to run it.
- Releases after each push to the main branch that passes validation and changes the package.

The requirements changed as follows [^requirements]:

| Id | Change |
|---|---|
| R-032 | New: `\n` line endings in generated files on every operating system |
| R-033 | New: `DEVELOPMENT` is always generated, following the standards of the forge |
| C-005, C-006 | New: Python projects use ty, and AutoGitSemVer when they use git |
| NG-011 | New: self-managed GitHub is not supported in the first release |
| R-015, G-013, NFR-004 | The setup guide is an HTML file and must always meet WCAG 2.2 AA |
| R-014, R-020, G-003 | Type checking and version generation are included |
| R-021 | Defines what starts a release |

# Why

The number of combinations grows with each SCM, forge, and language. Options stored as data, and a contract that needs no content for each forge and language pair, keep the cost of adding one low.

Notable decisions:

- A command wraps Copier because updates must render the old version of plugin content accurately. Otherwise, changes to that content could be lost.
- Generated git projects include `.gitattributes`, because a file saved with `\r\n` caused a whole-file conflict when an update was tested without it.
- AutoGitSemVer decides both the version and whether to release, so a single list of files controls both. Comparing with the package registry means a failed release is published by the next push.

[^architecture]: copier-ProjectScaffolding architecture
[^requirements]: copier-ProjectScaffolding requirements
