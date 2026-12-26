# Prepare artwork, animation, models and sound

Use these commands in the **game folder** once you know the requested look
and which first build the player wants. For a graphics-first build, prepare
one representative scene with its actual artwork and controls. For a
mechanics-first build, save these steps until the player wants to add art.

## Pick only the tools you need

Run `python tools/tato.py media doctor`. Its JSON lists detected executables
and the Pillow version. A `null` value means unavailable to this Python
environment. Detection checks locations. Try an actual export to verify the
installed codecs, exporter and source file.

| Task | Optional project | Get it running |
| --- | --- | --- |
| Resize raster art or combine drawn frames | [Pillow](https://github.com/python-pillow/Pillow) | In the game's Python environment, [install Pillow](https://pillow.readthedocs.io/en/stable/installation/basic-installation.html) with `python -m pip install Pillow`. |
| Rasterize an SVG | [Inkscape](https://gitlab.com/inkscape/inkscape) | [Install Inkscape](https://inkscape.org/release/), then expose `inkscape` on PATH. |
| Export a Blender scene with meshes, skinning and animation | [Blender](https://projects.blender.org/blender/blender) | [Install Blender](https://www.blender.org/download/) with its glTF exporter. Put `blender` on PATH or set the override below. An already packed GLB needs only Python. |
| Convert a recording to a WAV | [FFmpeg](https://github.com/FFmpeg/FFmpeg) | Use a [local FFmpeg build](https://ffmpeg.org/download.html) on PATH or install [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg) with `python -m pip install imageio-ffmpeg`. |

On Linux use `python3` where needed. On Windows the tool also checks common
Program Files locations for Inkscape and Blender. For a portable install
set `TATO_BLENDER`, `TATO_INKSCAPE` or `TATO_FFMPEG` to the **absolute
executable path** for this terminal. An explicit override takes priority.
In PowerShell use `$env:TATO_BLENDER = 'D:\Apps\Blender\blender.exe'`.
In Bash use `export TATO_BLENDER=/opt/blender/blender`. Adjust these paths.

These are authoring tools. No additional software is installed by Tato.
The game ships the resulting files. Record tool versions and options in
the game's own production notes if another person will repeat the exports.

## Make a game-ready copy

Work with trusted files and tools. Keep editable originals in a private
folder outside `assets/` and `shaders/`. The examples use `art/` for local
work. Exclude it from version control if it contains private material.
Some formats load linked files, so check the source and its dependencies.

The output must be a new game-relative path under `assets/`. Choose a fresh
name when revising an export, compare the result in play and switch the
reference when it is ready. Each command returns JSON with the file path,
byte size and relevant details. It leaves the scene and credits unchanged.

### Sprites, textures and interface art

```sh
python tools/tato.py media image art/icon.svg assets/images/icon.png --width 96
python tools/tato.py media image art/painted.webp assets/images/painted.png --width 768
python tools/tato.py media image art/tile.png assets/images/tile.png --width 64 --pixel
```

[Inkscape](https://wiki.inkscape.org/wiki/index.php?title=Using_the_Command_Line)
exports the SVG page. For raster art, Pillow applies orientation and writes
a single RGBA PNG. Set `--width` to resize proportionally. Add `--pixel`
for [nearest-neighbor resampling](https://pillow.readthedocs.io/en/stable/handbook/concepts.html#filters)
when resizing pixel art. Set `visual.filter` to `nearest` in the game if
it should keep crisp texels. Open the result against the actual background
to check transparent edges and contrast.

### Sprite animation

Put one animation's PNG frames in their own directory. Both commands
read visible PNG files directly inside it, with `run2.png` before
`run10.png`. Every cell plays. Any explicit column count must divide
the number of frames exactly.

#### Uneven poses or effects

Use `sprites` for individual cutouts, including frames from an image
generator. Check that each pose shows the same character at the same
scale and that any background is already transparent.

```sh
python tools/tato.py media sprites art/run assets/images/run.png --padding 2 --anchor bottom --fps 12
python tools/tato.py media sprites art/sparks assets/images/sparks.png --anchor center --trim --once
```

The first example aligns the bottom edges of the drawings and centers
each horizontally. The widest and tallest frames set the common canvas.
Two transparent pixels on each side keep neighboring cells apart. For
example, a maximum drawing size of 60 × 90 makes each cell 64 × 94.
No pixels are rescaled. The JSON includes this padded `frameSize` and a
`visual` value ready to copy into the scene.

The second example removes transparent margins before centering each
effect. Use `--trim` only if those margins are accidental. Trimming can
erase intentional motion inside a canvas and rejects fully transparent
frames. Keep the original margins for jumps, moving shadows or a
deliberate empty frame. Check alignment in the actual animation.

By default, `sprites` chooses a full grid with the shortest possible
longest edge. Set `--columns` to request a particular layout. A clip
can have up to 4096 frames and the output must fit within 4096 × 4096
pixels. Split long clips or shrink large frames if necessary.

#### Already aligned frames

Use `sheet` for frames drawn at the same dimensions with an aligned
pivot. It keeps the original canvas and requires `--columns`.

```sh
python tools/tato.py media sheet art/run assets/images/run.png --columns 4 --fps 12
```

With eight frames the result includes this `visual` value. Copy the object
into the entity, set its screen position and scale for one frame and
keep its collider independent. Use a `quad` for an upright world surface.

```json
{
  "shape": "sprite",
  "texture": "assets/images/run.png",
  "sheet": { "columns": 4, "rows": 2, "fps": 12, "loop": true }
}
```

Both commands default to 12 fps on repeat. Use `--once` to hold the last frame.
Use `--fps 0` with the one-based Lua call `tato.set_frame(name, index)`
for manual control. Check [frame order and limits](../source/Scene/README.md#texture-sheets)
and inspect the animation on the smallest target screen.

### Models and skeletal animation

```sh
python tools/tato.py media model art/actor.blend assets/models/actor.glb
python tools/tato.py model assets/models/actor.glb --portable
```

The first command uses Blender in [background mode](https://docs.blender.org/manual/en/latest/advanced/command_line/arguments.html)
with automatic scripts disabled. Prepare a dedicated source file containing
the objects you intend to ship. The [glTF exporter](https://docs.blender.org/manual/en/latest/addons/scene_gltf2.html)
writes a Y-up GLB with skins and animation enabled. Bake any required
scripted motion beforehand. An existing packed `.glb` can be used as the
input instead. The single-file adapter checks for a mesh, a binary buffer
and embedded image references. It refuses external textures and URI buffers.

The second command uses Tato's real importer via Node.js. Inspect mesh
instances, exact joint names, clips and durations. Verify textures, scale,
origin, orientation and deformation in the game. Review [supported
materials](../source/Renderer/README.md#model-and-image-import) and
[animation playback](../source/Animation/README.md) before approving a rig.

### Sound effects, ambience and music

```sh
python tools/tato.py media audio art/hit.flac assets/audio/hit.wav --mono
python tools/tato.py media audio art/room.wav assets/audio/room.wav
```

[FFmpeg](https://ffmpeg.org/ffmpeg.html) selects the first audio stream
and writes 48 kHz, 16-bit PCM. Use `--mono` for positional effects.
The default is stereo. Register a [named cue](../source/Audio/README.md#named-cues)
in `assets/sounds.json` with the right bus, volume and loop settings.
Listen for clicks, silent starts and clipping where cues overlap. For
long tracks on the web, compare WAV size with a licensed MP3 or FLAC,
which the engine can play directly.

## Credit and verify

1. Add each exported path and its real source, rights and attribution to
   [assets/credits.json](ASSETS.md#record-credits-with-the-files). Keep the
   required notices with the game. Conversion alone grants no usage rights.
2. Run `python tools/tato.py media check` to check credit records and see
   the total bytes and five largest [recognized media files](../tools/asset_manifest.py).
   This measures the files on disk. It excludes scripts, the engine and
   decoded GPU or audio memory.
3. Wire the files into the scene or cue bank. Run
   `python tools/tato.py check --static`, then
   `python tools/tato.py preview --test` with Node.js. Open the game.
   Compare movement, silhouettes, contacts and sound in the chosen scene.
   Repeat on the actual target platforms before delivery.
