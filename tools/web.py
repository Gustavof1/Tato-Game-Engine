"""Build the same game for WebGL 2. No npm, network services or server runtime."""

from functools import partial
from html import escape
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

from tools.build import ROOT, ToolError, cache_value, configure_key, find_cmake, logged
from tools.project_json import load_json

BUILD = ROOT / "build-web"
SHELL = ROOT / "web"
BIN = BUILD / "bin/Release"


def sdk_root() -> Path:
    """Prefer an activated SDK, then reuse the game's configured toolchain."""
    choices = []
    if os.environ.get("EMSDK"):
        choices.append(Path(os.environ["EMSDK"]) / "upstream/emscripten")
    if emcc := shutil.which("emcc"):
        choices.append(Path(emcc).resolve().parent)
    # A new agent terminal may not have inherited the first shell's PATH.
    # Only trust a generated cache for this checkout, never a copied one.
    cache = BUILD / "CMakeCache.txt"
    source = cache_value(cache, "CMAKE_HOME_DIRECTORY")
    toolchain = cache_value(cache, "CMAKE_TOOLCHAIN_FILE")
    if source and toolchain and Path(source).resolve() == ROOT:
        file = Path(toolchain)
        if file.is_absolute() and file.parts[-4:] == ("cmake", "Modules", "Platform", "Emscripten.cmake"):
            choices.append(file.parents[3])
    choices.extend([ROOT / "build-cache/emsdk/upstream/emscripten",
                    Path.home() / "emsdk/upstream/emscripten"])
    for folder in choices:
        if (folder / "tools/file_packager.py").is_file() and (
                folder / "cmake/Modules/Platform/Emscripten.cmake").is_file():
            return folder.resolve()
    raise ToolError("Activate Emscripten or set EMSDK to your emsdk folder. See docs/WEB.md.")


def build_game(sdk: Path, jobs: int, configure: bool) -> None:
    cmake = find_cmake()
    ninja = shutil.which("ninja")
    if not ninja and sys.platform == "win32" and len(Path(cmake).parents) >= 3:
        candidate = Path(cmake).parents[2] / "Ninja/ninja.exe"
        if candidate.is_file():
            ninja = str(candidate)
    if not ninja:
        raise ToolError("Install Ninja or put it on PATH. See docs/WEB.md.")

    cache = BUILD / "CMakeCache.txt"
    toolchain = sdk / "cmake/Modules/Platform/Emscripten.cmake"
    for key, expected in (("CMAKE_HOME_DIRECTORY", ROOT), ("CMAKE_TOOLCHAIN_FILE", toolchain)):
        if (value := cache_value(cache, key)) and Path(value).resolve() != expected:
            raise ToolError(f"{BUILD} uses {value}. Move it aside before switching workspaces or SDKs.")
    stamp = BUILD / "tato-configured.txt"
    version = sdk / "emscripten-version.txt"
    signature = configure_key() + (version.read_text().strip() if version.exists() else "")
    if (configure or not (BUILD / "build.ninja").exists() or not stamp.exists()
            or stamp.read_text(encoding="utf-8") != signature):
        logged([cmake, "-S", str(ROOT), "-B", str(BUILD), "-G", "Ninja",
                f"-DCMAKE_MAKE_PROGRAM={Path(ninja).as_posix()}",
                f"-DCMAKE_TOOLCHAIN_FILE={toolchain.as_posix()}",
                f"-DTATO_DOWNLOAD_DIR:PATH={ROOT / 'build-cache/downloads'}",
                "-DCMAKE_BUILD_TYPE=Release", "-DTATO_TOOLS=OFF"], BUILD / "logs/configure.log")
        stamp.write_text(signature, encoding="utf-8")
    logged([cmake, "--build", str(BUILD), "--target", "tato_app", "--parallel", str(jobs)],
           BUILD / "logs/build.log")


def controls(file: Path) -> dict:
    """Keep the HTML and agent-editable bindings in sync without an npm build."""
    data = load_json(file)

    def valid(text):
        return isinstance(text, str) and 0 < len(text.strip()) <= 32 and "\0" not in text

    if not isinstance(data, dict) or set(data) != {"move", "look", "buttons"}:
        raise ToolError(f"{file} needs move, look and buttons. See docs/WEB.md.")
    for pad in ("move", "look"):
        keys = data[pad]
        if keys is not None and (not isinstance(keys, list) or len(keys) != 4 or not all(map(valid, keys))):
            raise ToolError(f"{file} {pad} must be null or four key names in left/right/up/down order.")
    buttons = data["buttons"]
    if not isinstance(buttons, list) or len(buttons) > 4 or any(
            not isinstance(b, dict) or set(b) != {"label", "key"} or
            not valid(b["label"]) or not valid(b["key"]) for b in buttons):
        raise ToolError(f"{file} expects up to four buttons with a label and key.")
    return data


def make_page(name: str, title: str, bindings: dict) -> str:
    settings = json.dumps({"id": name, **bindings}, ensure_ascii=True).replace("<", r"\u003c")
    template = (SHELL / "index.html").read_text(encoding="utf-8")
    # A title or button can contain the other placeholder literally.
    # Substitute in one pass so user text cannot change the JSON structure.
    values = {"@@CONTROLS@@": settings, "@@TITLE@@": escape(title)}
    return re.sub(r"@@(?:CONTROLS|TITLE)@@", lambda match: values[match[0]], template)


def stage(destination: Path, sdk: Path, name: str, title: str, bindings: dict) -> None:
    # A data-only edit runs just the SDK's official packager. No relink.
    for filename in ("game.js", "game.wasm"):
        if not (BIN / filename).is_file():
            raise ToolError("No web binary. Run python tools/tato.py web without --no-build.")
        shutil.copy2(BIN / filename, destination)
    mounts = []
    for folder in ("assets", "shaders"):
        source = ROOT / folder
        if source.resolve() != source or not source.is_dir():
            raise ToolError(f"Expected local directory {source}.")
        for file in source.rglob("*"):
            # file_packager matches globs against the entire absolute name.
            # A "*/.*" exclude would silently drop games under ~/.cache.
            if file.name.startswith(".") and file.name != ".gitkeep":
                raise ToolError(f"Move hidden files outside the shipped {folder} directory: {file}")
            if not file.resolve().is_relative_to(source) or (file.is_dir() and file.resolve() != file):
                raise ToolError(f"Refusing to package an external path: {file}")
        mounts.append(source.as_posix().replace("@", "@@") + "@/" + folder)
    logged([sys.executable, str(sdk / "tools/file_packager.py"), "content.data",
            "--preload", *mounts, "--exclude", "*.md", "*.schema.json", "*/.gitkeep",
            "--no-node", "--js-output=content.js"], BUILD / "logs/content.log", cwd=destination)
    for filename in ("host.js", "host.css"):
        shutil.copy2(SHELL / filename, destination)
    (destination / "index.html").write_text(make_page(name, title, bindings), encoding="utf-8")
    shutil.copytree(ROOT / "notices", destination / "notices")
    shutil.copy2(ROOT / "THIRD_PARTY.md", destination)
    shutil.copy2(ROOT / "LICENSE", destination)
    if (sdk / "LICENSE").is_file():
        shutil.copy2(sdk / "LICENSE", destination / "notices/Emscripten.txt")
    for filename in ("content.data", "content.js", "game.js", "game.wasm"):
        if not (destination / filename).stat().st_size:
            raise ToolError(f"Empty browser output: {filename}")


class GameHandler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".wasm": "application/wasm",
                      ".js": "text/javascript", ".data": "application/octet-stream"}

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def web(name: str, jobs: int, no_build: bool, configure: bool, archive: bool, serve: bool, port: int) -> None:
    if jobs < 1 or not 1 <= port <= 65535 or (no_build and configure):
        raise ToolError("Use positive --jobs, port 1–65535 and at most one of --no-build or --configure.")
    bundle = ROOT / "dist" / (name + "-web.zip")
    if archive and (bundle.exists() or bundle.resolve() != bundle):
        raise ToolError(f"Move the previous archive before packaging: {bundle}")
    bindings = controls(SHELL / "controls.json")
    scene = load_json(ROOT / "assets/scene.json")
    title = scene.get("title") if isinstance(scene, dict) else None
    if not isinstance(title, str) or not title.strip():
        title = name
    sdk = sdk_root()
    if not no_build:
        build_game(sdk, jobs, configure)

    site = BUILD / "site"
    if not BUILD.is_dir() or site.resolve() != site:
        raise ToolError("Build the game first and use a local build-web/site directory.")
    # Stage only runtime files in a fresh directory. Neither stale outputs
    # nor the project's design documents can leak into a release archive.
    with TemporaryDirectory(dir=BUILD) as tmp:
        fresh = Path(tmp)
        stage(fresh, sdk, name, title, bindings)
        if archive:
            bundle.parent.mkdir(exist_ok=True)
            with ZipFile(bundle, "x", compression=ZIP_DEFLATED) as output:
                for file in sorted(fresh.rglob("*")):
                    if file.is_file():
                        output.write(file, file.relative_to(fresh))
            print(f"Archive: {bundle}")
        shutil.copytree(fresh, site, dirs_exist_ok=True)
    print(f"Web build: {site} (use HTTP or HTTPS, not file://)")
    if serve:
        handler = partial(GameHandler, directory=str(site))
        with ThreadingHTTPServer(("127.0.0.1", port), handler) as server:
            print(f"Play at http://127.0.0.1:{port}/ • Ctrl+C to stop", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
