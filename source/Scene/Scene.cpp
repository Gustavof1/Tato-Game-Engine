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

float scalar(const Json& data, const char* key, float fallback)
{
    if (!data.contains(key)) return fallback;
    const auto& value = data.at(key);
    require(value.is_number() && std::isfinite(value.get<float>()), std::string("Invalid number for ") + key);
    return value.get<float>();
}

Environment readEnvironment(const Json& data)
{
    fields(data, {"sunDirection", "sunColor", "ambient", "sunIntensity", "shadowDistance", "lights",
                  "fogDensity", "fogColor", "sky", "horizon", "zenith", "exposure",
                  "gamma", "vignette", "toneMapping", "fxaa"});
    auto color = [](const Json& object, const char* key, Vector3 fallback) {
        const auto rgb = vectorField(object, key, fallback);
        require(glm::all(glm::greaterThanEqual(rgb, Vector3(0))), std::string("Negative color in ") + key);
        return rgb;
    };
    Environment env;
    env.sunDirection = vectorField(data, "sunDirection", env.sunDirection);
    const float length = glm::length(env.sunDirection);
    require(std::isfinite(length) && length > 0, "sunDirection must be nonzero");
    env.sunColor = color(data, "sunColor", env.sunColor);
    env.ambient = color(data, "ambient", env.ambient);
    env.fogColor = color(data, "fogColor", env.fogColor);
    env.horizon = color(data, "horizon", env.horizon);
    env.zenith = color(data, "zenith", env.zenith);
    env.sunIntensity = scalar(data, "sunIntensity", env.sunIntensity);
    env.shadowDistance = scalar(data, "shadowDistance", env.shadowDistance);
    require(env.shadowDistance >= 0 && env.shadowDistance <= 10000, "shadowDistance must be in [0, 10000]");
    env.fogDensity = scalar(data, "fogDensity", env.fogDensity);
    env.exposure = scalar(data, "exposure", env.exposure);
    env.gamma = scalar(data, "gamma", env.gamma);
    env.vignette = scalar(data, "vignette", env.vignette);
    env.sky = data.value("sky", false);
    env.fxaa = data.value("fxaa", false);
    env.toneMapping = data.value("toneMapping", false);
    require(env.gamma > 0 && env.exposure >= 0 && env.sunIntensity >= 0 && env.fogDensity >= 0
            && env.vignette >= 0 && env.vignette <= 1, "Out-of-range environment parameter");
    if (data.contains("lights"))
    {
        const auto& list = data.at("lights");
        require(list.is_array() && list.size() <= Environment::MaxLights, "Expected up to eight point lights");
        for (const auto& item : list)
        {
            fields(item, {"position", "color", "intensity", "radius"});
            PointLight light;
            light.position = vectorField(item, "position", light.position);
            light.color = color(item, "color", light.color);
            light.intensity = scalar(item, "intensity", light.intensity);
            light.radius = scalar(item, "radius", light.radius);
            require(light.intensity >= 0 && light.radius > 0, "Invalid point light");
            env.lights.push_back(light);
        }
    }
    return env;
}

Collider readCollider(const Json& entity, const Vector3& scale)
{
    Collider c;
    c.halfExtents = vectorField(entity, "halfExtents", scale * 0.5f);
    if (entity.contains("collider"))
    {
        const auto& data = entity.at("collider");
        fields(data, {"shape", "radius", "halfHeight", "mass", "friction", "restitution",
                      "gravityFactor", "sensor", "lockRotation", "continuous"});
        const auto shape = data.value("shape", "box");
        if (shape == "sphere") c.shape = ColliderShape::Sphere;
        else if (shape == "capsule") c.shape = ColliderShape::Capsule;
        else require(shape == "box", "Unknown collider shape");
        require(shape == "box" || !entity.contains("halfExtents"), "Only boxes take halfExtents");
        require(shape != "box" || !data.contains("radius"), "Boxes cannot have a radius");
        require(shape == "capsule" || !data.contains("halfHeight"), "Only capsules take halfHeight");
        c.radius = scalar(data, "radius", c.radius);
        c.halfHeight = scalar(data, "halfHeight", c.halfHeight);
        c.mass = scalar(data, "mass", c.mass);
        c.friction = scalar(data, "friction", c.friction);
        c.restitution = scalar(data, "restitution", c.restitution);
        c.gravityFactor = scalar(data, "gravityFactor", c.gravityFactor);
        c.sensor = data.value("sensor", false);
        c.lockRotation = data.value("lockRotation", false);
        c.continuous = data.value("continuous", false);
    }
    require(c.valid(), "Invalid collider dimensions or material");
    return c;
}

// Share the spelling of every visual between the loader and --inspect.
struct ShapeEntry { const char* name; Shape shape; };
constexpr ShapeEntry shapes[] = {
    {"cube", Shape::Cube}, {"plane", Shape::Plane}, {"quad", Shape::Quad}, {"mesh", Shape::Mesh},
    {"sprite", Shape::Sprite}, {"sphere", Shape::Sphere}, {"ramp", Shape::Ramp},
    {"cylinder", Shape::Cylinder}, {"cone", Shape::Cone}, {"polygon", Shape::Polygon}
};

Shape readShape(const std::string& name)
{
    for (const auto& entry : shapes)
        if (name == entry.name) return entry.shape;
    throw std::runtime_error("Unknown shape '" + name + "'");
}

struct ShadingEntry { const char* name; Shading shading; };
constexpr ShadingEntry styles[] = {
    {"smooth", Shading::Smooth}, {"flat", Shading::Flat},
    {"cel", Shading::Cel}, {"unlit", Shading::Unlit}
};

Shading readShading(const std::string& name)
{
    for (const auto& entry : styles)
        if (name == entry.name) return entry.shading;
    throw std::runtime_error("Unknown shading '" + name + "'");
}

Visual readVisual(const Json& data)
{
    fields(data, {"shape", "color", "mesh", "texture", "animation", "sheet", "sides", "shading", "filter"});
    Visual v;
    v.shape = readShape(data.at("shape").get<std::string>());
    v.shading = readShading(data.value("shading", "smooth"));
    const auto filter = data.value("filter", "linear");
    require(filter == "linear" || filter == "nearest", "Expected filter 'linear' or 'nearest'");
    v.nearest = filter == "nearest";
    if (data.contains("sides"))
    {
        require(v.usesSides(), "Only cylinder, cone and polygon visuals accept sides");
        const auto& sides = data.at("sides");
        require(sides.is_number_integer() && sides >= Visual::MinSides && sides <= Visual::MaxSides,
                "Expected an integer side count from 3 to 64");
        v.sides = sides.get<int>();
    }
    v.color = vectorField(data, "color", v.color);
    v.mesh = data.value("mesh", "");
    v.texture = data.value("texture", "");
    require(v.shape == Shape::Mesh ? relativePath(std::filesystem::u8path(v.mesh)) : v.mesh.empty(),
            "Only a mesh shape takes a relative mesh path");
    require(v.texture.empty() || relativePath(std::filesystem::u8path(v.texture)), "Expected a relative texture path");
    if (data.contains("animation"))
    {
        require(v.shape == Shape::Mesh, "Only meshes support skeletal animation");
        const auto& anim = data.at("animation");
        fields(anim, {"clip", "speed", "loop", "paused"});
        Playback p;
        p.clip = anim.value("clip", "");
        p.speed = scalar(anim, "speed", p.speed);
        p.loop = anim.value("loop", true);
        p.paused = anim.value("paused", false);
        require(p.speed >= 0, "Animation speed cannot be negative");
        v.animation = p;
    }
    if (data.contains("sheet"))
    {
        const auto& sheet = data.at("sheet");
        fields(sheet, {"columns", "rows", "fps", "loop"});
        require(!v.texture.empty(), "A sheet requires a texture");
        for (auto key : {"columns", "rows"})
            require(sheet.at(key).is_number_integer() && sheet.at(key) >= 1 && sheet.at(key) <= 4096,
                    "Expected an integer sheet dimension from 1 to 4096");
        v.columns = sheet.at("columns").get<int>();
        v.rows = sheet.at("rows").get<int>();
        v.fps = scalar(sheet, "fps", 0);
        v.repeat = sheet.value("loop", true);
        require(v.fps >= 0, "Negative sheet fps");
    }
    return v;
}

bool attach(Entity& entity, PhysicsWorld& physics, std::string& error)
{
    return entity.body == Body::None ||
           physics.addBody(entity.actor, entity.body == Body::Dynamic, entity.collider, error);
}
}

const char* shapeName(Shape shape)
{
    for (const auto& entry : shapes)
        if (entry.shape == shape) return entry.name;
    throw std::runtime_error("Unknown visual shape");
}

const char* shadingName(Shading shading)
{
    for (const auto& entry : styles)
        if (entry.shading == shading) return entry.name;
    throw std::runtime_error("Unknown shading");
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
    require(stream.good(), "Cannot open " + file.u8string());
    const auto doc = Json::parse(stream);
    fields(doc, {"$schema", "title", "script", "clearColor", "camera", "entities", "gravity", "environment"});
    auto scene = std::make_unique<Scene>();
    scene->title = doc.value("title", scene->title);
    scene->script = doc.value("script", "");
    require(scene->script.empty() || relativePath(std::filesystem::u8path(scene->script)),
            "Expected a relative script path");
    scene->clearColor = vectorField(doc, "clearColor", scene->clearColor);
    scene->gravity = vectorField(doc, "gravity", scene->gravity);
    require(std::isfinite(glm::length2(scene->gravity)), "Invalid gravity");
    if (doc.contains("environment")) scene->environment = readEnvironment(doc.at("environment"));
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
            fields(data, {"name", "position", "rotation", "scale", "visual", "visible", "body",
                          "halfExtents", "collider", "attachment"});
            auto& a = entity.actor;
            a.position = vectorField(data, "position", a.position);
            const auto angles = vectorField(data, "rotation", Vector3(0));
            a.rotation = glm::normalize(Quaternion(glm::radians(angles)));
            a.scale = vectorField(data, "scale", a.scale);
            require(glm::all(glm::greaterThan(a.scale, Vector3(0))), "Scale must be positive");
            entity.visible = data.value("visible", true);
            if (data.contains("visual")) entity.visual = readVisual(data.at("visual"));
            const auto type = data.value("body", "none");
            if (data.contains("attachment"))
            {
                const auto& link = data.at("attachment");
                fields(link, {"parent", "joint"});
                require(type == "none" && entity.visual && entity.visual->shape != Shape::Sprite,
                        "An attachment needs a world visual and no body");
                entity.attachment = Attachment{link.at("parent").get<std::string>(),
                                               link.at("joint").get<std::string>()};
            }
            if (type == "none")
            {
                require(!data.contains("halfExtents") && !data.contains("collider"), "Collider requires a body");
                continue;
            }
            require(type == "static" || type == "dynamic", "Unknown body type");
            require(++bodies <= 8192, "Too many physics bodies");
            entity.body = type == "static" ? Body::Static : Body::Dynamic;
            require(std::isfinite(glm::length2(a.position)), "Invalid body position");
            entity.collider = readCollider(data, a.scale);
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

std::optional<Matrix4> Scene::world(const Entity& item) const
{
    if (!item.attachment) return item.actor.worldTransform();
    // Resolve by name to avoid dangling pointers when a parent is removed.
    // A single attachment level also prevents cycles in generated data.
    const auto* parent = find(item.attachment->parent);
    if (!parent || parent->attachment) return std::nullopt;
    const int joint = parent->animator.joint(item.attachment->joint);
    if (joint < 0) return std::nullopt;
    return parent->actor.worldTransform() * parent->animator.pose().at(joint) * item.actor.worldTransform();
}

void Scene::validateAttachments() const
{
    for (const auto& item : ordered)
        if (item->attachment && !world(*item))
            throw std::runtime_error(item->actor.name + ": invalid attachment to " +
                item->attachment->parent + "/" + item->attachment->joint);
}

bool Scene::attachBodies(PhysicsWorld& physics, std::string& error)
{
    physics.setGravity(gravity);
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
    entity.collider = source.collider;
    entity.animator = source.animator;
    entity.attachment = source.attachment;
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
    // Use identical poses, visibility and attachments in both world passes.
    auto submit = [&](bool overlay)
    {
        for (const auto& item : ordered)
            if (item->visible && item->visual && (item->visual->shape == Shape::Sprite) == overlay)
                if (const auto transform = world(*item))
                    renderer.draw(*item->visual, *transform, &item->animator);
    };
    if (renderer.beginShadow(camera, environment)) submit(false);
    renderer.begin(width, height, camera, clearColor, environment);
    for (bool overlay : {false, true})
    {
        submit(overlay);
        particles.draw(renderer, overlay);
    }
    renderer.end();
}
}
