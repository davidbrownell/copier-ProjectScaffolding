# copier-ProjectScaffolding Architecture

| Status | Version | Requirements Version |
|---|---|---|
| Accepted | 0.6.0 | [0.9.0](REQUIREMENTS.md) |

This document describes how the System meets its [requirements](REQUIREMENTS.md). It is written for Maintainers and Customization Authors. Capitalized terms are defined in the [requirements terminology](REQUIREMENTS.md#terminology).

## Overview

The System has three parts, all kept in this repository:

| Part | Responsibility |
|---|---|
| **Command** | A Python command-line program. It loads Option classes, runs checks that Copier cannot, asks the questions that Option classes add, calls Copier, and initializes the repository. |
| **Template** | A Copier template containing the shared questions and almost nothing else. Copier asks those questions, handles existing files, records answers, and performs Updates. |
| **Content** | Shared Content and one class per Option, loaded when the Command runs. The **composer**, a Jinja extension supplied with the Command, combines what the chosen classes return into the files that Copier writes. |

```mermaid
flowchart LR
    Dev([Developer]) --> Cmd[Command]
    Plugins[(Installed Plugins)] --> Cmd
    Cmd -->|version, Plugin versions| Copier
    Template[(Template)] --> Copier
    Copier <-->|options, files| Composer
    Shared[(Shared Content)] --> Composer
    Options[(Included Options)] --> Manager[Plugin manager]
    Plugins --> Manager
    Manager -->|Option classes| Composer
    Copier --> Project[(Generated Project)]
    Cmd -->|initialize repository| Project
```

Three rules keep the cost of a new Option low:

1. **Every Option is a class, loaded dynamically.** Included Options, Plugin Options, and "none" all implement the same interface. The Command and composer never name a specific Option.
2. **Options contribute; they never replace.** An Option adds files, or adds content at an Extension Point.
3. **Languages and Forges meet through a neutral contract.** A Language states *what* to run and a Forge decides *how* to run it, so their combinations need no content of their own.

The requirements reserve the term Plugin for a package distributed separately from the System. This document does the same, and uses **Option class** for the class that implements an Option, wherever it is kept. [pluggy](https://pluggy.readthedocs.io/en/stable/) manages both kinds in the same way, so to pluggy every Option is a plugin.

## Repository Layout

```text
copier.yml                      Stub that includes the file under src/
CUSTOMIZATION.md                Instructions for adding Options (R-030)
src/copier_projectscaffolding/
  *.py                          Command and composer
  plugin_api.py                 Interface that Option classes implement
  copier.yml                    Shared questions and Copier settings
  template/                     The two files Copier renders (see "Composition")
  content/
    shared/
      files/                    Files for every Generated Project
      partials/                 Reusable text, such as issue template bodies
      licenses/                 One file per license
      extension-points.yml      Name, location, and purpose of every Extension Point
      line-endings.yml          Files that need `\r\n`
    options/                    One package per Option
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

The published package contains only the Command, the composer, and `plugin_api.py`. `copier.yml`, `template/`, and `content/`, including the included Option classes, are excluded because they must be read from a checkout of the matching version (see [Update](#update)). A packaged copy could be read by mistake.

The published package name is `copier-ProjectScaffolding`. It was unused on PyPI on 2027-01-01, but is not reserved until the first version is published. PyPI ignores case in names, and the importable name is `copier_projectscaffolding`. The command is installed in both its mixed-case and lowercase forms, because Linux file names are case-sensitive.

## Options

### Option packages

Each Option is a Python package containing its class and, usually, its templates:

```text
src/copier_projectscaffolding/content/options/forge/github/
  __init__.py                   Option class, and the hook that supplies it
  files/                        Created at the same relative path, without `.jinja`
    .github/workflows/validation.yml.jinja
  extensions/                   One directory per Extension Point used
    setup.forge/
      10-create-repository.html
```

```python
from copier_projectscaffolding.plugin_api import Context, LanguagePlugin, Template, hookimpl


class PythonPlugin(LanguagePlugin):
    def GetId(self) -> str:
        return "python"

    def GetFiles(self, context: Context) -> list[Template]:
        files = super().GetFiles(context)

        if context.scm != "git":  # AutoGitSemVer supports only git
            files = [file for file in files if file.path != "src/AutoGitSemVer.yaml"]

        return files

    ...


@hookimpl
def GetPlugin() -> LanguagePlugin:
    return PythonPlugin()
```

### Option classes

`plugin_api.py` defines an abstract base class for each kind: `ScmPlugin`, `ForgePlugin`, and `LanguagePlugin`. The base class states the kind, so there is no method for it.

| Method | Applies to | Result | Default |
|---|---|---|---|
| `GetId()`, `GetLabel()` | All | Recorded answer, and the text shown to the Developer. An id contains only lowercase letters, digits, and `-`, and starts with a letter. | Required |
| `GetWorksWith()` | All | Ids of Options of the other two kinds that this Option can be used with, such as `{Kind.SCM: ["git"]}`. | None |
| `GetQuestions(context)` | All | Questions to ask when this Option is chosen. See [Questions from Option classes](#questions-from-option-classes). | None |
| `GetFiles(context)` | All | Templates of the files to create, each with its path in the Generated Project. | Every file under `files/` |
| `GetExtensions(context)` | All | Templates of the content to add, each with its Extension Point. | Every file under `extensions/` |
| `GetMarkers()` | SCM | Names that identify a repository, such as `.git`. | Required |
| `GetInitializeCommand()` | SCM | Command that creates a repository, such as `["git", "init", "--initial-branch=main"]`. | Required |
| `GetDevelopmentFile()` | Forge | Path of the development instructions, such as `DEVELOPMENT.md`. | Required |
| `GetIdentity()` | Forge | Facts a package registry needs to recognize the Forge's Release, such as the workflow path. | None |
| `GetValidation(context)`, `GetRelease(context)` | Language | See [Validation and Release](#validation-and-release). | None |

- **`context`** contains the answers and the ids of the three chosen Options. For `GetQuestions`, the answers are those to the shared questions. A class uses it where its content depends on another Option. Methods without it describe the Option itself, and are called before any answer exists.
- **Defaults cover the usual case.** Most classes override only the methods that return data, and keep their text in templates.
- **Results are checked.** The composer checks each result against a schema. An invalid result or an exception is an error that names the class and method.
- **Methods are repeatable.** The same `context` must always give the same result. A method must not use the network, clock, environment, or destination, or change anything, because an Update repeats earlier renderings (see [Update](#update)).
- **Imports are limited** to the Python standard library, `copier_projectscaffolding.plugin_api`, and modules in the Option's own package, which must be imported relatively. This lets two versions of one class be loaded together.

### Loading

pluggy defines one hook, `GetPlugin`, which returns an instance of an Option class. The hook supplies the instance, and the composer then calls that instance's methods directly. The methods are not hooks themselves, because pluggy calls a hook on every plugin, while the composer needs results from only the three chosen Options.

| Option | How its package is registered with pluggy |
|---|---|
| Included | The composer finds each package in `content/options/<kind>/` of the checkout, imports it, and registers it. |
| From a Plugin | pluggy loads each entry point in the group `copier_projectscaffolding.plugins`. |
| From a Plugin version older than the installed one, during an Update | The composer reads the entry points of the recorded version, then imports and registers each package. |

Each rendering has its own pluggy `PluginManager`, and the composer imports packages under names that are unique to their location. The old and new versions of an Option therefore do not affect each other during an Update. A prototype using pluggy 1.7.0 confirmed this.

An Option that cannot be loaded, or two with the same kind and id, is an error that names the sources.

### Templates

Files under `files/` and `extensions/` are Jinja templates and receive the same variables: the answers, including those to questions from Option classes, the checked results of the chosen classes, and `crlf_patterns`, the file patterns that need `\r\n` (see [Line endings](#line-endings)). Because these files contain Forge syntax such as `${{ }}` and TOML such as `[[table]]`, the composer renders them with different delimiters from Jinja's defaults: `[[= value =]]`, `[[=% statement %=]]`, and `[[=# comment #=]]`. These do not conflict with TOML, and can be used in file names on Windows. A variable that does not exist is an error. Templates run in Jinja's sandbox, which catches mistakes such as changing an answer. It is not a security measure, because Option classes can run any code.

Paths under `files/` are rendered in the same way, so a directory can be named after the Project.

Every file under `files/`, including those in Shared Content, has the suffix `.jinja`, which is removed from the created file's path. A file without it is an error. The suffix prevents files intended for a Generated Project, such as `.gitignore`, `pyproject.toml`, and tests, from affecting this repository. In particular, AutoGitSemVer ignores changes to files beside a nested `AutoGitSemVer.yaml`, so without the suffix, changes to the Python sample code would never be released.

### Valid Combinations

Two Options are compatible when **at least one of them names the other** in `GetWorksWith`. A Combination is valid when all three pairs are compatible. There is no wildcard, so an undeclared pair is always rejected.

| Option | `GetWorksWith` |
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
| `choices` of a question | `options(kind)` | The Options of that kind, from the System and from Plugins. One that conflicts with an earlier answer is disabled, with a message that names both. |
| `validator` of a question | `destination_error(...)` | An error message, or nothing |
| Template file name | `files()` | Every file to create, with its path and content. While questions are being asked, it supplies the shared answers to the Command and returns no files. |
| Answers file | `used_plugins()` | Plugins that supplied a chosen Option |

`template/` therefore contains only the answers file and one file whose name uses Copier's `yield` tag to produce every other file. The name of the answers file also calls `files()`, because Copier can render the two in either order.

Conflicts are part of `choices` because Copier does not use the `validator` of a question when the Developer selects from a list.

The composer builds the file list as follows:

1. Get templates from Shared Content, then from the chosen SCM, Forge, and Language, always in that order.
2. Render each file. Fill each Extension Point with the matching content from each Option, in the order above and then by file name ([R-027](REQUIREMENTS.md#r-027)).
3. Stop with an error if two sources create the same path, ignoring case, if one source creates a file where another needs a directory, or if an Extension Point does not exist. A path that could leave the Generated Project, or that Windows would change, is also an error: it cannot contain `\`, `:`, or an empty segment, and no segment can end with `.` or a space. Content for an Extension Point that no file in the Combination contains is also an error, because it would be silently omitted.
4. Convert line endings to `\n` ([R-032](REQUIREMENTS.md#r-032)).

The composer finishes this list before Copier writes the first file, so an error in any Option leaves the destination unchanged.

All Option classes are loaded so that they can be offered, but the methods that supply content are never called on an unchosen one. This is how [R-009](REQUIREMENTS.md#r-009) is met. Shared Content must not mention a specific Option; a test searches it for Option names.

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

Each template for an Extension Point is one piece of content. Its final newline is removed, pieces are separated by one newline, and empty pieces are ignored. Content cannot itself contain an Extension Point.

An Option's own files can also declare Extension Points, which must be listed in `extension-points.yml`; `ignore.patterns` is declared by each SCM. Ignore patterns must use only the syntax common to git and Mercurial's `glob` mode: names and `*`, with no leading or trailing `/`.

### Line endings

| Stage | Measure |
|---|---|
| Creating files | The composer emits `\n`. Copier writes those bytes unchanged on every operating system. |
| Checking files out | The git Option includes `.gitattributes` containing `* text=auto eol=lf`, which overrides a Developer's `core.autocrlf` setting. Mercurial does not convert line endings by default. |
| Exceptions | `line-endings.yml`, in Shared Content, lists file patterns that need `\r\n`, such as `*.bat` and `*.cmd`, with the reason for each. A pattern applies to a file's name, so it cannot contain `/`. The composer applies it, and supplies the patterns to templates as `crlf_patterns`. The git Option's `.gitattributes` adds `<pattern> text eol=crlf` for each one, so that git does not undo the conversion. |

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
    M->>M: Load Plugins
    M->>C: Ask only, using the template at the Command's own version
    C->>X: Which Options exist?
    C->>D: Shared questions
    D->>C: Answers
    C->>X: Are the answers valid?
    X->>D: Questions from the chosen Option classes
    D->>X: Answers
    Note over C,X: Any rejection stops here, before files are created
    M->>C: Copy template again, with every answer
    C->>X: Compose files
    C->>D: Overwrite existing file? (only if one exists)
    C->>C: Write files and answers
    M->>M: Initialize repository if needed
    M->>D: Location of the Setup Guide
```

- **Shared questions.** SCM, Forge, and Language, then license, Project name, description, author name, and contact email. If there is a Forge, the account that will own the repository is also requested; this is a shared question because every Forge and several shared documents need it. Every question has a validator whose message states the accepted format. None asks for a secret ([NFR-001](REQUIREMENTS.md#nfr-001)). The three Option questions have no default, so unattended use must supply them, and any question from an Option class that has no default. `--data <name>=<value>` supplies an answer; a name that matches no question is an error. Without a terminal, the Command uses the default of every other question instead of asking.
- **Repository detection.** The composer searches the destination and its parents for the markers of every SCM and uses the nearest match. A different SCM from the one chosen is an error ([R-008](REQUIREMENTS.md#r-008)). A missing SCM program is also an error at this stage.
- **Initialization.** The Command runs the SCM's initialize command after Copier finishes, and only if no repository was found. Copier tasks are not used because Copier would also run them in the temporary copies it makes during an Update.
- **Existing files.** Copier asks before overwriting each one and continues if the Developer declines ([R-010](REQUIREMENTS.md#r-010)).

Copier is an implementation detail. Running `copier copy` or `copier update` directly on this repository is not supported, because it skips the Command's checks and does not supply Plugin versions.

The Command finds the template from its own location:

| Command | Template |
|---|---|
| Running from a checkout of this repository | That checkout, including changes that are not committed |
| Installed from a published package | The tag of this repository that matches the Command's version |
| Installed from a package that was not released, whose version is `0.0.0` | None; `--source` is required |

A checkout is recognized by the `copier.yml` beside the Command, which packages do not contain. Two options, `--source` and `--ref`, select another repository or local checkout and a commit in it. They are for developing the System and are omitted from `--help`. A `--source` URL cannot contain credentials, because Copier writes it to the answers file ([NFR-002](REQUIREMENTS.md#nfr-002)).

The Command requires git for every SCM, because Copier uses it to read the template and to record its version.

### Questions from Option classes

`GetQuestions` returns the questions that only this Option needs:

```python
def GetQuestions(self, context: Context) -> list[Question]:
    return [
        Question(
            name="package_name",
            prompt="Name used to import the package",
            default=_ToPackageName(context.answers["project_name"]),
            validator=_CheckPackageName,  # Returns an error that states the accepted format, or None
        ),
    ]
```

A `Question` can also have a list of `choices`. It has no way to hide what is typed, and must not ask for a secret ([NFR-001](REQUIREMENTS.md#nfr-001)). Included classes ask only for what cannot be derived from the shared answers, and never for a choice between Development Tools ([NG-008](REQUIREMENTS.md#ng-008)).

Copier reads its questions from a fixed file, so it cannot ask these. The Command therefore calls Copier twice:

1. **Ask.** Copier runs with `pretend`, which writes nothing. It asks the shared questions and checks the answers. The composer then calls `GetQuestions` on the three chosen classes, in the order SCM, Forge, and Language, and asks the results.
2. **Generate.** Copier runs normally with every answer supplied, so the only thing it can ask is whether to overwrite an existing file.

`copier.yml` declares one more question, `option_answers`, which is never displayed. It holds these answers, grouped by kind so that names from different Options cannot conflict, and Copier records it with the others:

```yaml
option_answers:
  language:
    package_name: my_project
```

Content uses the same structure, such as `[[= option_answers.language.package_name =]]`.

## Update

```shell
uvx copier-ProjectScaffolding@latest update
```

Copier updates a Project by rendering the *old* Scaffolding, comparing it with the Project to find the Developer's edits, rendering the *new* Scaffolding, and reapplying those edits. The old rendering must be accurate. If it used new content or a new Option class, Copier would mistake the System's changes for the Developer's and discard them.

| Content | How the old version is obtained |
|---|---|
| Template, Shared Content, included Options | The answers file records a version of this repository, which Copier checks out. The composer loads `content/`, including the Option classes, from that checkout. |
| Plugin Options | The answers file records the exact source and version of each Plugin used. The Command passes the installed versions to Copier as new answers; Copier uses the recorded ones for the old rendering. If the two differ, the composer obtains the recorded version with `uv pip install --no-deps --target <cache>` and loads its classes from there. |

A Plugin can therefore be updated with or without a new System version. An earlier prototype using Copier 9.19.3 confirmed both cases for Options made only of data; PRs 13 and 17 of the [plan](IMPLEMENTATION_PLAN.md) test them with classes.

An Update also asks before it changes anything, using Copier's `recopy` with `pretend`. Recorded answers from Option classes are reused if they are still valid, so the Developer is asked only questions that are new or whose answers are no longer accepted. The old rendering uses the recorded answers and does not call `GetQuestions`. A prototype using Copier 9.19.3 confirmed both passes, and that each rendering received its own answers.

Before calling Copier, the Command refuses an Update, leaving the Project unchanged, when:

- the Project does not use git ([R-024](REQUIREMENTS.md#r-024));
- a recorded Plugin is not installed ([R-029](REQUIREMENTS.md#r-029));
- an installed Plugin is older than the recorded one; or
- the answers file records a different source for the System, or for a Plugin, from the one in use. `--source` states the System's source explicitly.

The last rule is a security measure. An Update runs Option classes from the recorded sources, so without it, the answers file of a Project obtained from someone else could name any code to run.

Copier itself refuses when there are uncommitted changes. Earlier answers are reused unless they are no longer valid ([R-022](REQUIREMENTS.md#r-022)). Conflicts appear as standard git conflict markers.

### Compatibility obligations

A new composer renders old content, so these are permanent interfaces:

- Composer functions called by any released template
- `plugin_api.py`: the base classes, the types they use, and the `GetPlugin` hook
- The layout of `files/` and `extensions/`, which the default methods read
- The entry point group `copier_projectscaffolding.plugins`
- Variable names available to content
- The structure of the answers file, including `option_answers`
- The location of `content/` in this repository

Old Option classes run against the new `plugin_api.py`, so a method can be added only with a default. A breaking change requires new base classes in a separate module, and the composer continues to support the earlier ones. Released tags must never be moved or deleted.

## Validation and Release

A Language's class describes its work without mentioning a Forge. `GetValidation` and `GetRelease` return:

```python
Validation(
    history="full",  # Version generation reads every commit
    image="ghcr.io/astral-sh/uv:<version>@sha256:<digest>",
    steps=[
        Step("Format", "uv run ruff format --check"),
        Step("Lint", "uv run ruff check"),
        Step("Types", "uv run ty check"),
        Step("Test", "uv run pytest"),
        *version_steps,  # Runs AutoGitSemVer; empty unless the SCM is git
        Step("Build", "uv build"),
    ],
)

Release(
    published="<command>",  # Prints whether the generated version is already published
    tokens=[  # Short-lived identity tokens the steps need
        Token(variable="SIGSTORE_ID_TOKEN", audience="sigstore"),
        Token(variable="PYPI_ID_TOKEN", audience="pypi"),
    ],
    steps=[
        *version_steps,
        Step("Build", "uv build"),
        Step("Sign", "uvx pypi-attestations sign dist/*"),
        Step("Publish", "uv publish"),
    ],
)
```

The version step runs `uvx --from AutoGitSemVer python -m AutoGitSemVer.scripts.UpdatePythonVersion pyproject.toml src`. Release uses the same image and history as Validation. The image must include git.

A Forge's templates receive both results and translate them into the Forge's own configuration. Both included Forges can run steps in a container image. GitHub has priority: it is built and verified first, and the contract is not compromised to suit GitLab.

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

**Secrets.** The Python Option publishes to PyPI with [Trusted Publishing](https://docs.pypi.org/trusted-publishers/), which replaces stored credentials with short-lived identity tokens. No secret needs to be stored. An Option that does need one must list it in the `secrets` of its `Release`, and a test confirms that the Setup Guide says where to store it ([R-017](REQUIREMENTS.md#r-017)).

## Generated Content

### Community Documents

Shared Content holds the README, code of conduct, contribution policy, and security policy, and the bodies of the development instructions and the issue and change proposal templates. Each Forge places the bodies according to its own standards:

| Forge | Development instructions | Issue templates | Change proposal template |
|---|---|---|---|
| GitHub | `DEVELOPMENT.md` | `.github/ISSUE_TEMPLATE/` | `.github/pull_request_template.md` |
| GitLab | `DEVELOPMENT.md` | `.gitlab/issue_templates/` | `.gitlab/merge_request_templates/Default.md` |
| None | `DEVELOPMENT.md` | `docs/templates/` | `docs/templates/` |

`DEVELOPMENT` is created for every Valid Combination ([R-033](REQUIREMENTS.md#r-033)). Every Forge must return its path from `GetDevelopmentFile`, and other documents use that value to link to it. Its content is written in Markdown, so a Forge can change the file's name and location but must be able to display Markdown.

The contribution policy covers how to propose a change and links to `DEVELOPMENT` for how to make one. Every SCM contributes to `development.setup`, so the file has useful content even with no Language or Forge. A section whose Extension Point receives no content is omitted, including its heading.

### Setup Guide

The Setup Guide is one HTML file, `SETUP.html`, assembled from the `setup.*` Extension Points. Content for these Extension Points is also HTML. Each step uses a shared macro that requires a purpose, an action, and an expected result, so a step that lacks one cannot be rendered ([R-016](REQUIREMENTS.md#r-016)).

- **Opened locally.** The Command displays the file's location when Generation finishes, and the Developer opens it in a browser. GitHub and GitLab show the source of HTML files instead of the page, so it is not intended to be read there.
- **Self-contained.** Styles are inside the file. It loads no scripts, fonts, or images from elsewhere, and works without a network connection.
- **Escaped.** The composer escapes the Developer's answers in files and Extension Point content whose names end with `.html`, so a description containing `&` or `<` displays correctly.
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

A Plugin is a Python package that contains one or more [Option packages](#option-packages). It depends on `copier-ProjectScaffolding` for `plugin_api.py`, and declares an entry point for each Option:

```toml
[project.entry-points."copier_projectscaffolding.plugins"]
fossil = "my_plugin.scm.fossil"
```

Plugins differ from included Options only in location and how they are registered, so an Option can move between the two without modification.

Installing a Plugin is an act of trust. Its code runs on the Developer's computer, with the Developer's permissions, during Generation and Update. Its content also becomes part of the Generated Project, including commands that run on the Forge.

## Testing

Each change runs these tests on Linux, macOS, and Windows. A single required check depends on all of them, so a missing result also prevents acceptance ([NFR-005](REQUIREMENTS.md#nfr-005)).

| Test | Confirms |
|---|---|
| Expected output | Every file of every Valid Combination matches a stored copy. Combinations are computed from the Option classes, so a new Option without stored copies fails. |
| Output rules | No placeholder, unchosen Option, secret, or unlisted `\r\n` appears. Every document link works. |
| Rejection | Invalid Combinations, answers (including those to questions from Option classes), and destinations leave the destination unchanged. |
| Python Project | Formatting, linting, type checking, tests, and build pass, and each fails when a fault is introduced. |
| Update | Changes arrive and edits survive, for new System versions, new Plugin versions, and every earlier version of the base classes. |
| Option classes | Every invalid result, exception, and loading failure is reported with its source. Each included class gives the same result when called again. |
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

There is one addition. The published package does not hold the template, Shared Content, or Option classes. It reads them from this repository at the matching tag, so the tag must exist first. The pipeline:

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
| One set of Option classes | One Copier template per Option, applied in turn | Separate templates cannot contribute to the same file. |
| Neutral Language contract | A file for each Forge and Language pair | The number of pairs grows with the product of the two, and a new Option would require content for each existing one. |
| Either Option can declare compatibility | Both must | Adding an Option would require editing existing ones. |
| Release each accepted change that affects the package | Release when a version tag is pushed | Publishing needs no manual action. |
| Detect those changes with AutoGitSemVer | Path filters in each Forge | One list controls both the version and the Release, so they cannot disagree. Path filters differ between Forges and would lose a failed Release. |
| Every Option is a class | A directory with a YAML manifest | Python expresses conditions directly, where a manifest needs a key for each kind of condition. The cost is that Plugins must be trusted more, and that classes must be repeatable. |
| Load Options with pluggy | Entry points read directly | pluggy supplies registration, hook checking, and the source and version of each Plugin. |
| One hook, which returns an instance | A hook for each method | pluggy calls a hook on every plugin, but most results are needed from only one Option. |
| Option classes ask questions in a separate pass | Copier asks every question | Copier's questions are fixed in `copier.yml`, which cannot name the questions of a Plugin. The cost is that Copier obtains the template twice. |
| Load included classes from the checkout | Ship them in the package | An Update needs the old version of each class, which the installed package does not have. |

## Risks

| Risk | Response |
|---|---|
| Copier changes the behavior that Updates rely on | Limit the supported Copier versions to one major version. Update tests cover both old-version mechanisms. |
| A recorded Plugin version is no longer available | The Update stops with a message naming it. Plugin instructions ask authors not to delete versions. |
| `uv publish` might not support Trusted Publishing from GitLab; its documentation does not say, and testing was inconclusive | Confirm before building the GitLab Option. If unsupported, exchange the token through PyPI's API and pass the result to `uv publish`. |
| PyPI Trusted Publishing supports gitlab.com but [not self-managed GitLab](https://docs.pypi.org/trusted-publishers/adding-a-publisher/) | The GitLab Option supports gitlab.com only, and its Setup Guide says so. |
| `pypi-attestations` does not promise a stable command-line interface | Use a fixed version in Generated Projects. |
| An Option class gives different results for the same answers, so an Update discards or repeats changes | `plugin_api.py` and the customization instructions state the rule. Tests check included classes; Customization Authors are responsible for their own. |
| An old Option class does not run on a newer version of Python | Keep included classes simple. Update tests use old versions of them. If one fails, run the Command with an earlier Python version, which `uvx --python` selects. |
| AutoGitSemVer fails in a repository without full history | Each Forge must honor `history="full"`. Tests in the GitHub and GitLab test repositories confirm it. |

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
