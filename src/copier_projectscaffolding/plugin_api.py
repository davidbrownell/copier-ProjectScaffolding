"""Interface that Option classes implement.

A method must always give the same result for the same arguments, and must not change anything or use the
network, clock, environment, or destination, because an Update repeats earlier renderings.
"""

import inspect

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
lazy from collections.abc import Mapping

from pluggy import HookimplMarker, HookspecMarker

from copier_projectscaffolding.templates import FILE_SUFFIX, FindTemplates, Template


# Type checkers reject an import of `Template` from here unless it is listed.
__all__ = [
    "Context",
    "ForgePlugin",
    "Kind",
    "LanguagePlugin",
    "Plugin",
    "ScmPlugin",
    "Template",
    "hookimpl",
]

HOOK_PROJECT = "copier_projectscaffolding"

hookspec = HookspecMarker(HOOK_PROJECT)
hookimpl = HookimplMarker(HOOK_PROJECT)


# ----------------------------------------------------------------------
class Kind(StrEnum):
    """Kind of an Option, which is also the name of the directory that contains Options of that kind."""

    SCM = "scm"
    FORGE = "forge"
    LANGUAGE = "language"


# ----------------------------------------------------------------------
@dataclass(frozen=True)
class Context:
    """The Developer's answers, and the ids of the chosen Options."""

    answers: Mapping[str, object]
    scm: str
    forge: str
    language: str


# ----------------------------------------------------------------------
class Plugin(ABC):
    """Methods of every Option class. Derive from the class for a kind instead of from this one."""

    # ----------------------------------------------------------------------
    @abstractmethod
    def GetId(self) -> str:
        """Return the recorded answer: lowercase letters, digits, and `-`, starting with a letter."""

    # ----------------------------------------------------------------------
    @abstractmethod
    def GetLabel(self) -> str:
        """Return the text shown to the Developer."""

    # ----------------------------------------------------------------------
    def GetWorksWith(self) -> dict[Kind, list[str]]:
        """Return ids of Options of the other kinds that this Option can be used with.

        Only one Option of a pair needs to name the other.
        """

        return {}

    # ----------------------------------------------------------------------
    # The parameters below are positional so that an override can name them `context`.
    def GetFiles(self, _context: Context, /) -> list[Template]:
        """Return the files to create; by default, those in `files/` beside the module of the class."""

        return FindTemplates(self._GetDirectory() / "files", FILE_SUFFIX)

    # ----------------------------------------------------------------------
    def GetExtensions(self, _context: Context, /) -> list[Template]:
        """Return content for Extension Points; by default, `extensions/` beside the module of the class."""

        return FindTemplates(self._GetDirectory() / "extensions")

    # ----------------------------------------------------------------------
    def _GetDirectory(self) -> Path:
        return Path(inspect.getfile(type(self))).parent


# ----------------------------------------------------------------------
class ScmPlugin(Plugin):
    """Base class for an SCM."""

    # ----------------------------------------------------------------------
    @abstractmethod
    def GetMarkers(self) -> list[str]:
        """Return names that identify a repository, such as `.git`."""

    # ----------------------------------------------------------------------
    @abstractmethod
    def GetInitializeCommand(self) -> list[str]:
        """Return the command that creates a repository."""


# ----------------------------------------------------------------------
class ForgePlugin(Plugin):
    """Base class for a Forge."""

    # ----------------------------------------------------------------------
    @abstractmethod
    def GetDevelopmentFile(self) -> str:
        """Return the path of the development instructions, such as `DEVELOPMENT.md`."""

    # ----------------------------------------------------------------------
    def GetIdentity(self) -> dict[str, str]:
        """Return facts that a package registry needs to recognize the Forge's Release."""

        return {}


# ----------------------------------------------------------------------
class LanguagePlugin(Plugin):
    """Base class for a Language."""


# ----------------------------------------------------------------------
@hookspec
def GetPlugin() -> Plugin:
    """Return an instance of the Option class in this package."""

    raise NotImplementedError  # pluggy uses only the signature  # pragma: no cover
