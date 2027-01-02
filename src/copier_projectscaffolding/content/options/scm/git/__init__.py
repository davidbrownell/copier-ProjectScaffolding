"""The git Option."""

from typing import override

from copier_projectscaffolding.plugin_api import Kind, ScmPlugin, hookimpl


# ----------------------------------------------------------------------
class GitPlugin(ScmPlugin):
    """Projects that use git."""

    # ----------------------------------------------------------------------
    @override
    def GetId(self) -> str:
        return "git"

    # ----------------------------------------------------------------------
    @override
    def GetLabel(self) -> str:
        return "git"

    # ----------------------------------------------------------------------
    @override
    def GetWorksWith(self) -> dict[Kind, list[str]]:
        return {Kind.FORGE: ["none"]}

    # ----------------------------------------------------------------------
    @override
    def GetMarkers(self) -> list[str]:
        return [".git"]

    # ----------------------------------------------------------------------
    @override
    def GetInitializeCommand(self) -> list[str]:
        return ["git", "init", "--initial-branch=main"]


# ----------------------------------------------------------------------
@hookimpl
def GetPlugin() -> ScmPlugin:
    """Supply the Option class."""

    return GitPlugin()
