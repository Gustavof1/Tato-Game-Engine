"""Export a local, independent game from a Tato clone or extracted GitHub ZIP."""

from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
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
            "Record observations separately from decisions. Note blocks or graphics for the first build, "
            "the chosen style, reference rights and the next question.\n"
        ),
    }


GAME = "tato.game.json"
MANIFEST = "tools/template-files.txt"
STUDIO = ".agents/skills/tato-game-engine/scripts/tato_design.py"


def game_readme(blank: bool) -> str:
    intro = ("This game starts with a design conversation. The first playable scene begins empty."
             if blank else "This game starts with Tato's movement example. Replace it as the design evolves.")
    return f"""# Your game

{intro}
This is already the game folder. Keep working here, including when switching assistants.

## Start with your idea

Give your assistant **this folder** and your idea or latest feedback. Try this message.

> Read AGENTS.md, run `python tools/tato.py status` and continue this game.
> Respect the decisions we've made. Show me what needs my input.

The [project brief](docs/PROJECT.md) records what's agreed and what to try next.
Choose a quick test with simple blocks or ask for graphics in the first
playable scene. You can request image examples to compare before choosing.
When the [design review](docs/DESIGN.md) is ready, open `design/Game-Design.html`
in a browser. Return your saved review to the assistant or discuss it in chat.

## Play a build

Once there's something to play, run `python tools/tato.py preview --open`.
Your assistant can also send you `out/Play.html`. Open it in a desktop browser.
The standalone preview resets saves when you reload.

Use [desktop builds](docs/BUILD.md) for Windows and Linux or
[web publishing](docs/WEB.md) for a link that also works in mobile browsers.
Keep private notes, API keys and personal references out of published builds.

Built with [Tato Game Engine](https://github.com/Gustavof1/Tato-Game-Engine).
"""


def template_paths(root: Path) -> list[str]:
    """Only named engine files can cross from a downloaded ZIP into a game."""
    manifest = root / MANIFEST
    if not manifest.is_file():
        raise ToolError("Missing template list. Use a fresh Tato clone or extract the full GitHub ZIP.")
    return manifest.read_text(encoding="utf-8").splitlines()


def export(root: Path, stage: Path, blank: bool) -> None:
    # Never copy a working tree wholesale. In a clone use the exact local
    # commit. An extracted GitHub ZIP has no Git history, so use an allowlist.
    overrides = blank_files() if blank else {}
    required = {"tools/tato.py", "AGENTS.md", "CMakeLists.txt", "assets/scene.json", "README.md",
                "docs/DESIGN.md", STUDIO, *overrides}
    overrides["README.md"] = game_readme(blank)

    def copy_files(names, read):
        if not required.issubset(names) or GAME in names:
            raise ToolError("Missing Tato template files. Start from a complete engine download.")
        for name in names:
            parts = name.split("/")
            if ("\\" in name or ":" in name or any(p in ("", ".", "..", ".git") for p in parts)
                    or parts[0] in ("design", "out", "dist") or ".env" in parts):
                raise ToolError(f"Unexpected template entry {name!r}. Use a clean engine download.")
            path = stage.joinpath(*parts)
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as output:
                output.write(overrides[name].encode("utf-8") if name in overrides else read(name))

    origin = {"starter": "blank" if blank else "example"}
    if (root / ".git").exists():
        try:
            result = subprocess.run(["git", "archive", "--format=zip", "HEAD"], cwd=root, capture_output=True)
        except FileNotFoundError as exc:
            raise ToolError("Install Git or extract the official Tato ZIP in a fresh directory.") from exc
        if result.returncode:
            raise ToolError("Cannot export the local commit. " + result.stderr.decode("utf-8", "replace")[-500:])
        with ZipFile(BytesIO(result.stdout)) as archive:
            names = [f.filename for f in archive.infolist() if not f.is_dir()]
            copy_files(names, archive.read)
            if archive.comment:
                origin["templateCommit"] = archive.comment.decode("ascii")
    else:
        def from_disk(name):
            path = root / name
            if path.resolve() != path or not path.is_file():
                raise ToolError(f"Missing or linked {name}. Extract the entire Tato ZIP, including hidden files.")
            return path.read_bytes()

        copy_files(template_paths(root), from_disk)
    (stage / GAME).write_text(json.dumps(origin, indent=2) + "\n", encoding="utf-8", newline="\n")


def create(root: Path, target: Path, blank: bool, design: list[str] | None = None) -> None:
    root = root.resolve()
    if (root / GAME).exists() or (root / "design/plan.json").exists():
        raise ToolError("This is already a game. Run python tools/tato.py status or start from a clean template.")
    if target.exists() or target.is_symlink():
        raise ToolError(f"Choose a new directory. Already exists: {target}")
    target = target.resolve()
    if target.is_relative_to(root):
        raise ToolError("Choose a folder outside this template, for example ../MyGame.")

    # Publish only a complete project. An invalid pitch or incomplete download
    # must leave the requested name free for a corrected attempt.
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".tato-", dir=target.parent) as temp:
        stage = Path(temp) / "game"
        stage.mkdir()
        export(root, stage, blank)
        if design is not None:
            result = subprocess.run([sys.executable, str(stage / STUDIO), "init", *design],
                                    cwd=stage, encoding="utf-8", capture_output=True)
            if result.returncode:
                raise ToolError(result.stderr.strip())
        if target.exists() or target.is_symlink():
            raise ToolError(f"Choose a new directory. Already exists: {target}")
        stage.rename(target)
