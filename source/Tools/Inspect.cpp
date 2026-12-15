#include "Inspect.h"
#include "Preview.h"
#include "../Engine.h"
#include "../Json.h"
#include "../Renderer/ModelData.h"
#include "../Scripting/Script.h"
#include <lua.hpp>
#include <algorithm>
#include <cmath>
#include <fstream>
#include <iostream>
#include <iterator>
#include <memory>
#include <stdexcept>
#include <unordered_map>
#include <utility>
#include <variant>
#include <vector>

namespace tato
{
namespace
{
using Json = nlohmann::json;
namespace fs = std::filesystem;

// Never execute user scripts while asking what a project contains. Even
// top-level Lua and require() can access the OS in a normal game session.
void checkScript(const fs::path& file)
{
    std::ifstream input(file, std::ios::binary);
    if (!input) throw std::runtime_error("Cannot read " + file.u8string());
    const std::string code(std::istreambuf_iterator<char>{input}, std::istreambuf_iterator<char>{});
    std::unique_ptr<lua_State, decltype(&lua_close)> state(luaL_newstate(), lua_close);
    if (!state) throw std::runtime_error("Cannot allocate Lua parser");
    if (luaL_loadbufferx(state.get(), code.data(), code.size(), "@script", "t") != LUA_OK)
        throw std::runtime_error(file.u8string() + ": " + lua_tostring(state.get(), -1));
}

Json checkScripts(const fs::path& root)
{
    const auto directory = root / "assets/scripts";
    if (!fs::exists(directory)) return {{"scripts", 0}};
    std::vector<fs::path> files;
    for (const auto& entry : fs::recursive_directory_iterator(directory))
        if (entry.path().extension() == ".lua" && entry.is_regular_file())
            files.push_back(entry.path().lexically_relative(root));

    // Report the same first problem on every filesystem. Validate modules
    // independently without running require(), imports or scene callbacks.
    std::sort(files.begin(), files.end());
    for (const auto& file : files)
        checkScript(graphics::resolveFile(root, file.generic_u8string()));
    return {{"scripts", files.size()}};
}

Json describe(const graphics::ModelData& model)
{
    Animator player;
    player.bind(model.rig);
    Json result{{"meshes", model.source->mNumMeshes}, {"instances", model.placements.size()},
                {"joints", Json::array()}, {"clips", Json::array()}};
    if (model.rig) result["joints"] = model.rig->joints();
    for (const auto& clip : player.clips())
    {
        player.play(clip);
        result["clips"].push_back({{"name", clip}, {"seconds", player.duration()}});
    }
    return result;
}

// Both commands use the renderer's CPU import path. Skip the full model
// inventory when only the final state of a simulation is requested.
std::unique_ptr<Scene> prepareScene(const fs::path& root, const std::string& path, Json* models)
{
    auto scene = Scene::load(graphics::resolveFile(root, path));
    if (!scene->script.empty())
    {
        const auto file = graphics::resolveFile(root, scene->script);
        if (models) checkScript(file); // The simulation loads the script itself.
    }

    // Keep rigs, not entire imported scenes, between entities. Runtime and
    // tooling use the same clip selection and attachment checks.
    std::unordered_map<std::string, std::shared_ptr<const Rig>> rigs;
    for (const auto& item : scene->entities())
    {
        if (!item->visual) continue;
        const auto& v = *item->visual;
        if (!v.texture.empty()) graphics::resolveFile(root, v.texture);
        if (v.shape != Shape::Mesh) continue;
        if (!rigs.count(v.mesh))
        {
            graphics::ModelData model(graphics::resolveFile(root, v.mesh));
            if (models) (*models)[v.mesh] = describe(model);
            rigs.emplace(v.mesh, model.rig);
        }
        graphics::configure(item->animator, rigs.at(v.mesh), v.animation);
    }
    scene->validateAttachments();
    return scene;
}

Json coordinates(Vector3 value)
{
    // nlohmann/json otherwise turns non-finite numbers into silent nulls.
    if (!std::isfinite(value.x) || !std::isfinite(value.y) || !std::isfinite(value.z))
        throw std::runtime_error("Non-finite entity coordinates");
    return Json::array({value.x, value.y, value.z});
}

Json inspectScene(const fs::path& root, const std::string& path)
{
    Json result{{"scene", path}, {"entities", Json::array()}, {"models", Json::object()}};
    auto scene = prepareScene(root, path, &result["models"]);
    result["script"] = scene->script;
    std::vector<std::string> names;
    for (const auto& cue : AudioSystem::loadCues(root)) names.push_back(cue.first);
    std::sort(names.begin(), names.end());
    result["cues"] = names;
    for (const auto& item : scene->entities())
    {
        Json record{{"name", item->actor.name}, {"visible", item->visible}};
        record["position"] = coordinates(item->actor.position);
        if (item->visual)
        {
            record["shape"] = shapeName(item->visual->shape);
            record["shading"] = shadingName(item->visual->shading);
            record["filter"] = item->visual->nearest ? "nearest" : "linear";
        }
        // Report resolved collider dimensions, including scale-derived boxes.
        // This lets an asset replacement be checked against the original body.
        if (item->body != Body::None)
        {
            record["body"] = item->body == Body::Static ? "static" : "dynamic";
            auto& data = record["collider"];
            const auto& collider = item->collider;
            data["sensor"] = collider.sensor;
            if (collider.shape == ColliderShape::Box)
            {
                data["shape"] = "box";
                data["halfExtents"] = coordinates(collider.halfExtents);
            }
            else
            {
                const bool capsule = collider.shape == ColliderShape::Capsule;
                data["shape"] = capsule ? "capsule" : "sphere";
                data["radius"] = collider.radius;
                if (capsule) data["halfHeight"] = collider.halfHeight;
            }
        }
        if (item->visual && item->visual->shape == Shape::Mesh)
        {
            record["mesh"] = item->visual->mesh;
            record["clip"] = item->animator.clip();
        }
        result["entities"].push_back(record);
    }
    return result;
}

Json simulate(const fs::path& root, const std::string& path, unsigned limit,
              const std::vector<tools::InputChange>& replay)
{
    auto scene = prepareScene(root, path, nullptr);
    tools::Preview preview(root, *scene, {1280, 720});
    const unsigned ticks = preview.advance(limit, replay);
    const auto& context = preview.context();

    // Report just the final state. Shorter runs can inspect intermediate ticks.
    Json entities = Json::object();
    for (const auto& item : scene->entities())
    {
        auto& record = entities[item->actor.name];
        record = {{"position", coordinates(item->actor.position)}, {"visible", item->visible}};
        if (item->body == Body::Dynamic) record["velocity"] = coordinates(context.physics.velocity(item->actor));
        if (!item->animator.clip().empty())
        {
            record["clip"] = item->animator.clip();
            record["time"] = item->animator.time();
        }
    }
    Json result{{"scene", path}, {"ticks", ticks}, {"quit", context.quit},
                {"nextScene", context.nextScene}, {"entities", std::move(entities)}, {"state", Json::object()}};
    for (const auto& field : preview.snapshot())
        std::visit([&](const auto& item) { result["state"][field.first] = item; }, field.second);
    return result;
}
}

int inspect(int argc, char** argv)
{
    Json report;
    try
    {
        const auto root = fs::canonical(fs::current_path());
        const std::string option = argv[1];
        if (option == "--api" && argc == 2)
            report = {{"functions", Script::bindings()}};
        else if (option == "--check-lua" && argc == 2)
            report = checkScripts(root);
        else if (option == "--inspect-model" && argc == 3)
            report = describe(graphics::ModelData(graphics::resolveFile(root, argv[2])));
        else if (option == "--inspect" && argc <= 3)
            report = inspectScene(root, argc == 3 ? argv[2] : "assets/scene.json");
        else if (option == "--simulate" && argc <= 5)
        {
            const unsigned ticks = argc >= 3 ? tools::tickCount(argv[2]) : 120;
            const auto replay = tools::readReplay(root, argc == 5 ? argv[4] : "");
            report = simulate(root, argc >= 4 ? argv[3] : "assets/scene.json", ticks, replay);
        }
        else
            throw std::runtime_error("Expected --api, --check-lua, --inspect [scene.json], --inspect-model file.glb, "
                                     "--simulate [ticks] [scene.json] [input.json] or --capture [scene.json] [ticks] [input.json] [--colliders]");
        report["ok"] = true;
    }
    catch (const std::exception& e)
    {
        report = {{"ok", false}, {"error", e.what()}};
    }
    // Preserve machine-readable output even if a faulty asset returned
    // malformed UTF-8 in a diagnostic.
    std::cout << report.dump(report.contains("ticks") ? -1 : 2, ' ', false, Json::error_handler_t::replace) << '\n';
    return report.at("ok").get<bool>() ? 0 : 1;
}
}
