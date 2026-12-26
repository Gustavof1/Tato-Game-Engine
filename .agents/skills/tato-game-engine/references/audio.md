# Sound effects, music and mixing

Write one line per cue with its event, start, stop, priority and visual
equivalent. Distinguish music and ambience that continue across actions
from one-shots. A useful first pass is a confirmation, a failure cue and
one background layer if the chosen scope calls for it.

## Prepare an original sound set

- Try [jsfxr](https://github.com/chr15m/jsfxr) for quick synthesized effects.
  Give actions different attacks and lengths so the player can identify
  them with their eyes closed. Use [Audacity](https://github.com/audacity/audacity)
  to trim silence, remove clicks and compare loudness at the same volume.
- For original music use the player's preferred workflow or an available,
  authorized music tool. [LMMS](https://github.com/LMMS/lmms) can arrange
  an original score and [export WAV](https://docs.lmms.io/user-manual/production/exporting).
  Describe pace, instrumentation, intensity and the desired loop length.
  Confirm the rights of samples, recordings and generated audio separately.
  Listen across several loop boundaries with effects playing.
- With [FFmpeg](https://github.com/FFmpeg/FFmpeg) available, use
  `python tools/tato.py media audio art/hit.flac assets/audio/hit.wav --mono`
  for a local point source. Keep stereo for ordinary music playback.
  Tato accepts WAV, FLAC and MP3. Credit each file in `assets/credits.json`.

## Connect sound to play

Merge cues into `assets/sounds.json`. Replace the example names and paths
with actual files. Keep editor projects, stems and masters outside `assets/`.

```json
{
  "sounds": {
    "hit": { "file": "assets/audio/hit.wav", "bus": "sfx", "volume": 0.6 },
    "theme": { "file": "assets/audio/theme.wav", "bus": "music", "loop": true, "volume": 0.25 }
  }
}
```

Trigger `tato.cue("hit", x, y, z)` once on impact. Call `tato.cue("theme")`
once at scene start and retain the handle. Zero means playback failed.
A fade to zero leaves the loop occupying a voice. After the fade, stop it
with `tato.stop(handle)` or pause it for later. The voice limit is 64.
Set `tato.bus_volume(bus, gain)` for `music`, `sfx`, `ui`, `ambient` or `voice`.

Verify repeated actions, pause, retry and scene changes with actual audio
output. Browser testing starts with a click or tap. Confirm the game
remains understandable muted. JSON checks cannot prove a file decodes,
a cue is audible or a loop is seamless.
