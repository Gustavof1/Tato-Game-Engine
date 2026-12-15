#pragma once

#include "../Engine.h"
#include "../Scripting/Script.h"
#include <string>
#include <string_view>
#include <vector>

namespace tato::tools
{
struct InputChange
{
    unsigned tick;
    std::vector<std::string> down;
    Vector2 cursor;
    Input::Axes axes;
};

unsigned tickCount(std::string_view value);
std::vector<InputChange> readReplay(const std::filesystem::path& root, const std::string& file);

// Both --simulate and --capture use one isolated Lua session with the same
// physics, controller edges, locale and temporary slots. The scene belongs
// to the caller and outlives this session, including Jolt and Lua teardown.
class Preview
{
public:
    Preview(const std::filesystem::path& root, Scene& scene, Vector2 viewport);
    unsigned advance(unsigned limit, const std::vector<InputChange>& changes);
    void draw();
    auto snapshot() { return script.snapshot(); }
    const Context& context() const { return host; }

private:
    PhysicsWorld physics;
    AudioSystem audio;
    Localization localization;
    Input input;
    Game game;
    Context host;
    Script script;
};
}
