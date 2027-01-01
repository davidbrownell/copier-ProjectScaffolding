# noqa: INP001
"""Creates the Vite+ project."""

import json
import subprocess

from pathlib import Path

lazy from dbrownell_Common.Streams.DoneManager import DoneManager


#  ----------------------------------------------------------------------
def Initialize(dm: DoneManager) -> None:
    """Create the Vite+ project and merge the template's values into package.json."""

    for function in [
        _VerifyVp,
        _CreateProject,
        _AddDevDependencies,
        _AugmentPackageJson,
    ]:
        function(dm)
        if dm.result < 0:
            return


#  ----------------------------------------------------------------------
#  ----------------------------------------------------------------------
#  ----------------------------------------------------------------------
def _VerifyVp(dm: DoneManager) -> None:
    with dm.Nested("Verifying that Vite+ is up-to-date...") as nested_dm:
        return_code, output = _Run(nested_dm, ["vp", "upgrade", "--check"])
        if return_code != 0:
            return

        # `vp create` pins the project to the version of Vite+ that runs it
        if "Already up to date" not in output:
            nested_dm.WriteError(f"{output}\nRun 'vp upgrade' and try again.\n")


#  ----------------------------------------------------------------------
def _CreateProject(dm: DoneManager) -> None:
    if Path("package.json").exists():
        dm.WriteInfo("package.json already exists.\n")
        return

    with dm.Nested("Creating Vite+ project...") as nested_dm:
        _Run(
            nested_dm,
            [
                "vp",
                "create",
                "vite:library",
                "--directory",
                ".",
                # Files provided by the template (such as vite.config.ts) take precedence over the library
                # template's versions.
                "--keep-existing",
                "--package-manager",
                "pnpm",
                "--no-interactive",
                "--no-git",
                "--no-agent",
                "--no-editor",
            ],
        )


#  ----------------------------------------------------------------------
def _AddDevDependencies(dm: DoneManager) -> None:
    with dm.Nested("Adding dev dependencies...") as nested_dm:
        _Run(
            nested_dm,
            [
                "vp",
                "add",
                "--save-dev",
                "@arethetypeswrong/core",
                "@changesets/cli",
                "@vitest/coverage-v8",
                "publint",
            ],
        )


#  ----------------------------------------------------------------------
def _AugmentPackageJson(dm: DoneManager) -> None:
    with dm.Nested("Augmenting package.json..."):
        package_json_filename = Path("package.json")
        additions_filename = Path(__file__).parent / "additions" / "package.json"

        package_json = json.loads(package_json_filename.read_text(encoding="utf-8"))
        _MergeJson(package_json, json.loads(additions_filename.read_text(encoding="utf-8")))

        package_json_filename.write_text(json.dumps(package_json, indent=2) + "\n", encoding="utf-8")


#  ----------------------------------------------------------------------
def _MergeJson(content: dict[str, object], additions: dict[str, object]) -> None:
    # Additions replace existing values rather than duplicating them so that merging can be repeated. A null
    # addition removes the value (such as the license when none was selected).
    for key, value in additions.items():
        existing = content.get(key)

        if value is None:
            content.pop(key, None)
        elif isinstance(value, dict) and isinstance(existing, dict):
            _MergeJson(existing, value)
        else:
            content[key] = value


#  ----------------------------------------------------------------------
def _Run(dm: DoneManager, args: list[str]) -> tuple[int, str]:
    result = subprocess.run(  # noqa: S603
        args,
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )

    if result.returncode != 0:
        dm.WriteError(result.stdout)

    return result.returncode, result.stdout
