from copier_projectscaffolding.plugin_api import Context, Kind, LanguagePlugin, Template, hookimpl


# ----------------------------------------------------------------------
class TypedPlugin(LanguagePlugin):
    def GetId(self) -> str:
        return "typed"

    def GetLabel(self) -> str:
        return "Typed"

    def GetWorksWith(self) -> dict[Kind, list[str]]:
        return {Kind.SCM: ["alpha", "beta"], Kind.FORGE: ["hosted", "none"]}

    def GetFiles(self, context: Context) -> list[Template]:
        files = super().GetFiles(context)

        if context.scm != "alpha":
            files = [file for file in files if file.path != "src/version.txt"]

        return files


# ----------------------------------------------------------------------
@hookimpl
def GetPlugin() -> LanguagePlugin:
    return TypedPlugin()
