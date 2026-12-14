# Actors

An `Actor` holds a name, a transform and optional C++ components. The scene owns
the actor. Keep it at a stable address, for example in a `std::unique_ptr`,
because components and physics refer to that address.

For a world actor, position uses meters with Y up. The quaternion constructor
takes `w, x, y, z`. Supply unit quaternions or construct them with
`glm::angleAxis(radians, normalizedAxis)`. The world transform applies local
scale, then rotation, then translation. Changing scale affects rendering.
To resize a box collider, remove its body and add it with new half extents.

Use [components](../Components/README.md) to attach behavior. For dynamic
bodies, use [PhysicsWorld](../Components/Physics/README.md) to move the actor.
Before removing an actor, unregister its body and release any cached pointers.

The design adapts Sanjay Madhav's *Game Programming in C++*. See the
[BSD license](../../notices/game-programming-in-cpp.txt).
