#pragma once

#include "../../Math.h"
#include <memory>
#include <optional>
#include <string>

namespace tato
{
class Actor;

struct RayHit
{
    Actor* actor;
    Vector3 position;
    float fraction;
};

// Owns Jolt bodies. Actors belong to the scene and must stay at the same
// address until remove() or clear(). Call these methods on the game thread.
class PhysicsWorld final
{
public:
    PhysicsWorld();
    ~PhysicsWorld();
    PhysicsWorld(const PhysicsWorld&) = delete;
    PhysicsWorld& operator=(const PhysicsWorld&) = delete;

    bool initialize(std::string& error);
    bool addBox(Actor& actor, bool dynamic, const Vector3& halfExtents, std::string& error);
    void remove(Actor& actor);
    void clear();

    void step(float dt);
    void teleport(Actor& actor);
    void setVelocity(Actor& actor, const Vector3& velocity);
    Vector3 velocity(const Actor& actor) const;

    // displacement includes the ray's length in meters. Pass an actor to
    // ignore its own collider when casting from its center.
    std::optional<RayHit> raycast(const Vector3& origin, const Vector3& displacement,
                                  const Actor* ignore = nullptr) const;

private:
    // Keep Jolt's platform-specific headers out of all game translation units.
    struct Impl;
    std::unique_ptr<Impl> impl;
};
}
