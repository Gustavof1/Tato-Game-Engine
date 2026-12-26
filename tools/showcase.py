"""Pack explicit Skyspool and Sunwake project files for the shared Pages player."""

import argparse
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import BadZipFile, ZipFile, ZipInfo

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.build import ROOT, ToolError
from tools.bundle import runtime_archive

SITE = ROOT / "website"

# Keep this release boundary explicit. Neither a new file in a game folder
# nor a path written into its playtests can expand the public download.
BASE = {
    "assets/scene.json", "assets/credits.json", "assets/scripts/main.lua",
    "assets/localization/localization.json", "assets/localization/pt-BR.json",
    "shaders/resolve.frag", "shaders/screen.vert", "shaders/sky.frag",
    "shaders/surface.frag", "shaders/surface.vert",
}
GAME_FILES = {
    "Skyspool": BASE | {
        *(f"assets/{look}/{sprite}.png" for look in ("blocks", "sunset", "moon")
          for sprite in ("runner", "sky", "island", "star", "gate", "mark1", "mark2")),
        *(f"assets/{look}/{sprite}.png" for look in ("sunset", "moon")
          for sprite in ("trees0", "trees1", "air", "kite", "dust", "halo", "pulse", "wings")),
    },
    "Sunwake": BASE | {
        "assets/scripts/sets.lua", "assets/coast/propeller.glb",
        *(f"assets/coast/{model}_{look}.glb" for look in ("blocks", "low", "pro")
          for model in ("balloon", "coast", "gardens", "gate", "lighthouse", "plane", "rock")),
    },
}
REPLAYS = {
    "Skyspool": {f"tests/{name}.json" for name in (
        "blunder", "boost", "fall", "late", "perfect", "prompt", "relaxed", "rescue", "reset", "retry", "switch"
    )},
    "Sunwake": {f"tests/{name}.json" for name in ("ace", "race", "reset", "start", "switch")},
}
CONTROLS = {
    "Skyspool": """Cross 12 gaps and collect all 48 stars. Press Space or Jump to start.
Press again to leap, then once more in midair for a double jump across
a wide gap. Landing restores both jumps. Space retries after a fall.
Collect every star on two consecutive jumps and land both to earn a
rescue wing. It catches one fall automatically. Keep collecting complete
arcs of stars to build a landing bonus or earn a new wing.
Use 1 for Blocks, 2 for Sunset or 3 for Moonlight. R resets the run.

Change the jump timing in `assets/scripts/main.lua` or redraw the sprites
in `assets/blocks/`, `assets/sunset/` and `assets/moon/`.""",
    "Sunwake": """Press Space or Roll to take off. Steer through 18 gates with A and D
on the WASD keys, the left and right arrows or the touch stick. Press
Space during a pass to barrel roll for bonus points. Every third gate
glows blue. Start your roll as its halo closes to pass upside down for
300 extra points. Aim for the center and string together clean passes.
Use 1 for Blocks, 2 for Low poly or 3
for the textured look. R resets the race.

Adjust the gate positions in `assets/scripts/main.lua` or change the models
in `assets/coast/`. Keep `assets/scripts/sets.lua` consistent with the scene.""",
}


def readme(name: str) -> bytes:
    return f"""# {name}

{CONTROLS[name]}

## Make your own version

Use Python 3.10+ and Node.js. The local preview uses Tato's own controls.
The website adds its own buttons, sound effects and score display.

1. Extract the [Tato engine ZIP](https://github.com/Gustavof1/Tato-Game-Engine/archive/refs/heads/main.zip)
   including hidden folders. Extract {name}.zip separately.
2. In the engine directory, create a new project with
   `python tools/tato.py new ../My{name} --blank`.
3. From the extracted {name} folder, merge the contents of `assets/`,
   `shaders/`, `tests/` and `web/` into the matching directories in My{name}.
   Overwrite matching starter files in the new project. Keep the other
   files, including Tato's web host and tools.
4. In My{name}, run `python tools/tato.py preview --test`. This checks
   the game and its replay tests. Open `out/Play.html` and choose Start game.
5. After editing, update the tests if the rules change and run the same
   preview command again.

On Linux, use python3 if needed. See LICENSE, assets/credits.json and
credits.txt for the original artwork, code and third-party notices.
""".encode()


def download(name: str) -> set[str]:
    return GAME_FILES[name] | REPLAYS[name] | {"tests/playtests.json", "web/controls.json"}


def validate(name: str, files: dict[str, bytes]) -> None:
    scene = json.loads(files["assets/scene.json"])
    if scene.get("title") != name or scene.get("script") != "assets/scripts/main.lua":
        raise ValueError(f"Choose the separate {name} game folder.")
    cases = json.loads(files["tests/playtests.json"])
    if {case["input"] for case in cases if "input" in case} != REPLAYS[name]:
        raise ValueError(f"Review the {name} replay allowlist before exporting changed fixtures.")
    expected = {path for path in GAME_FILES[name] if path.endswith((".glb", ".png"))}
    credits = json.loads(files["assets/credits.json"])
    if {path for entry in credits["assets"] for path in entry["files"]} != expected:
        raise ValueError(f"Check the assets and credits for {name}.")


def game_files(root: Path) -> tuple[str, dict[str, bytes]]:
    root = root.resolve(strict=True)
    scene = root / "assets/scene.json"
    if root == ROOT or scene.resolve() != scene or not scene.is_file():
        raise ValueError("Choose a separate Skyspool or Sunwake game folder.")
    name = json.loads(scene.read_bytes()).get("title")
    if name not in GAME_FILES:
        raise ValueError("Expected Skyspool or Sunwake as the scene title.")
    files = {}
    for path in sorted(download(name)):
        file = root / path
        if file.resolve() != file or not file.is_file():
            raise ValueError(f"Expected a local game file: {path}")
        data = file.read_bytes()
        # Normalize text from Windows checkouts. Binary models and textures
        # must survive byte for byte, including embedded CRLF sequences.
        if file.suffix in (".json", ".lua", ".frag", ".vert"):
            data = data.replace(b"\r\n", b"\n")
        files[path] = data
    validate(name, files)
    return name, files


def package(name: str, files: dict[str, bytes]) -> tuple[bytes, bytes]:
    # Stored ZIP entries have byte offsets. The browser mounts the same
    # files people download without a ZIP library or a second asset bundle.
    data = BytesIO()
    with ZipFile(data, "w") as archive:
        for path, payload in sorted(files.items()):
            entry = ZipInfo(path)  # Fixed epoch, stored without compression.
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, payload)
    with ZipFile(data) as archive:
        index = [[i.filename, i.header_offset + len(i.FileHeader()), i.file_size]
                 for i in archive.infolist() if i.filename in GAME_FILES[name]]
    return data.getvalue(), (json.dumps(index, indent=2) + "\n").encode()


def verify_game(name: str) -> None:
    """Check the exact archive and every range mounted by the browser."""
    site = SITE / name.lower()
    data = (site / f"{name}.zip").read_bytes()
    index = json.loads((site / "files.json").read_text("utf-8"))
    if [row[0] for row in index] != sorted(GAME_FILES[name]):
        raise ValueError(f"The live {name} demo and its game file list differ.")
    try:
        with ZipFile(BytesIO(data)) as archive:
            doc = name.upper() + ".md"
            allowed = download(name) | {"LICENSE", doc, "credits.txt"}
            if sorted(archive.namelist()) != sorted(allowed) or archive.testzip():
                raise ValueError(f"Check the public {name} download.")
            if archive.read("credits.txt") != (site / "credits.txt").read_bytes() or archive.read(doc) != readme(name):
                raise ValueError(f"{name} credits or instructions changed. Rebuild the download.")
            validate(name, {path: archive.read(path) for path in download(name)})
            for path, start, size in index:
                if data[start:start + size] != archive.read(path):
                    raise ValueError(f"Rebuild {name}. Stale byte range for {path}.")
    except BadZipFile as error:
        raise ValueError(f"Invalid {name} archive.") from error


def verify() -> None:
    for name in GAME_FILES:
        verify_game(name)


def pack(roots: list[Path]) -> None:
    projects = [game_files(root) for root in roots]
    if len({name for name, _ in projects}) != len(projects):
        raise ValueError("Choose each game only once.")
    with runtime_archive(ROOT) as runtime:
        binaries = {path: runtime.read(path) for path in ("portable.js", "portable.wasm")}
        notices = [runtime.read(path) for path in sorted(runtime.namelist()) if path not in binaries]
    # Both games share one host and runtime. Only the selected ZIP is fetched.
    outputs = {f"skyspool/{path}": data for path, data in binaries.items()}
    for name, files in projects:
        site = name.lower()
        joined = b"\n\n".join([f"{name} artwork".encode(), files["assets/credits.json"], *notices])
        credits = b"\n".join(line.rstrip() for line in joined.splitlines()).rstrip() + b"\n"
        files.update({name.upper() + ".md": readme(name),
                      "LICENSE": (ROOT / "LICENSE").read_bytes().replace(b"\r\n", b"\n"),
                      "credits.txt": credits})
        outputs[f"{site}/{name}.zip"], outputs[f"{site}/files.json"] = package(name, files)
        outputs[f"{site}/credits.txt"] = credits
    for path, content in outputs.items():
        target = SITE / path
        if target.resolve() != target:
            raise ValueError(f"Expected a local site file: {path}")
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(content)
    for name, files in projects:
        verify_game(name)
        count = len(json.loads(files["tests/playtests.json"]))
        print(f"Packed {name} with {len(GAME_FILES[name])} runtime files and {count} playtests.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("games", type=Path, nargs="+", help="separate Skyspool and/or Sunwake game folders")
    args = parser.parse_args()
    try:
        pack(args.games)
    except (OSError, ValueError, ToolError) as error:
        parser.error(str(error))
