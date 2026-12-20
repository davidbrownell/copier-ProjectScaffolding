---
type: Change
title: Apply the template to its own repository
description: The repository is generated from its own copier template, adding the answers file, community health files, GitHub issue and pull request templates, and an MIT license, and changes to `extensions/` now trigger a release.
tags:
  - copier
  - template
  - documentation
  - release
status: stable
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-20T19:24:43Z
sources:
  - id: answers
    resource: .copier-answers.yml
  - id: community-files
    resource: template/
  - id: github-templates
    resource: .github/
  - id: release-sources
    resource: .github/release_sources.yaml
  - id: cicd
    resource: .github/workflows/CICD_impl.yml
---

# Summary

The template was run against this repository, so the repository now carries the same community health files, GitHub templates, and license that it generates for other projects. Changes under `extensions/` now trigger a release.

# What changed

- `.copier-answers.yml` [^answers]: records template `v0.1.0` from source `.`, author, GitHub repository `davidbrownell/copier-ProjectScaffolding`, license `MIT`, and project type `none`.
- Community files generated from the template [^community-files]: `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, `GOVERNANCE.md`, `MAINTAINERS.md`, `SECURITY.md`, and `LICENSE` (MIT).
- GitHub templates [^github-templates]: `.github/ISSUE_TEMPLATE/config.yml` (disables blank issues), `custom.md`, `feature_request.md`, and `.github/pull_request_template.md`.
- `.github/release_sources.yaml` [^release-sources]: adds `extensions/**` to the release trigger paths used by the CI/CD workflow [^cicd]; quoting changed to double quotes.

# Why

Generating the repository from its own template keeps its community files consistent with what the template produces and allows `copier update` to propagate later template changes to it. The Jinja filters in `extensions/` are loaded when the template renders, so changes to them alter generated output and require a release, the same as changes to `template/`.

[^answers]: .copier-answers.yml
[^community-files]: template/
[^github-templates]: .github/
[^release-sources]: .github/release_sources.yaml
[^cicd]: .github/workflows/CICD_impl.yml
