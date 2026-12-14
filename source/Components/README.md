# C++ components

Derive from `tato::Component` to reuse behavior across actors. The actor
supplies the first constructor argument and owns the resulting object.
For example, attach this component to a visual with no physics body.

```cpp
#include "source/Actors/Actor.h"

class Spin final : public tato::Component
{
public:
    Spin(tato::Actor& owner, float radiansPerSecond)
        : Component(owner), rate(radiansPerSecond) {}

    void update(float dt) override
    {
        // Normalize after multiplication to prevent accumulated drift.
        auto turn = glm::angleAxis(rate * dt, Vector3(0, 1, 0));
        actor.rotation = glm::normalize(turn * actor.rotation);
    }

private:
    float rate;
};

void attachSpin(tato::Actor& object)
{
    object.addComponent<Spin>(1.25f);
}
```

`Actor::update(dt)` visits enabled components in insertion order. The time
step uses seconds. Components added during an update start on the actor's
next tick. Keep the reference returned by `addComponent` to toggle
`enabled`, and discard it when the owning actor leaves the scene.

The [physics world](Physics/README.md) manages bodies centrally so Jolt can
resolve contacts for the whole scene in one simulation step.
The [particle pool](Particles/README.md) also belongs to the scene and
updates short-lived effects without allocating individual actors.
