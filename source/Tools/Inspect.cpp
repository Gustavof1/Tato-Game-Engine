#include "Inspect.h"
#include "../Audio/AudioSystem.h"
#include "../Json.h"
#include "../Renderer/ModelData.h"
#include "../Scene/Scene.h"
#include "../Scripting/Script.h"
#include <lua.hpp>
#include <algorithm>
#include <fstream>
#include <iostream>
#include <iterator>
#include <memory>
#include <stdexcept>
#include <unordered_map>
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
    if (luaL_loadbufferx(state.get(), code.data(), code.size(), file.u8string().c_str(), "t") != LUA_OK)
        throw std::runtime_error(lua_tostring(state.get(), -1));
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

Json inspectScene(const fs::path& root, const std::string& path)
{
    auto scene = Scene::load(graphics::resolveFile(root, path));
    Json result{{"scene", path}, {"script", scene->script}, {"entities", Json::array()},
                {"models", Json::object()}, {"cues", Json::array()}};
    if (!scene->script.empty()) checkScript(graphics::resolveFile(root, scene->script));
    std::vector<std::string> names;
    for (const auto& cue : AudioSystem::loadCues(root)) names.push_back(cue.first);
    std::sort(names.begin(), names.end());
    result["cues"] = names;

    // Keep rigs, not entire imported scenes, between entities. Runtime and
    // tooling use the same clip selection and attachment checks.
    std::unordered_map<std::string, std::shared_ptr<const Rig>> rigs;
    for (const auto& item : scene->entities())
    {
        Json record{{"name", item->actor.name}, {"visible", item->visible}};
        if (item->visual)
        {
            const auto& v = *item->visual;
            if (!v.texture.empty()) graphics::resolveFile(root, v.texture);
            if (v.shape == Shape::Mesh)
            {
                if (!rigs.count(v.mesh))
                {
                    graphics::ModelData model(graphics::resolveFile(root, v.mesh));
                    result["models"][v.mesh] = describe(model);
                    rigs.emplace(v.mesh, model.rig);
                }
                graphics::configure(item->animator, rigs.at(v.mesh), v.animation);
                record["mesh"] = v.mesh;
                record["clip"] = item->animator.clip();
            }
        }
        result["entities"].push_back(record);
    }
    scene->validateAttachments();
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
        else if (option == "--inspect-model" && argc == 3)
            report = describe(graphics::ModelData(graphics::resolveFile(root, argv[2])));
        else if (option == "--inspect" && argc <= 3)
            report = inspectScene(root, argc == 3 ? argv[2] : "assets/scene.json");
        else
            throw std::runtime_error("Expected --api, --inspect [scene.json] or --inspect-model file.glb");
        report["ok"] = true;
    }
    catch (const std::exception& e)
    {
        report = {{"ok", false}, {"error", e.what()}};
    }
    // Preserve machine-readable output even if a faulty asset returned
    // malformed UTF-8 in a diagnostic.
    std::cout << report.dump(2, ' ', false, Json::error_handler_t::replace) << '\n';
    return report.at("ok").get<bool>() ? 0 : 1;
}
}
