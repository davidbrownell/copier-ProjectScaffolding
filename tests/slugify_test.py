"""Unit tests for extensions/slugify.py."""

import pytest

from jinja2 import Environment
from jinja2.ext import Extension

from extensions.slugify import PythonPackageifyExtension, PythonStrictPackageifyExtension, SlugifyExtension


# ----------------------------------------------------------------------
@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("MyProject", "MyProject"),
        ("My Project", "My-Project"),
        ("my--project", "my-project"),
        ("my - \t project", "my-project"),
        ("my_project", "my_project"),
        ("my.project!@#$%", "myproject"),
        ("café", "cafe"),
        (123, "123"),
        (" My Project ", "My-Project"),
        ("-_my-project_-", "my-project"),
        ("---", ""),
        ("", ""),
    ],
)
def test_Slugify(value, expected):
    assert _Render(SlugifyExtension, "{{ value | slugify }}", value) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("café", "café"),
        # NFKC normalization decomposes compatibility characters such as the "fi" ligature
        ("\ufb01le", "file"),
    ],
)
def test_SlugifyAllowUnicode(value, expected):
    assert _Render(SlugifyExtension, "{{ value | slugify(allow_unicode=True) }}", value) == expected


# ----------------------------------------------------------------------
@pytest.mark.parametrize(
    ("template", "expected"),
    [
        ("{{ value | pythonpackageify }}", "my_project_name_cafe"),
        ("{{ value | pythonpackageify(allow_unicode=True) }}", "my_project_name_café"),
    ],
)
def test_PythonPackageify(template, expected):
    assert _Render(PythonPackageifyExtension, template, "My Project--Name café") == expected


# ----------------------------------------------------------------------
@pytest.mark.parametrize(
    ("template", "expected"),
    [
        ("{{ value | strictpythonpackageify }}", "my-project-name-cafe"),
        ("{{ value | strictpythonpackageify(allow_unicode=True) }}", "my-project-name-café"),
    ],
)
def test_StrictPythonPackageify(template, expected):
    assert _Render(PythonStrictPackageifyExtension, template, "My Project_Name café") == expected


# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
def _Render(extension: type[Extension], template: str, value: object) -> str:
    return Environment(extensions=[extension]).from_string(template).render(value=value)
