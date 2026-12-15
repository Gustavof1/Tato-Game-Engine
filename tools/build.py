"""Incremental native build shared by all Tato commands. No package installs."""

from hashlib import sha256
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PRESET = {"win32": "windows", "linux": "linux"}.get(sys.platform)
DEFAULT_JOBS = min(os.cpu_count() or 1, 4)


class ToolError(Exception):
    """A short actionable failure, with build details in a local log."""


def find_cmake() -> str:
    override = os.environ.get("CMAKE")
    if override:
        return override
    if found := shutil.which("cmake"):
        return found
    # VS includes a private copy even when a fresh terminal has no cmake on PATH.
    if sys.platform == "win32":
        for folder in ("ProgramFiles", "ProgramFiles(x86)"):
            base = Path(os.environ.get(folder, "C:/Program Files")) / "Microsoft Visual Studio"
            for path in base.glob("2022/*/Common7/IDE/CommonExtensions/Microsoft/CMake/CMake/bin/cmake.exe"):
                if path.is_file():
                    return str(path)
    raise ToolError("CMake 3.28+ missing. Set CMAKE to its executable. See docs/BUILD.md.")


def check_cmake() -> str:
    cmake = find_cmake()
    result = subprocess.run([cmake, "--version"], text=True, capture_output=True, check=False)
    match = re.search(r"cmake version (\d+)\.(\d+)", result.stdout)
    if not match or tuple(map(int, match.groups())) < (3, 28):
        raise ToolError(f"Need CMake 3.28 or newer. Found {cmake}.")
    print(f"Python {sys.version.split()[0]} | {result.stdout.splitlines()[0]}")
    print(f"CMake: {cmake}")
    return cmake


def doctor() -> str:
    if not PRESET:
        raise ToolError("Available desktop presets are windows and linux.")
    print(f"Target: {PRESET}")
    cmake = check_cmake()
    if PRESET == "linux":
        for name in ("ninja", os.environ.get("CXX", "c++")):
            if not shutil.which(name):
                raise ToolError(f"Missing {name}. See docs/BUILD.md.")
    else:
        vswhere = Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)"))
        vswhere /= "Microsoft Visual Studio/Installer/vswhere.exe"
        if vswhere.exists():
            result = subprocess.run([vswhere, "-version", "[17.0,18.0)", "-products", "*",
                                     "-requires", "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
                                     "-property", "installationPath"], capture_output=True, check=False)
            if not result.stdout.strip():
                raise ToolError("Visual Studio 2022 C++ tools not detected. See docs/BUILD.md.")
        else:
            print("vswhere unavailable. CMake will check Visual Studio during configuration.")
    return cmake


def logged(args: list[str], log: Path, cwd: Path = ROOT) -> None:
    """Limit console noise for assistants. Preserve the whole command output on disk."""
    log.parent.mkdir(parents=True, exist_ok=True)
    print(f"{log.stem} -> {log.relative_to(ROOT)}", file=sys.stderr, flush=True)
    with log.open("wb") as stream:
        result = subprocess.run(args, cwd=cwd, stdout=stream, stderr=subprocess.STDOUT, check=False)
    if result.returncode:
        raw = log.read_bytes()
        try:
            lines = raw.decode("utf-8").splitlines()
        except UnicodeDecodeError:
            lines = raw.decode("mbcs" if PRESET == "windows" else "utf-8", "replace").splitlines()
        # A failed dependency download or compiler error can be buried far above the end.
        pattern = r"\b(?:error|erro)(?:\s+[A-Z]+\d+)?:|fatal error|CMake Error|^FAILED:"
        first = next((i for i, line in enumerate(lines)
                      if re.search(pattern, line, re.I)), max(0, len(lines) - 12))
        excerpt = "\n".join(line[:350] for line in lines[first:first + 12])
        raise ToolError(f"{excerpt}\n{log.stem} failed ({result.returncode}). Full log: {log}")


def configure_key() -> str:
    # Generators may miss a CMake edit made during a long initial download.
    # Persist the inputs seen *before* configuration, and only after success.
    digest = sha256()
    files = [ROOT / "CMakeLists.txt", ROOT / "CMakePresets.json", *sorted((ROOT / "cmake").rglob("*.cmake"))]
    for file in files:
        digest.update(file.relative_to(ROOT).as_posix().encode())
        digest.update(file.read_bytes())
    return digest.hexdigest()


def cache_value(cache: Path, name: str) -> str | None:
    if cache.is_file():
        for line in cache.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith(name + ":"):
                return line.partition("=")[2]
    return None


def executable(folder: Path) -> Path:
    """Locate the current target without requiring a toolchain or starting CMake."""
    cache = folder / "CMakeCache.txt"
    name = cache_value(cache, "TATO_APP_NAME") or "Tato"
    exe = folder / "bin/Release" / (name + (".exe" if PRESET == "windows" else ""))
    if not exe.is_file():
        raise ToolError(f"Missing {exe}. Run the build command first.")
    return exe


def development(jobs: int, no_build: bool) -> Path:
    if not PRESET:
        raise ToolError("This checkout has desktop presets for Windows and Linux.")
    # Fast path for an agent iterating on scenes, shaders or Lua only.
    return executable(ROOT / f"build-{PRESET}") if no_build else build(jobs)


def build(jobs: int, configure: bool = False, definitions: tuple[str, ...] = (),
          package_name: str | None = None) -> Path:
    if not PRESET:
        raise ToolError("This checkout has desktop presets for Windows and Linux.")
    if jobs < 1:
        raise ToolError("--jobs must be a positive integer.")
    cmake = find_cmake()
    folder = ROOT / (f"build-{PRESET}" + ("-package" if package_name else ""))
    cache = folder / "CMakeCache.txt"
    source = cache_value(cache, "CMAKE_HOME_DIRECTORY")
    if source and Path(source).resolve() != ROOT:
        raise ToolError(f"Build cache belongs to {source}. Use a fresh build directory.")
    logs = folder / "logs"
    marker = folder / ("tato_app.vcxproj" if PRESET == "windows" else "build.ninja")
    stamp = folder / "tato-configured.txt"
    key = configure_key()
    refresh = not stamp.is_file() or stamp.read_text(encoding="utf-8") != key
    if package_name:
        refresh |= (cache_value(cache, "TATO_APP_NAME") != package_name
                    or cache_value(cache, "TATO_TOOLS") != "OFF")
    if configure or definitions or refresh or not cache.exists() or not marker.exists():
        args = [cmake, "--preset", PRESET, "-B", str(folder)]
        if not cache_value(cache, "TATO_DOWNLOAD_DIR"):
            args.append(f"-DTATO_DOWNLOAD_DIR:PATH={ROOT / 'build-cache/downloads'}")
        args.extend("-D" + item for item in definitions)
        if package_name:
            args.extend(["-DTATO_TOOLS=OFF", "-DTATO_APP_NAME=" + package_name])
        logged(args, logs / "configure.log")
        stamp.write_text(key, encoding="utf-8")

    # Both generators track modified headers and CMake inputs automatically.
    # Always target the game, never every utility in third-party projects.
    args = [cmake, "--build", str(folder), "--config", "Release", "--target",
            "tato_app", "--parallel", str(jobs)]
    if PRESET == "windows":
        # CMake limits concurrent VS projects. Dependencies also enable /MP,
        # which can otherwise launch a full CPU's worth of compilers per project.
        # Give all projects the same shared compiler budget for this build only.
        args.extend(["--", "/p:UseMultiToolTask=true", "/p:EnforceProcessCountAcrossBuilds=true",
                     f"/p:CL_MPCount={jobs}"])
    logged(args, logs / "build.log")
    return executable(folder)
