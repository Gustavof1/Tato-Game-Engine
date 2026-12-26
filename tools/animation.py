"""Convert an Aseprite JSON + PNG pair to a manual Tato sprite sheet and a Lua module."""

import argparse
import json
from pathlib import Path
import re

from tools.build import ROOT, ToolError
from tools.media import destination, pillow
from tools.project_json import load_json

# Keep generated textures within the range of common mobile GPUs. Transparent
# cells on the last row are safe because the Lua player controls every frame.
MAX_SIDE = 4096


def numbers(item: object, fields: str, context: str) -> tuple:
    if not isinstance(item, dict) or any(type(item.get(k)) is not int for k in fields):
        raise ToolError(f"Expected integer {', '.join(fields)} in {context}.")
    return tuple(item[k] for k in fields)


def timeline(data: dict) -> tuple:
    """Read in export order. Sorting hash keys would move frame 10 before 2."""
    if not isinstance(data, dict) or not isinstance(data.get("meta"), dict):
        raise ToolError("Expected an Aseprite JSON export with meta and frames.")
    meta, frames = data["meta"], data.get("frames")
    if isinstance(frames, dict):
        frames = list(frames.values())
    if not isinstance(frames, list) or not 1 <= len(frames) <= 4096:
        raise ToolError("Export between 1 and 4096 animation frames in a single timeline.")

    durations = []
    for i, item in enumerate(frames):
        ms = item.get("duration") if isinstance(item, dict) else None
        if type(ms) is not int or not 1 <= ms <= 65535:
            raise ToolError(f"Frame {i} needs a duration of 1 to 65535 milliseconds.")
        durations.append(ms)

    tags = meta.get("frameTags", [])
    if not isinstance(tags, list):
        raise ToolError("Expected a list in meta.frameTags.")
    if not tags:
        tags = [{"name": "default", "from": 0, "to": len(frames) - 1}]
    clips = {}
    total = 0
    for tag in tags:
        if not isinstance(tag, dict):
            raise ToolError("Expected a frame tag with name, from and to.")
        name = tag.get("name")
        if (not isinstance(name, str) or not name.strip() or not name.isprintable()
                or len(name) > 128 or name in clips):
            raise ToolError("Use unique, printable animation tag names of 1 to 128 characters.")
        first, last = tag.get("from"), tag.get("to")
        if type(first) is not int or type(last) is not int or not 0 <= first <= last < len(frames):
            raise ToolError(f"Tag {name!r} falls outside the exported timeline. Export all frames.")
        direction = tag.get("direction", "forward")
        if direction not in ("forward", "reverse", "pingpong", "pingpong_reverse"):
            raise ToolError(f"Unknown playback direction for tag {name!r}.")
        repeat = tag.get("repeat", 0)
        if isinstance(repeat, str) and re.fullmatch("[0-9]{1,5}", repeat):
            repeat = int(repeat)
        if type(repeat) is not int or not 0 <= repeat <= 65535:
            raise ToolError(f"Invalid repeat count for tag {name!r}.")
        if repeat and direction.startswith("pingpong"):
            raise ToolError(f"Tag {name!r} needs an endless ping-pong or explicit forward frames for finite playback.")
        order = list(range(first, last + 1))
        if direction in ("reverse", "pingpong_reverse"):
            order.reverse()
        if direction.startswith("pingpong"):
            order.extend(order[-2:0:-1])  # Do not double the hold at either turnaround.
        total += len(order)
        if total > 65536:
            raise ToolError("Split this export into smaller sets of tags.")
        # Accumulate milliseconds before sampling. Rounding a pose to whole
        # ticks here would change the speed of every repetition.
        ends, elapsed = [], 0
        for index in order:
            elapsed += durations[index]
            ends.append(elapsed)
        clips[name] = {"frames": [i + 1 for i in order], "ends": ends, "cycles": repeat}
    return frames, clips


def repack(source: Path, meta: dict, frames: list):
    name = meta.get("image")
    if (not isinstance(name, str) or not name.lower().endswith(".png")
            or any(c in name for c in "/\\:\0") or name.startswith(".")):
        raise ToolError("Set meta.image to the name of a PNG beside the JSON.")
    png = source.parent / name
    if png.resolve() != png or not png.is_file():
        raise ToolError("Use a local PNG beside the JSON without links.")
    Image, _ = pillow()
    try:
        with Image.open(png, formats=["PNG"]) as original:
            if original.width * original.height > MAX_SIDE ** 2 or original.n_frames != 1:
                raise ToolError("Use a single PNG sheet up to 16 megapixels.")
            if "size" in meta and original.size != numbers(meta["size"], "wh", "meta.size"):
                raise ToolError("The image does not match meta.size. Export the PNG and JSON together.")
            sheet = original.convert("RGBA")
    except Image.DecompressionBombError as exc:
        raise ToolError("Shrink the source sheet before importing.") from exc

    w, h = numbers(frames[0].get("sourceSize"), "wh", "sourceSize")
    if not 1 <= w <= MAX_SIDE or not 1 <= h <= MAX_SIDE:
        raise ToolError("Use frames up to 4096 pixels on each side.")
    # Prefer a short longest edge, then less unused space.
    grids = ((c, (len(frames) + c - 1) // c) for c in range(1, min(len(frames), MAX_SIDE // w) + 1))
    columns, rows = min(grids, key=lambda grid: (max(w * grid[0], h * grid[1]), grid[0] * grid[1]))
    if rows * h > MAX_SIDE:
        raise ToolError("The restored frames exceed a 4096 × 4096 atlas. Split the export or shrink the art.")
    atlas = Image.new("RGBA", (columns * w, rows * h))
    for i, item in enumerate(frames):
        if item.get("rotated", False) is not False:
            raise ToolError(f"Disable rotation in the sheet exporter. Frame {i} is rotated.")
        if numbers(item.get("sourceSize"), "wh", "sourceSize") != (w, h):
            raise ToolError("All frames must share the same original canvas size.")
        x, y, fw, fh = numbers(item.get("frame"), "xywh", f"frame {i}")
        dx, dy, dw, dh = numbers(item.get("spriteSourceSize"), "xywh", f"spriteSourceSize {i}")
        if (min(x, y, dx, dy) < 0 or min(fw, fh) <= 0 or (fw, fh) != (dw, dh)
                or x + fw > sheet.width or y + fh > sheet.height or dx + fw > w or dy + fh > h):
            raise ToolError(f"Frame {i} does not fit its PNG or source canvas. Check trim and padding options.")
        # Restore each trimmed frame's transparent border so the character's
        # feet stay fixed even if the occupied rectangle changes shape.
        atlas.paste(sheet.crop((x, y, x + fw, y + fh)), (i % columns * w + dx, i // columns * h + dy))
    return atlas, (w, h), columns, rows


PLAYER = """}

-- Tick zero is the first pose. The clock belongs to the caller, so any
-- number of actors can share these clips and restart them independently.
local function frame(name, tick, once)
    local clip = assert(clips[name], "Unknown animation clip")
    assert(tick >= 0 and tick % 1 == 0, "Expected whole ticks since clip start")
    local ends, frames = clip.ends, clip.frames
    local elapsed, duration = tick * 1000, ends[#ends] * 60
    local cycles = once and 1 or clip.cycles
    if cycles > 0 and elapsed >= duration * cycles then
        return frames[#frames], true
    end
    elapsed = elapsed % duration
    local lo, hi = 1, #ends
    while lo < hi do
        local mid = math.floor((lo + hi) / 2)
        if elapsed < ends[mid] * 60 then hi = mid else lo = mid + 1 end
    end
    return frames[lo], false
end

return {frame = frame}
"""


def module(clips: dict) -> str:
    lines = ["-- Generated by Tato from Aseprite. Re-export the original to revise the clips.", "local clips = {"]
    for name, clip in clips.items():
        # Only printable names reach here. JSON double-quoted strings escape
        # backslashes and quotes for Lua without treating a tag as source code.
        key = json.dumps(name, ensure_ascii=False)
        frames = ", ".join(map(str, clip["frames"]))
        ends = ", ".join(map(str, clip["ends"]))
        lines.append(f'    [{key}] = {{frames={{{frames}}}, ends={{{ends}}}, cycles={clip["cycles"]}}},')
    return "\n".join([*lines, PLAYER])


def prepare(root: Path, source: Path, name: str) -> dict:
    root = root.resolve()
    source = (root / source).resolve(strict=True)
    if (source.suffix.lower() != ".json" or not source.is_file()
            or any(source.is_relative_to(root / part) for part in ("assets", "shaders"))):
        raise ToolError("Use an Aseprite JSON file outside assets/ and shaders/.")
    if not re.fullmatch("[a-z][a-z0-9_]{0,63}", name) or re.fullmatch("con|prn|aux|nul|(?:com|lpt)[1-9]", name):
        raise ToolError("Choose a portable identifier like hero_run, using lowercase letters, digits and underscores.")
    image = Path(f"assets/images/{name}.png")
    script = Path(f"assets/scripts/animations/{name}.lua")
    png = destination(root, image, ".png")
    lua = destination(root, script, ".lua")
    if source.stat().st_size > 8 * 1024 * 1024:
        raise ToolError("Split JSON exports larger than 8 MiB.")
    data = load_json(source)
    frames, clips = timeline(data)
    atlas, size, columns, rows = repack(source, data["meta"], frames)
    created = []
    try:
        # Publish the pair together. Roll back only paths this call created.
        for target in (png, lua):
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.resolve() != target:
                raise ToolError("Destination changed during export. Use local files without links.")
            with target.open("xb") as out:
                created.append(target)
                if target == png:
                    atlas.save(out, "PNG")
                else:
                    out.write(module(clips).encode("utf-8"))
    except BaseException:
        for target in created:
            target.unlink(missing_ok=True)
        raise

    result = {
        "file": image.as_posix(), "script": script.as_posix(), "module": f"animations.{name}",
        "frameSize": size, "frames": len(frames),
        "clips": {key: {"durationMs": clip["ends"][-1], "cycles": clip["cycles"]} for key, clip in clips.items()},
        "visual": {"shape": "sprite", "texture": image.as_posix(), "filter": "nearest",
                   "sheet": {"columns": columns, "rows": rows, "fps": 0, "loop": False}},
        "next": "Credit the PNG in assets/credits.json. Copy visual into the scene and call frame(). See docs/ANIMATION.md."
    }
    if any(f["duration"] * 60 < 1000 for f in frames):
        result["warning"] = "Some poses are shorter than one 60 Hz tick and may be skipped."
    return result


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python tools/tato.py animation",
                                     description="Import trusted Aseprite JSON and a sibling PNG. See docs/ANIMATION.md.")
    parser.add_argument("source", type=Path, help="Aseprite JSON export with frames and meta.image")
    parser.add_argument("name", help="new animation name, e.g. hero")
    args = parser.parse_args(argv)
    print(json.dumps(prepare(ROOT, args.source, args.name), separators=(",", ":")))
    return 0
