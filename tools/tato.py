"""One stable command for game authors and agents on desktop and the web."""

import argparse
from contextlib import nullcontext
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
from zipfile import ZIP_DEFLATED, ZipFile

# Import this checkout's tools both as a script and under unittest.
if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.asset_manifest import check_assets
from tools.build import DEFAULT_JOBS, PRESET, ROOT, ToolError, build, development, doctor, find_cmake, logged
from tools.new_project import create
from tools.kits import KITS, activate
from tools.playtest import Runner, cases, play, report
from tools.project_json import load_json

SCENE = "assets/scene.json"


def project_context(symbol: str | None = None) -> dict:
    """Stay usable before toolchain setup. Derive the catalog from the editor hints."""
    hints = (ROOT / "docs/tato.lua").read_text(encoding="utf-8-sig")
    if symbol:
        # Keep the same units and return types the editor sees. A single
        # lookup should never require reading the entire API into a chat.
        lines = hints.splitlines()
        for index, line in enumerate(lines):
            match = re.fullmatch(r"function ([\w.]+)\(([^)]*)\) end", line)
            if match and match[1] in (symbol, "tato." + symbol):
                start = index
                while start and lines[start - 1].startswith("---"):
                    start -= 1
                return {"source": "docs/tato.lua", "line": index + 1,
                        "signature": f"{match[1]}({match[2]})",
                        "notes": [item[3:] for item in lines[start:index]]}
        raise ToolError(f"Unknown Lua function {symbol!r}. Use context without a name to list functions.")
    definitions = load_json(ROOT / "assets/scene.schema.json")["$defs"]
    return {
        "brief": "docs/PROJECT.md", "workflow": "AGENTS.md",
        "scene": SCENE, "schema": "assets/scene.schema.json", "lua": "docs/tato.lua",
        "callbacks": re.findall(r"^function (\w+\([^)]*\))", hints, re.MULTILINE),
        "timing": "Access tato inside callbacks only. update runs at 60 Hz. snapshot is simulation-only.",
        "design": {"guide": "docs/DESIGN.md", "plan": "design/plan.json", "record": "design/GDD.md",
                   "review": "design/Game-Design.html", "exists": (ROOT / "design/plan.json").is_file()},
        "commands": ["start", "status", "doctor", "context", "new", "design", "preview", "build", "check",
                     "test", "run", "api", "inspect", "model", "simulate", "capture", "package", "web", "kit",
                     "toolkit", "concepts", "level", "media", "animation"],
        "kits": list(KITS),
        "targets": {"desktop": ["windows", "linux"], "web": "WebGL 2, keyboard and touch",
                    "webGuide": "docs/WEB.md", "touch": "web/controls.json"},
        "shapes": definitions["visual"]["properties"]["shape"]["enum"],
        "shading": definitions["visual"]["properties"]["shading"]["enum"],
        "filters": definitions["visual"]["properties"]["filter"]["enum"],
        "colliders": definitions["collider"]["properties"]["shape"]["enum"],
        "modules": sorted("tato." + p.stem for p in (ROOT / "assets/scripts/tato").glob("*.lua")),
        "bindings": re.findall(r"^function tato\.(\w+\([^)]*\))", hints, re.MULTILINE),
    }


def static_checks() -> None:
    errors = check_assets(ROOT)
    if errors:
        raise ToolError("\n".join(errors[:10]) + f"\n{len(errors)} asset issue(s). See docs/ASSETS.md.")
    # Catch invalid JSON even for scenes other than the active one. Native
    # inspection below owns semantic checks, so there is no second scene parser.
    for file in sorted((ROOT / "assets").rglob("*.json")):
        try:
            load_json(file)
        except ValueError as error:
            raise ToolError(f"{file.relative_to(ROOT)}: {error}") from error
    if not (ROOT / SCENE).is_file():
        raise ToolError(f"Missing startup scene {SCENE}")


def native_checks(exe: Runner, scene: str) -> None:
    declared = [entry.partition("(")[0] for entry in project_context()["bindings"]]
    registered = report(ROOT, exe, "--api")["functions"]
    if sorted(declared) != sorted(registered) or len(set(registered)) != len(registered):
        mismatch = sorted(set(declared).symmetric_difference(registered))
        raise ToolError(f"Update Lua declarations or remove duplicate registrations. Differences: {mismatch}")
    scripts = report(ROOT, exe, "--check-lua")["scripts"]
    metadata = report(ROOT, exe, "--inspect", scene)
    print(f"OK  {scene} | {len(metadata['entities'])} entities | {scripts} scripts | "
          f"{len(registered)} bindings | asset credits")


def run_tests(exe: Runner, graphics: bool, live: bool, game_only: bool = False) -> None:
    checks = cases(ROOT)
    # Even an empty game project gets one exercise of the real start/update path.
    report(ROOT, exe, "--simulate", "120", SCENE)
    print("OK  startup and up to 120 simulation ticks")
    for case in checks:
        play(ROOT, exe, case)
        print("OK  " + case["name"])
    if graphics:
        frame = report(ROOT, exe, "--capture")
        print(f"OK  rendered {frame['width']} x {frame['height']} to {frame['path']}")
    if not game_only and (ROOT / "tests").is_dir():
        # Each engine fixture launches this exact executable in its own
        # temporary project. There is no second build or global test install.
        sys.stdout.flush()
        result = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"],
                                cwd=ROOT, env={**os.environ, "TATO_TEST_EXE": str(exe),
                                               "TATO_TEST_GRAPHICS": "1" if graphics else "0",
                                               "TATO_TEST_LIVE": "1" if live else "0"})
        if result.returncode:
            raise ToolError("Python checks failed.")


def archive_path(folder: Path) -> Path:
    suffix = "-windows-x64.zip" if PRESET == "windows" else "-linux-x64.tar.gz"
    return folder.with_name(folder.name + suffix)


def archive_runtime(folder: Path) -> Path:
    """Keep the complete folder together, including the Linux execute bit."""
    output = archive_path(folder)
    if PRESET == "windows":
        with ZipFile(output, "x", compression=ZIP_DEFLATED) as archive:
            for file in sorted(folder.rglob("*")):
                if file.is_file():
                    archive.write(file, file.relative_to(folder.parent))
    else:
        with tarfile.open(output, "x:gz") as archive:
            archive.add(folder, arcname=folder.name)
    return output


def check_name(name: str) -> None:
    # Separate build trees keep the development shortcuts and save ID intact.
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,62}", name) or re.fullmatch(
            r"(?i:con|prn|aux|nul|com[1-9]|lpt[1-9])", name):
        raise ToolError("Choose a portable application name, e.g. MyGame.")


def package(name: str, jobs: int, archive: bool = False) -> None:
    check_name(name)
    destination = ROOT / "dist" / str(PRESET) / name
    if destination.resolve() != destination or destination.exists():
        raise ToolError(f"Already exists: {destination}. Move the previous package before installing.")
    if archive and (archive_path(destination).exists() or archive_path(destination).is_symlink()):
        raise ToolError(f"Move the previous archive before packaging: {archive_path(destination)}")
    static_checks()
    exe = build(jobs, package_name=name)
    native_checks(exe, SCENE)
    folder = ROOT / f"build-{PRESET}-package"
    install = [find_cmake(), "--install", str(folder), "--config", "Release",
               "--component", "Runtime", "--prefix", str(destination)]
    if PRESET == "linux":
        install.append("--strip")  # Retain debug information in the build tree only.
    logged(install, folder / "logs/install.log")
    # Start the installed scripts from their own directory. Imports that
    # accidentally depend on unshipped files should fail here, before delivery.
    installed = destination / exe.name
    report(destination, installed, "--inspect")
    report(destination, installed, "--check-lua")
    report(destination, installed, "--simulate", "120")
    print(f"Installed and checked startup in {destination}")
    if archive:
        print(f"Archive: {archive_runtime(destination)}")


def run_game_command(args) -> int:
    """Choose one backend for the whole command, including all replays."""
    action = args.command
    portable = getattr(args, "portable", False)
    if action in ("check", "test"):
        static_checks()
        if action == "check" and args.static:
            print("OK  JSON syntax and asset credits only")
            return 0
    if portable:
        from tools.portable import inspector
        backend = inspector(ROOT)
    else:
        backend = nullcontext(development(args.jobs, args.no_build))
    with backend as exe:
        if action in ("check", "test"):
            native_checks(exe, getattr(args, "scene", SCENE))
            if action == "test":
                run_tests(exe, args.graphics or args.live, args.live, args.game or portable)
            return 0
        if action == "run":
            return subprocess.run([exe, ROOT], cwd=ROOT).returncode
        if action == "capture":
            options = ["--capture", args.scene, str(args.ticks)]
            if args.input:
                options.append(args.input)
            if args.colliders:
                options.append("--colliders")
        elif action == "simulate":
            options = ["--simulate", str(args.ticks), args.scene]
            if args.input:
                options.append(args.input)
        elif action == "model":
            options = ["--inspect-model", args.path]
        elif action == "api":
            options = ["--api"]
        else:
            options = ["--inspect", args.scene]
        if action == "simulate" and args.state_only:
            data = report(ROOT, exe, *options)
            data.pop("entities", None)
            print(json.dumps(data, separators=(",", ":")))
            return 0
        # Preserve JSON and exit status for other tools. Bound a replay in
        # case user-authored Lua accidentally enters an infinite loop.
        command = exe if portable else (exe,)
        try:
            return subprocess.run([*command, *options], cwd=ROOT, timeout=90).returncode
        except subprocess.TimeoutExpired as error:
            raise ToolError(f"{action} timed out after 90 seconds.") from error


def main() -> int:
    if len(sys.argv) == 1:
        from tools.workflow import project_status
        state = project_status(ROOT)
        print(f"Tato Game Engine | {state.get('title', state['project'])} | {state['stage']}")
        print(state["action"])
        if "command" in state:
            print(state["command"])
        print("Use --help to list commands or status for the full project summary.")
        return 0
    # Keep optional importers out of the startup path for other commands.
    if sys.argv[1:2] == ["concepts"]:
        from tools.concepts import main as concepts_main
        return concepts_main(sys.argv[2:])
    if sys.argv[1:2] == ["animation"]:
        from tools.animation import main as animation_main
        return animation_main(sys.argv[2:])
    if sys.argv[1:2] == ["level"]:
        from tools.level import main as level_main
        return level_main(sys.argv[2:])
    if sys.argv[1:2] == ["media"]:
        from tools.media import main as media_main
        return media_main(sys.argv[2:])
    if sys.argv[1:2] == ["design"]:
        studio = ROOT / ".agents/skills/tato-game-engine/scripts/tato_design.py"
        return subprocess.run([sys.executable, str(studio), *sys.argv[2:]], cwd=ROOT).returncode
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("design", help="co-design the game in HTML before prototyping (see design --help)")
    from tools.pack_agent import GUIDES, SKILL
    commands.add_parser("media", help="prepare images, models and sounds with optional local tools (see media --help)")
    commands.add_parser("animation", help="turn tagged Aseprite exports into timed sprite clips")
    commands.add_parser("level", help="generate a playable maze or import a Tiled JSON map")
    commands.add_parser("concepts", help="compare styles with prompts or optional local image models")
    toolkit = commands.add_parser("toolkit", help="suggest tools for a pitch or read a creative guide")
    source = toolkit.add_mutually_exclusive_group()
    source.add_argument("discipline", nargs="?", choices=tuple(GUIDES))
    source.add_argument("--idea", help="recommend tools for an English or Portuguese game idea")
    source.add_argument("--plan", action="store_true", help="use the pitch in design/plan.json")
    toolkit.add_argument("--language", choices=["en", "pt-BR"], default="en", help="language for --idea")
    commands.add_parser("status", help="show the current stage, unresolved choices and next step as JSON")
    diagnostics = commands.add_parser("doctor", help="check desktop prerequisites without installing anything")
    target = diagnostics.add_mutually_exclusive_group()
    target.add_argument("--web", action="store_true", help="check web build tools instead")
    target.add_argument("--preview", action="store_true", help="verify the bundled offline runtime instead")
    context = commands.add_parser("context", help="print a compact JSON catalog without building")
    context.add_argument("symbol", nargs="?", help="one Lua function, e.g. raycast or tato.raycast")
    start = commands.add_parser("start", help="create a blank game and its design outline from a player's pitch")
    start.add_argument("directory", type=Path, help="new folder outside the template, e.g. ../MyGame")
    start.add_argument("--title", help="working title, defaults to the new folder name")
    pitch = start.add_mutually_exclusive_group(required=True)
    pitch.add_argument("--idea", help="the player's original idea")
    pitch.add_argument("--idea-file", type=Path, help="UTF-8 pitch file, useful for long or multiline ideas")
    start.add_argument("--language", choices=("en", "pt-BR"), default="en", help="review interface language")
    new = commands.add_parser("new", help="export a game from a Git clone or extracted Tato ZIP")
    new.add_argument("directory", type=Path)
    new.add_argument("--blank", action="store_true", help="start in design with an empty scene and a startup test")
    kit = commands.add_parser("kit", help="list camera starters or apply one in a fresh blank game")
    kit.add_argument("name", nargs="?", choices=tuple(KITS))
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--jobs", type=int, default=DEFAULT_JOBS, help="parallel native jobs")
    iteration = argparse.ArgumentParser(add_help=False, parents=[common])
    iteration.add_argument("--no-build", action="store_true",
                           help="reuse an existing executable after data-only changes")
    preview = commands.add_parser("preview", help="make a single offline playtest HTML using the bundled engine")
    preview.add_argument("--open", action="store_true", help="also open the result in the default browser")
    preview.add_argument("--test", action="store_true", help="first run portable game checks and replays with Node.js")
    inspection = argparse.ArgumentParser(add_help=False, parents=[iteration])
    inspection.add_argument("--portable", action="store_true",
                            help="use the bundled WebAssembly engine with Node.js, no compiler or engine fixtures")
    native = commands.add_parser("build", parents=[common], help="incrementally compile the game")
    native.add_argument("--configure", action="store_true", help="refresh cached configure options")
    native.add_argument("-D", dest="definitions", action="append", default=[], metavar="KEY=VALUE")
    commands.add_parser("run", parents=[iteration], help="build and launch the current checkout")
    check = commands.add_parser("check", parents=[inspection], help="check assets, Lua, bindings and scene")
    check.add_argument("--static", action="store_true", help="JSON and asset checks only, no compiler")
    check.add_argument("--scene", default=SCENE)
    tests = commands.add_parser("test", parents=[inspection], help="check, simulate trusted logic and run tests")
    tests.add_argument("--game", action="store_true", help="run game checks and replays only, skip engine fixtures")
    tests.add_argument("--graphics", action="store_true",
                       help="capture the startup frame and run OpenGL tests (requires a display)")
    tests.add_argument("--live", action="store_true",
                       help="include graphics and a short, self-closing live window test")
    commands.add_parser("api", parents=[inspection], help="list native Lua bindings as JSON")
    inspect = commands.add_parser("inspect", parents=[inspection], help="inspect a scene without executing Lua")
    inspect.add_argument("scene", nargs="?", default=SCENE)
    capture = commands.add_parser("capture", parents=[iteration], help="render a trusted scene to out/preview.png")
    capture.add_argument("scene", nargs="?", default=SCENE)
    capture.add_argument("--ticks", type=int, default=0, help="advance simulation before drawing")
    capture.add_argument("--input", help="optional input replay, used with --ticks")
    capture.add_argument("--colliders", action="store_true", help="overlay physics shapes, including sensors")
    model = commands.add_parser("model", parents=[inspection], help="list actual joints and clips as JSON")
    model.add_argument("path")
    sim = commands.add_parser("simulate", parents=[inspection], help="run trusted logic and print final state")
    sim.add_argument("--ticks", default=120, type=int)
    sim.add_argument("--scene", default=SCENE)
    sim.add_argument("--state-only", action="store_true", help="omit the entity list from JSON output")
    sim.add_argument("--input", help="replay JSON, e.g. tests/jump.json")
    release = commands.add_parser("package", parents=[common], help="install a fresh desktop release")
    release.add_argument("name", help="portable application and save directory name")
    release.add_argument("--archive", action="store_true", help="also create a ZIP or Linux tar.gz")
    browser = commands.add_parser("web", parents=[iteration], help="build a playable static WebAssembly site")
    browser.add_argument("--portable", action="store_true", help="stage the bundled engine without installing an SDK")
    browser.add_argument("name", nargs="?", default="Tato", help="stable browser save ID")
    browser.add_argument("--archive", action="store_true", help="write a new ZIP with index.html at its root")
    browser.add_argument("--serve", action="store_true", help="start a local playtest server after staging")
    browser.add_argument("--port", type=int, default=8080, help="localhost port for --serve")
    browser.add_argument("--configure", action="store_true", help="refresh the web toolchain options")
    args = parser.parse_args()
    action = args.command
    if action == "test" and args.portable and (args.graphics or args.live):
        parser.error("--portable is headless. Use preview --open for graphics or run test --live natively.")
    if action == "check" and args.static and args.portable:
        parser.error("choose either --static (Python only) or --portable (includes Lua and scene checks)")
    if action == "test" and args.game and args.live:
        parser.error("use --game --graphics for a game capture or --live for the full engine suite")
    if action in ("simulate", "capture"):
        if not 0 <= args.ticks <= 36000:
            parser.error("--ticks must be between 0 and 36000")
        if args.input and not args.ticks:
            parser.error("use a positive --ticks value with --input")
    if action == "doctor" and args.preview:
        from tools.bundle import check_runtime
        check_runtime(ROOT)
        print("OK  offline preview runtime and native sources match. Use python tools/tato.py preview.")
        if node := shutil.which("node"):
            print(f"Node.js: {node}. Add --test to check game logic before creating the preview.")
        else:
            print("Node.js missing. Preview works with Python alone. Add Node.js to use preview --test.")
    elif action == "doctor" and args.web:
        from tools.web import doctor_web
        doctor_web()
    elif action == "doctor":
        doctor()
    elif action == "toolkit":
        guides = {key: SKILL / "references" / (name + ".md") for key, name in GUIDES.items()}
        if args.plan or args.idea is not None:
            from tools.recommend import for_plan, suggest
            result = for_plan(ROOT) if args.plan else suggest(args.idea, args.language)
            print(json.dumps(result, ensure_ascii=True, separators=(",", ":")))
        elif args.discipline:
            print(guides[args.discipline].read_text(encoding="utf-8"))
        else:
            print(json.dumps({"overview": "docs/TOOLKIT.md", "command": "python tools/tato.py toolkit <discipline>",
                              "check": "python tools/tato.py media doctor", "recommend": "python tools/tato.py toolkit --plan",
                              "guides": {k: p.relative_to(ROOT).as_posix() for k, p in guides.items()}}))
    elif action == "status":
        from tools.workflow import project_status
        print(json.dumps(project_status(ROOT), separators=(",", ":")))
    elif action == "start":
        pitch = f"--idea-file={args.idea_file.resolve()}" if args.idea_file else f"--idea={args.idea}"
        title = args.title if args.title is not None else args.directory.name
        create(ROOT, args.directory, True, [f"--title={title}", pitch, "--language", args.language])
        print(f"Created {args.directory.resolve()}\nWork in that folder. Read AGENTS.md and fill design/plan.json "
              "using docs/DESIGN.md. Run python tools/tato.py toolkit --plan for optional tools "
              "and python tools/tato.py status to check progress. "
              "Share the interactive review before implementing gameplay.")
    elif action == "context":
        print(json.dumps(project_context(args.symbol), separators=(",", ":")))
    elif action == "new":
        create(ROOT, args.directory, args.blank)
        guide = "start with AGENTS.md and python tools/tato.py design init --help" if args.blank else (
            "read AGENTS.md and use python tools/tato.py test for the preview")
        print(f"Created {args.directory.resolve()}. Open that folder and {guide}.")
    elif action == "kit":
        if args.name:
            activate(ROOT, args.name)
            print(f"Applied {args.name}. Adapt the example rules, controls and replays to your game. "
                  "Check the route with python tools/tato.py preview --test or use the native test command.")
        else:
            print(json.dumps(KITS, indent=2, ensure_ascii=False))
    elif action == "preview":
        from tools.preview import create_preview
        static_checks()
        if args.test:
            from tools.portable import inspector
            with inspector(ROOT) as exe:
                native_checks(exe, SCENE)
                run_tests(exe, False, False, game_only=True)
        page = create_preview(ROOT)
        print(f"Playtest: {page}\nOpen this file in a desktop browser. Saves reset on reload.")
        if args.open:
            import webbrowser
            if not webbrowser.open(page.as_uri()):
                raise ToolError(f"Open {page} manually.")
    elif action == "package":
        package(args.name, args.jobs, args.archive)
    elif action == "web":
        from tools.web import web
        check_name(args.name)
        static_checks()
        web(args.name, args.jobs, args.no_build, args.configure, args.archive, args.serve, args.port, args.portable)
    elif action == "build":
        print(build(args.jobs, args.configure, tuple(args.definitions)))
    else:
        return run_game_command(args)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ToolError, OSError, ValueError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
