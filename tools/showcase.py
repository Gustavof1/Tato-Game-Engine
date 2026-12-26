"""Export a separate, trusted Skyspool project and its replay fixtures for Pages."""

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

SITE = ROOT / "website/skyspool"

# Keep this release boundary explicit. Neither a new file in a game folder
# nor a path written into its playtests can expand the public download.
REPLAYS = {f"tests/{name}.json" for name in (
    "early", "fall", "first", "jump", "last", "restart", "short", "streak", "switch", "waiting"
)}
GAME_FILES = {
    "assets/scene.json", "assets/credits.json", "assets/scripts/main.lua",
    "assets/localization/localization.json", "assets/localization/pt-BR.json",
    "shaders/resolve.frag", "shaders/screen.vert", "shaders/sky.frag",
    "shaders/surface.frag", "shaders/surface.vert",
    *(f"assets/{look}/{sprite}.png" for look in ("blocks", "sunset", "moon")
      for sprite in ("runner", "sky", "trees0", "trees1", "island", "star", "dust")),
}
DOWNLOAD = GAME_FILES | REPLAYS | {"tests/playtests.json", "web/controls.json"}

README = """# Skyspool

Run with Space or Jump, press again in the gold zone, and land to score.
Switch between Blocks, Sunset and Moonlight with 1, 2 and 3, even in midair.
R returns to the start and clears your streak. The website adds its own
buttons, instructions and score panel. The local preview uses Tato's controls.

## Make your own version

Use Python 3.10+ and Node.js. No compiler is required for the preview.

1. Extract the [Tato engine ZIP](https://github.com/Gustavof1/Tato-Game-Engine/archive/refs/heads/main.zip)
   including hidden folders. Extract Skyspool.zip separately.
2. In the engine directory, create a new project with
   `python tools/tato.py new ../MySkyspool --blank`.
3. From the extracted Skyspool folder, merge the contents of `assets/`,
   `shaders/`, `tests/` and `web/` into the matching directories in MySkyspool.
   Overwrite matching starter files in the new project. Keep the other
   files, including Tato's web host and tools.
4. In MySkyspool, run `python tools/tato.py preview --test`. This checks
   the game and its replay tests. Open `out/Play.html` and choose Start game.
5. Edit `assets/scripts/main.lua` or redraw one of the three sprite sets,
   then run the preview command again. Update the tests if the rules change.

On Linux, use python3 if needed. See LICENSE, assets/credits.json and
credits.txt for the original artwork, code and third-party notices.
"""


def game_files(root: Path) -> dict[str, bytes]:
    """Validate exactly the bytes that will be served and offered for download."""
    root = root.resolve(strict=True)
    if root == ROOT:
        raise ValueError("Choose the separate Skyspool game folder.")
    files = {}
    for name in sorted(DOWNLOAD):
        path = root / name
        if path.resolve() != path or not path.is_file():
            raise ValueError(f"Expected a local game file: {name}")
        data = path.read_bytes()
        # A Windows checkout can have different line endings from GitHub.
        if path.suffix != ".png":
            data = data.replace(b"\r\n", b"\n")
        files[name] = data
    scene = json.loads(files["assets/scene.json"])
    if scene.get("title") != "Skyspool" or scene.get("script") != "assets/scripts/main.lua":
        raise ValueError("Choose the separate Skyspool game folder.")
    cases = json.loads(files["tests/playtests.json"])
    if {case["input"] for case in cases if "input" in case} != REPLAYS:
        raise ValueError("Review the Skyspool replay allowlist before exporting changed fixtures.")
    return files


def package(files: dict[str, bytes]) -> tuple[bytes, bytes]:
    # Stored ZIP entries have byte offsets. The browser mounts the same
    # files people download without a ZIP library or a second asset bundle.
    data = BytesIO()
    with ZipFile(data, "w") as archive:
        for name, payload in sorted(files.items()):
            entry = ZipInfo(name)  # Fixed epoch, stored without compression.
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, payload)
    with ZipFile(data) as archive:
        index = [[i.filename, i.header_offset + len(i.FileHeader()), i.file_size]
                 for i in archive.infolist() if i.filename in GAME_FILES]
        for name, offset, size in index:
            if data.getbuffer()[offset:offset+size] != archive.read(name):
                raise ValueError(f"Unusable offset for {name}")
    return data.getvalue(), (json.dumps(index, indent=2) + "\n").encode()


def verify() -> None:
    """A stale byte index may load a different sprite or corrupt a script."""
    data = (SITE / "Skyspool.zip").read_bytes()
    index = json.loads((SITE / "files.json").read_text("utf-8"))
    if [row[0] for row in index] != sorted(GAME_FILES):
        raise ValueError("The live demo and its game file list differ.")
    try:
        with ZipFile(BytesIO(data)) as archive:
            allowed = DOWNLOAD | {"LICENSE", "SKYSPOOL.md", "credits.txt"}
            if sorted(archive.namelist()) != sorted(allowed) or archive.testzip():
                raise ValueError("Check the public Skyspool download.")
            if archive.read("credits.txt") != (SITE / "credits.txt").read_bytes():
                raise ValueError("Skyspool credits changed. Rebuild the download.")
            for name, start, size in index:
                if data[start:start + size] != archive.read(name):
                    raise ValueError(f"Rebuild Skyspool. Stale byte range for {name}.")
    except BadZipFile as error:
        raise ValueError("Invalid Skyspool archive.") from error


def pack(root: Path) -> None:
    files = game_files(root)
    with runtime_archive(ROOT) as runtime:
        binaries = {name: runtime.read(name) for name in ("portable.js", "portable.wasm")}
        notices = [runtime.read(name) for name in sorted(runtime.namelist()) if name not in binaries]
    # Normalize trailing spaces and CRLF in notices for cross-platform exports.
    joined = b"\n\n".join([b"Skyspool artwork", files["assets/credits.json"], *notices])
    credits = b"\n".join(line.rstrip() for line in joined.splitlines()).rstrip() + b"\n"
    files.update({"SKYSPOOL.md": README.encode(), "LICENSE": (ROOT / "LICENSE").read_bytes().replace(b"\r\n", b"\n"),
                  "credits.txt": credits})
    binaries["Skyspool.zip"], binaries["files.json"] = package(files)
    binaries["credits.txt"] = credits
    SITE.mkdir(exist_ok=True)
    for name, content in binaries.items():
        target = SITE / name
        if target.resolve() != target:
            raise ValueError(f"Expected a local site file: {name}")
        target.write_bytes(content)
    verify()
    count = len(json.loads(files["tests/playtests.json"]))
    print(f"Packed {len(GAME_FILES)} runtime files and {count} playtests. Review the download before publishing.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    args = parser.parse_args()
    try:
        pack(args.game)
    except (OSError, ValueError, ToolError) as error:
        parser.error(str(error))
