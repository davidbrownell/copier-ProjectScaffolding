---
type: Change
title: Plan Option classes to replace manifests
description: Amends the architecture and implementation plan so that every Option is a Python class loaded with pluggy, instead of a directory described by a YAML manifest.
tags: [architecture, plan, plugins, options]
status: stable
generated:
  by: claude-code/claude-opus-5-6
  at: 2027-01-01T21:31:35-05:00
sources:
  - id: architecture
    resource: ../ARCHITECTURE.md
    title: copier-ProjectScaffolding architecture
  - id: plan
    resource: ../IMPLEMENTATION_PLAN.md
    title: copier-ProjectScaffolding implementation plan
---

# Summary

Version 0.5.0 of the [architecture](../ARCHITECTURE.md) replaces `option.yml` manifests with Option classes, and the [implementation plan](../IMPLEMENTATION_PLAN.md) adds PR 4a to make the change. Only documentation changes here; the code still uses manifests.

# What changed

| Area | Change |
|---|---|
| Options | Each Option is a Python package with a class derived from `ScmPlugin`, `ForgePlugin`, or `LanguagePlugin`. By default, its files still come from `files/` and `extensions/` [^architecture] |
| Loading | pluggy registers included Options from the checkout and Plugins from entry points, through one hook, `GetPlugin` [^architecture] |
| Questions | Option classes can ask their own questions. The Command runs Copier once to ask and again to generate, and records the answers in `option_answers` [^architecture] |
| Updates | The old rendering loads the recorded version of each class. An Update is refused if the answers file records a different source for the System or a Plugin [^architecture] |
| Line endings | Templates receive the `\r\n` patterns as `crlf_patterns`, so that `.gitattributes` can list them [^architecture] |
| Plan | Added PR 4a, and revised PRs 5 to 20 where they depended on manifests [^plan] |

# Why

One dynamic mechanism supplies the data and files of both included Options and Plugins [^plan]. Python expresses conditions directly, where a manifest needs a key for each kind of condition. A Plugin may also need information that the shared questions do not request [^plan].

Notable decisions:

- PR 4a comes before PR 5, so that no included Option is written in the old format [^plan].
- Plugins now run code on the Developer's computer, so they must be trusted more. The check of recorded sources prevents the answers file of someone else's Project from naming code to run [^architecture].
- Methods must give the same result for the same answers, because an Update repeats earlier renderings [^architecture].
- There is one hook, rather than one for each method, because pluggy calls a hook on every plugin and most results are needed from only one Option [^architecture].

# Remaining steps

- PR 4a replaces the manifests from PRs 3 and 4 with Option classes [^plan].
- PR 6 adds questions from Option classes, and PRs 13 and 17 test Updates with different versions of a class [^plan].

[^architecture]: copier-ProjectScaffolding architecture
[^plan]: copier-ProjectScaffolding implementation plan
