from copier_projectscaffolding.plugin_api import Kind, ScmPlugin, hookimpl


# ----------------------------------------------------------------------
class AlphaPlugin(ScmPlugin):
    def GetId(self) -> str:
        return "alpha"

    def GetLabel(self) -> str:
        return "Alpha"

    def GetWorksWith(self) -> dict[Kind, list[str]]:
        return {Kind.FORGE: ["none"]}

    def GetMarkers(self) -> list[str]:
        return [".alpha"]

    def GetInitializeCommand(self) -> list[str]:
        return ["alpha", "init"]


# ----------------------------------------------------------------------
@hookimpl
def GetPlugin() -> ScmPlugin:
    return AlphaPlugin()
