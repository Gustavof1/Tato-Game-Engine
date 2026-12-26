"""Generate a maze or turn an orthogonal Tiled map into a separate playable Tato scene."""

import argparse
from collections import deque
import json
from pathlib import Path
import random
import struct

from tools.build import ROOT, ToolError
from tools.media import destination
from tools.project_json import load_json


def layer(layers: list, name: str, kind: str) -> dict:
    matches = [entry for entry in layers if entry.get("name") == name]
    if len(matches) != 1 or matches[0].get("type") != kind:
        raise ToolError(f"Expected one top-level {kind} named {name!r}.")
    result = matches[0]
    if any(result.get(key, 0) != 0 for key in ("x", "y", "offsetx", "offsety")):
        raise ToolError(f"Remove the layer offset from {name!r} before exporting.")
    return result


def route(width: int, height: int, occupied: list[bool], start: tuple, goal: tuple) -> int:
    """A four-way walk certifies a clear path for the smaller-than-tile player."""
    seen = {start}
    todo = deque([(start, 0)])
    while todo:
        (x, y), distance = todo.popleft()
        if (x, y) == goal:
            return distance
        for nx, ny in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
            if 0 <= nx < width and 0 <= ny < height and (nx, ny) not in seen:
                if not occupied[ny * width + nx]:
                    seen.add((nx, ny))
                    todo.append(((nx, ny), distance + 1))
    raise ToolError("The goal is unreachable. Clear a four-way route from spawn to goal.")


def rectangles(width: int, height: int, occupied: list[bool]) -> list:
    """Combine horizontal runs with identical spans on consecutive rows."""
    walls = []
    previous = {}
    for y in range(height):
        current = {}
        x = 0
        while x < width:
            if not occupied[y * width + x]:
                x += 1
                continue
            left = x
            while x < width and occupied[y * width + x]:
                x += 1
            key = (left, x)
            if key in previous:
                wall = previous[key]
                wall[3] += 1
            else:
                wall = [left, y, x - left, 1]
                walls.append(wall)
                # Leave space for the four limits, player and goal sensor.
                if len(walls) > 8192 - 6:
                    raise ToolError("Too many separate walls for one scene. Split the map into rooms.")
            current[key] = wall
        previous = current
    return walls


def parse(data: dict, solids: str) -> tuple:
    if (not isinstance(data, dict) or data.get("type", "map") != "map"
            or data.get("orientation") != "orthogonal" or data.get("infinite", False) is not False):
        raise ToolError("Export a finite orthogonal map from Tiled.")
    width, height = data.get("width"), data.get("height")
    side = data.get("tilewidth")
    if any(type(n) is not int or not 1 <= n <= 512 for n in (width, height)):
        raise ToolError("Use a map from 1 to 512 tiles along each axis.")
    if (type(side) is not int or not 1 <= side <= 4096
            or type(data.get("tileheight")) is not int or data["tileheight"] != side):
        raise ToolError("Use square tiles from 1 to 4096 pixels wide.")
    layers = data.get("layers")
    if not isinstance(layers, list) or not all(isinstance(entry, dict) for entry in layers):
        raise ToolError("Expected a Tiled layers array.")
    tiles = layer(layers, solids, "tilelayer")
    gids = tiles.get("data")
    if (type(tiles.get("width")) is not int or type(tiles.get("height")) is not int
            or tiles["width"] != width or tiles["height"] != height
            or tiles.get("encoding", "csv") != "csv" or tiles.get("compression")
            or not isinstance(gids, list) or len(gids) != width * height
            or any(type(gid) is not int or not 0 <= gid <= 0xFFFFFFFF for gid in gids)):
        raise ToolError(f"Use CSV in Tiled. {solids!r} must contain one integer tile ID for each cell.")
    # Tiled reserves the high four bits for transformations. A flipped
    # tile is still solid. Tileset links are data and are never opened.
    occupied = [bool(gid & 0x0FFFFFFF) for gid in gids]
    objects = layer(layers, "Markers", "objectgroup").get("objects")
    if not isinstance(objects, list) or not all(isinstance(obj, dict) for obj in objects):
        raise ToolError("Expected a Markers object layer with spawn and goal points.")
    markers = {}
    for name in ("spawn", "goal"):
        points = [item for item in objects if item.get("name") == name]
        if len(points) != 1 or points[0].get("point") is not True:
            raise ToolError(f"Place one Tiled point object named {name!r} in Markers.")
        x, y = points[0].get("x"), points[0].get("y")
        if (type(x) not in (int, float) or type(y) not in (int, float)
                or not 0 <= x < width * side or not 0 <= y < height * side):
            raise ToolError(f"Move {name} inside the map.")
        col, row = int(x // side), int(y // side)
        if occupied[row * width + col]:
            raise ToolError(f"Move {name} out of the solid tile at ({col}, {row}).")
        markers[name] = (col, row)
    if markers["spawn"] == markers["goal"]:
        raise ToolError("Place spawn and goal in different cells.")
    distance = route(width, height, occupied, markers["spawn"], markers["goal"])
    return width, height, side, markers, rectangles(width, height, occupied), distance


def board_art(root: Path, art: Path, width: int, height: int) -> str:
    if (art.anchor or art.parts[:1] != ("assets",) or art.suffix != ".png"
            or any(p.startswith(".") or any(c in p for c in "\\:\r\n") for p in art.parts)):
        raise ToolError("Use a local map PNG under assets/.")
    file = root / art
    if not file.is_file() or file.resolve().parts != file.parts:
        raise ToolError(f"Check the local map image path and case: {art}")
    # The optional image is one unscaled, uncropped Tiled export. Checking
    # the dimensions catches common shifts before rendering and playtesting.
    with file.open("rb") as stream:
        header = stream.read(24)
    if (not header.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
            or header[16:24] != struct.pack(">II", width, height)):
        raise ToolError(f"Export the full map as a {width} x {height} PNG at 100% scale.")
    return art.as_posix()


def scene(width, height, markers, walls, script, art):
    cx, cy = width / 2, height / 2
    board = {"shape": "quad", "shading": "unlit", "color": [0.09, 0.16, 0.25, 1]}
    if art:
        board.update(texture=art, filter="nearest", color=[1, 1, 1, 1])
    entities = [{"name": "board", "position": [cx, cy, 1], "scale": [width, height, 1], "visual": board}]

    def wall(name, x, y, w, h, show=False):
        item = {"name": name, "position": [x, y, 0], "scale": [w, h, 1], "body": "static"}
        if show:
            item["visual"] = {"shape": "quad", "shading": "unlit", "color": [0.42, 0.55, 0.72, 1]}
        entities.append(item)

    # Tiled measures from the top left. World XY measures from the bottom left.
    for left, row, w, h in walls:
        wall(f"wall_{left}_{row}", left + w / 2, height - row - h / 2, w, h, not art)
    wall("west", -0.5, cy, 1, height)
    wall("east", width + 0.5, cy, 1, height)
    wall("south", cx, -0.5, width, 1)
    wall("north", cx, height + 0.5, width, 1)
    for key, name, z, color in (("goal", "goal", -0.05, [1, 0.71, 0.12, 1]),
                                 ("spawn", "player", -0.1, [0.07, 0.93, 0.72, 1])):
        col, row = markers[key]
        player = name == "player"
        entities.append({"name": name, "position": [col + 0.5, height - row - 0.5, z],
                         "scale": [0.7, 0.7, 0.5], "body": "dynamic" if player else "static",
                         "collider": {"lockRotation": True, "friction": 0} if player else {"sensor": True},
                         "visual": {"shape": "quad", "color": color, "shading": "unlit"}})
    return {"title": "Tato / Tiled", "script": script, "gravity": [0, 0, 0],
            "camera": {"eye": [cx, cy, -10], "target": [cx, cy, 0], "orthoHeight": max(width, height) + 1},
            "environment": {"fxaa": False}, "entities": entities}


def convert(root: Path, source: Path, output: Path, solids="Solids", art: Path | None = None) -> dict:
    root = root.resolve()
    source = (root / source).resolve(strict=True)
    if not source.is_file() or source.suffix.lower() not in (".tmj", ".json"):
        raise ToolError("Use a Tiled .tmj or .json export.")
    if any(source.is_relative_to(root / name) for name in ("assets", "shaders")):
        raise ToolError("Keep the editable Tiled source outside the shipped assets/ and shaders/ folders.")
    if source.stat().st_size > 16 * 1024 * 1024:
        raise ToolError("Map exceeds 16 MiB. Export a smaller room.")
    w, h, side, markers, walls, distance = parse(load_json(source), solids)
    texture = board_art(root, art, w * side, h * side) if art else None
    return publish(root, output, w, h, markers, walls, distance, texture)


def maze(root: Path, output: Path, columns: int, rows: int, seed: int) -> dict:
    """Carve a tree between odd-numbered cells so all rooms have exactly one route."""
    if any(type(n) is not int or not 2 <= n <= 40 for n in (columns, rows)):
        raise ToolError("Choose 2 to 40 columns and rows for the maze.")
    rng = random.Random(seed)
    w, h = 2 * columns + 1, 2 * rows + 1
    occupied = [True] * (w * h)
    occupied[w + 1] = False
    stack = [(1, 1)]
    goal, depth = (1, 1), 1
    # A stack avoids Python's recursion limit and gives the exact distance
    # to the start. Use the most distant room as a meaningful finish.
    while stack:
        x, y = stack[-1]
        options = [(a, b) for a, b in ((x+2,y), (x-2,y), (x,y+2), (x,y-2))
                   if 0 < a < w-1 and 0 < b < h-1 and occupied[b*w + a]]
        if not options:
            stack.pop()
            continue
        a, b = rng.choice(options)
        occupied[((y+b)//2)*w + (x+a)//2] = occupied[b*w + a] = False
        stack.append((a, b))
        if len(stack) > depth:
            goal, depth = (a, b), len(stack)
    markers = {"spawn": (1, 1), "goal": goal}
    distance = route(w, h, occupied, markers["spawn"], goal)
    result = publish(root.resolve(), output, w, h, markers, rectangles(w, h, occupied),
                     distance, None, f"Tato / Maze {seed}")
    return {**result, "seed": seed, "goal": goal}


def publish(root, output, w, h, markers, walls, distance, texture, title="Tato / Tiled"):
    target = destination(root, output, ".json")
    script = output.with_suffix(".lua")
    controller = destination(root, script, ".lua")
    level = scene(w, h, markers, walls, script.as_posix(), texture)
    level["title"] = title
    code = (ROOT / "tools/level.lua").read_text(encoding="utf-8")
    target.parent.mkdir(parents=True, exist_ok=True)
    # Publish the controller first. Roll back only files created by this call
    # if either exclusive create or write fails.
    created = []
    try:
        for file, text in ((controller, code), (target, json.dumps(level, indent=2) + "\n")):
            with file.open("x", encoding="utf-8", newline="\n") as stream:
                created.append(file)
                stream.write(text)
    except BaseException:
        for file in created:
            file.unlink(missing_ok=True)
        raise
    return {"scene": output.as_posix(), "script": script.as_posix(), "width": w, "height": h,
            "walls": len(walls), "steps": distance, "art": texture,
            "check": ["python", "tools/tato.py", "check", "--portable", "--scene", output.as_posix()],
            "next": "Check and simulate the new scene. See docs/LEVELS.md."}


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python tools/tato.py level", description=__doc__)
    commands = parser.add_subparsers(required=True, dest="command")
    generated = commands.add_parser("maze", help="create a seeded top-down maze and playable controller")
    generated.add_argument("output", type=Path, help="new scene under assets/ with a free .lua sibling")
    generated.add_argument("--columns", type=int, default=8, help="rooms across (2 to 40)")
    generated.add_argument("--rows", type=int, default=5, help="rooms down (2 to 40)")
    generated.add_argument("--seed", type=int, default=1)
    tiled = commands.add_parser("tiled", help="convert a finite top-down map with Solids and Markers")
    tiled.add_argument("source", type=Path, help="Tiled .tmj or .json file outside assets/")
    tiled.add_argument("output", type=Path, help="new .json scene below assets/ with a free .lua sibling")
    tiled.add_argument("--solids", default="Solids", help="name of the collision tile layer")
    tiled.add_argument("--art", type=Path, help="full-size Tiled map PNG already under assets/")
    args = parser.parse_args(argv)
    result = (maze(ROOT, args.output, args.columns, args.rows, args.seed) if args.command == "maze"
              else convert(ROOT, args.source, args.output, args.solids, args.art))
    print(json.dumps(result, separators=(",", ":")))
    return 0
