#pragma once

#include "../Actors/Actor.h"
#include "../Renderer/Renderer.h"
#include "../Components/Physics/PhysicsWorld.h"
#include <filesystem>
#include <memory>
#include <optional>
#include <string>
#include <unordered_map>
#include <vector>

namespace tato
{
enum class Body { None, Static, Dynamic };

struct Entity
{
    Actor actor;
    std::optional<Visual> visual;
    bool visible = true;
    Body body = Body::None;
    Vector3 halfExtents{0.5f};
};

// Entities keep stable addresses even when a script adds siblings. A separate
// index avoids scanning the entire draw list on each named Lua lookup.
class Scene
{
public:
    std::string title = "Tato Game Engine";
    std::string script;
    Camera camera;
    Vector3 clearColor{0.04f, 0.06f, 0.1f};

    static std::unique_ptr<Scene> load(const std::filesystem::path& file);
    Entity* find(const std::string& name) const;
    const auto& entities() const { return ordered; }

    bool attachBodies(PhysicsWorld& physics, std::string& error);
    bool spawn(const Entity& prototype, const std::string& name, const Vector3& position,
               PhysicsWorld& physics, std::string& error);
    void remove(Entity& entity, PhysicsWorld& physics);
    void draw(Renderer& renderer, int width, int height) const;

private:
    Entity& add(const std::string& name);
    std::vector<std::unique_ptr<Entity>> ordered;
    std::unordered_map<std::string, Entity*> index;
};

bool validCamera(const Camera& camera);
bool relativePath(const std::filesystem::path& path);
}
