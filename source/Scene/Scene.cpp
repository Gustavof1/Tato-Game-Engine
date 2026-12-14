#include "Scene.h"
#include "../Json.h"
#include <algorithm>
#include <cmath>
#include <fstream>
#include <initializer_list>
#include <stdexcept>
#include <string_view>

namespace tato
{
namespace
{
using Json = nlohmann::json;

void require(bool condition, const std::string& reason)
{
    if (!condition) throw std::runtime_error(reason);
}

// Unknown keys are almost always typos in a generated scene. Report them at
// load time instead of silently drawing a default object in the wrong place.
void fields(const Json& object, std::initializer_list<std::string_view> allowed)
{
    require(object.is_object(), "Expected an object");
    for (const auto& item : object.items())
        require(std::find(allowed.begin(), allowed.end(), std::string_view(item.key())) != allowed.end(),
                "Unknown field '" + item.key() + "'");
}

template<class V>
V vectorField(const Json& object, const char* key, V fallback)
{
    if (!object.contains(key)) return fallback;
    const auto& data = object.at(key);
    require(data.is_array() && data.size() == static_cast<size_t>(fallback.length()),
            std::string("Wrong number of values in ") + key);
    for (int i = 0; i < fallback.length(); ++i)
    {
        require(data.at(i).is_number(), std::string("Expected numbers in ") + key);
        fallback[i] = data.at(i).get<float>();
        require(std::isfinite(fallback[i]), std::string("Non-finite value in ") + key);
    }
    return fallback;
}

Visual readVisual(const Json& data)
{
    fields(data, {"shape", "color", "mesh", "texture"});
    Visual v;
    const auto shape = data.at("shape").get<std::string>();
    if (shape == "cube") v.shape = Shape::Cube;
    else if (shape == "plane") v.shape = Shape::Plane;
    else if (shape == "mesh") v.shape = Shape::Mesh;
    else if (shape == "sprite") v.shape = Shape::Sprite;
    else throw std::runtime_error("Unknown shape '" + shape + "'");
    v.color = vectorField(data, "color", v.color);
    v.mesh = data.value("mesh", "");
    v.texture = data.value("texture", "");
    require(v.shape == Shape::Mesh ? relativePath(std::filesystem::u8path(v.mesh)) : v.mesh.empty(),
            "Only a mesh shape takes a relative mesh path");
    require(v.texture.empty() || relativePath(std::filesystem::u8path(v.texture)), "Expected a relative texture path");
    return v;
}

bool attach(Entity& entity, PhysicsWorld& physics, std::string& error)
{
    return entity.body == Body::None ||
           physics.addBox(entity.actor, entity.body == Body::Dynamic, entity.halfExtents, error);
}
}

bool relativePath(const std::filesystem::path& path)
{
    const auto text = path.generic_u8string();
    return !path.empty() && !path.has_root_path() && path.has_filename()
        && text.find_first_of("\r\n\0", 0, 3) == std::string::npos
        && text.find('\\') == std::string::npos
        && !(text.size() >= 2 && text[1] == ':')
        && std::find(path.begin(), path.end(), "..") == path.end();
}

bool validCamera(const Camera& c)
{
    const Vector3 side = glm::cross(c.target - c.eye, c.up);
    return std::isfinite(glm::length2(side)) && glm::length2(side) > 1e-10f
        && c.fov > 0 && c.fov < 180 && c.nearPlane > 0 && c.farPlane > c.nearPlane
        && std::isfinite(c.farPlane) && std::isfinite(c.orthoHeight) && c.orthoHeight >= 0;
}

std::unique_ptr<Scene> Scene::load(const std::filesystem::path& file)
{
    std::ifstream stream(file);
    require(stream.good(), "Cannot open " + file.string());
    const auto doc = Json::parse(stream);
    fields(doc, {"$schema", "title", "script", "clearColor", "camera", "entities"});
    auto scene = std::make_unique<Scene>();
    scene->title = doc.value("title", scene->title);
    scene->script = doc.value("script", "");
    require(scene->script.empty() || relativePath(std::filesystem::u8path(scene->script)),
            "Expected a relative script path");
    scene->clearColor = vectorField(doc, "clearColor", scene->clearColor);
    if (doc.contains("camera"))
    {
        const auto& data = doc.at("camera");
        fields(data, {"eye", "target", "up", "fov", "nearPlane", "farPlane", "orthoHeight"});
        auto& c = scene->camera;
        c.eye = vectorField(data, "eye", c.eye);
        c.target = vectorField(data, "target", c.target);
        c.up = vectorField(data, "up", c.up);
        for (const char* key : {"fov", "nearPlane", "farPlane", "orthoHeight"})
            require(!data.contains(key) || data.at(key).is_number(), std::string("Expected a number for ") + key);
        c.fov = data.value("fov", c.fov);
        c.nearPlane = data.value("nearPlane", c.nearPlane);
        c.farPlane = data.value("farPlane", c.farPlane);
        c.orthoHeight = data.value("orthoHeight", c.orthoHeight);
        require(validCamera(c), "Invalid camera projection, target or up direction");
    }

    const auto& list = doc.at("entities");
    require(list.is_array(), "entities must be an array");
    size_t bodies = 0;
    for (const auto& data : list)
    {
        const auto name = data.at("name").get<std::string>();
        auto& entity = scene->add(name);
        try
        {
            fields(data, {"name", "position", "rotation", "scale", "visual", "visible", "body", "halfExtents"});
            auto& a = entity.actor;
            a.position = vectorField(data, "position", a.position);
            const auto angles = vectorField(data, "rotation", Vector3(0));
            a.rotation = glm::normalize(Quaternion(glm::radians(angles)));
            a.scale = vectorField(data, "scale", a.scale);
            require(glm::all(glm::greaterThan(a.scale, Vector3(0))), "Scale must be positive");
            entity.visible = data.value("visible", true);
            if (data.contains("visual")) entity.visual = readVisual(data.at("visual"));
            const auto type = data.value("body", "none");
            if (type == "none")
            {
                require(!data.contains("halfExtents"), "halfExtents requires a body");
                continue;
            }
            require(type == "static" || type == "dynamic", "Unknown body type");
            require(++bodies <= 8192, "Too many physics bodies");
            entity.body = type == "static" ? Body::Static : Body::Dynamic;
            entity.halfExtents = vectorField(data, "halfExtents", a.scale * 0.5f);
            require(std::isfinite(glm::length2(a.position))
                && glm::all(glm::greaterThanEqual(entity.halfExtents, Vector3(0.001f)))
                && glm::all(glm::lessThanEqual(entity.halfExtents, Vector3(10000.0f))),
                "Invalid box pose or size");
        }
        catch (const std::exception& e)
        {
            throw std::runtime_error(name + ": " + e.what());
        }
    }
    return scene;
}

Entity& Scene::add(const std::string& name)
{
    require(!name.empty() && name.find('\0') == std::string::npos && !find(name),
            "Invalid or duplicate entity name '" + name + "'");
    auto& entity = *ordered.emplace_back(std::make_unique<Entity>());
    entity.actor.name = name;
    index.emplace(name, &entity);
    return entity;
}

Entity* Scene::find(const std::string& name) const
{
    const auto it = index.find(name);
    return it == index.end() ? nullptr : it->second;
}

bool Scene::attachBodies(PhysicsWorld& physics, std::string& error)
{
    for (auto& item : ordered)
        if (!attach(*item, physics, error)) return false;
    return true;
}

bool Scene::spawn(const Entity& source, const std::string& name, const Vector3& position,
                  PhysicsWorld& physics, std::string& error)
{
    // Duplicate data, never live component addresses, scripts or Jolt handles.
    if (name.empty() || find(name))
    {
        error = "Expected a unique, non-empty entity name";
        return false;
    }
    auto& entity = add(name);
    entity.actor.position = position;
    entity.actor.rotation = source.actor.rotation;
    entity.actor.scale = source.actor.scale;
    entity.visual = source.visual;
    entity.body = source.body;
    entity.halfExtents = source.halfExtents;
    if (attach(entity, physics, error)) return true;
    remove(entity, physics);
    return false;
}

void Scene::remove(Entity& entity, PhysicsWorld& physics)
{
    physics.remove(entity.actor);
    index.erase(entity.actor.name);
    const auto it = std::find_if(ordered.begin(), ordered.end(),
        [&](const auto& item) { return item.get() == &entity; });
    if (it != ordered.end()) ordered.erase(it);
}

void Scene::draw(Renderer& renderer, int width, int height) const
{
    renderer.begin(width, height, camera, clearColor);
    // Preserve authoring order within each pass, especially for overlapping UI.
    for (bool overlay : {false, true})
        for (const auto& item : ordered)
            if (item->visible && item->visual && (item->visual->shape == Shape::Sprite) == overlay)
                renderer.draw(*item->visual, item->actor.worldTransform());
    renderer.end();
}
}
