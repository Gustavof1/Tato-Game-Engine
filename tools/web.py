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

from tools.build import ROOT, ToolError, cache_value, check_cmake, configure_key, find_cmake, logged
from tools.bundle import browser_loader, runtime_archive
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
    raise ToolError("Activate Emscripten or set EMSDK to your emsdk folder. See docs/WEB.md. "
                    "For a single offline playtest file use python tools/tato.py preview without an SDK.")


def find_ninja(cmake: str) -> str:
    ninja = shutil.which("ninja")
    if not ninja and sys.platform == "win32" and len(Path(cmake).parents) >= 3:
        candidate = Path(cmake).parents[2] / "Ninja/ninja.exe"
        if candidate.is_file():
            ninja = str(candidate)
    if not ninja:
        raise ToolError("Install Ninja or put it on PATH. See docs/WEB.md.")

    return ninja


def doctor_web() -> None:
    """A web-only developer doesn't need Visual Studio or a desktop compiler."""
    print("Target: web")
    print(f"Ninja: {find_ninja(check_cmake())}")
    sdk = sdk_root()
    version = sdk / "emscripten-version.txt"
    print(f"Emscripten {version.read_text().strip() if version.is_file() else ''}: {sdk}")


def build_game(sdk: Path, jobs: int, configure: bool, target: str = "tato_app") -> None:
    cmake = find_cmake()
    ninja = find_ninja(cmake)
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
    logged([cmake, "--build", str(BUILD), "--target", target, "--parallel", str(jobs)],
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


def make_page(name: str, title: str, bindings: dict, shell: Path = SHELL) -> str:
    settings = json.dumps({"id": name, **bindings}, ensure_ascii=True).replace("<", r"\u003c")
    template = (shell / "index.html").read_text(encoding="utf-8")
    # A title or button can contain the other placeholder literally.
    # Substitute in one pass so user text cannot change the JSON structure.
    values = {"@@CONTROLS@@": settings, "@@TITLE@@": escape(title)}
    return re.sub(r"@@(?:CONTROLS|TITLE)@@", lambda match: values[match[0]], template)


def runtime_files(root: Path) -> list[Path]:
    """Share the same boundary for local previews and hosted web games."""
    files = []
    for folder in ("assets", "shaders"):
        source = root / folder
        if source.resolve() != source or not source.is_dir():
            raise ToolError(f"Expected local directory {source}.")
        for file in source.rglob("*"):
            # file_packager matches globs against the entire absolute name.
            # A "*/.*" exclude would silently drop games under ~/.cache.
            if file.name.startswith(".") and file.name != ".gitkeep":
                raise ToolError(f"Move hidden files outside the shipped {folder} directory: {file}")
            if not file.resolve().is_relative_to(source) or (file.is_dir() and file.resolve() != file):
                raise ToolError(f"Refusing to package an external path: {file}")
            if file.is_dir():
                continue
            if not file.is_file():
                raise ToolError(f"Expected a regular file: {file}")
            if file.name != ".gitkeep" and not file.name.endswith((".md", ".schema.json")):
                files.append(file)
    return sorted(files)


def portable_content(root: Path, destination: Path) -> None:
    """Keep the web payload binary, using the exact files shipped by offline preview."""
    with runtime_archive(root) as engine:
        (destination / "game.js").write_text(browser_loader(engine), encoding="utf-8", newline="\n")
        (destination / "game.wasm").write_bytes(engine.read("portable.wasm"))
        (destination / "notices/Emscripten.txt").write_bytes(engine.read("notices/Emscripten.txt"))
    sizes = []
    with (destination / "content.data").open("wb") as data:
        for file in runtime_files(root):
            start = data.tell()
            with file.open("rb") as source:
                shutil.copyfileobj(source, data)
            sizes.append([file.relative_to(root).as_posix(), data.tell() - start])
    loader = (root / "web/portable.js").read_text(encoding="utf-8")
    placeholder = "/*@@FILES@@*/[]"
    if loader.count(placeholder) != 1:
        raise ToolError("Keep the @@FILES@@ placeholder in web/portable.js.")
    (destination / "content.js").write_text(loader.replace(placeholder, json.dumps(sizes)),
                                             encoding="utf-8", newline="\n")


def compiled_content(destination: Path, sdk: Path) -> None:
    # A data-only edit runs just the SDK's official packager. No relink.
    for filename in ("game.js", "game.wasm"):
        if not (BIN / filename).is_file():
            raise ToolError("No web binary. Run python tools/tato.py web without --no-build.")
        shutil.copy2(BIN / filename, destination)
    runtime_files(ROOT)
    mounts = []
    for folder in ("assets", "shaders"):
        source = ROOT / folder
        mounts.append(source.as_posix().replace("@", "@@") + "@/" + folder)
    logged([sys.executable, str(sdk / "tools/file_packager.py"), "content.data",
            "--preload", *mounts, "--exclude", "*.md", "*.schema.json", "*/.gitkeep",
            "--no-node", "--js-output=content.js"], BUILD / "logs/content.log", cwd=destination)
    if (sdk / "LICENSE").is_file():
        shutil.copy2(sdk / "LICENSE", destination / "notices/Emscripten.txt")


def stage(destination: Path, sdk: Path | None, name: str, title: str, bindings: dict) -> None:
    shutil.copytree(ROOT / "notices", destination / "notices")
    if sdk is None:
        portable_content(ROOT, destination)
    else:
        compiled_content(destination, sdk)
    for filename in ("host.js", "host.css"):
        shutil.copy2(SHELL / filename, destination)
    (destination / "index.html").write_text(make_page(name, title, bindings), encoding="utf-8")
    shutil.copy2(ROOT / "THIRD_PARTY.md", destination)
    shutil.copy2(ROOT / "LICENSE", destination)
    for filename in ("content.data", "content.js", "game.js", "game.wasm"):
        if not (destination / filename).stat().st_size:
            raise ToolError(f"Empty browser output: {filename}")


class GameHandler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".wasm": "application/wasm",
                      ".js": "text/javascript", ".data": "application/octet-stream"}

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def web(name: str, jobs: int, no_build: bool, configure: bool, archive: bool, serve: bool, port: int,
        portable: bool = False) -> None:
    if portable and (configure or no_build):
        raise ToolError("Use --portable alone, without --configure or --no-build.")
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
    sdk = None if portable else sdk_root()
    if portable and BUILD.resolve() == BUILD:
        BUILD.mkdir(exist_ok=True)
    if sdk and not no_build:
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
