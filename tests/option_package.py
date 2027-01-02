"""Helpers for tests that change a copy of an Option package."""

lazy from pathlib import Path

from copier_projectscaffolding.options import Combination, FindOptions
from copier_projectscaffolding.plugin_api import Kind


def Override(package: Path, method: str, expression: str) -> str:
    """Replace a method of the class, and return the source that errors name."""

    path = package / "__init__.py"
    text = path.read_text(encoding="utf-8")
    name = text.partition("class ")[2].partition("(")[0]

    Append(
        package,
        f"from copier_projectscaffolding.plugin_api import Kind, Template\n"
        f"{name}.{method} = lambda self, context=None: {expression}\n",
    )

    return f"{package}: {name}: {method}"


def Append(package: Path, code: str) -> None:
    path = package / "__init__.py"
    path.write_text(f"{path.read_text(encoding='utf-8')}\n{code}", encoding="utf-8")


def GetCombination(root: Path, scm: str, forge: str, language: str) -> Combination:
    options = {(option.description.kind, option.description.id): option for option in FindOptions(root)}

    return Combination(options[Kind.SCM, scm], options[Kind.FORGE, forge], options[Kind.LANGUAGE, language])
