"""The Option for no Forge."""

from typing import override

from copier_projectscaffolding.plugin_api import ForgePlugin, hookimpl


# ----------------------------------------------------------------------
class NoForgePlugin(ForgePlugin):
    """Projects that are not hosted on a Forge."""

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
    def GetDevelopmentFile(self) -> str:
        return "DEVELOPMENT.md"


# ----------------------------------------------------------------------
@hookimpl
def GetPlugin() -> ForgePlugin:
    """Supply the Option class."""

    return NoForgePlugin()
