# Effects, particles and shaders

Choose one gameplay event, its position and its timing. Describe the cue
that must remain visible with flashes or motion turned down. Keep gameplay
state independent of particle availability and shader quality.

## Choose one approach per effect

- **Small sparks or dust.** Emit a burst from the event edge in Lua. World
  particles are lit cubes in meters. Screen particles are squares in pixels,
  with Y down. Both move at constant velocity and fade. Each costs a draw
  call. The scene shares 4,096 slots, so measure the worst simultaneous
  event and reduce count or lifetime before filling the pool.
- **Illustrated smoke, magic or trails.** Use [Effekseer](https://github.com/effekseer/Effekseer)
  as an authoring tool. Its [Recorder](https://effekseer.github.io/Helps/16x/Tool/en/ToolReference/record.html)
  can export a transparent [PNG sheet](art-2d.md). Use a complete grid,
  record the playback rate, credit the textures and test transparency
  against both bright and dark backgrounds. Tato uses the exported frames.
  Separate additive passes need additional renderer work.
- **Lighting and atmosphere.** Try `environment` in `assets/scene.json`
  first. Tune fog and sun, up to eight point lights and optional shadows.
  Tone mapping, exposure, gamma, FXAA and vignette affect the world before
  sprites and UI. Use `shaders/resolve.frag` for a new screen effect
  or `shaders/surface.frag` for how a material responds to light.

## Example burst

Call this once on a confirmed event. At 60 Hz it lasts about 12 ticks.

```lua
local function impact(x, y, z)
    for i = 0, 5 do
        local a = i * math.pi / 3
        tato.emit(x, y, z, math.cos(a), 0.6, math.sin(a),
                  1, 0.65, 0.2, 0.85, 0.045, 0.2, false)
    end
end
```

For trails, accumulate `rate * dt` and emit only the whole count, carrying
the fractional remainder to the next update. A one-shot sheet holds its last
frame. Hide it at the end, or make the last cell transparent.

## Verify the cost and the result

For shader changes, preserve the desktop version line. Tato supplies the
WebGL 2 preamble. [glslang](https://github.com/KhronosGroup/glslang)
can catch syntax errors with `glslang shaders/resolve.frag`. Verify the
actual programs on both targets, including 8-bit color fallback when
available. New uniforms also need renderer bindings and a native rebuild.
Compare the same replay before and after. Check silhouettes, readable HUD,
low-motion settings and frame time during the busiest burst.
