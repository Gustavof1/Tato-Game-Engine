# Physics

`tato::PhysicsWorld` integrates [Jolt Physics](https://github.com/jrouwe/JoltPhysics)
by Jorrit Rouwe and contributors. See the [MIT license](../../../notices/Jolt.txt).

Use one initialized world on the game thread. Jolt maintains a process-wide
type registry and runs its own workers during each step. Calls to
`initialize(error)` on the same world are safe to repeat.

## Bodies

`addBody(actor, dynamic, collider, error)` creates one body at the actor's
position and rotation. A world accepts up to 8192 bodies. Static bodies
stay fixed. Dynamic bodies collide with static and other dynamic bodies.
`addBox(actor, dynamic, halfExtents, error)` remains a shortcut for boxes
with default material properties. See [scene authoring](../../Scene/README.md)
to configure bodies in JSON.

| `tato::Collider` field | Meaning |
| --- | --- |
| `shape` | `ColliderShape::Box` (default), `Sphere` or `Capsule` |
| `halfExtents` | Half the box dimensions on each local axis |
| `radius` | Sphere radius or capsule end cap radius |
| `halfHeight` | Half the capsule cylinder length along local Y. Total height is twice the sum of `halfHeight` and `radius`. |
| `friction` | Surface friction from 0 to 10, default 0.2 |
| `restitution` | Bounce from 0 to 1, default 0 |
| `sensor` | When true, detect overlap without pushing the other body |
| `mass` | Dynamic body mass in kg, 0.000001 to 1000000. Zero uses Jolt's density and the shape's volume. |
| `gravityFactor` | Multiplier for global gravity on this dynamic body, from −100 to 100, default 1 |
| `lockRotation` | Keep a dynamic body's orientation fixed under simulation |
| `continuous` | Use linear casting for fast dynamic solids to reduce tunneling |

Dimensions are in meters and range from 0.001 to 10000 inclusive. Jolt
uses the values at body creation. To resize a collider, remove it, create
the replacement and restore any velocity you want to keep. Changes to
visual scale alone leave the body unchanged.

## Simulation

- Call `step(1.0f / 60.0f)` once per fixed tick. Default gravity is −9.81 m/s² along Y.
  After the step, dynamic actors have their simulated positions and rotations.
  The wrapper reports contact capacity errors to stderr once per scene.
- `gravity()` returns world acceleration in m/s². `setGravity(acceleration)`
  wakes sleeping bodies if gravity changes.
- Use `velocity(actor)` and `setVelocity(actor, value)` for linear velocity in
  meters per second. Unregistered and static bodies report zero velocity.
  To reposition a body immediately, edit the actor's position or rotation
  and call `teleport(actor)`. This preserves velocity.
- `impulse(actor, value)` applies a one-time change in momentum at the
  center of mass, in newton-seconds. A 6 N·s impulse on a 2 kg body adds
  3 m/s before other forces act. Static bodies ignore impulses.
- Call `remove(actor)` before deleting an actor or replacing its body.
  On scene reload, call `clear()` before releasing all actors. This frees
  every body and keeps the existing world and worker threads available.

## Sensors and overlap

Use `touching(a, b)` for two distinct registered actors. This directly checks
their current Jolt shapes, including sensors, static pairs and sleeping
bodies. It returns false if either body is missing. A query can run before
the first tick or immediately after `teleport`. To detect entry and exit,
keep the previous boolean and compare it with the result on the next tick.
Clear that state if either actor is removed or the scene reloads.

Jolt excludes sensors from continuous collision detection. A very fast
body can cross a thin sensor between ticks. Use a larger volume or a
segment query along the path when the crossing itself matters.

```cpp
// world is initialized. The scene owns both actors at stable addresses.
tato::Collider volume;
volume.shape = tato::ColliderShape::Sphere;
volume.radius = 2.0f;
volume.sensor = true;
std::string error;
if (world.addBody(zone, false, volume, error))
{
    bool inside = world.touching(zone, movingActor);
    // Store the result to compare with the next tick.
}
```

## Ray queries

The second argument contains the full displacement. This segment starts at
the actor's center and runs two meters downward, ignoring its own collider.

```cpp
auto hit = world.raycast(actor.position, Vector3(0, -2, 0), &actor);
if (hit)
{
    // The fraction along the segment ranges from zero to one.
    float distanceMeters = 2.0f * hit->fraction;
    Vector3 point = hit->position;
    tato::Actor* surface = hit->actor;
}
```

The closest hit includes sensors and borrows the actor pointer from the scene.
Resolve it again after a despawn or reload. A zero-length ray returns an empty
optional.
