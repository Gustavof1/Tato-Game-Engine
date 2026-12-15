#include "Preview.h"
#include "../Json.h"
#include "../Renderer/ModelData.h"
#include <charconv>
#include <cmath>
#include <fstream>
#include <stdexcept>

namespace tato::tools
{
using Json = nlohmann::json;
namespace fs = std::filesystem;

constexpr unsigned maxTicks = 36000; // Ten minutes at 60 Hz.

unsigned tickCount(std::string_view value)
{
    unsigned ticks = 0;
    const char* end = value.data() + value.size();
    const auto parsed = std::from_chars(value.data(), end, ticks);
    if (parsed.ec != std::errc{} || parsed.ptr != end || ticks > maxTicks)
        throw std::runtime_error("Expected an integer tick count from 0 to 36000");
    return ticks;
}

std::vector<InputChange> readReplay(const fs::path& root, const std::string& file)
{
    if (file.empty()) return {};
    std::ifstream input(graphics::resolveFile(root, file));
    const auto changes = Json::parse(input);
    if (!changes.is_array()) throw std::runtime_error("Expected an array of input changes");
    std::vector<InputChange> replay;
    Vector2 cursor(0);
    Input::Axes axes{};
    for (const auto& change : changes)
    {
        if (!change.is_object() || !change.contains("tick") || !change.contains("down")
            || change.size() != 2u + change.contains("mouse") + change.contains("axes")
            || !change.at("down").is_array())
            throw std::runtime_error("Each change requires tick, down and optionally mouse and axes");
        const auto& tick = change.at("tick");
        if (!tick.is_number_unsigned() || tick < 1 || tick > maxTicks
            || (!replay.empty() && tick <= replay.back().tick))
            throw std::runtime_error("Input ticks must increase strictly from 1 through 36000");
        if (change.contains("mouse"))
        {
            const auto& mouse = change.at("mouse");
            if (!mouse.is_array() || mouse.size() != 2 || !mouse[0].is_number() || !mouse[1].is_number())
                throw std::runtime_error("Expected mouse position [x, y]");
            cursor = Vector2(mouse[0].get<float>(), mouse[1].get<float>());
            if (!std::isfinite(cursor.x) || !std::isfinite(cursor.y))
                throw std::runtime_error("Mouse coordinates must be finite");
        }
        // Omitting axes leaves the stick in place during a button tap.
        // Supplying an object describes a new complete state, so {} centers it.
        if (change.contains("axes"))
        {
            const auto& values = change.at("axes");
            if (!values.is_object()) throw std::runtime_error("Expected axes to be an object");
            axes.fill(0);
            for (const auto& entry : values.items())
            {
                const auto index = SDL_GameControllerGetAxisFromString(entry.key().c_str());
                if (index == SDL_CONTROLLER_AXIS_INVALID || entry.key() != SDL_GameControllerGetStringForAxis(index))
                    throw std::runtime_error("Unknown controller axis '" + entry.key() + "'");
                const bool trigger = index == SDL_CONTROLLER_AXIS_TRIGGERLEFT || index == SDL_CONTROLLER_AXIS_TRIGGERRIGHT;
                const auto& value = entry.value();
                if (!value.is_number() || value < (trigger ? 0 : -1) || value > 1)
                    throw std::runtime_error("Invalid value for " + entry.key() + (trigger ? " (0 to 1)" : " (-1 to 1)"));
                axes[index] = value.get<float>();
            }
        }
        replay.push_back({tick.get<unsigned>(), change.at("down").get<std::vector<std::string>>(), cursor, axes});
    }
    return replay;
}

Preview::Preview(const fs::path& root, Scene& scene, Vector2 viewport)
    : input(viewport), host{root, scene, physics, audio, input, localization, {}, false, Storage::temporary()}
{
    std::string error;
    if (!physics.initialize(error) || !scene.attachBodies(physics, error))
        throw std::runtime_error(error);
    audio.setCues(AudioSystem::loadCues(root)); // Validate files without opening a device.
    const auto manifest = root / "assets/localization/localization.json";
    if (fs::exists(manifest)) localization.Initialize(manifest.u8string());
    script.load(root, scene.script, true);
    script.start(host);
    if (!script.error().empty()) throw std::runtime_error("start: " + script.error());
}

unsigned Preview::advance(unsigned limit, const std::vector<InputChange>& changes)
{
    // Stop at the first requested transition. Loading the next scene would
    // hide the state that caused a level change or restart.
    auto change = changes.begin();
    unsigned ticks = 0;
    while (ticks < limit && !host.quit && host.nextScene.empty())
    {
        ++ticks;
        if (change != changes.end() && change->tick == ticks)
        {
            input.replay(change->down, change->cursor, change->axes);
            ++change;
        }
        fixedUpdate(host, game, script);
        input.finishTick();
        if (!script.error().empty())
            throw std::runtime_error("tick " + std::to_string(ticks) + ": " + script.error());
    }
    return ticks;
}

void Preview::draw()
{
    script.draw();
    if (!script.error().empty()) throw std::runtime_error("draw: " + script.error());
}
}
