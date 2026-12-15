#pragma once

#include "Audio/AudioSystem.h"
#include "Localization.h"
#include "Platform/Input.h"
#include "Scene/Scene.h"
#include "Storage/Storage.h"

namespace tato
{
// Valid for the current scene only. Resolve names again in start() after
// reload. Requests for another scene are handled between frames.
struct Context
{
    const std::filesystem::path& root;
    Scene& scene;
    PhysicsWorld& physics;
    AudioSystem& audio;
    const Input& input;
    Localization& localization;
    std::string nextScene;
    bool quit = false;
    Storage storage;
};

// Optional native hooks run before the corresponding Lua callbacks.
// Derive in app/ when a feature needs C++ or another native library.
class Game
{
public:
    virtual ~Game() = default;
    virtual void start(Context&) {}
    virtual void update(Context&, float /*dt*/) {}
    virtual void draw(Context&) {}
};

class Script;
// Build and validate a candidate with the caller's GL context current.
void prepareGraphics(const std::filesystem::path& root, Scene& scene, Renderer& renderer);

// Both the desktop loop and headless runner execute this exact 60 Hz tick.
// The caller owns input events and clears their edges after every tick.
void fixedUpdate(Context& context, Game& game, Script& script, float* physicsMs = nullptr);
int run(const std::filesystem::path& root, Game& game);
}
