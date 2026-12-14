# Particles

A scene stores short-lived visual effects in one `tato::Particles` pool.
Each emission copies the position, velocity, RGBA tint, size and lifetime.
Particles move at constant velocity and fade linearly to zero alpha, then
return their space to the pool. They need no actor, collision body or assets.

| Space | Shape | Position and size | Velocity |
| --- | --- | --- | --- |
| World, default | Lit cube | Center and side in meters, Y up | Meters per second |
| Screen, `screenSpace = true` | Unlit square | Center and side in drawable pixels, top-left origin, Y down | Pixels per second |

For a burst, call `emit` several times with different velocities. For a
steady rate, carry the fractional count across fixed updates. This example
emits 12 particles per second even when the frame rate changes.

```cpp
#include "source/Components/Particles/Particles.h"

void emitTrail(tato::Particles& particles, Vector3 position, float dt, float& fraction)
{
    fraction += 12.0f * dt;
    while (fraction >= 1.0f)
    {
        fraction -= 1.0f;
        particles.emit(position, Vector3(0, 0.5f, 0), Vector4(1, 0.6f, 0.2f, 1),
                       0.05f, 0.8f);
    }
}
```

Initialize each emitter's `fraction` to zero. Keep that counter on the
emitter and let the scene update and draw the particles. Call `clear()`
to stop all active effects. The pool rejects nonpositive sizes and lifetimes,
invalid numeric input and emissions beyond 4096 live particles across both
spaces.

This path targets small bursts and trails. Each particle uses one draw
with the [renderer](../../Renderer/README.md), in emission order within
its pass. World particles share the renderer's transparency limitations.
A high-volume effect would benefit from GPU instancing and depth sorting.
