from copier_projectscaffolding.plugin_api import ForgePlugin, hookimpl


# ----------------------------------------------------------------------
class NoForgePlugin(ForgePlugin):
    def GetId(self) -> str:
        return "none"

    def GetLabel(self) -> str:
        return "None"

    def GetDevelopmentFile(self) -> str:
        return "DEVELOPMENT.md"


# ----------------------------------------------------------------------
@hookimpl
def GetPlugin() -> ForgePlugin:
    return NoForgePlugin()
