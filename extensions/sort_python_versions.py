# noqa: D100
lazy from jinja2 import Environment
from jinja2.ext import Extension


# ----------------------------------------------------------------------
class SortPythonVersionsExtension(Extension):
    """Extension to parse a comma-delimited string of python versions into a list sorted newest first."""

    def __init__(self, environment: Environment) -> None:
        super().__init__(environment)

        # ----------------------------------------------------------------------
        def SortPythonVersions(value: str) -> list[str]:
            # Versions are sorted numerically, but returned with their original spelling
            versions: list[tuple[tuple[int, int], str]] = []

            for version in value.split(","):
                version = version.strip()  # noqa: PLW2901

                # The validator permits a trailing comma
                if not version:
                    continue

                major, minor = version.split(".")

                versions.append(((int(major), int(minor)), version))

            versions.sort(key=lambda x: x[0])

            return [version[1] for version in reversed(versions)]

        # ----------------------------------------------------------------------

        environment.filters["sortpythonversions"] = SortPythonVersions
