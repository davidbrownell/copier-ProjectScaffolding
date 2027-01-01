# copier-ProjectScaffolding Architecture

| Status | Version | Requirements Version |
|---|---|---|
| Accepted | 0.4.0 | [0.9.0](REQUIREMENTS.md) |

This document describes how the System meets its [requirements](REQUIREMENTS.md). It is written for Maintainers and Customization Authors. Capitalized terms are defined in the [requirements terminology](REQUIREMENTS.md#terminology).

## Overview

The System has three parts, all kept in this repository:

| Part | Responsibility |
|---|---|
| **Command** | A Python command-line program. It finds installed Plugins, runs checks that Copier cannot, calls Copier, and initializes the repository. |
| **Template** | A Copier template containing the questions and almost nothing else. Copier asks the questions, handles existing files, records answers, and performs Updates. |
| **Content** | Shared Content and one directory per Option. The **composer**, a Jinja extension supplied with the Command, combines the chosen directories into the files that Copier writes. |

```mermaid
flowchart LR
    Dev([Developer]) --> Cmd[Command]
    Plugins[(Installed Plugins)] --> Cmd
    Cmd -->|version, Plugin versions| Copier
    Template[(Template)] --> Copier
    Copier <-->|options, files| Composer
    Shared[(Shared Content)] --> Composer
    Options[(Chosen Options)] --> Composer
    Plugins --> Composer
    Copier --> Project[(Generated Project)]
    Cmd -->|initialize repository| Project
```

Three rules keep the cost of a new Option low:

1. **Every Option is a directory of data.** Included Options, Plugin Options, and "none" all use the same format. No code names a specific Option.
2. **Options contribute; they never replace.** An Option adds files, or adds content at an Extension Point.
3. **Languages and Forges meet through a neutral contract.** A Language states *what* to run and a Forge decides *how* to run it, so their combinations need no content of their own.

## Repository Layout

```text
copier.yml                      Stub that includes the file under src/
CUSTOMIZATION.md                Instructions for adding Options (R-030)
src/copier_projectscaffolding/
  *.py                          Command and composer
  copier.yml                    Questions and Copier settings
  template/                     The two files Copier renders (see "Composition")
  content/
    shared/
      files/                    Files for every Generated Project
      partials/                 Reusable text, such as issue template bodies
      licenses/                 One file per license
      extension-points.yml      Name, location, and purpose of every Extension Point
      line-endings.yml          Files that need `\r\n`
    options/
      scm/{git,mercurial}/
      forge/{github,gitlab,none}/
      language/{python,none}/
tests/
docs/
  development-tools.md          Rationale for each Development Tool (R-031)
```

Copier looks for `copier.yml` only at the root of a template's repository, so a stub remains there:

```yaml
---
!include src/copier_projectscaffolding/copier.yml
```

The published package contains only the Python code. `copier.yml`, `template/`, and `content/` are excluded because Copier and the composer must read them from a checkout of the matching version (see [Update](#update)). A packaged copy could be read by mistake.

The published package name is `copier-ProjectScaffolding`. It was unused on PyPI on 2027-01-01, but is not reserved until the first version is published. PyPI ignores case in names, and the importable name is `copier_projectscaffolding`. The command is installed in both its mixed-case and lowercase forms, because Linux file names are case-sensitive.

## Options

### Directory format

```text
src/copier_projectscaffolding/content/options/forge/github/
  option.yml                    Manifest
  files/                        Created at the same relative path, without `.jinja`
    .github/workflows/validation.yml.jinja
  extensions/                   One directory per Extension Point used
    setup.forge/
      10-create-repository.html
```

All files under `files/` and `extensions/` are Jinja templates and receive the same variables. Because these files contain Forge syntax such as `${{ }}` and TOML such as `[[table]]`, the composer renders them with different delimiters from Jinja's defaults: `[[= value =]]`, `[[=% statement %=]]`, and `[[=# comment #=]]`. These do not conflict with TOML, and can be used in file names on Windows. A variable that does not exist is an error. Templates run in Jinja's sandbox.

Paths under `files/` are rendered in the same way, so a directory can be named after the Project.

Every file under `files/`, including those in Shared Content, has the suffix `.jinja`, which the composer removes. A file without it is an error. The suffix prevents files intended for a Generated Project, such as `.gitignore`, `pyproject.toml`, and tests, from affecting this repository. In particular, AutoGitSemVer ignores changes to files beside a nested `AutoGitSemVer.yaml`, so without the suffix, changes to the Python sample code would never be released.

### Manifest

| Key | Applies to | Purpose |
|---|---|---|
| `format` | All | Version of this directory format, currently `1`. |
| `id`, `label` | All | Recorded answer, and the text shown to the Developer. An id contains only lowercase letters, digits, and `-`, and starts with a letter. |
| `works_with` | All | Ids of Options of the other two kinds that this Option can be used with, such as `{ scm: [git], forge: [none] }`. |
| `files_when` | All | Conditions for files that are only sometimes needed: each path under `files/`, including `.jinja`, and the Options it requires, such as `{ src/AutoGitSemVer.yaml.jinja: { scm: [git] } }`. |
| `markers` | SCM | Names that identify a repository, such as `.git`. |
| `initialize` | SCM | Command that creates a repository, such as `["git", "init", "--initial-branch=main"]`. |
| `validation`, `release` | Language | See [Validation and Release](#validation-and-release). |
| `development_file` | Forge | Required. Path of the development instructions, such as `DEVELOPMENT.md`. |
| `identity` | Forge | Facts a package registry needs to recognize the Forge's Release, such as the workflow path. |

Manifests are checked against a schema when loaded. An error names the file and key. The kind is not a key, because the directory that contains the Option states it.

### Valid Combinations

Two Options are compatible when **at least one of them names the other** in `works_with`. A Combination is valid when all three pairs are compatible. There is no wildcard, so an undeclared pair is always rejected.

| Option | `works_with` |
|---|---|
| git | Forge: none |
| Mercurial | Forge: none |
| GitHub, GitLab | SCM: git |
| Python, no Language | SCM: git, Mercurial. Forge: GitHub, GitLab, none |
| No Forge | Nothing; the others name it |

This gives the eight Valid Combinations in [R-003](REQUIREMENTS.md#r-003). Either side can make the declaration, so a new Option never requires an edit to an existing one. A Plugin for a Forge that hosts Mercurial, for example, names Mercurial itself.

## Composition

Copier has no built-in way to offer choices from separately installed packages, or to merge several sources into one file. The composer supplies both through functions that the template calls:

| Used in | Function | Result |
|---|---|---|
| `choices` of a question | `options(kind)` | The Options of that kind, from the System and from Plugins |
| `validator` of a question | `combination_error(...)`, `destination_error(...)` | An error message, or nothing |
| Template file name | `files()` | Every file to create, with its path and content |
| Answers file | `used_plugins()` | Plugins that supplied a chosen Option |

`template/` therefore contains only the answers file and one file whose name uses Copier's `yield` tag to produce every other file.

The composer builds the file list as follows:

1. Read Shared Content, then the chosen SCM, Forge, and Language, always in that order.
2. Render each file. Fill each Extension Point with the matching content from each Option, in the order above and then by file name ([R-027](REQUIREMENTS.md#r-027)).
3. Stop with an error if two sources create the same path, ignoring case, if one source creates a file where another needs a directory, or if an Extension Point does not exist. A path that could leave the Generated Project, or that Windows would change, is also an error: it cannot contain `\`, `:`, or an empty segment, and no segment can end with `.` or a space. Content for an Extension Point that no file in the Combination contains is also an error, because it would be silently omitted.
4. Convert line endings to `\n` ([R-032](REQUIREMENTS.md#r-032)).

The composer finishes this list before Copier writes the first file, so an error in any Option leaves the destination unchanged.

An unchosen Option is never read, which is how [R-009](REQUIREMENTS.md#r-009) is met. Shared Content must not mention a specific Option; a test searches it for Option names.

### Extension Points

Shared Content declares an Extension Point with `[[= extension_point("development.checks") =]]`. The initial set is:

| Extension Point | Location | Purpose |
|---|---|---|
| `readme.badges` | README | Status badges |
| `readme.usage` | README | Installation and use |
| `readme.verification` | README | Verifying a published package's signature |
| `development.setup` | `DEVELOPMENT` | Obtaining the Project and installing what it needs |
| `development.checks` | `DEVELOPMENT` | Formatting, linting, type checking, testing, and building |
| `development.release` | `DEVELOPMENT` | How versions are chosen and published |
| `contributing.proposing` | Contribution policy | Proposing a change |
| `security.reporting` | Security policy | Reporting a vulnerability privately |
| `ignore.patterns` | Ignore file of the chosen SCM | Files the SCM should not track |
| `setup.tools` | Setup Guide | Installing required tools |
| `setup.local` | Setup Guide | Running the checks locally |
| `setup.commit` | Setup Guide | Making the first commit |
| `setup.forge` | Setup Guide | Creating and configuring the hosted repository |
| `setup.release` | Setup Guide | Registering the Project with its package registry |
| `setup.push` | Setup Guide | Pushing the first commit, which starts the first Release |

Each file in an Extension Point's directory is one piece of content. Its final newline is removed, pieces are separated by one newline, and empty pieces are ignored. Content cannot itself contain an Extension Point.

An Option's own files can also declare Extension Points, which must be listed in `extension-points.yml`; `ignore.patterns` is declared by each SCM. Ignore patterns must use only the syntax common to git and Mercurial's `glob` mode: names and `*`, with no leading or trailing `/`.

### Line endings

| Stage | Measure |
|---|---|
| Creating files | The composer emits `\n`. Copier writes those bytes unchanged on every operating system. |
| Checking files out | The git Option includes `.gitattributes` containing `* text=auto eol=lf`, which overrides a Developer's `core.autocrlf` setting. Mercurial does not convert line endings by default. |
| Exceptions | `line-endings.yml`, in Shared Content, lists file patterns that need `\r\n`, such as `*.bat` and `*.cmd`, with the reason for each. A pattern applies to a file's name, so it cannot contain `/`. The composer and the git Option both read it. |

`.gitattributes` also protects Updates. In testing with `core.autocrlf=false`, a file saved with `\r\n` caused a conflict across the whole file during an Update. With `.gitattributes`, the same Update completed cleanly.

## Generation

The Developer runs one command. Plugins are installed alongside it:

```shell
uvx copier-ProjectScaffolding new my-project
uvx --with my-plugin copier-ProjectScaffolding new my-project
```

```mermaid
sequenceDiagram
    actor D as Developer
    participant M as Command
    participant C as Copier
    participant X as Composer
    D->>M: new my-project
    M->>M: Find Plugins
    M->>C: Copy template at the Command's own version
    C->>X: Which Options exist?
    C->>D: Questions
    D->>C: Answers
    C->>X: Are the answers valid?
    Note over C,X: Any rejection stops here, before files are created
    C->>X: Compose files
    C->>D: Overwrite existing file? (only if one exists)
    C->>C: Write files and answers
    M->>M: Initialize repository if needed
    M->>D: Location of the Setup Guide
```

- **Questions.** SCM, Forge, and Language, then license, Project name, description, author name, and contact email. If there is a Forge, the account that will own the repository is also requested. Every question has a validator whose message states the accepted format. None asks for a secret ([NFR-001](REQUIREMENTS.md#nfr-001)). The three Option questions have no default, so unattended use must supply them.
- **Repository detection.** The composer searches the destination and its parents for the `markers` of every SCM and uses the nearest match. A different SCM from the one chosen is an error ([R-008](REQUIREMENTS.md#r-008)). A missing SCM program is also an error at this stage.
- **Initialization.** The Command runs the SCM's `initialize` command after Copier finishes, and only if no repository was found. Copier tasks are not used because Copier would also run them in the temporary copies it makes during an Update.
- **Existing files.** Copier asks before overwriting each one and continues if the Developer declines ([R-010](REQUIREMENTS.md#r-010)).

Copier is an implementation detail. Running `copier copy` or `copier update` directly on this repository is not supported, because it skips the Command's checks and does not supply Plugin versions.

The Command normally uses the tag of this repository that matches its own version. Two options, `--source` and `--ref`, select another repository or local checkout and a commit in it. They are for developing the System and are omitted from `--help`. An unreleased Command, whose version is `0.0.0`, has no matching tag and requires `--source`.

Options cannot add questions. Names an Option needs, such as a Python package name, are derived from the answers above.

## Update

```shell
uvx copier-ProjectScaffolding@latest update
```

Copier updates a Project by rendering the *old* Scaffolding, comparing it with the Project to find the Developer's edits, rendering the *new* Scaffolding, and reapplying those edits. The old rendering must be accurate. If it used new content, Copier would mistake the System's changes for the Developer's and discard them.

| Content | How the old version is obtained |
|---|---|
| Template, Shared Content, included Options | The answers file records a version of this repository, which Copier checks out. The composer reads `content/` from that checkout. |
| Plugin Options | The answers file records the exact source and version of each Plugin used. The Command passes the installed versions to Copier as new answers; Copier uses the recorded ones for the old rendering. If the two differ, the composer obtains the recorded version with `uv pip install --no-deps --target <cache>`. |

A Plugin can therefore be updated with or without a new System version. Both cases were confirmed with a prototype using Copier 9.19.3.

Before calling Copier, the Command refuses an Update, leaving the Project unchanged, when:

- the Project does not use git ([R-024](REQUIREMENTS.md#r-024));
- a recorded Plugin is not installed ([R-029](REQUIREMENTS.md#r-029)); or
- an installed Plugin is older than the recorded one.

Copier itself refuses when there are uncommitted changes. Earlier answers are reused unless they are no longer valid ([R-022](REQUIREMENTS.md#r-022)). Conflicts appear as standard git conflict markers.

### Compatibility obligations

A new composer renders old content, so these are permanent interfaces:

- Composer functions called by any released template
- The Option directory format, identified by `format`
- Variable names available to content
- The structure of the answers file
- The location of `content/` in this repository

A breaking change to the directory format requires a new `format` number, and the composer continues to support earlier ones. Released tags must never be moved or deleted.

## Validation and Release

A Language's manifest describes its work without mentioning a Forge:

```yaml
validation:
  history: full                 # Version generation reads every commit
  image: ghcr.io/astral-sh/uv:<version>@sha256:<digest>
  steps:
    - { name: Format, run: uv run ruff format --check }
    - { name: Lint,   run: uv run ruff check }
    - { name: Types,  run: uv run ty check }
    - { name: Test,   run: uv run pytest }
    - { name: Version, when: { scm: [git] }, run: uvx --from AutoGitSemVer python -m AutoGitSemVer.scripts.UpdatePythonVersion pyproject.toml src }
    - { name: Build,  run: uv build }
release:
  published: <command>          # Prints whether the generated version is already published
  tokens:                       # Short-lived identity tokens the steps need
    - { variable: SIGSTORE_ID_TOKEN, audience: sigstore }
    - { variable: PYPI_ID_TOKEN,     audience: pypi }
  steps:
    - { name: Version, when: { scm: [git] }, run: uvx --from AutoGitSemVer python -m AutoGitSemVer.scripts.UpdatePythonVersion pyproject.toml src }
    - { name: Build,   run: uv build }
    - { name: Sign,    run: uvx pypi-attestations sign dist/* }
    - { name: Publish, run: uv publish }
```

`when` limits a step to particular Options. Release uses the same image and history as Validation. The image must include git.

A Forge translates this into its own configuration. Both included Forges can run steps in a container image. GitHub has priority: it is built and verified first, and the contract is not compromised to suit GitLab.

| Concern | GitHub | GitLab |
|---|---|---|
| Validation runs on | Pull requests, and pushes to the main branch | Merge requests, and pushes to the main branch |
| Full history | `fetch-depth: 0` | `GIT_DEPTH: 0` |
| Identity tokens | `id-token: write` permission | `id_tokens` entries |
| Release runs on | Pushes to the main branch, after Validation succeeds | Pushes to the main branch, after Validation succeeds |

Validation has up to two jobs:

- **Documents**, in every Project with a Forge. [lychee](https://lychee.cli.rs/), in offline mode, finds broken internal links. A text search finds unfilled placeholders, which always have the form `<<REPLACE: description>>` ([R-019](REQUIREMENTS.md#r-019)).
- **Language**, where there is one, running the steps above ([R-020](REQUIREMENTS.md#r-020)).

Release is part of the same pipeline. After a push to the main branch, it starts only if both jobs succeed. It then generates the version and, if that version is not yet published, builds, signs, and publishes it ([R-021](REQUIREMENTS.md#r-021)). It never runs for a proposed change, and Validation jobs have no access to identity tokens. Releases run one at a time, in order.

**What causes a Release.** Only changes to files that affect the package are published. The version identifies them: AutoGitSemVer counts only commits that change `src/` or a file listed in `src/AutoGitSemVer.yaml`, so any other commit leaves the version unchanged. Release asks the package registry whether the version exists, through the `published` command, and stops successfully if it does.

```yaml
# src/AutoGitSemVer.yaml
additional_dependencies:
  - ../pyproject.toml
  - ../README.md                # Displayed on PyPI
  - ../LICENSE                  # Only if a license was chosen
```

Comparing with the registry instead of with the previous push means that a failed Release is not lost: the next push publishes it, whatever that push changes. The `published` command prints `true` or `false`. Any other output, or a failing exit code, means "could not find out" and fails the Release. The exit code alone is not used for the answer, because an unhandled error in a Python program also exits with 1.

Two consequences affect the Setup Guide:

- The first push publishes the first version, so the Project is registered with its package registry *before* that push. PyPI allows this for a package that does not exist yet.
- Anyone who can push to the main branch can publish, so one step protects the branch.

**Secrets.** The Python Option publishes to PyPI with [Trusted Publishing](https://docs.pypi.org/trusted-publishers/), which replaces stored credentials with short-lived identity tokens. No secret needs to be stored. An Option that does need one must list it in `release.secrets`, and a test confirms that the Setup Guide says where to store it ([R-017](REQUIREMENTS.md#r-017)).

## Generated Content

### Community Documents

Shared Content holds the README, code of conduct, contribution policy, and security policy, and the bodies of the development instructions and the issue and change proposal templates. Each Forge places the bodies according to its own standards:

| Forge | Development instructions | Issue templates | Change proposal template |
|---|---|---|---|
| GitHub | `DEVELOPMENT.md` | `.github/ISSUE_TEMPLATE/` | `.github/pull_request_template.md` |
| GitLab | `DEVELOPMENT.md` | `.gitlab/issue_templates/` | `.gitlab/merge_request_templates/Default.md` |
| None | `DEVELOPMENT.md` | `docs/templates/` | `docs/templates/` |

`DEVELOPMENT` is created for every Valid Combination ([R-033](REQUIREMENTS.md#r-033)). Every Forge must state its path in `development_file`, and other documents use that value to link to it. Its content is written in Markdown, so a Forge can change the file's name and location but must be able to display Markdown.

The contribution policy covers how to propose a change and links to `DEVELOPMENT` for how to make one. Every SCM contributes to `development.setup`, so the file has useful content even with no Language or Forge. A section whose Extension Point receives no content is omitted, including its heading.

### Setup Guide

The Setup Guide is one HTML file, `SETUP.html`, assembled from the `setup.*` Extension Points. Content for these Extension Points is also HTML. Each step uses a shared macro that requires a purpose, an action, and an expected result, so a step that lacks one cannot be rendered ([R-016](REQUIREMENTS.md#r-016)).

- **Opened locally.** The Command displays the file's location when Generation finishes, and the Developer opens it in a browser. GitHub and GitLab show the source of HTML files instead of the page, so it is not intended to be read there.
- **Self-contained.** Styles are inside the file. It loads no scripts, fonts, or images from elsewhere, and works without a network connection.
- **Escaped.** The composer escapes the Developer's answers in files and Extension Point content whose names end with `.html`, so a Project name containing `&` or `<` displays correctly.
- **Accessible.** The shared page and step macro supply the language, headings in order, landmarks, and sufficient contrast, so Options do not each have to ([NFR-004](REQUIREMENTS.md#nfr-004)).

No other document links to `SETUP.html`, so a Developer can delete it when finished. Copier does not recreate deleted files during an Update.

### Python

| Purpose | Development Tool |
|---|---|
| Formatting and linting | Ruff |
| Version generation, with git | AutoGitSemVer ([C-006](REQUIREMENTS.md#c-006)) |
| Static type checking | ty ([C-005](REQUIREMENTS.md#c-005)) |
| Testing | pytest |
| Code coverage | coverage.py, through pytest-cov |
| Dependencies, building, publishing | uv ([C-002](REQUIREMENTS.md#c-002)) |
| Signing | pypi-attestations |

The reasons for these choices belong in `docs/development-tools.md`.

**Versions.** With git, AutoGitSemVer calculates the version from commits. Each commit that affects the package increases the patch number, and `+minor` or `+major` in a commit message increases that number instead. `pyproject.toml` always contains `0.0.0` in the repository; the `Version` step replaces it immediately before each build, and the change is never committed. Checks other than the build do not need a version, so they work before the first commit.

Publishing needs no action from the Developer. `DEVELOPMENT` explains how to choose a minor or major version, and that `+minor` and `+major` have no effect in a commit that does not affect the package.

AutoGitSemVer does not support Mercurial. Python Projects that use it have a version in `pyproject.toml` that the Developer changes by hand, and `DEVELOPMENT` says so.

## Plugins

A Plugin is a Python package that contains one or more Option directories and declares an entry point in the group `copier_projectscaffolding.plugins`, which names the package holding them. It contains no code that the System runs.

Plugins differ from included Options only in location, so an Option can move between the two without modification. Two Options with the same kind and id are an error that names both sources.

Installing a Plugin is an act of trust. Although the System does not run its code, its content becomes part of the Generated Project, including commands that run on the Forge.

## Testing

Each change runs these tests on Linux, macOS, and Windows. A single required check depends on all of them, so a missing result also prevents acceptance ([NFR-005](REQUIREMENTS.md#nfr-005)).

| Test | Confirms |
|---|---|
| Expected output | Every file of every Valid Combination matches a stored copy. Combinations are computed from the manifests, so a new Option without stored copies fails. |
| Output rules | No placeholder, unchosen Option, secret, or unlisted `\r\n` appears. Every document link works. |
| Rejection | Invalid Combinations, answers, and destinations leave the destination unchanged. |
| Python Project | Formatting, linting, type checking, tests, and build pass, and each fails when a fault is introduced. |
| Update | Changes arrive and edits survive, for new System versions, new Plugin versions, and every earlier directory format. |
| Extension | A test SCM, Forge, and Language work both as included Options and as Plugins. |
| Documentation | Every Extension Point and Development Tool is documented. |
| Setup Guide | The HTML is valid, loads nothing external, and passes an automated accessibility check for every Valid Combination. |

Each parallel test process needs its own `COPIER_CACHE_DIR`. Copier's shared cache fails with lock errors when several processes use it at once.

Some requirements need a real service or person, so they cannot be checked for every change. Because accepted changes are released immediately, they are checked *before* accepting a change that affects them:

| Check | Requirements |
|---|---|
| Validation and Release in test repositories on github.com and gitlab.com, publishing to TestPyPI | R-011, R-018 to R-021 |
| Timed trial with five Developers, when the Setup Guide changes substantially | NFR-003 |
| Manual accessibility review of the Setup Guide | NFR-004 |

## Releasing the System

The System is released in the same way as the Projects it generates: a push to the main branch that passes all tests publishes a version if it changes the package. The list of files that affect it is `src/` and the root `copier.yml`, `pyproject.toml`, `README.md`, and `LICENSE`. Shared Content and Options are under `src/`, so changes to them are published; changes to `docs/` and `tests/` are not. The System uses the same Development Tools as a generated Python Project, including AutoGitSemVer.

There is one addition. The published package holds only code and reads the rest from this repository at the matching tag, so the tag must exist first. The pipeline:

1. Runs all tests.
2. Calculates the version, and stops if it is already published.
3. Creates and pushes the tag `v<version>`, or checks out the tag if an earlier attempt created it, and builds the package.
4. Installs the built package and generates a Project from that tag.
5. Signs and publishes the package.

If step 4 fails, nothing is published. The unused tag is harmless, because the Command requests only the tag that matches its own version. A correction changes the package, so it receives a new version.

## Key Decisions

| Decision | Alternative | Reason |
|---|---|---|
| Keep everything possible under `src` | Template and content at the repository root | Developers use the Command, not Copier, so the root need not follow the layout of a Copier template. |
| A Command that calls Copier | Developers run Copier directly | Copier cannot initialize a repository without tasks, cannot name a missing Plugin, and requires a `--trust` flag for templates with extensions. The Command also distinguishes old from new Plugin versions through Copier's public interface. |
| Compose during rendering | Assemble a complete temporary template, then run Copier on it | The answers file would record a temporary location, and Updates would need a reconstructed history. |
| One set of Option directories | One Copier template per Option, applied in turn | Separate templates cannot contribute to the same file. |
| Neutral Language contract | A file for each Forge and Language pair | The number of pairs grows with the product of the two, and a new Option would require content for each existing one. |
| Either Option can declare compatibility | Both must | Adding an Option would require editing existing ones. |
| Release each accepted change that affects the package | Release when a version tag is pushed | Publishing needs no manual action. |
| Detect those changes with AutoGitSemVer | Path filters in each Forge | One list controls both the version and the Release, so they cannot disagree. Path filters differ between Forges and would lose a failed Release. |
| Plugins contain only data | Plugins run code | Data can be validated, tested, and rendered again for later Updates. |

## Risks

| Risk | Response |
|---|---|
| Copier changes the behavior that Updates rely on | Limit the supported Copier versions to one major version. Update tests cover both old-version mechanisms. |
| A recorded Plugin version is no longer available | The Update stops with a message naming it. Plugin instructions ask authors not to delete versions. |
| `uv publish` might not support Trusted Publishing from GitLab; its documentation does not say, and testing was inconclusive | Confirm before building the GitLab Option. If unsupported, exchange the token through PyPI's API and pass the result to `uv publish`. |
| PyPI Trusted Publishing supports gitlab.com but [not self-managed GitLab](https://docs.pypi.org/trusted-publishers/adding-a-publisher/) | The GitLab Option supports gitlab.com only, and its Setup Guide says so. |
| `pypi-attestations` does not promise a stable command-line interface | Use a fixed version in Generated Projects. |
| AutoGitSemVer fails in a repository without full history | Each Forge must honor `history: full`. Tests in the GitHub and GitLab test repositories confirm it. |

## Requirements Coverage

| Section | Requirements |
|---|---|
| [Options](#options) | R-002, R-003, R-025, R-028 |
| [Composition](#composition) | R-006, R-009, R-025, R-027, R-032 |
| [Generation](#generation) | R-001, R-003 to R-008, R-010, NFR-001 |
| [Update](#update) | R-022 to R-024, R-029, NFR-001 |
| [Validation and Release](#validation-and-release) | R-014, R-017 to R-021, NFR-002 |
| [Generated Content](#generated-content) | R-011 to R-016, R-033, NFR-003, NFR-004 |
| [Plugins](#plugins) | R-026, R-028, R-029 |
| [Repository Layout](#repository-layout) | R-030, R-031 |
| [Releasing the System](#releasing-the-system) | NFR-005 |
| [Testing](#testing) | NFR-002 to NFR-005 |
