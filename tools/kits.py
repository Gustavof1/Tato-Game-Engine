"""Editable art-free camera and movement starters for an approved prototype."""

import json
from pathlib import Path

from tools.build import ToolError
from tools.new_project import blank_files

KITS = {
    "platformer": "Side view with XY collision, jump and world-space sprites",
    "top-down": "Overhead view with XZ movement and sharp texels",
    "isometric": "Isometric view with screen-relative movement and faceted shapes",
    "first-person": "First person with free look and an eye-level camera",
    "third-person": "Third person with an orbit camera and banded lighting",
    "chase": "Chase camera with throttle and steering",
}
TEAL = [0.12, 0.88, 0.78, 1]
GOLD = [1, 0.70, 0.15, 1]
SLATE = [0.27, 0.36, 0.5, 1]
STONE = [0.67, 0.72, 0.84, 1]


def scene(name: str) -> dict:
    """A small physical scale exercise. The JSON remains fully editable."""
    side = name == "platformer"
    overhead = name == "top-down"
    iso = name == "isometric"
    fixed = side or overhead or iso
    style = {"isometric": "flat", "third-person": "cel",
             "platformer": "unlit", "top-down": "unlit"}.get(name, "smooth")
    environment = {"ambient": [0.45, 0.48, 0.55], "sunDirection": [-0.35, 1, -0.5],
                   "sunIntensity": 0.72, "shadowDistance": 0 if side or overhead else 12,
                   "fxaa": not (side or overhead), "sky": not fixed}
    camera = {
        "platformer": {"eye": [0, 1.5, -9], "target": [0, 1.5, 0], "orthoHeight": 6},
        "top-down": {"eye": [0, 10, 0], "target": [0, 0, 0], "up": [0, 0, 1], "orthoHeight": 9},
        "isometric": {"eye": [-8, 8, -8], "target": [0, 0, 0], "orthoHeight": 9.5},
    }.get(name, {"eye": [0, 2.5, -7], "target": [0, 1, 0], "fov": 68})
    entities = []

    def add(tag, position, scale, color, shape="cube", body="static", **options):
        visual = {"shape": shape, "color": color, "shading": style}
        if overhead:
            visual["filter"] = "nearest"
        if shape in ("cone", "cylinder") and iso:
            visual["sides"] = 6
        entity = dict(name=tag, position=position, scale=scale, visual=visual, body=body, **options)
        entities.append(entity)
        return entity

    base = [10, 0.5, 2 if side else 7] if fixed else [8, 0.5, 17]
    add("floor", [0, -0.25, 0], base, SLATE)
    start = [-3, 0.5, 0] if fixed else [0, 0.5, -3]
    goal = [3, 0.08, 0] if fixed else [0, 0.08, 3]
    # Colliders stay useful if the visible primitive is swapped for a thin
    # textured plane, a glTF mesh, or hidden from a first-person camera.
    player = add("player", start, [0.8, 0.8, 0.8], TEAL,
                 {"platformer": "quad", "top-down": "plane", "isometric": "cylinder",
                  "third-person": "sphere", "chase": "sphere"}.get(name, "cube"),
                 "dynamic", halfExtents=[0.4, 0.4, 0.4],
                 collider={"lockRotation": True, "friction": 0, "mass": 1})
    if name == "first-person":
        player["visible"] = False
    if name == "chase":
        player["scale"] = [1.08, 0.62, 1.6]
        player["halfExtents"] = [0.54, 0.31, 0.8]
        # Two rails and painted lane markings give a driver speed cues.
        # Only the rails have collision. The markings sit above the floor.
        for sign, edge in ((-1, "L"), (1, "R")):
            add("rail" + edge, [sign * 3.85, 0.28, 0], [0.3, 0.56, 17], STONE)
            for i in range(8):
                add(f"line{edge}{i}", [sign * 1.5, 0.004, i * 2 - 7], [0.1, 0.01, 1],
                    [0.85, 0.91, 1, 1], "plane", "none")
    add("goal", goal, [1.3, 0.16, 1.3], GOLD, "cube" if side else "cylinder",
        halfExtents=[0.55, 0.22, 0.55], collider={"sensor": True})
    if side:
        add("step", [0, 0.34, 0], [0.55, 0.68, 1], STONE)
    else:
        for sign, label in ((-1, "left"), (1, "right")):
            pos = [0, 0.6, sign * 2.1] if fixed else [sign * 2.25, 0.6, 0]
            add(label, pos, [1.3, 1.2, 1.3], STONE, "cone" if iso else "cube")
        if not fixed:
            # Make distance legible even from eye level.
            for sign, label in ((-1, "west"), (1, "east")):
                add(label, [sign * 1.35, 1.15, 3], [0.3, 2.3, 0.3], STONE)
            add("lintel", [0, 2.4, 3], [3, 0.25, 0.35], STONE, body="none")
    return {"$schema": "./scene.schema.json", "title": "Prototype", "script": "assets/scripts/main.lua",
            "clearColor": [0.07, 0.11, 0.2], "camera": camera, "environment": environment,
            "entities": entities}


def files(root: Path, name: str) -> dict[str, str]:
    if name not in KITS:
        raise ToolError(f"Unknown starter {name!r}. Run python tools/tato.py kit for the list.")
    code = (root / "tools/kits/play.lua").read_text(encoding="utf-8")
    control = {"move": ["A", "D", "W", "S"], "look": None, "buttons": [{"label": "Reset", "key": "R"}]}
    yaw, pitch = (45 if name == "isometric" else 0), 0
    camera = "-- Fixed camera from scene.json."
    motion = ["local dx, dz = view:direction(right, forward)"]
    route = ["W"]
    hint = "WASD to move"
    if name == "platformer":
        hint = "A/D to move   /   Space to jump"
        route = ["D"]
        control["buttons"].insert(0, {"label": "Jump", "key": "Space"})
        motion = [
            'local dx, dz = view:direction(right, 0)',
            'if controls:pressed("jump") then',
            '    local ground = tato.raycast(x, y, z, 0, -0.46, 0, "player")',
            '    if ground == "floor" or ground == "step" then vy = 5.6 end',
            'end',
        ]
    elif name == "top-down":
        route = ["D"]
    elif name == "isometric":
        route = ["W", "D"]
    elif name in ("first-person", "third-person"):
        hint += "   /   Drag or use arrows to look"
        control["look"] = ["Left", "Right", "Up", "Down"]
        first = name == "first-person"
        pitch = -10 if first else -22
        camera = "view:follow(x, y + 1, z, 0)" if first else "view:follow(x, y + 0.55, z, 4.5)"
        motion = [
            'local turn = button(tato.down("Right")) - button(tato.down("Left")) + controls:axis("rightx")',
            'local tilt = button(tato.down("Up")) - button(tato.down("Down")) - controls:axis("righty")',
            'view:turn(turn * 110 * dt, tilt * 85 * dt)',
            'view:drag(0.2)',
            *motion,
        ]
    else:
        pitch = -18
        camera = "view:follow(x, y + 0.75, z, 3.75)"
        hint = "W/S throttle   /   A/D steer"
        motion = [
            "view:turn(right * 95 * dt, 0)",
            'if right ~= 0 then tato.set_rotation("player", 0, view.yaw, 0) end',
            "local dx, dz = view:direction(0, forward)",
        ]
    values = {"YAW": yaw, "PITCH": pitch, "MOTION": "\n    ".join(motion),
              "SPEED": 6 if name == "chase" else 4, "CAMERA": camera, "HELP": hint}
    for key, value in values.items():
        code = code.replace("@" + key + "@", str(value))

    moves = [{"tick": 10, "down": route}]
    if name == "platformer":
        moves += [{"tick": 38, "down": ["D", "Space"]}, {"tick": 39, "down": route}]
    moves.append({"tick": 113, "down": []})
    checks = [
        {"name": "Starts outside the marker", "ticks": 60, "expect": {"state": {"reached": False}}},
        {"name": "Can reach the marker", "ticks": 130, "input": "tests/kit-route.json",
         "expect": {"state": {"reached": True}}},
        {"name": "Restart loads a fresh scene", "ticks": 20, "input": "tests/kit-reset.json",
         "expect": {"ticks": 5, "nextScene": "assets/scene.json"}},
    ]
    data = {"assets/scene.json": scene(name), "web/controls.json": control, "tests/playtests.json": checks,
            "tests/kit-route.json": moves, "tests/kit-reset.json": [{"tick": 5, "down": ["R"]}]}
    return {"assets/scripts/main.lua": code, **{k: json.dumps(v, indent=2) + "\n" for k, v in data.items()}}


def activate(root: Path, name: str) -> None:
    """Replace only untouched blanks. Never reset a game's design or custom work."""
    root = root.resolve()
    replacements = files(root, name)
    initial = blank_files()
    for relative in replacements:
        path = root / relative
        if path.resolve() != path or (path.exists() and (
                relative not in initial or path.read_text(encoding="utf-8") != initial[relative])):
            raise ToolError(f"Keeping {relative}. Apply a kit in a new --blank game and copy selected parts.")
    for relative, text in replacements.items():
        (root / relative).write_text(text, encoding="utf-8", newline="\n")
