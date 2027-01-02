from copier_projectscaffolding.plugin_api import Kind, ScmPlugin, hookimpl


# ----------------------------------------------------------------------
class BetaPlugin(ScmPlugin):
    def GetId(self) -> str:
        return "beta"

    def GetLabel(self) -> str:
        return "Beta"

    def GetWorksWith(self) -> dict[Kind, list[str]]:
        return {Kind.FORGE: ["none"]}

    def GetMarkers(self) -> list[str]:
        return [".beta", "_beta"]

    def GetInitializeCommand(self) -> list[str]:
        return ["beta", "init"]


# ----------------------------------------------------------------------
@hookimpl
def GetPlugin() -> ScmPlugin:
    return BetaPlugin()
