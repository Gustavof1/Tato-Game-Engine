// Actor and component design adapted from Game Programming in C++.
// Copyright (c) 2017 Sanjay Madhav. All rights reserved. BSD 3-Clause.
// See notices/game-programming-in-cpp.txt for the original license.
#pragma once

#include "../Math.h"
#include "../Components/Component.h"
#include <memory>
#include <string>
#include <utility>
#include <vector>

namespace tato
{
class Actor final
{
public:
    Actor() = default;

    // Components and the physics world keep the address of their owner.
    // Move unique_ptr<Actor> when reorganizing a scene, keeping that address fixed.
    Actor(const Actor&) = delete;
    Actor& operator=(const Actor&) = delete;
    Actor(Actor&&) = delete;
    Actor& operator=(Actor&&) = delete;

    std::string name;
    Vector3 position{0.0f};
    Vector3 scale{1.0f};
    Quaternion rotation{1.0f, 0.0f, 0.0f, 0.0f};

    Matrix4 worldTransform() const;
    void update(float dt);

    template<class T, class... Args>
    T& addComponent(Args&&... args)
    {
        // Register only fully constructed instances. A failed constructor
        // cannot leave a partially initialized component in the update loop.
        auto component = std::make_unique<T>(*this, std::forward<Args>(args)...);
        T& result = *component;
        components.push_back(std::move(component));
        return result;
    }

private:
    std::vector<std::unique_ptr<Component>> components;
};
}
