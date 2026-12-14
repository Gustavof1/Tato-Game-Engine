# Audio

`tato::AudioSystem` uses [miniaudio](../../notices/miniaudio.txt) by David Reid
for playback, mixing, fades and spatialization. Only `AudioSystem.cpp` defines
`MINIAUDIO_IMPLEMENTATION`. [JSON for Modern C++](../../notices/nlohmann-json.txt)
by Niels Lohmann reads the optional cue definitions.

## Named cues

In a game project, add `assets/sounds.json` to play clips by name. This example
uses two files you supply. The optional `$schema` points editors to the
[sound cue schema](sounds.schema.json).

```json
{
  "$schema": "../source/Audio/sounds.schema.json",
  "sounds": {
    "click": { "file": "assets/click.wav", "bus": "ui", "volume": 0.4 },
    "wind": { "file": "assets/wind.wav", "bus": "ambient", "loop": true, "volume": 0.25 }
  }
}
```

Use unique, nonempty, case-sensitive cue names. Every cue needs a `file` path
relative to the project root, with forward slashes. The file must exist under
`assets/`. Parent traversal and links that resolve outside this directory are
rejected. Optional fields are `bus` (`sfx`, `music`, `ambient`, `ui` or `voice`,
default `sfx`), `loop` (default `false`) and `volume` (0 to 1, default 1).

Scene load and F5 read the manifest even on a machine without an audio device.
Invalid definitions or missing clip paths abort the reload and leave the old
voices playing. A successful reload stops old voices and replaces the cue bank.
Omitting the manifest gives an empty bank. Clip decoding starts on playback,
so a corrupt audio file can still fail at that point.

## Playback and mixing

Call the public methods on the main thread. Call `initialize(error)` once.
If opening a device fails the engine can continue silently and retry later.
Use `setListener(eye, target - eye, up)` as the camera moves and `update()`
each frame to reclaim finished sounds. Destroying the system stops all sounds.

```cpp
audio.playCue("click");
Vector3 source{2.0f, 0.0f, 3.0f};
int loop = audio.playCue("wind", &source);
audio.setBusVolume("ambient", 0.8f);
audio.fade(loop, 0.5f, 2.0f);
// Later, as the source moves or the user pauses playback
audio.setPosition(loop, source);
audio.pause(loop, true);
audio.pause(loop, false);
audio.stop(loop);
```

- The direct `audio.play(root / "assets/click.wav", 0.4f, false)` API plays on
  the `sfx` bus without a manifest. It also accepts a position as a fourth argument.
- Use WAV, FLAC or MP3 files. The C++ API takes a filesystem path and opens
  the file synchronously. Prefer short clips for frequently triggered effects.
- Omitting the position preserves stereo playback. Passing a position,
  including the origin, enables distance attenuation and directional panning.
  Use mono clips for point sources. Positions are copied in world units.
- Voice volume, fade gain, bus gain and master `setVolume` multiply together.
  Each ranges from 0 to 1. Bus and master settings affect active and future
  voices and persist across scene reloads.
- `fade(handle, gain, seconds)` ramps from the current gain over 0 to 3600
  seconds. Gain 1 restores the authored volume. Gain 0 silences the voice
  while playback continues. `pause(handle, true)` holds the playback position
  until `pause(handle, false)`. Release loops with `stop(handle)` or `stopAll()`.
- `play` and `playCue` return a positive handle or 0 for an unknown cue,
  unavailable device, invalid file, playback failure or exhausted voice limit
  (64). Paused voices still occupy a slot. `fade`, `pause` and `setBusVolume`
  return false for unavailable voices, unavailable buses or invalid arguments.
