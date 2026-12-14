# Audio

`tato::AudioSystem` wraps [miniaudio](https://miniaud.io) by David Reid.
The implementation and license are in `vendor/miniaudio/miniaudio.h`.
Only `AudioSystem.cpp` defines `MINIAUDIO_IMPLEMENTATION`.

Call the public methods on the main thread. Call `initialize(error)` once.
If opening a device fails the engine can continue silently and retry later.
Use `setListener(eye, target - eye, up)` as the camera moves and `update()`
each frame to reclaim finished sounds. Destroying the system stops all sounds.

```cpp
// root is the directory containing assets/. Supply your own audio files.
audio.play(root / "assets/click.wav", 0.4f, false);
Vector3 source{2.0f, 0.0f, 3.0f};
int loop = audio.play(root / "assets/wind.wav", 0.25f, true, &source);
// Later, as the sound source moves
audio.setPosition(loop, source);
audio.stop(loop);
```

- Use WAV, FLAC or MP3 files. The C++ API takes a filesystem path and opens
  the file synchronously. Prefer short clips for frequently triggered effects.
- Omitting the position preserves stereo playback. Passing a position,
  including the origin, enables distance attenuation and directional panning.
  Use mono clips for point sources. Positions are copied in world units.
- Both the per-sound volume and master `setVolume` use linear gain from 0 to 1.
- `play` returns 0 for an unavailable device, invalid file, playback failure
  or exhausted voice limit (64). Unknown and expired handles are harmless.
  Use `stopAll()` when replacing the scene to release active loops.
