# Level design and collision maps

Ask what the player should notice, decide and do in this room. Draw the
route from entry to reward, then mark the place where the player can
learn from a mistake. Prefer a short, readable route before a large map.

## Top-down rooms

To start without a map editor, run
`python tools/tato.py level maze assets/levels/maze.json --columns 8 --rows 5 --seed 7`
in a game checkout. This creates a new scene and controller with a reachable
exit. Try the suggested check, keep the seed with the playtest and preserve
the existing startup scene until the new level is approved.

Use [Tiled](https://github.com/mapeditor/tiled) or write a compatible
[JSON map](https://doc.mapeditor.org/en/stable/reference/json-map-format/).
From a full Tato checkout, see `docs/LEVELS.md` for a complete sample.

- Use a finite orthogonal map, square tiles and CSV tile data. Paint a
  `Solids` tile layer with blocked cells. Add a `Markers` object layer with
  two point objects named `spawn` and `goal` on empty cells. Keep both
  layers at the top level with zero offset.
- Export `art/room.tmj` outside the shipped directories. Keep source art
  and layer data separate. For a finished look, export the whole map at
  100% as `assets/maps/room.png` without the collision guides.
- Import to a fresh scene. Append `--art assets/maps/room.png` to the
  first command for the illustrated version. Credit the artwork.

```sh
python tools/tato.py level tiled art/room.tmj assets/levels/room.json
python tools/tato.py check --portable --scene assets/levels/room.json
python tools/tato.py simulate --portable --scene assets/levels/room.json --ticks 120 --state-only
```

The importer checks a four-way route, merges walls and writes an adjacent
Lua controller. Load the scene at the intended transition with
`tato.load_scene("assets/levels/room.json")`. Update the replay for that
transition to expect `nextScene`. Test the room in a separate replay
with its own `scene` field. Match the player and goal
visuals to the agreed style. Add WASD touch movement and R for Reset in
`web/controls.json` if targeting phones. Imported solid cells block the
whole tile. Add doors, hazards, slopes and scripted encounters separately.

## Review at play size

- Replay a direct collision, the intended detour and a reset after victory.
  Assert `state.reached` and player `x` and `y` in `tests/playtests.json`.
- Check a capture with `--colliders` and another without. Along the
  trickiest corner, compare where the art suggests the player can stand
  with where collision actually stops them.
- In a 3D or side-view level, use Tato's matching camera starter and
  scene bodies. Test sight lines, jump distances or turns at actual player
  speed. The Tiled converter handles top-down XY movement only.
