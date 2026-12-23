"""Unit tests for extensions/sort_python_versions.py."""

from collections.abc import Callable
from typing import cast

import pytest

from jinja2 import Environment

from extensions.sort_python_versions import SortPythonVersionsExtension


# ----------------------------------------------------------------------
@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("3.12", ["3.12"]),
        ("3.11, 3.12, 3.13", ["3.13", "3.12", "3.11"]),
        ("3.13,3.11,3.12", ["3.13", "3.12", "3.11"]),
        # Sorted numerically rather than lexically
        ("3.9, 3.10, 2.7", ["3.10", "3.9", "2.7"]),
        # Original spelling of each version is preserved
        (" 3.09 ,\t3.1 ", ["3.09", "3.1"]),
        ("3.11, 3.12,", ["3.12", "3.11"]),
    ],
)
def test_SortPythonVersions(value, expected):
    sort_python_versions = cast(
        "Callable[[str], list[str]]",
        Environment(extensions=[SortPythonVersionsExtension]).filters["sortpythonversions"],
    )

    assert sort_python_versions(value) == expected
