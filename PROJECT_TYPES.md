# Project Types

A project type adds questions, content, and generation logic for one kind of project (for example, `python-uv`). The user picks one with the `project_type` question. Each project type lives in its own directory:

```
template/__project_types/{% if project_type == '<project_type>' %}customizations{% endif %}/
```

The directory name has a condition so that copier only renders the selected type's files, which may use answers that other types do not define. Only one type is ever rendered, so every type's directory renders as `__project_types/customizations`, which is where generation looks for it.

`__project_types` is deleted from the generated project after generation, so nothing in it ends up in the output unless a hook or fragment puts it there.

## Adding a Project Type

1. Add a `"<project_type> - <description>": <project_type>` entry to the `project_type` `choices` in [copier.yml](copier.yml). The key is the label displayed to the user; the value is the stored answer.
2. Create the project type directory `template/__project_types/{% if project_type == '<project_type>' %}customizations{% endif %}/`.
3. Create `copier.yml` in the project type directory. It is required, even if it is empty (see [none/copier.yml](<template/__project_types/{% if project_type == 'none' %}customizations{% endif %}/copier.yml>)).
4. Create a `fragments` directory in the project type directory, and add a file for every fragment listed in [Required Fragments](#required-fragments).
5. Run `uv run pytest` and review the new snapshot. The tests in [tests/template_test.py](tests/template_test.py) find project types from the conditions in the `__project_types` directory names, so the new type is tested automatically. `test_DirectoryNames` fails if a directory name does not follow the convention above.

## What Can Be Customized

| Item | Location | Required |
| --- | --- | --- |
| [Questions](#questions) | `copier.yml` | Yes |
| [Fragments](#fragments) | `fragments/` | Yes |
| [Post generation steps](#post-generation-steps) | `post_generation_instructions/` | No |
| [Template files](#template-files) | `templates/` | No |
| [Initialize hook](#hooks) | `initialize.py` | No |
| [Cleanup hook](#hooks) | `cleanup.py` | No |
| [Excluded directories](#excluded-directories) | `excluded_directories` | No |

### Questions

`copier.yml` is included in the root [copier.yml](copier.yml) through `!include template/__project_types/*/copier.yml`, so its questions are asked after `project_type`. Every project type's file is included, whichever type is selected. Because of this:

- Every question must have a `when` condition that checks `project_type`, for example `when: "{{ project_type == 'python-uv' }}"`.
- Question names must be unique across all project types.

Questions that are never shown but hold computed values use `when: False` (see `github_url` in [copier.yml](copier.yml)).

### Fragments

Fragments are named pieces of text that the selected project type inserts into shared template files. Each file in the fragments directory is one fragment. The file name is the fragment name. A fragment file may end in `.jinja-p1`. Copier renders it with the answers and removes the suffix before the fragment is read.

Shared template files use fragments through a second rendering pass that runs after copier finishes:

- A file that should get fragments ends in `.jinja-p2.jinja-p1`. Copier renders it and removes `.jinja-p1`. [initialize.py](template/__tools/initialize.py.jinja-p1) then renders the result and removes `.jinja-p2`. Distinct suffixes keep both passes from rendering `.jinja` files that belong to the generated project.
- A fragment is available as the variable `frag_<name>`, where `<name>` is the fragment file name (without `.jinja-p1`). The prefix keeps fragment names from colliding with other variables in this pass, such as `post_generation_steps`.
- The second pass uses `{{{ }}}` as its delimiter so that it does not clash with copier's `{{ }}`. In a copier-rendered file, wrap the expression in `{% raw %}...{% endraw %}`. Example from [bug_report.md.jinja-p2.jinja-p1](template/.github/ISSUE_TEMPLATE/bug_report.md.jinja-p2.jinja-p1):

  ```
  {% raw %}{{{ frag_bug_report_environment }}}{% endraw %}
  ```

- Undefined fragments cause an error. **Every project type must provide every fragment that the shared templates use**, even if it is empty (see [none/fragments/bug_report_environment](<template/__project_types/{% if project_type == 'none' %}customizations{% endif %}/fragments/bug_report_environment>)).
- Fragment content is inserted exactly as written, including any trailing newline.

#### Required Fragments

Every project type must define each of these fragments.

| Fragment | Used in | Value |
| --- | --- | --- |
| `bug_report_environment` | `.github/ISSUE_TEMPLATE/bug_report.md` | Markdown list items appended to the "Environment" section, after the shared `- OS:` item. Each line has the form `- <Name>: [e.g. <example>]` and ends with a newline. Leave the file empty if the project type requests no additional environment details. |
| `development_activities` | `DEVELOPMENT.md` | Markdown content of the "Development Activities" section. |
| `development_enlistment_steps` | `DEVELOPMENT.md` | Markdown table rows appended to the "Enlistment" table, directly after the shared `1. Clone the repository locally.` row. Each row has three columns (step, command line, additional information), and steps are numbered starting at 2. |
| `gitignore` | `.gitignore` | Entries appended after the shared `post_generation_instructions.html` entry, one per line. Leave the file empty if the project type adds no entries. |
| `readme_badges` | `README.md` | Markdown appended directly after the shared project badges. Start with two newlines so that the content begins a new paragraph (for example, `**Package:**` followed by badge lines). Leave the file empty if the project type adds no badges. |
| `readme_installation` | `README.md` | Markdown content of the "Installation" section. |

### Post Generation Steps

`post_generation_instructions.html` lists the steps to complete after the repository is generated. Each step has a checkbox, and checked steps are saved in the browser's local storage so that they persist when the page is reopened.

Each step is a YAML file named `<number>_<name>.yaml`. Shared steps are in [template/__post_generation_instructions](template/__post_generation_instructions), and a project type adds its own steps in `post_generation_instructions/`. [initialize.py](template/__tools/initialize.py.jinja-p1) sorts all steps together, first by number and then by name. Shared steps leave gaps between their numbers, so a project type can insert a step before, between, or after them by choosing its number (for example, `0450_create_pypi_token.yaml` runs between `0300` and `0600`).

```yaml
title: Create a PyPI token
content: |
  <p>...</p>
```

- `title` and `content` are HTML. `content` is inserted as written, so `<pre>` blocks keep their formatting. Each `<pre>` block, and each `<code>` element outside of `<pre>` and `title`, gets a button that copies its content.
- A file may end in `.jinja-p1`. Copier renders it with the answers and removes the suffix before the step is read.
- `<name>` is the step's id, which is used to save its check mark. It must be unique across shared and project type steps. Renumbering a step keeps its check mark, but renaming it loses the check mark.

### Template Files

Files in `templates/` are copied to the root of the generated project, keeping their relative paths and creating directories as needed. For example, `templates/dir1/dir2/bar.py` is copied to `dir1/dir2/bar.py`. Copier renders these files like any other template file, and a file that ends in `.jinja-p2.jinja-p1` can use [fragments](#fragments). Existing files are overwritten.

### Hooks

`initialize.py` and `cleanup.py`, if present in the project type directory, are loaded and run as Python modules during generation. They may be plain `.py` files or `.jinja-p1` files that copier renders with the answers. The working directory is the root of the generated project.

`initialize.py` must define `Initialize(dm: DoneManager) -> None` and `cleanup.py` must define `Cleanup(dm: DoneManager) -> None`; each is called with the [DoneManager](https://github.com/davidbrownell/dbrownell_Common) of the step that runs it. Write output through `dm` so that it is nested within the step and so that errors and warnings are reflected in the generation result.

Generation runs in this order:

1. Copier asks questions and renders the template into the destination.
2. The project type's `templates/` content is copied into the destination.
3. The project type's `initialize.py` runs.
4. Post generation steps are collected, and fragments are applied to `.jinja-p2` files.
5. The license is moved into place.
6. The project type's `cleanup.py` runs.
7. `__licenses`, `__post_generation_instructions`, `__project_types`, and `__tools` are deleted.
8. A message that links to `post_generation_instructions.html` is displayed.

Use `initialize.py` for work that must happen before fragments are applied, such as creating files that themselves use fragments. Use `cleanup.py` for work that needs the final content, such as moving files out of `__project_types` before it is deleted.

Both hooks run again on `copier update`, so they must work when the destination already has content. During an update, copier also runs them in temporary renders of the old and new template versions and applies the difference between those renders to the project. A hook that creates files whose content differs on every run (such as keys) must check that the `COPIER_OPERATION` environment variable is `copy` (see [python-uv/initialize.py.jinja-p1](<template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/initialize.py.jinja-p1>)).

### Excluded Directories

The fragment pass walks the whole generated project looking for `.jinja-p2` files. Only `.git` is always skipped. `__project_types` and `__tools` are walked so that files a hook moves into place can use fragments. List any other directories the project type creates, one per line and relative to the project root, in `excluded_directories`. This keeps large directories from being searched and keeps their `.jinja-p2` files from being rendered. Example from [python-uv/excluded_directories](<template/__project_types/{% if project_type == 'python-uv' %}customizations{% endif %}/excluded_directories>):

```
.venv
```
