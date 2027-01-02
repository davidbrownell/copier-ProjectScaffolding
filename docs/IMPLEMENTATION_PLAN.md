# copier-ProjectScaffolding Implementation Plan

| Status | Architecture Version | Requirements Version |
|---|---|---|
| Accepted | [0.6.0](ARCHITECTURE.md) | [0.9.0](REQUIREMENTS.md) |

This plan divides the [architecture](ARCHITECTURE.md) into 22 pull requests (PRs), numbered 1 to 21 with one addition (4a), plus small follow-up PRs that apply the template to this repository. It is written for Maintainers. Capitalized terms are defined in the [requirements terminology](REQUIREMENTS.md#terminology).

## Approach

- **Every PR leaves `main` working.** All tests pass on Linux, macOS, and Windows, and every Option that is offered is usable. An Option does not appear until its PR adds it.
- **Nothing is published until PR 21.** Versions are tagged from PR 2, but a tag alone is not a release. The first published version makes the interface of Option classes, composer functions, variable names, and answers file [permanent](ARCHITECTURE.md#compatibility-obligations). Until then, they can change freely.
- **Generation works from PR 5.** Later PRs add to a working command, so each can be reviewed by generating a Project.
- **Tests arrive with the behavior they check.** Each PR also adds stored copies for its new output. Review the source first; the stored copies show its effect.

## Sequence

| PR | Title | Depends on | Size | Valid Combinations | Status |
|---|---|---|---|---|---|
| [1](#pr-1-amend-the-architecture) | Amend the architecture | - | S | 0 | Done |
| [2](#pr-2-package-and-tests-for-each-change) | Package, and tests for each change | - | M | 0 | Done |
| [3](#pr-3-option-manifests) | Option manifests | 1, 2 | M | 0 | [Done](https://github.com/davidbrownell/copier-ProjectScaffolding/pull/39) |
| [4](#pr-4-composer) | Composer | 3 | M | 0 | [Done](https://github.com/davidbrownell/copier-ProjectScaffolding/pull/40) |
| [4a](#pr-4a-option-classes) | Option classes | 4 | M | 0 | [Done](https://github.com/davidbrownell/copier-ProjectScaffolding/pull/42) |
| [5](#pr-5-first-generation) | First Generation | 4a | M | 1 | [Done](https://github.com/davidbrownell/copier-ProjectScaffolding/pull/43) |
| [6](#pr-6-project-details-and-licenses) | Project details and licenses | 5 | M | 1 | - |
| [7](#pr-7-repositories-and-existing-files) | Repositories and existing files | 5 | M | 1 | - |
| [8](#pr-8-community-documents) | Community Documents | 6 | M | 1 | - |
| [9](#pr-9-setup-guide) | Setup Guide | 7, 8 | M | 1 | - |
| [10](#pr-10-python) | Python | 9 | L | 2 | - |
| [11](#pr-11-github-validation) | GitHub Validation | 10 | L | 4 | - |
| [12](#pr-12-adopt-the-template-in-this-repository) | Adopt the template in this repository | 11 | M | 4 | - |
| [13](#pr-13-update) | Update | 12 | M | 4 | - |
| [14](#pr-14-github-release) | GitHub Release | 13 | M | 4 | - |
| [15](#pr-15-mercurial) | Mercurial | 10 | S | 6 | - |
| [16](#pr-16-plugins) | Plugins | 9 | M | 6 | - |
| [17](#pr-17-update-with-plugins) | Update with Plugins | 13, 16 | M | 6 | - |
| [18](#pr-18-gitlab-validation) | GitLab Validation | 11 | M | 8 | - |
| [19](#pr-19-gitlab-release) | GitLab Release | 14, 18 | S | 8 | - |
| [20](#pr-20-customization-instructions) | Customization instructions | 15, 17, 19 | M | 8 | - |
| [21](#pr-21-release-the-system) | Release the System | 20 | M | 8 | - |

Size is the relative review effort, excluding stored copies. Valid Combinations is the total available after the PR, in numeric order. Each PR sets its own status to "Done", with a link to the PR on GitHub, whose number differs from the one in this plan.

Python and GitHub come before the other Options because this repository uses them, so it can adopt the template sooner. After PR 13, Mercurial (15), Plugins (16 and 17), and the remaining Forge work (14, 18, and 19) can proceed independently.

## Dogfooding

This repository is a git, GitHub, and Python Project, so it becomes a Generated Project of its own template in PR 12, the first point at which those Options exist.

| Stage | Practice |
|---|---|
| PRs 2 to 11 | Files written by hand in PR 2 are kept to what is needed. They are the starting point for the Python and GitHub Options, so the two should not diverge without a reason. |
| PR 12 | This repository adopts the template. |
| After PR 13 | Each PR that changes the output for git, GitHub, and Python is followed by a small PR that runs `update` here. Its difference shows what a Developer would receive. |
| After PR 21 | The same practice, using released versions and `uvx copier-ProjectScaffolding@latest update`. |

- **Follow-up PRs are separate** because the answers file records a commit. Merging with a squash discards the commits of a branch, so only a commit already on `main` can be relied on by the next Update.
- **Shared files are changed in the template, not here.** A change made only here is limited to what is specific to this repository.
- **Release stays disabled here until PR 21.** The Update that follows PR 14 brings in the Release job, which would try to publish an unfinished version. That follow-up PR disables the job with a local edit, which later Updates preserve, and PR 21 removes the edit.

## Findings That Affect the Plan

A prototype using Copier 9.19.3 confirmed the central design: the root stub, Options offered by the composer, rejection before any file is written, several files from one `yield` template, and an Update between two tagged versions. It and related checks also found the following.

| Finding | Effect |
|---|---|
| This repository can be both the template and a Generated Project. In a test, it adopted its own template from a commit, and an Update to a later commit applied a template change and kept a local edit, without any tags. | Dogfooding can begin before the first version. |
| A nested `AutoGitSemVer.yaml` hides the files beside it from the System's own version. In a test, a change to sample code next to such a file left the version at `0.1.1`; after renaming the nested file, the same change produced `0.1.2`. As designed, changes to the Python sample code would never be released. | PR 1 changes the directory format. |
| The command requests the tag that matches its own version, but a command that is not built from a tag has no matching version. | PR 1 defines a way to use a local checkout. |
| Copier calls `files()` three times for each rendering. | The composer must reuse its result (PR 5). |
| A prototype using pluggy 1.7.0 loaded two versions of one Plugin together: the installed one through its entry point, and an older one from another directory. Each had its own `PluginManager` and module name. | Option classes can be used in Updates (PRs 4a, 13, and 17). |
| Copier cannot ask questions that are not in `copier.yml`. A prototype using Copier 9.19.3 ran Copier once with `pretend` to ask, and again to generate. The first pass wrote nothing. In an Update that added an answer, each rendering received its own answers and a local edit survived. | Option classes can ask questions (PRs 6 and 13). |
| A Developer's git settings can break tests. Creating tags failed on a computer configured to sign them. | Tests use their own git configuration (PR 5). It must also be set in plumbum, which Copier uses to run git, because plumbum copies the environment when it is imported. |
| Copier does not use the `validator` of a question when the Developer selects from a list. | `options` disables conflicting choices (PR 5). |
| The `uv` 0.14.0 program contains GitLab identity token names, although its documentation does not mention GitLab. This suggests that `uv publish` supports Trusted Publishing there, but does not prove it. | PR 19 begins by testing it. |

## Pull Requests

### PR 1: Amend the architecture

Changes only documentation: the architecture, and this plan. It comes first because these points affect permanent interfaces.

| Amendment | Reason |
|---|---|
| Every file under `files/` has the suffix `.jinja`, which the composer removes. A file without it is an error. | Prevents `AutoGitSemVer.yaml`, `.gitignore`, `.gitattributes`, `pyproject.toml`, and test files from affecting this repository. |
| Paths under `files/` are rendered as templates, as content is. | The Python package directory is named after the Project. |
| `release.published` prints `true` or `false`. Any other result, or a failing exit code, fails the Release. | The architecture requires "could not find out" to be distinct. Exit codes cannot do this reliably, because an unhandled Python error exits with 1. |
| The command has undocumented `--source` and `--ref` options, naming a repository or local checkout and a commit in it. An unreleased command (version `0.0.0`) requires `--source`; since PR 5, only when it is not running from a checkout. | Needed for development, for every test that generates a Project, and to apply the template to this repository. |

**Done when:** the architecture contains the amendments and its version is increased.

### PR 2: Package, and tests for each change

- `pyproject.toml`, `uv.lock`, `LICENSE` (MIT), `README.md`, `.gitignore`, and `.gitattributes`. `AGENTS.md` changes from `\r\n` to `\n` line endings to match.
- `src/copier_projectscaffolding/` with a command that supports `--version` and `--help`, installed under both names.
- Ruff, ty, pytest, and coverage configuration.
- A GitHub workflow that runs every check on the three operating systems, and one final job that fails if any result is missing or unsuccessful.
- A job that runs after the final job succeeds on `main`. It calculates the version with AutoGitSemVer and creates the tag `v<version>` if it does not exist. `src/AutoGitSemVer.yaml` lists the files outside `src/` that affect the version.

**Done when:** the workflow passes, and a deliberate failure on one operating system fails the final job.

**Manual action:** after merging, add a branch ruleset for `main` that requires the final job. The repository has no rulesets at present, so [NFR-005](REQUIREMENTS.md#nfr-005) is not enforced until this is done.

### PR 3: Option manifests

[PR 4a](#pr-4a-option-classes) replaces the manifests with classes. The checks, and the rules for Valid Combinations, remain.

- Load and check `option.yml`, including `format`. Errors name the file and key.
- Find the Options under a given directory, and reject two with the same kind and id.
- Decide whether a Combination is valid, and list all Valid Combinations.

This PR is Python code with no dependency on Copier. Tests use small Option directories under `tests/`.

**Done when:** a test covers each manifest error, and compatibility declared by either side is accepted while an undeclared pair is rejected ([R-028](REQUIREMENTS.md#r-028)).

### PR 4: Composer

- Render Shared Content and the chosen Options into a list of paths and contents, using the alternative delimiters.
- Fill Extension Points in the defined order, and read `extension-points.yml`.
- Apply `files_when`, escape answers in HTML files, and convert line endings using `line-endings.yml`.
- Stop if two sources create one path, or if an Extension Point does not exist.

This PR also has no dependency on Copier.

**Done when:** tests cover ordering ([R-027](REQUIREMENTS.md#r-027)), line endings ([R-032](REQUIREMENTS.md#r-032)), escaping, and each error, and show that an unchosen Option is never read ([R-009](REQUIREMENTS.md#r-009)).

### PR 4a: Option classes

Replaces `option.yml` with [Option classes](ARCHITECTURE.md#option-classes) managed by pluggy. It comes before PR 5 so that no included Option is written in the old format.

- `plugin_api.py`: the three base classes, `Context`, `Template`, and the `GetPlugin` hook. `GetQuestions`, `GetValidation`, and `GetRelease` are added by the PRs that first use them (6, 10, and 14).
- Load the Option packages under a given directory, import each under a unique name, and register it with a `PluginManager`. Entry points are added in PR 16.
- Check the results of each class with the schemas from PR 3. Errors name the class and method instead of the file and key.
- The composer gets templates from `GetFiles` and `GetExtensions`. Their default methods use the file search from PR 4.
- Apply Ruff, ty, and coverage to Option packages.

It also replaces or removes these parts of PRs 3 and 4, by editing them instead of reverting the commits, because most of that work remains:

| Committed work | Change |
|---|---|
| `option.yml`, with its `format` and `files_when` keys | Removed, including the code in the composer that applies `files_when`. |
| Manifest models, and the functions that find and load them | The models check the results of methods instead of the keys of a file. The functions load classes. |
| Test Options under `tests/options/` | Converted to classes. |
| Tests of the YAML loader, such as repeated keys and invalid values | Kept, but moved to `extension-points.yml` or `line-endings.yml`, which still use the loader. They currently use `option.yml`. |
| Comments that describe manifests, or the sandbox as protection from Plugin code | Corrected. |

Rules for Valid Combinations, Extension Points, rendering, path checks, and line endings do not change. The files in `docs/changes` for PRs 3 and 4 also remain, as a record of what those PRs did.

**Done when:** the behavior covered by the tests of PRs 3 and 4 is still covered, except for the removed keys; tests cover an invalid result, an exception, a package that cannot be imported, and a package without the hook; two versions of one Option can be loaded together; and the content methods of an unchosen Option are never called ([R-009](REQUIREMENTS.md#r-009)).

### PR 5: First Generation

The first version that produces a Project: git, no Forge, no Language.

- Root `copier.yml`, its counterpart under `src/`, and `template/`. The root file is added to `src/AutoGitSemVer.yaml`, because it affects the package.
- The Jinja extension that connects the composer to Copier.
- `new`, with the three Option questions, the Project name, `--data`, `--source`, and `--ref`. A command running from a checkout uses that checkout, so `--source` is needed only to select another.
- The [pass that only asks](ARCHITECTURE.md#questions-from-option-classes), so that every answer and the source are checked before anything is written.
- The git, no Forge, and no Language classes, loaded from the checkout that Copier makes, with a minimal README and `.gitattributes`.
- `line-endings.yml` in Shared Content, and the `crlf_patterns` variable, from which `.gitattributes` lists the exceptions to `\n`.
- A test that each included class gives the same result when called again.
- Package configuration that excludes the template and content, including the included classes, and a test of the built package.
- The expected output and output rules tests, which find Valid Combinations from the Option classes. Each test process has its own git configuration and `COPIER_CACHE_DIR`.

**Done when:** `new my-project`, run from a checkout, creates the expected files on each operating system, git checks out a file that matches `crlf_patterns` with `\r\n` and others with `\n`, and an error in an Option leaves the destination unchanged.

### PR 6: Project details and licenses

- Shared questions for license, description, author name, and contact email. Each validator states the accepted format.
- [Questions from Option classes](ARCHITECTURE.md#questions-from-option-classes): `GetQuestions`, the `Question` type, and `option_answers`. Test Options ask them until an included Option needs one.
- One file for each license in [R-004](REQUIREMENTS.md#r-004).

The repository account question is added in PR 11, with the first Forge that needs it.

**Done when:** each invalid answer, including one to a question from an Option class, is rejected with the destination unchanged ([R-005](REQUIREMENTS.md#r-005)); only the chosen Options ask questions; two Options can use the same question name; and each license matches its published text ([R-012](REQUIREMENTS.md#r-012)).

### PR 7: Repositories and existing files

- Find a repository in the destination or its parents, and reject a different SCM or a missing SCM program.
- Run `initialize` after Copier finishes, when no repository was found.
- Ask before overwriting an existing file.

A test SCM supplies the second SCM until PR 15.

**Done when:** [R-007](REQUIREMENTS.md#r-007), [R-008](REQUIREMENTS.md#r-008), and [R-010](REQUIREMENTS.md#r-010) are each covered by a test, including a destination inside an existing repository.

### PR 8: Community Documents

- The complete README, code of conduct, contribution policy, and security policy.
- Shared bodies for `DEVELOPMENT`, and for the issue and change proposal templates, placed by the "no Forge" Option.
- The `readme.*`, `development.*`, `contributing.*`, and `security.*` Extension Points, and git's contributions to them.
- `development_file`, and omission of sections that receive no content.

**Done when:** every Community Document exists, every link works, and no document mentions an unchosen Option or license.

### PR 9: Setup Guide

- The `SETUP.html` page, its styles, and the step macro.
- The `setup.*` Extension Points, and git's steps.
- The command displays the file's location when it finishes.
- Tests for valid HTML, external resources, and accessibility.

**Done when:** a step without a purpose, action, or expected result cannot be rendered ([R-016](REQUIREMENTS.md#r-016)), and all Setup Guide tests pass.

**Manual action:** review accessibility by hand, because later PRs reuse this page and macro ([NFR-004](REQUIREMENTS.md#nfr-004)).

### PR 10: Python

- Sample code, its test, `pyproject.toml`, and `src/AutoGitSemVer.yaml` when git is used.
- Contributions to `DEVELOPMENT`, the README, ignore patterns, and the Setup Guide.
- `GetValidation`, with the `Validation` and `Step` types.
- The Python class, which omits AutoGitSemVer's file and step when the SCM is not git.
- `docs/development-tools.md`, with a test that every Development Tool has an entry.
- The Python Project test. It runs the steps that `GetValidation` returns, so the steps that a Forge will run are tested before any Forge exists.

The Python Project test runs as separate workflow jobs, because it installs tools and is slower than the others.

Content for an SCM that AutoGitSemVer does not support, where the Developer changes the version by hand, is included and tested with the test SCM from PR 7.

**Done when:** every step passes on an unedited Project with each SCM, including the test SCM, and each step fails when its fault is introduced ([R-013](REQUIREMENTS.md#r-013), [R-014](REQUIREMENTS.md#r-014), [R-031](REQUIREMENTS.md#r-031)).

**If the review is too large:** move `docs/development-tools.md` and its test to a separate PR that follows immediately.

**Manual action:** run the timed trial with five Developers ([NFR-003](REQUIREMENTS.md#nfr-003)). Doing so here leaves time to correct the Setup Guide before the first version.

### PR 11: GitHub Validation

- The GitHub Option: class, repository account question, issue and change proposal templates, and Setup Guide steps.
- A workflow with the Documents job and, where there is a Language, the Language job built from the result of `GetValidation`.

**Done when:** the test SCM with GitHub is rejected, and the generated workflow passes a workflow linter.

**Manual action, before merging:** in a test repository on github.com, complete the Setup Guide and confirm that an unedited Project passes and each introduced fault fails, with and without Python ([R-011](REQUIREMENTS.md#r-011), [R-018](REQUIREMENTS.md#r-018) to [R-020](REQUIREMENTS.md#r-020)).

### PR 12: Adopt the template in this repository

Applies the merged template to this repository, with git, GitHub, and Python. See [Dogfooding](#dogfooding).

- Add the generated files and `.copier-answers.yml`. Replace the configuration written by hand in PR 2 where the generated equivalent serves.
- Keep the tests on three operating systems, which a generated Project does not have. The generated pipeline calls the workflow from PR 2, and one final job still depends on everything.
- Keep the root `copier.yml` in the generated `src/AutoGitSemVer.yaml`.
- Remove the sample code and, once its steps are complete, `SETUP.html`.

Anything else that has to be edited by hand is probably a fault in the template. Correct it there, in a separate PR, unless it is specific to this repository.

**Done when:** all checks pass, and the PR description lists each remaining difference from the generated files with its reason.

**Manual action:** update the ruleset from PR 2 if the name of the final job changed.

### PR 13: Update

- `update`, for included Options, with refusal of Projects that do not use git, or whose answers file records a different source for the System.
- Tests that create a temporary repository with two tagged versions of the template, with different versions of an Option class.
- The first follow-up PR, which updates this repository from the commit recorded in PR 12.

**Done when:** changes arrive, including one made only in an Option class, edits survive, earlier answers are reused, including those to questions from Option classes, only new or invalid ones are requested, `\r\n` in an edited file causes no conflict, and a Project that uses the test SCM is refused and unchanged ([R-022](REQUIREMENTS.md#r-022) to [R-024](REQUIREMENTS.md#r-024)).

### PR 14: GitHub Release

- `GetRelease`, with the `Release` and `Token` types, and Python's steps, including the `published` command.
- The Release job, which alone has access to identity tokens.
- Setup Guide steps for registering with PyPI and protecting the main branch, and README instructions for verifying a signature.
- The test that every entry in the `secrets` of a `Release` has a Setup Guide step ([R-017](REQUIREMENTS.md#r-017)).

Between PRs 11 and 14, a GitHub Project has Validation but no Release. Its documents must not mention one until this PR.

**Done when:** tests show that `published` distinguishes its three results, and that no Validation job can request an identity token.

**Manual action, before merging:** publish to TestPyPI from the test repository. Confirm that the signature can be verified, that a change only to tests publishes nothing, and that a failed Release is published by the next push ([R-021](REQUIREMENTS.md#r-021)).

### PR 15: Mercurial

- The Mercurial Option: class, `.hgignore`, and its contributions to the documents and Setup Guide.
- Installation of Mercurial in the test workflow.
- The rejection of Mercurial with GitHub ([R-003](REQUIREMENTS.md#r-003)).

This is the first check of the claim that an Option needs no edits elsewhere. If Shared Content or the Python Option must change, treat that as a design fault and discuss it in the review.

**Done when:** no existing content was edited, and Mercurial recognizes the repository on each operating system.

### PR 16: Plugins

- Load Plugins through pluggy's entry point support, and offer their Options alongside the included ones.
- Record the source and version of each Plugin used in the answers file.
- The extension test: a test SCM, Forge, and Language work both as included Options and as Plugins, from the same packages.

**Done when:** [R-025](REQUIREMENTS.md#r-025) and [R-026](REQUIREMENTS.md#r-026) are covered, and a duplicate Option is an error that names both sources. A Plugin that cannot be loaded is an error that names it.

### PR 17: Update with Plugins

- Refuse an Update when a recorded Plugin is missing, is installed from a different source, or is older than the recorded version.
- Obtain the recorded version with `uv pip install --target` when it differs from the installed one, and load its classes into the `PluginManager` of the old rendering.

**Done when:** tests cover a new Plugin version with an unchanged System version, both changing together, and each refusal ([R-029](REQUIREMENTS.md#r-029)). Test Plugins are built locally, so no package registry is needed.

### PR 18: GitLab Validation

- The GitLab Option, equivalent to PR 11.
- A test that the offered Options are exactly those in [R-002](REQUIREMENTS.md#r-002), now that all are present.

No Language or Shared Content should change. If either must, the neutral contract needs correcting, and that is still possible without a compatibility cost.

**Done when:** all eight Valid Combinations pass every test.

**Manual action, before merging:** repeat the checks from PR 11 on gitlab.com.

### PR 19: GitLab Release

Begin by testing `uv publish` with Trusted Publishing in a gitlab.com test project. If it fails, use the alternative in the architecture's [risks](ARCHITECTURE.md#risks).

- The Release job, with `id_tokens` entries.
- Setup Guide steps, including the limit to gitlab.com.
- The result of the test, recorded in the architecture's risks.

**Manual action, before merging:** repeat the checks from PR 14 on gitlab.com.

### PR 20: Customization instructions

- `CUSTOMIZATION.md`, covering an SCM, a Forge, and a Language, each in the System and as a Plugin. It lists every method of the base classes, and states that methods must be repeatable and which imports are allowed.
- A test that every Extension Point is listed with its location and purpose.

Writing this before the first version gives a final review of the Option class interface while it can still change.

**Done when:** [R-030](REQUIREMENTS.md#r-030) is met, and a person who did not write the instructions can add an Option by following them.

### PR 21: Release the System

- The Release jobs, which extend the tagging job from PR 2: calculate the version, create the tag, build, generate a Project from that tag using the built package, sign, and publish.
- Removal of the local edit that disables the Release job. The steps specific to this repository are added to the generated pipeline.
- Complete README instructions for `new` and `update`.

**Before merging:**

1. Register the package with PyPI as a pending Trusted Publisher. The name `copier-ProjectScaffolding` was still unused on 2027-01-01.
2. Publish to TestPyPI from a copy of this repository, including a retry after a failure that leaves a tag.
3. Confirm that every requirement is covered by a passing test or a recorded manual check.

Merging this PR publishes the first version.

**Done when:** `uvx copier-ProjectScaffolding new my-project` works on a computer without a checkout. A follow-up PR then updates this repository to the released version, and the next release confirms `uvx copier-ProjectScaffolding@latest update` here.

## Decisions

Made on 2027-01-01.

| Decision | Reason |
|---|---|
| The amendments in PR 1 are accepted. | The first corrects a fault; the others fill gaps. |
| This repository and the published package are both named `copier-ProjectScaffolding`. | The repository's address is recorded in every Generated Project and read by every Update, so it should not change after the first version. |
| The first version waits for GitLab. | GitLab is the only included check that the Language contract is neutral, and the contract becomes permanent once published. |
| Every Option is a class that can contain code, managed by pluggy. This replaces the manifests from PR 3. | One dynamic mechanism supplies the data and files of both included Options and Plugins. |
| Option classes can ask their own questions. | A Plugin may need information that the shared questions do not request. |

## Requirements Coverage

| PR | Requirements completed |
|---|---|
| 2 | NFR-005, with the ruleset |
| 4 | R-027 |
| 4a | R-009 |
| 5 | R-001 |
| 6 | R-004, R-005, R-012 |
| 7 | R-007, R-008, R-010 |
| 9 | R-016 |
| 10 | R-013, R-014, R-031, NFR-003 |
| 13 | R-022, R-023, R-024, R-032 |
| 16 | R-025, R-026, R-028 |
| 17 | R-029, NFR-001 |
| 18 | R-002, R-003, R-006, R-011, R-018, R-019, R-020 |
| 19 | R-015, R-017, R-021, R-033, NFR-002, NFR-004 |
| 20 | R-030 |

A requirement is listed where its last part is completed. Tests that run for every Valid Combination continue to check earlier requirements as Options are added.
