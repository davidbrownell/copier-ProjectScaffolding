"""The Option for no Language."""

from typing import override

from copier_projectscaffolding.plugin_api import Kind, LanguagePlugin, hookimpl


# ----------------------------------------------------------------------
class NoLanguagePlugin(LanguagePlugin):
    """Projects without a programming language."""

    # ----------------------------------------------------------------------
    @override
    def GetId(self) -> str:
        return "none"

    # ----------------------------------------------------------------------
    @override
    def GetLabel(self) -> str:
        return "None"

    # ----------------------------------------------------------------------
    @override
    def GetWorksWith(self) -> dict[Kind, list[str]]:
        return {Kind.SCM: ["git", "mercurial"], Kind.FORGE: ["github", "gitlab", "none"]}


# ----------------------------------------------------------------------
@hookimpl
def GetPlugin() -> LanguagePlugin:
    """Supply the Option class."""

    return NoLanguagePlugin()
