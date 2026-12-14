// Adapted from Game Programming in C++ by Sanjay Madhav (2017).
// BSD 3-Clause. See notices/game-programming-in-cpp.txt.
#pragma once

namespace tato
{
class Actor;

// Actor owns each component, so the owner reference is valid throughout update.
class Component
{
public:
    explicit Component(Actor& owner) : actor(owner) {}
    virtual ~Component() = default;
    virtual void update(float dt) = 0;

    bool enabled = true;

protected:
    Actor& actor;
};
}
