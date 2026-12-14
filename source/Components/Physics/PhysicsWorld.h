#pragma once

#include "../../Math.h"
#include <memory>
#include <optional>
#include <string>

namespace tato
{
class Actor;

enum class ColliderShape { Box, Sphere, Capsule };

// Lengths are in meters and already include any intended visual scale.
// Keep this data separate from the live Jolt body so spawns can copy it.
struct Collider
{
    ColliderShape shape = ColliderShape::Box;
    Vector3 halfExtents{0.5f};
    float radius = 0.5f;
    float halfHeight = 0.5f; // Capsule cylinder only, along local Y.
    float mass = 0.0f;       // Zero lets Jolt compute mass from density.
    float friction = 0.2f;
    float restitution = 0.0f;
    float gravityFactor = 1.0f;
    bool sensor = false;
    bool lockRotation = false;
    bool continuous = false;

    bool valid() const;
};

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
    bool addBody(Actor& actor, bool dynamic, const Collider& collider, std::string& error);
    bool addBox(Actor& actor, bool dynamic, const Vector3& halfExtents, std::string& error);
    void remove(Actor& actor);
    void clear();

    void step(float dt);
    void teleport(Actor& actor);
    void setVelocity(Actor& actor, const Vector3& velocity);
    Vector3 velocity(const Actor& actor) const;
    void impulse(Actor& actor, const Vector3& impulse);
    void setGravity(const Vector3& acceleration);
    Vector3 gravity() const;

    // Test the geometry now, including sensors and sleeping bodies.
    bool touching(const Actor& a, const Actor& b) const;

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
