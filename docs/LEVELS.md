# Generate a maze or draw a room in Tiled

Generate a maze to try a chase or an escape puzzle quickly. Use
[Tiled](https://github.com/mapeditor/tiled) when you want to draw a
particular route or fit walls to an illustration. Both tools create a
separate top-down scene with solid walls, a controllable player, a goal
sensor and a reset. Creation needs Python 3.10+. Portable tests use Node.js.

## Generate a maze

Run these commands from the game folder. The first creates a maze and
its controller. The other two check the scene and simulate two seconds
with no movement.

```sh
python tools/tato.py level maze assets/levels/forest.json --columns 8 --rows 5 --seed 42
python tools/tato.py check --portable --scene assets/levels/forest.json
python tools/tato.py simulate --portable --scene assets/levels/forest.json --ticks 120 --state-only
```

The teal player starts in the upper-left room. Each room connects to
every other by one route. The gold exit is in a room that takes the
most steps to reach. The JSON report gives the shortest walk in tile
`steps` and the `goal` tile as a zero-based column and row from the
top left. This example creates a 17 × 11 tile board with a 66-step route.

- Choose **2 to 40 rooms** per axis. The defaults are 8 columns,
  5 rows and seed 1. Corridors and walls bring each dimension to twice
  the room count plus one tile. Try a smaller maze for a phone screen.
- Reuse the dimensions and integer seed to reproduce a route. Change
  the seed and choose a fresh output path to try another. Compare
  `steps` and play both routes before deciding how long a timer should run.
- Keep `forest.json` and `forest.lua` together. If either already exists,
  Tato stops before writing. The layout lives in the JSON, so every run
  starts with the same walls. Save that scene with its replay.

To [play the maze](#play-the-room), use `assets/levels/forest.json` in
the scene transition and test below. Record inputs for the chosen maze.
For the default player speed, hold one direction for 15 ticks per tile.
The Tiled detour below is specific to that sample map.

## Make a map

1. Use [Tiled](https://www.mapeditor.org/) to create a **finite,
   orthogonal** map with square tiles. Try 16 × 16 pixels per tile.
2. Paint impassable tiles on a top-level tile layer named **Solids**.
   Erase the tiles wherever the player can walk. Use `--solids Walls`
   if you already have a collision layer named `Walls`.
3. Add a top-level object layer named **Markers**. Place two **point**
   objects named `spawn` and `goal` on different, walkable tiles. Both
   snap to the center of the cell containing the point.
4. Keep both layers at zero offset. Choose CSV as the tile layer format
   and [export JSON](https://doc.mapeditor.org/en/stable/reference/json-map-format/)
   to `art/room.tmj` outside `assets/`. The JSON export should contain an
   array of integers in `data`.

To try the importer without an editor, save this small input as
`art/room.tmj`. It uses just the map fields needed for collision.

```json
{
  "type": "map", "orientation": "orthogonal", "infinite": false,
  "width": 6, "height": 4, "tilewidth": 16, "tileheight": 16,
  "layers": [
    {"name": "Solids", "type": "tilelayer", "width": 6, "height": 4,
     "data": [0,0,1,1,0,0,
              0,0,1,1,0,0,
              0,0,0,0,0,0,
              0,1,0,0,0,0]},
    {"name": "Markers", "type": "objectgroup", "objects": [
      {"name": "spawn", "point": true, "x": 8, "y": 24},
      {"name": "goal", "point": true, "x": 88, "y": 24}
    ]}
  ]
}
```

## Convert and test

Run these commands in the game root. The portable checks need Node.js.

```sh
python tools/tato.py level tiled art/room.tmj assets/levels/room.json
python tools/tato.py check --portable --scene assets/levels/room.json
python tools/tato.py simulate --portable --scene assets/levels/room.json --ticks 120 --state-only
```

The converter writes **two fresh files**. Keep `assets/levels/room.json`
and its adjacent `room.lua` together. An existing file stops the export.
For an iteration, choose another name and compare the resulting scenes.
Reuse your edited controller by pointing the new scene's `script` at it.

The sample has five solid tiles, two merged wall colliders and a shortest
four-way route of seven steps. To verify the detour in Tato, save these
inputs in `tests/room-route.json`.

```json
[
  {"tick": 1, "down": ["S"]},
  {"tick": 16, "down": ["D"]},
  {"tick": 91, "down": ["W"]},
  {"tick": 106, "down": []}
]
```

```sh
python tools/tato.py simulate --portable --scene assets/levels/room.json --ticks 130 --input tests/room-route.json --state-only
```

Expect `state.reached` to be true. Holding D alone should stop the player
at the first wall. Add a [replay test](../tests/README.md) for the actual
map. Specify `"scene": "assets/levels/room.json"` in that test.

## Play the room

Both commands leave the startup scene, scripts and web controls untouched.
In a **blank** game, add this to `assets/scripts/main.lua`.
For a game with its own startup
logic, call `tato.load_scene` when the player enters the room.

```lua
function start()
    tato.load_scene("assets/levels/room.json")
end
```

The default blank-game replay expects 120 ticks in the startup scene.
The new transition ends that simulation immediately. For the sample,
replace the blank startup test in `tests/playtests.json` with these
two cases. Adapt the inputs and scene path for your own room.

```json
[
  {"name": "Enter room", "ticks": 20,
   "expect": {"ticks": 0, "nextScene": "assets/levels/room.json"}},
  {"name": "Detour", "scene": "assets/levels/room.json", "ticks": 130,
   "input": "tests/room-route.json", "expect": {"state": {"reached": true}}}
]
```

Run `python tools/tato.py preview --test` and open `out/Play.html`.
Move the teal player to the gold square with
**WASD**, arrows, the D-pad or left stick. Press **R** or controller
**Y** to reset. For phone controls, merge this configuration into
[web/controls.json](WEB.md) before generating the preview.

```json
{"move": ["A", "D", "W", "S"], "look": null, "buttons": [{"label": "Reset", "key": "R"}]}
```

## Use illustrated scenery

In Tiled, export one full-size PNG of the visible map, including its artwork. Hide
editor guides, collision overlays and point markers in the **image**.
Keep both data layers in the JSON. Use 100% scale, no cropping or padding.
For the sample above, the image must be 96 × 64 pixels.

```sh
python tools/tato.py level tiled art/room.tmj assets/levels/painted.json --art assets/maps/room.png
```

The PNG must already exist in the project. [Credit the image and its
sources](ASSETS.md). The importer checks its header dimensions. Tato draws
it on a single nearest-filtered quad and keeps the walls invisible and
solid. Capture the scene to verify alignment and actual image decoding.

```sh
python tools/tato.py capture assets/levels/painted.json --colliders
```

For graphics-first playtests, replace the teal player and gold goal
visuals with the chosen [art or animation](MEDIA.md) before sharing.
Preserve the entity names and collision sizes. Check the result at the
target viewport.

## Boundaries of this importer

- Each square tile is one world meter. The lower-left corner is (0, 0).
  World Y runs upward. Four invisible limits surround the board.
- Every nonempty tile on the collision layer blocks its full cell. The
  [Tiled flip flags](https://doc.mapeditor.org/en/stable/reference/global-tile-ids/)
  are ignored. Runs with matching edges merge across consecutive rows.
- Only the selected tile layer and two points are read, even if hidden.
  Other layers, object shapes, custom properties and tileset links are
  ignored. No external resources are fetched. Animated tiles, slopes,
  parallax and interactions need separate visuals or game logic.
- Limits are 512 tiles per axis, 4,096 pixels per tile side, 16 MiB per
  map and 8,186 merged walls. Use smaller rooms for readable play on
  phones. Check image dimensions against target hardware.
- The reachability check requires a connected four-way path. It cannot
  guarantee a fun route or account for different player sizes, keys,
  portals or doors added later. Test actual play at each change.
