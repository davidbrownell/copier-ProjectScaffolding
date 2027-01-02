---
type: Change
title: Load Options from Python classes
description: Replaces option.yml manifests with Option classes that are loaded with pluggy and supply both the description and the templates of an Option.
tags: [options, plugins, composer, templates]
status: stable
generated:
  by: claude-code/claude-opus-5-6
  at: 2027-01-01T22:18:01-05:00
sources:
  - id: plan
    resource: ../IMPLEMENTATION_PLAN.md
    title: copier-ProjectScaffolding implementation plan
  - id: architecture
    resource: ../ARCHITECTURE.md
    title: copier-ProjectScaffolding architecture
  - id: plugin-api
    resource: ../../src/copier_projectscaffolding/plugin_api.py
    title: Plugin API module
  - id: options
    resource: ../../src/copier_projectscaffolding/options.py
    title: Options module
  - id: templates
    resource: ../../src/copier_projectscaffolding/templates.py
    title: Templates module
  - id: composer
    resource: ../../src/copier_projectscaffolding/composer.py
    title: Composer module
  - id: content-error
    resource: ../../src/copier_projectscaffolding/content_error.py
    title: Content error module
---

# Summary

Completed PR 4a of the [implementation plan](../IMPLEMENTATION_PLAN.md). Each Option is now a Python package that contains a class, instead of a directory described by `option.yml`. The command does not use this code yet, and the package does not contain any Options.

# What changed

| Area | Change |
|---|---|
| Plugin API | Added `ScmPlugin`, `ForgePlugin`, `LanguagePlugin`, `Context`, and the `GetPlugin` hook [^plugin-api] |
| Loading | `FindOptions` imports each Option package, registers it with pluggy, and checks the results of its methods [^options] |
| Templates | The file search moved from the composer to `FindTemplates`, which the default `GetFiles` and `GetExtensions` methods use [^templates] |
| Composer | Gets templates from the chosen Options. `files_when` is removed, because a class can filter its own files [^composer] |
| Paths | The composer rejects paths that contain NUL [^composer] |
| Errors | `NameInErrors` adds the source to every error. Errors in an Option name its class and method [^content-error] |
| Dependencies | Added `pluggy` |
| Coverage | Measures `src` instead of the imported package, because Option packages are imported under other names |
| Tests | Converted the Options under `tests/options/` to classes, and revised the tests of Options and the composer |

# Why

One dynamic mechanism supplies the data and files of both included Options and Plugins [^plan]. Python expresses conditions directly, where a manifest needs a key for each kind of condition [^architecture]. The change comes before PR 5 so that no included Option is written in the old format [^plan].

Notable decisions:

- Each package is imported under a unique name, because an Update loads two versions of the same package [^options].
- `GetPlugin` is called on each package separately. Calling the hook through pluggy would not show which package supplied a result or raised an exception [^options].
- Results are checked strictly, and errors name the method that returned them [^options].
- Jinja's sandbox remains, but only to catch mistakes. It is not a security measure, because Option classes can run any code [^composer].

# Remaining steps

- PR 5 adds the first included Options and connects the composer to Copier [^plan].
- PRs 6, 10, and 14 add `GetQuestions`, `GetValidation`, and `GetRelease`. PR 16 loads Plugins from entry points [^plan].

[^plan]: copier-ProjectScaffolding implementation plan
[^architecture]: copier-ProjectScaffolding architecture
[^plugin-api]: Plugin API module
[^options]: Options module
[^templates]: Templates module
[^composer]: Composer module
[^content-error]: Content error module
