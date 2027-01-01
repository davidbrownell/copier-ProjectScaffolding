---
type: Change
title: Add project requirements
description: Defines the accepted v0.1.0 requirements for a Copier-based system that scaffolds projects for a chosen SCM, forge, and language.
tags: [requirements, documentation]
status: stable
generated:
  by: claude-code/claude-opus-5-6
  at: 2027-01-01T15:51:51-05:00
sources:
  - id: requirements
    resource: ../REQUIREMENTS.md
    title: copier-ProjectScaffolding requirements
---

# Summary

Added [docs/REQUIREMENTS.md](../REQUIREMENTS.md) (status Accepted, version 0.1.0), the first content in this repository.

# What changed

The document defines [^requirements]:

- 22 terms and 3 personas: Developer, Customization Author, and Maintainer.
- 14 prioritized goals (G-001 to G-014), each with a success criterion.
- 4 constraints (C-001 to C-004): Copier for generation and update; uv for Python projects; support for Linux, macOS, and Windows; and the MIT license.
- 10 non-goals (NG-001 to NG-010).
- 31 functional requirements (R-001 to R-031) and 5 quality requirements (NFR-001 to NFR-005), each traced to goals with acceptance criteria.

The first release covers git and Mercurial; GitHub, GitLab, and no forge; and Python and no language. Mercurial with GitHub or GitLab is rejected, which leaves eight valid combinations.

# Why

Developers may not know the SCM, forge, or language they are starting with, but still want a professional setup. Supporting many combinations risks duplicating content for each one, so the requirements call for shared content with extension points, and for plugins that add options without editing existing content.

Notable decisions:

- Copier is required because the system must be able to update previously generated projects. Copier updates only projects tracked by git, so updating Mercurial projects is a non-goal for the first release.
- Forge changes, such as creating a repository or storing secrets, are left to a setup guide. This keeps secrets out of generation.
- Validation is required even when a project has no language, because its documents still need to be checked.

[^requirements]: copier-ProjectScaffolding requirements
