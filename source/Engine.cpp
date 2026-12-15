#include "Engine.h"
#include "Platform/Window.h"
#include "Scripting/Script.h"
#include "Tools/PerfTimer.h"
#include "Tools/Colliders.h"
#ifdef __EMSCRIPTEN__
#include <emscripten.h>
#endif
#include <imgui.h>
#include <imgui_impl_sdl2.h>
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <stdexcept>
#include <utility>

namespace tato
{
namespace
{
namespace fs = std::filesystem;
using Clock = std::chrono::steady_clock;
constexpr double tick = 1.0 / 60.0;

// A candidate can parse JSON, allocate GL resources and load Lua definitions
// without disturbing the active scene. Context and Script keep stable addresses.
struct Session
{
    std::string file;
    Renderer renderer;
    std::unique_ptr<Scene> scene;
    std::optional<Context> context;
    Script script;
};

struct Runtime
{
    const fs::path root;
    Game& game;
    Window& window;
    Input input;
    PhysicsWorld physics;
    AudioSystem audio;
    Localization localization;
    std::unique_ptr<Session> active;
    std::string loadError;
    bool inspect = false;
    bool showColliders = false;
    float simulationMs = 0, physicsMs = 0, renderMs = 0;

    Runtime(const fs::path& path, Game& hooks, Window& display)
        : root(path), game(hooks), window(display) {}

    ~Runtime() { physics.clear(); }

    bool load(const std::string& file)
    {
        auto next = std::make_unique<Session>();
        AudioSystem::CueBank cues;
        try
        {
            next->file = file;
            auto path = fs::u8path(file);
            if (!relativePath(path)) throw std::runtime_error("Expected a project-relative scene");
            next->scene = Scene::load(root / path);
            prepareGraphics(root, *next->scene, next->renderer);
            cues = AudioSystem::loadCues(root);
            next->script.load(root, next->scene->script);
        }
        catch (const std::exception& error)
        {
            loadError = file + ": " + error.what();
            SDL_Log("%s", loadError.c_str());
            return false;
        }

        // Jolt has a process-wide type registry. Reuse its world, releasing
        // the old bodies before their actors. JSON validation already checked
        // sizes and capacity, but guard a backend failure as well.
        physics.clear();
        std::string error;
        if (!next->scene->attachBodies(physics, error))
        {
            physics.clear();
            loadError = file + ": " + error;
            if (active && !active->scene->attachBodies(physics, error))
                throw std::runtime_error("Could not restore physics: " + error);
            return false;
        }
        audio.stopAll();
        audio.setCues(std::move(cues));
        active = std::move(next);
        loadError.clear();
        const auto manifest = root / "assets/localization/localization.json";
        if (fs::exists(manifest)) localization.Initialize(manifest.u8string());
        else localization = Localization{};
        SDL_SetWindowTitle(window.get(), active->scene->title.c_str());
        active->context.emplace(Context{root, *active->scene, physics, audio, input, localization, {}, false, {}});
        game.start(*active->context);
        active->script.start(*active->context);
        return true;
    }

    void simulate()
    {
        PerfTimer simulation(simulationMs, inspect);
        fixedUpdate(*active->context, game, active->script, inspect ? &physicsMs : nullptr);
        input.finishTick();
    }

    void overlay()
    {
        const auto& message = loadError.empty() ? active->script.error() : loadError;
        if (!message.empty())
        {
            ImGui::SetNextWindowSize(ImVec2(460, 150), ImGuiCond_FirstUseEver);
            ImGui::Begin("Scene error");
            ImGui::TextWrapped("%s", message.c_str());
#ifdef TATO_TOOLS
            ImGui::TextUnformatted("F5 reloads the active scene.");
#endif
            ImGui::End();
        }
#ifdef TATO_TOOLS
        if (!inspect) return;
        ImGui::SetNextWindowSize(ImVec2(350, 420), ImGuiCond_FirstUseEver);
        if (ImGui::Begin("Tato inspector", &inspect))
        {
            ImGui::Text("%s  |  %.0f FPS", active->file.c_str(), ImGui::GetIO().Framerate);
            const auto& stats = active->renderer.stats();
            ImGui::Text("Simulation %.2f ms (physics %.2f)", simulationMs, physicsMs);
            ImGui::Text("Scene CPU %.2f ms", renderMs);
            ImGui::Text("Draws %u  Shadow %u  Culled %u", stats.draws, stats.shadowDraws, stats.culled);
            ImGui::TextUnformatted("Temporary changes. F5 reloads the file.");
            ImGui::Checkbox("Colliders (F2)", &showColliders);
            if (showColliders) ImGui::TextUnformatted("Blue static / green dynamic / pink sensor");
            ImGui::ColorEdit3("Background", glm::value_ptr(active->scene->clearColor));
            for (const auto& item : active->scene->entities())
            {
                auto& a = item->actor;
                if (!ImGui::TreeNode(item.get(), "%s", a.name.c_str())) continue;
                if (ImGui::DragFloat3("Position", glm::value_ptr(a.position), 0.025f))
                    physics.teleport(a);
                if (item->visual)
                {
                    ImGui::Checkbox("Visible", &item->visible);
                    ImGui::ColorEdit4("Tint", glm::value_ptr(item->visual->color));
                }
                // Scrubbing modifies the same per-entity clock used by Lua.
                auto& player = item->animator;
                if (!player.clips().empty())
                {
                    const std::string current = player.clip();
                    if (ImGui::BeginCombo("Clip", current.empty() ? "(rest)" : current.c_str()))
                    {
                        for (const auto& name : player.clips())
                            if (ImGui::Selectable(name.c_str(), current == name)) player.play(name);
                        ImGui::EndCombo();
                    }
                    if (player.duration() > 0)
                    {
                        bool paused = player.paused();
                        if (ImGui::Checkbox("Paused", &paused)) player.pause(paused);
                        float seconds = player.time();
                        if (ImGui::SliderFloat("Seconds", &seconds, 0, player.duration())) player.seek(seconds);
                    }
                }
                ImGui::TreePop();
            }
        }
        ImGui::End();
#endif
    }

    void render()
    {
        const auto& camera = active->scene->camera;
        audio.setListener(camera.eye, camera.target - camera.eye, camera.up);
        audio.update();
        const Vector2 size = input.size();
        {
            PerfTimer sceneTime(renderMs, inspect);
            active->scene->draw(active->renderer, static_cast<int>(size.x), static_cast<int>(size.y));
        }
#ifdef TATO_TOOLS
        if (showColliders) drawColliders(*active->scene, active->renderer.worldToClip());
#endif
        game.draw(*active->context);
        active->script.draw();
        overlay();
        window.present();
    }

    double accumulator = 0;
    Clock::time_point previous;

    void initialize()
    {
        std::string error;
        if (!physics.initialize(error)) throw std::runtime_error(error);
        if (!audio.initialize(error)) SDL_Log("%s. Continuing silently.", error.c_str());
        previous = Clock::now();
    }

    // Both hosts own the same event, simulation and rendering sequence.
    // A browser must return to JavaScript before it can display a frame.
    bool frame()
    {
        simulationMs = physicsMs = renderMs = 0;
        bool reload = !active;
        SDL_Event event;
        while (SDL_PollEvent(&event))
        {
            ImGui_ImplSDL2_ProcessEvent(&event);
            input.handle(event);
            if (event.type == SDL_QUIT ||
                (event.type == SDL_WINDOWEVENT && event.window.event == SDL_WINDOWEVENT_CLOSE))
                return false;
#ifdef TATO_TOOLS
            if (event.type == SDL_KEYDOWN && !event.key.repeat)
            {
                if (event.key.keysym.sym == SDLK_F1) inspect = !inspect;
                if (event.key.keysym.sym == SDLK_F2) showColliders = !showColliders;
                if (event.key.keysym.sym == SDLK_F5) reload = true;
            }
#endif
        }
        window.beginUI();
        const auto& io = ImGui::GetIO();
        input.refresh(window.get(), io.WantCaptureKeyboard, io.WantCaptureMouse);

        if (reload || !active->context->nextScene.empty())
        {
            std::string path = "assets/scene.json";
            if (active)
            {
                path = reload ? active->file : active->context->nextScene;
                active->context->nextScene.clear();
            }
            if (!load(path) && !active) throw std::runtime_error(loadError);
            // Loading time must never turn into physics catch-up work.
            previous = Clock::now();
            accumulator = 0;
        }

        // Limit catch-up after a breakpoint or a long drag of the window.
        // Pending input survives frames shorter than a simulation tick.
        const auto now = Clock::now();
        accumulator += std::min(0.1, std::chrono::duration<double>(now - previous).count());
        previous = now;
        while (accumulator >= tick && !active->context->quit && active->context->nextScene.empty())
        {
            simulate();
            accumulator -= tick;
        }
        if (active->context->quit) return false;
        render();
        if (active->context->quit) return false;
        return true;
    }
};

#ifdef __EMSCRIPTEN__
// Keep the window and all its GL clients alive after main returns. Destroy
// the runtime before the window when a game ends or a scene fails to load.
struct BrowserSession
{
    Window window;
    std::unique_ptr<Runtime> runtime;

    static void advance(void* data)
    {
        auto* session = static_cast<BrowserSession*>(data);
        try
        {
            if (session->runtime->frame()) return;
            EM_ASM({ Module["gameEnded"](""); });
        }
        catch (const std::exception& error)
        {
            EM_ASM({ Module["gameEnded"](UTF8ToString($0)); }, error.what());
        }
        emscripten_cancel_main_loop();
        delete session;
    }
};
#endif
}

void prepareGraphics(const std::filesystem::path& root, Scene& scene, Renderer& renderer)
{
    std::string error;
    if (!renderer.initialize(root, error)) throw std::runtime_error(error);
    for (const auto& item : scene.entities())
        if (item->visual && !renderer.prepare(*item->visual, error, &item->animator))
            throw std::runtime_error(item->actor.name + ": " + error);
    // A child is allowed to precede its parent in a scene file. Bind every
    // rig before resolving the first named joint in either renderer.
    scene.validateAttachments();
}

void fixedUpdate(Context& context, Game& game, Script& script, float* physicsMs)
{
    constexpr float dt = static_cast<float>(tick);
    context.scene.particles.update(dt);
    // App hooks may spawn or remove actors before the component traversal.
    game.update(context, dt);
    script.update(dt);
    for (const auto& item : context.scene.entities())
    {
        item->actor.update(dt);
        item->animator.update(dt);
        if (item->visual) item->visual->advance(dt);
    }
    float unused = 0;
    PerfTimer integration(physicsMs ? *physicsMs : unused, physicsMs != nullptr);
    context.physics.step(dt);
}

int run(const std::filesystem::path& root, Game& game)
{
    try
    {
#ifdef __EMSCRIPTEN__
        auto session = std::make_unique<BrowserSession>();
        session->window.open();
        session->runtime = std::make_unique<Runtime>(root, game, session->window);
        session->runtime->initialize();
        emscripten_set_main_loop_arg(BrowserSession::advance, session.release(), 0, false);
#else
        Window window;
        window.open();
        Runtime runtime(root, game, window);
        runtime.initialize();
        while (runtime.frame())
            if (SDL_GetWindowFlags(window.get()) & SDL_WINDOW_MINIMIZED) SDL_Delay(50);
#endif
        return 0;
    }
    catch (const std::exception& e)
    {
        std::fprintf(stderr, "Tato: %s\n", e.what());
#ifdef __EMSCRIPTEN__
        EM_ASM({ Module["gameEnded"](UTF8ToString($0)); }, e.what());
#else
        SDL_ShowSimpleMessageBox(SDL_MESSAGEBOX_ERROR, "Tato Game Engine", e.what(), nullptr);
#endif
        return 1;
    }
}
}
