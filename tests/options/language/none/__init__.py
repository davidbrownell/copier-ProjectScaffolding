from copier_projectscaffolding.plugin_api import Kind, LanguagePlugin, hookimpl


# ----------------------------------------------------------------------
class NoLanguagePlugin(LanguagePlugin):
    def GetId(self) -> str:
        return "none"

    def GetLabel(self) -> str:
        return "None"

    def GetWorksWith(self) -> dict[Kind, list[str]]:
        return {Kind.SCM: ["alpha", "beta"], Kind.FORGE: ["hosted", "none"]}


# ----------------------------------------------------------------------
@hookimpl
def GetPlugin() -> LanguagePlugin:
    return NoLanguagePlugin()
