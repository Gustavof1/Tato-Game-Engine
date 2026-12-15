#pragma once

#include "../Actors/Actor.h"
#include "../Animation/Animation.h"
#include "../Renderer/Renderer.h"
#include "../Components/Physics/PhysicsWorld.h"
#include "../Components/Particles/Particles.h"
#include <filesystem>
#include <memory>
#include <optional>
#include <string>
#include <unordered_map>
#include <vector>

namespace tato
{
enum class Body { None, Static, Dynamic };

struct Attachment
{
    std::string parent;
    std::string joint;
};

struct Entity
{
    Actor actor;
    std::optional<Visual> visual;
    bool visible = true;
    Body body = Body::None;
    Collider collider;
    Animator animator;
    std::optional<Attachment> attachment;
};

// Entities keep stable addresses even when a script adds siblings. A separate
// index avoids scanning the entire draw list on each named Lua lookup.
class Scene
{
public:
    std::string title = "Tato Game Engine";
    std::string script;
    Camera camera;
    Environment environment;
    Particles particles;
    Vector3 gravity{0, -9.81f, 0};
    Vector3 clearColor{0.04f, 0.06f, 0.1f};

    static std::unique_ptr<Scene> load(const std::filesystem::path& file);
    Entity* find(const std::string& name) const;
    const auto& entities() const { return ordered; }
    // Run after every visual has been prepared, so a child may be listed first.
    void validateAttachments() const;
    std::optional<Matrix4> world(const Entity& entity) const;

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
const char* shapeName(Shape shape);
const char* shadingName(Shading shading);
}
