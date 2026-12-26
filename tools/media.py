"""Local authoring adapters. Only final game media belongs under assets/."""

import argparse
from importlib import metadata
import json
import math
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
from tempfile import TemporaryDirectory
import wave

from tools.asset_manifest import check_assets, MEDIA
from tools.build import ROOT, ToolError

FORMATS = {
    "image": (".png", (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tga", ".svg")),
    "sheet": (".png", ("a folder of equal-size PNG frames",)),
    "sprites": (".png", ("a folder of uneven PNG frames, aligned and padded with Pillow",)),
    "model": (".glb", (".blend", ".glb")),
    "audio": (".wav", (".wav", ".mp3", ".flac", ".ogg", ".opus", ".m4a", ".aiff", ".aif")),
}


def executable(name: str) -> str | None:
    """Use an explicit portable install first. An invalid override must be visible."""
    override = os.environ.get("TATO_" + name.upper())
    if override:
        return shutil.which(override) if Path(override).is_absolute() else None
    if found := shutil.which(name):
        return found
    if os.name == "nt" and os.environ.get("ProgramFiles"):
        programs = Path(os.environ["ProgramFiles"])
        if name == "inkscape":
            return shutil.which(str(programs / "Inkscape/bin/inkscape.com"))
        if name == "blender":
            installs = (programs / "Blender Foundation").glob("Blender */blender.exe")
            return next((str(p) for p in sorted(installs, reverse=True) if p.is_file()), None)
    if name == "ffmpeg":
        try:
            import imageio_ffmpeg
            return shutil.which(imageio_ffmpeg.get_ffmpeg_exe())
        except (ImportError, RuntimeError, OSError):
            pass
    return None


def command(name: str, *args) -> None:
    tool = executable(name)
    if not tool:
        key = "TATO_" + name.upper()
        raise ToolError(f"Cannot find {name}. Check PATH or set {key} to the executable. See docs/MEDIA.md.")
    try:
        result = subprocess.run([tool, *args], stdin=subprocess.DEVNULL, capture_output=True,
                                encoding="utf-8", errors="replace", timeout=300)
    except subprocess.TimeoutExpired as exc:
        raise ToolError(f"{name} took over five minutes. Try exporting this source separately.") from exc
    if result.returncode:
        detail = (result.stderr.strip() or result.stdout.strip())[-700:]
        raise ToolError(f"{name} failed ({result.returncode}). {detail}")


def pillow():
    try:
        from PIL import Image, ImageOps
        return Image, ImageOps
    except (ImportError, OSError) as exc:
        raise ToolError("Raster images and sheets need Pillow. See docs/MEDIA.md.") from exc


def frame(source: Path, *, sprite: bool = False):
    Image, ImageOps = pillow()
    try:
        with Image.open(source, formats=["PNG"] if sprite else None) as original:
            if getattr(original, "n_frames", 1) != 1:
                raise ToolError(f"Use a single frame for {source.name}. Export animations as separate PNGs.")
            if sprite and max(original.size) > 4096:
                raise ToolError(f"Shrink {source.name} to 4096 pixels or less on each side.")
            rgba = ImageOps.exif_transpose(original).convert("RGBA")
    except Image.DecompressionBombError as exc:
        raise ToolError(f"Shrink {source.name} before importing.") from exc
    except OSError as exc:
        raise ToolError(f"Cannot decode {source.name}. Check the source image and format.") from exc
    rgba.info.clear()  # Keep orientation, leave camera metadata behind.
    return rgba


def image(source: Path, output: Path, width: int | None, pixel: bool) -> dict:
    if width is not None and width < 1:
        raise ToolError("Set --width to a positive pixel count.")
    if source.suffix.lower() == ".svg":
        if pixel:
            raise ToolError("Use --pixel with raster artwork and --width.")
        options = [f"--export-width={width}"] if width else []
        command("inkscape", source, "--export-area-page", "--export-type=png",
                f"--export-filename={output}", *options)
    else:
        if pixel and not width:
            raise ToolError("Use --pixel with --width when resizing raster artwork.")
        Image, _ = pillow()
        rgba = frame(source)
        if width:
            height = max(1, round(rgba.height * width / rgba.width))
            filters = getattr(Image, "Resampling", Image)
            rgba = rgba.resize((width, height), filters.NEAREST if pixel else filters.LANCZOS)
        rgba.save(output, "PNG")

    with output.open("rb") as png:
        header = png.read(24)
    if len(header) != 24 or not header.startswith(b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR"):
        raise ToolError("The image exporter did not produce a PNG.")
    w, h = struct.unpack(">II", header[16:])
    if not w or not h or (width and w != width):
        raise ToolError(f"Unexpected PNG dimensions {w} x {h}.")
    return {"width": w, "height": h}


def sprite_grid(paths: list[Path], args: argparse.Namespace):
    """Align differently sized drawings at their original resolution."""
    if args.padding < 0:
        raise ToolError("Use a nonnegative --padding in pixels.")
    if len(paths) > 4096:
        raise ToolError("Split this animation into groups of at most 4096 frames.")
    cells = []
    w = h = 0
    for path in paths:
        cell = frame(path, sprite=True)
        if args.trim:
            bounds = cell.getchannel("A").getbbox()
            if not bounds:
                raise ToolError(f"{path.name} is fully transparent. Remove --trim to preserve empty poses.")
            cell = cell.crop(bounds)
        w = max(w, cell.width + 2 * args.padding)
        h = max(h, cell.height + 2 * args.padding)
        # Bound retained RGBA pixels as we go. The largest pose sets the
        # dimensions of every cell, including those we haven't decoded yet.
        if max(w, h) > 4096 or w * h * len(paths) > 4096 ** 2:
            raise ToolError("Sprites exceed a 4096 × 4096 sheet. Shrink the frames, reduce padding or split the clip.")
        cells.append(cell)

    # Playback visits every cell. Use only exact grids and minimize the
    # longer texture edge, taking the actual artwork aspect ratio into account.
    columns = args.columns
    if columns is None:
        choices = (c for c in range(1, len(paths) + 1) if len(paths) % c == 0)
        columns = min(choices, key=lambda c: (max(c * w, len(paths) // c * h), -c))
    rows = len(paths) // columns
    if max(columns * w, rows * h) > 4096:
        raise ToolError("Grid exceeds 4096 pixels on one side. Omit --columns, shrink frames or split the clip.")
    Image, _ = pillow()
    atlas = Image.new("RGBA", (columns * w, rows * h))
    for i, cell in enumerate(cells):
        dx = (w - cell.width) // 2
        dy = h - args.padding - cell.height if args.anchor == "bottom" else (h - cell.height) // 2
        # Copy RGBA exactly. A second alpha mask would fade semi-transparent edges.
        atlas.paste(cell, (i % columns * w + dx, i // columns * h + dy))
    return atlas, columns


def fixed_grid(paths: list[Path], columns: int):
    Image, _ = pillow()
    first = frame(paths[0])
    w, h = first.size
    if Image.MAX_IMAGE_PIXELS and w * h * len(paths) > Image.MAX_IMAGE_PIXELS:
        raise ToolError("Split this sheet or shrink the frames to fit Pillow's image size limit.")
    atlas = Image.new("RGBA", (columns * w, len(paths) // columns * h))
    for index, path in enumerate(paths):
        cell = first if not index else frame(path)
        if cell.size != first.size:
            raise ToolError(f"Expected {w} x {h} frames. {path.name} is {cell.width} x {cell.height}.")
        atlas.paste(cell, (index % columns * w, index // columns * h))
    return atlas


def sheet(source: Path, output: Path, relative: Path, args: argparse.Namespace) -> dict:
    # Keep 2.png ahead of 10.png. The filename breaks ties like 1.png vs 01.png.
    def order(p):
        return [int(s) if i % 2 else s for i, s in enumerate(re.split(r"(\d+)", p.name.casefold()))], p.name

    paths = sorted((p for p in source.iterdir() if p.suffix.lower() == ".png" and not p.name.startswith(".")),
                   key=order)
    if not paths or any(not p.is_file() or p.resolve() != p for p in paths):
        raise ToolError("Use a folder of local PNG frames without links.")
    if not math.isfinite(args.fps) or args.fps < 0:
        raise ToolError("Use a nonnegative frame rate. Zero selects manual control.")
    # Tato displays every cell in row order. Avoid an incomplete last row.
    columns = args.columns
    if columns is not None and (not 1 <= columns <= 4096 or len(paths) % columns or len(paths) // columns > 4096):
        raise ToolError(f"Choose --columns that divides {len(paths)} frames into a full grid of at most 4096 per side.")
    if args.action == "sprites":
        atlas, columns = sprite_grid(paths, args)
    else:
        atlas = fixed_grid(paths, columns)
    rows = len(paths) // columns
    atlas.save(output, "PNG")
    grid = {"columns": columns, "rows": rows, "fps": args.fps, "loop": not args.once}
    return {"width": atlas.width, "height": atlas.height, "frameSize": [atlas.width // columns, atlas.height // rows],
            "visual": {"shape": "sprite", "texture": relative.as_posix(), "sheet": grid}}


def audio(source: Path, output: Path, mono: bool) -> dict:
    channels = 1 if mono else 2
    command("ffmpeg", "-nostdin", "-v", "error", "-xerror", "-protocol_whitelist", "file",
            "-i", source, "-map", "0:a:0", "-map_metadata", "-1", "-map_chapters", "-1",
            "-ar", "48000", "-ac", str(channels), "-c:a", "pcm_s16le", "-n", output)
    try:
        with wave.open(str(output), "rb") as clip:
            frames = clip.getnframes()
            if (clip.getnchannels(), clip.getframerate(), clip.getsampwidth()) != (channels, 48000, 2) or not frames:
                raise ToolError("Expected nonempty 48 kHz, 16-bit PCM audio.")
            clip.setpos(frames - 1)
            if len(clip.readframes(1)) != channels * 2:
                raise ToolError("The audio exporter wrote an incomplete WAV.")
    except (wave.Error, EOFError) as exc:
        raise ToolError("The audio exporter did not produce a PCM WAV.") from exc
    return {"channels": channels, "rate": 48000, "frames": frames}


# The output path is a separate argument, never interpolated into Python.
BLENDER_EXPORT = """import bpy, sys
result = bpy.ops.export_scene.gltf(filepath=sys.argv[-1], export_format='GLB',
                                  export_yup=True, export_animations=True, export_skins=True)
if 'FINISHED' not in result:
    raise RuntimeError('Blender did not finish exporting the scene')
"""


def model(source: Path, output: Path) -> dict:
    if source.suffix.lower() == ".blend":
        command("blender", "--background", "--factory-startup", "--disable-autoexec", source,
                "--python-exit-code", "1", "--python-expr", BLENDER_EXPORT, "--", output)
    else:
        shutil.copyfile(source, output)

    # This adapter moves exactly one file. Check the glTF container for missing
    # sidecars before publishing it. Tato's model command owns actual import.
    size = output.stat().st_size
    with output.open("rb") as glb:
        if size < 28:
            raise ToolError("Expected a binary glTF 2.0 model.")
        magic, version, length, count, tag = struct.unpack("<4sIII4s", glb.read(20))
        if (magic, version, length, tag) != (b"glTF", 2, size, b"JSON") or count > size - 28:
            raise ToolError("Expected a GLB 2.0 file with JSON and binary chunks.")
        data = json.loads(glb.read(count))
        n, kind = struct.unpack("<I4s", glb.read(8))
        if kind != b"BIN\0" or not n or glb.tell() + n != size:
            raise ToolError("Export a single packed GLB with one binary chunk.")
    if not isinstance(data, dict) or not isinstance(data.get("meshes"), list) or not data["meshes"]:
        raise ToolError("The GLB needs a mesh.")
    for group in ("buffers", "images"):
        entries = data.get(group, [])
        if not isinstance(entries, list) or any(not isinstance(item, dict) or "uri" in item for item in entries):
            raise ToolError("Pack buffers and images into GLB buffer views. URI references cannot be copied.")
    buffers = data.get("buffers", [])
    length = buffers[0].get("byteLength") if len(buffers) == 1 else None
    if type(length) is not int or not 0 < length <= n or n - length > 3:
        raise ToolError("Expected one packed GLB buffer matching the binary chunk.")
    if any("bufferView" not in item for item in data.get("images", [])):
        raise ToolError("Pack the GLB textures into buffer views.")
    return {"meshes": len(data["meshes"])}


def destination(root: Path, relative: Path, suffix: str) -> Path:
    """Check an unused local asset destination before running any exporter."""
    if (relative.anchor or relative.parts[:1] != ("assets",) or relative.suffix != suffix
            or any(p.startswith(".") or any(c in p for c in "\\:\r\n") for p in relative.parts)):
        raise ToolError(f"Use a project-relative destination under assets/ ending in {suffix}.")
    target = root / relative
    if not (root / "assets").is_dir() or target.resolve() != target:
        raise ToolError("Use local paths in the game's assets/ directory.")
    parent = root
    for part in relative.parts:
        # A Linux export must not collide with an existing name on Windows.
        for existing in parent.iterdir():
            if existing.name.casefold() == part.casefold() and existing.name != part:
                raise ToolError(f"Case conflict with {existing.name}. Match file and directory names exactly.")
        parent = parent / part
        if parent != target and parent.exists() and not parent.is_dir():
            raise ToolError(f"Expected a directory at {parent}.")
        if not parent.is_dir():
            break
    if target.exists() or target.is_symlink():
        raise ToolError(f"Already exists: {relative}. Choose a new output name.")
    return target


def prepare(root: Path, args: argparse.Namespace) -> dict:
    root = root.resolve()
    source = (root / args.source).resolve(strict=True)
    if any(source.is_relative_to(root / name) for name in ("assets", "shaders")):
        raise ToolError("Use a source outside the shipped assets/ and shaders/ directories.")
    suffix, inputs = FORMATS[args.action]
    if args.action in ("sheet", "sprites"):
        if not source.is_dir():
            raise ToolError("Use a folder of PNG frames for a sprite sheet.")
    elif not source.is_file() or source.suffix.lower() not in inputs:
        raise ToolError(f"Expected one of {', '.join(inputs)} as input.")
    relative = Path(args.output)
    target = destination(root, relative, suffix)

    # No partial converter output can ship, even after timeout or cancellation.
    with TemporaryDirectory(prefix="tato-export-") as temp:
        staged = Path(temp) / ("export" + suffix)
        if args.action == "image":
            info = image(source, staged, args.width, args.pixel)
        elif args.action in ("sheet", "sprites"):
            info = sheet(source, staged, relative, args)
        elif args.action == "audio":
            info = audio(source, staged, args.mono)
        else:
            info = model(source, staged)
        if target.resolve() != target:
            raise ToolError("The output path changed during export. Use local paths without links.")
        target.parent.mkdir(parents=True, exist_ok=True)
        with staged.open("rb") as stream, target.open("xb") as dest:
            try:
                shutil.copyfileobj(stream, dest)
                dest.flush()
            except BaseException:
                dest.close()
                target.unlink(missing_ok=True)
                raise
    step = "Copy visual into the entity and set its scale for one frame. " if "visual" in info else ""
    return {"file": relative.as_posix(), "bytes": target.stat().st_size, **info,
            "next": step + "Record this file in assets/credits.json. See docs/ASSETS.md, "
                           "then run python tools/tato.py check --static."}


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python tools/tato.py media",
                                     description="Prepare trusted local game assets. See docs/MEDIA.md.")
    tasks = parser.add_subparsers(dest="action", required=True)
    tasks.add_parser("doctor", help="locate optional tools without installing anything")
    tasks.add_parser("check", help="check credits and list the largest recognized media files")
    for name, (suffix, formats) in FORMATS.items():
        usage = f"prepare {suffix} from {', '.join(formats)}"
        task = tasks.add_parser(name, help=usage, description=usage)
        task.add_argument("source", type=Path, help="trusted local input outside assets/ and shaders/")
        task.add_argument("output", help=f"new assets/ path ending in {suffix}")
        if name == "image":
            task.add_argument("--width", type=int, help="pixel width, preserving aspect ratio")
            task.add_argument("--pixel", action="store_true", help="resize pixel art with nearest filtering")
        elif name == "audio":
            task.add_argument("--mono", action="store_true", help="use one channel for spatial sounds")
        elif name in ("sheet", "sprites"):
            task.add_argument("--columns", type=int, required=name == "sheet",
                              help="cells per row, dividing frame count exactly (automatic for sprites)")
            task.add_argument("--fps", type=float, default=12, help="frames per second, 0 for manual control")
            task.add_argument("--once", action="store_true", help="hold the last frame instead of repeating")
            if name == "sprites":
                task.add_argument("--padding", type=int, default=2, help="transparent pixels on each side (default 2)")
                task.add_argument("--anchor", choices=("bottom", "center"), default="bottom",
                                  help="align feet (default) or center effects in each cell")
                task.add_argument("--trim", action="store_true",
                                  help="remove fully transparent margins before alignment")
    args = parser.parse_args(argv)
    if args.action == "doctor":
        try:
            version = pillow()[0].__version__
        except ToolError:
            version = None
        result = {name: executable(name) for name in ("inkscape", "blender", "ffmpeg")}
        result.update(pillow=version, guide="docs/MEDIA.md")
        # Inspect package metadata without loading a GPU runtime or weights.
        packages = {}
        for package in ("torch", "diffusers", "transformers", "accelerate", "safetensors", "sentencepiece"):
            try:
                packages[package] = metadata.version(package)
            except metadata.PackageNotFoundError:
                packages[package] = None
        result.update(imagePackages=packages, imageGuide="python tools/tato.py toolkit images")
    elif args.action == "check":
        errors = check_assets(ROOT)
        if errors:
            raise ToolError("\n".join(errors[:10]) + f"\n{len(errors)} asset issue(s). See docs/ASSETS.md.")
        files = sorted(((p.stat().st_size, p.relative_to(ROOT).as_posix())
                        for p in (ROOT / "assets").rglob("*") if p.is_file() and p.suffix.lower() in MEDIA),
                       reverse=True)
        result = {"count": len(files), "bytes": sum(n for n, _ in files),
                  "largest": [{"file": name, "bytes": n} for n, name in files[:5]]}
    else:
        result = prepare(ROOT, args)
    print(json.dumps(result, separators=(",", ":")))
    return 0
