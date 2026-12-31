---
type: Change
title: Move license placement into the initialize task
description: The selected license is now moved into place by a DoneManager step in `__tools/initialize.py` instead of a standalone `__licenses/postprocess.py` copier task, and changes to `copier.yml` now trigger a release.
tags:
  - license
  - generation
  - release
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-31T20:15:40Z
sources:
  - id: initialize
    resource: template/__tools/initialize.py.jinja
  - id: postprocess
    resource: template/__licenses/postprocess.py.jinja
  - id: copier
    resource: copier.yml
  - id: release-sources
    resource: .github/release_sources.yaml
---

# Summary

License placement is now a nested step of the initialize task, reported through the same DoneManager as the other generation steps [^initialize].

# What changed

- `initialize.py.jinja` adds `_MoveLicense`, run after `_InitializeGitRepository`; it removes any existing `LICENSE` and, unless the license is `None`, moves `__licenses/<license>_LICENSE.txt` to `LICENSE` [^initialize].
- `__licenses/postprocess.py.jinja` was deleted [^postprocess].
- The `python __licenses/postprocess.py` entry was removed from `_tasks` in `copier.yml` [^copier].
- `copier.yml` was added to the release sources [^release-sources].

# Why

The standalone license task ran outside the DoneManager that reports the other generation steps, so its progress was not shown and its failures surfaced as tracebacks rather than reported errors. Folding it into `initialize.py` removes a separate task and keeps generation output consistent. `copier.yml` defines the questions and tasks that shape generated projects, so changes to it, such as the removed task, warrant a release.

[^initialize]: template/__tools/initialize.py.jinja
[^postprocess]: template/__licenses/postprocess.py.jinja
[^copier]: copier.yml
[^release-sources]: .github/release_sources.yaml
