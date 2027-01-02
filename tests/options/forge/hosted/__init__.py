from copier_projectscaffolding.plugin_api import ForgePlugin, Kind, hookimpl


# ----------------------------------------------------------------------
class HostedPlugin(ForgePlugin):
    def GetId(self) -> str:
        return "hosted"

    def GetLabel(self) -> str:
        return "Hosted"

    def GetWorksWith(self) -> dict[Kind, list[str]]:
        return {Kind.SCM: ["alpha"]}

    def GetDevelopmentFile(self) -> str:
        return "DEVELOPMENT.md"

    def GetIdentity(self) -> dict[str, str]:
        return {"workflow": ".hosted/validation.yml"}


# ----------------------------------------------------------------------
@hookimpl
def GetPlugin() -> ForgePlugin:
    return HostedPlugin()
