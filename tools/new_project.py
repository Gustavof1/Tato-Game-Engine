"""Export a local, independent game from a committed Tato template."""

from io import BytesIO
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile

from tools.build import ToolError


def blank_files() -> dict[str, str]:
    """Replace only the preview. Keep modules, schemas and engine checks."""
    scene = {"$schema": "./scene.schema.json", "title": "Prototype",
             "script": "assets/scripts/main.lua", "entities": []}
    smoke = [{"name": "Startup completes", "ticks": 120, "expect": {"ticks": 120}}]
    return {
        "assets/scene.json": json.dumps(scene, indent=2) + "\n",
        "web/controls.json": '{"move": null, "look": null, "buttons": []}\n',
        "assets/localization/pt-BR.json": '{"strings": {}}\n',
        "assets/scripts/main.lua": (
            "-- Keep rules in separate modules as the prototype grows.\n"
            "function update(dt)\nend\n\nfunction draw()\nend\n"
        ),
        "tests/playtests.json": json.dumps(smoke, indent=2) + "\n",
        "docs/PROJECT.md": (
            "# Project brief\n\n**Phase** — Design\n\n"
            "Start with [Design Studio](DESIGN.md). Share the interactive GDD and discuss it\n"
            "before gameplay work. Record the agreed scope here when moving to Prototype.\n\n"
            "## Design decisions\n\n"
            "- Original pitch and constraints\n- Feedback from the player\n"
            "- Agreed first playtest\n- Open questions and deferred choices\n\n"
            "## First playtest\n\n"
            "The [scene](../assets/scene.json) starts empty. Connect the first playable loop\n"
            "in [main.lua](../assets/scripts/main.lua) and adapt the [playtests](../tests/README.md).\n"
            "The movement example in the engine docs is reference material.\n\n"
            "- Action and goal\n- Controls and restart\n- Assumptions and constraints\n"
            "- One question for the player\n\n## Feedback and next change\n\n"
            "Record observations separately from decisions. Defer art until the player is ready.\n"
        ),
    }


def create(root: Path, target: Path, blank: bool) -> None:
    root = root.resolve()
    target = target.absolute()
    if target.exists() or target.is_symlink():
        raise ToolError(f"Choose a new directory. Already exists: {target}")
    target = target.resolve()
    if target.is_relative_to(root):
        raise ToolError("Choose a folder outside this template, for example ../MyGame.")
    if not (root / ".git").exists():
        raise ToolError("Run new from a local Git clone, or unpack the template ZIP into a fresh folder.")

    # Export committed files only. An agent should never inherit this checkout's
    # remote, ignored credentials, build outputs or pending experiments.
    try:
        result = subprocess.run(["git", "archive", "--format=zip", "HEAD"], cwd=root, capture_output=True)
    except FileNotFoundError as exc:
        raise ToolError("Install Git to export the template. See docs/BUILD.md.") from exc
    if result.returncode:
        raise ToolError("Cannot export the local commit. " + result.stderr.decode("utf-8", "replace")[-500:])
    overrides = blank_files() if blank else {}
    with ZipFile(BytesIO(result.stdout)) as archive:
        required = {"tools/tato.py", "AGENTS.md", "CMakeLists.txt", "assets/scene.json",
                    "docs/DESIGN.md", ".agents/skills/tato-game-engine/scripts/tato_design.py", *overrides}
        if not required.issubset(archive.namelist()):
            raise ToolError("The current commit is missing Tato template files.")
        target.mkdir(parents=True, exist_ok=False)
        for item in archive.infolist():
            if item.is_dir():
                continue
            path = (target / item.filename).resolve()
            if not path.is_relative_to(target):
                raise ToolError("Invalid path in template archive.")
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as output:
                if item.filename in overrides:
                    output.write(overrides[item.filename].encode("utf-8"))
                else:
                    output.write(archive.read(item))
