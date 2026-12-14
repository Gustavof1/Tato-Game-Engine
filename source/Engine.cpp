#include "Engine.h"
#include "Platform/Window.h"
#include "Scripting/Script.h"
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
    const fs::path& root;
    Game& game;
    Window& window;
    Input input;
    PhysicsWorld physics;
    AudioSystem audio;
    Localization localization;
    std::unique_ptr<Session> active;
    std::string loadError;
    bool inspect = false;

    Runtime(const fs::path& path, Game& hooks, Window& display)
        : root(path), game(hooks), window(display) {}

    ~Runtime() { physics.clear(); }

    bool load(const std::string& file)
    {
        auto next = std::make_unique<Session>();
        try
        {
            next->file = file;
            auto path = fs::u8path(file);
            if (!relativePath(path)) throw std::runtime_error("Expected a project-relative scene");
            next->scene = Scene::load(root / path);
            std::string error;
            if (!next->renderer.initialize(root, error)) throw std::runtime_error(error);
            for (const auto& item : next->scene->entities())
                if (item->visual && !next->renderer.prepare(*item->visual, error))
                    throw std::runtime_error(item->actor.name + ": " + error);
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
        active = std::move(next);
        loadError.clear();
        const auto manifest = root / "assets/localization/localization.json";
        if (fs::exists(manifest)) localization.Initialize(manifest.u8string());
        else localization = Localization{};
        SDL_SetWindowTitle(window.get(), active->scene->title.c_str());
        active->context.emplace(Context{root, *active->scene, physics, audio, input, localization, {}, false});
        game.start(*active->context);
        active->script.start(*active->context);
        return true;
    }

    void simulate()
    {
        // App hooks may spawn or remove actors before the component traversal.
        game.update(*active->context, static_cast<float>(tick));
        active->script.update(static_cast<float>(tick));
        for (const auto& item : active->scene->entities())
            item->actor.update(static_cast<float>(tick));
        physics.step(static_cast<float>(tick));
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
            ImGui::TextUnformatted("Temporary changes. F5 reloads the file.");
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
        active->scene->draw(active->renderer, static_cast<int>(size.x), static_cast<int>(size.y));
        game.draw(*active->context);
        active->script.draw();
        overlay();
        window.present();
    }

    void loop()
    {
        std::string error;
        if (!physics.initialize(error)) throw std::runtime_error(error);
        if (!audio.initialize(error)) SDL_Log("%s. Continuing silently.", error.c_str());

        double accumulator = 0;
        auto previous = Clock::now();
        for (;;)
        {
            bool reload = !active;
            SDL_Event event;
            while (SDL_PollEvent(&event))
            {
                ImGui_ImplSDL2_ProcessEvent(&event);
                input.handle(event);
                if (event.type == SDL_QUIT ||
                    (event.type == SDL_WINDOWEVENT && event.window.event == SDL_WINDOWEVENT_CLOSE))
                    return;
#ifdef TATO_TOOLS
                if (event.type == SDL_KEYDOWN && !event.key.repeat)
                {
                    if (event.key.keysym.sym == SDLK_F1) inspect = !inspect;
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
            if (active->context->quit) return;
            render();
            if (active->context->quit) return;
            if (SDL_GetWindowFlags(window.get()) & SDL_WINDOW_MINIMIZED) SDL_Delay(50);
        }
    }
};
}

int run(const std::filesystem::path& root, Game& game)
{
    try
    {
        Window window;
        window.open();
        Runtime runtime(root, game, window);
        runtime.loop();
        return 0;
    }
    catch (const std::exception& e)
    {
        std::fprintf(stderr, "Tato: %s\n", e.what());
        SDL_ShowSimpleMessageBox(SDL_MESSAGEBOX_ERROR, "Tato Game Engine", e.what(), nullptr);
        return 1;
    }
}
}
