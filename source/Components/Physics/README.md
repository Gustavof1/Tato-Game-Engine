# Physics

`tato::PhysicsWorld` integrates [Jolt Physics](https://github.com/jrouwe/JoltPhysics)
by Jorrit Rouwe and contributors. See the [MIT license](../../../notices/Jolt.txt).

Use one initialized world on the game thread. Jolt maintains a process-wide
type registry and runs its own workers during each step. Calls to
`initialize(error)` on the same world are safe to repeat.

- `addBox(actor, dynamic, halfExtents, error)` registers one oriented box.
  The actor defines its center and rotation. Pass half the desired full
  dimensions in meters on each local axis, from 0.001 to 10000 inclusive.
  Static bodies collide with dynamic bodies. Dynamic bodies also collide
  with one another. The default capacity is 8192 bodies.
- Call `step(1.0f / 60.0f)` once per fixed tick. Gravity is −9.81 m/s² along Y.
  After the step, dynamic actors have their simulated positions and rotations.
  The wrapper reports contact capacity errors to stderr once per scene.
- Use `velocity(actor)` and `setVelocity(actor, value)` for linear velocity in
  meters per second. Unregistered and static bodies report zero velocity.
  To reposition a body immediately, edit the actor's position or rotation
  and call `teleport(actor)`. This preserves velocity.
- Call `remove(actor)` before deleting an actor or replacing its body.
  On scene reload, call `clear()` before releasing all actors. This frees
  every body and keeps the existing world and worker threads available.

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

The closest hit borrows the actor pointer from the scene. Resolve it again
after a despawn or reload. A zero-length ray returns an empty optional.
