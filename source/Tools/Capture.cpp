#include <GL/glew.h>
#include <SDL_image.h>
#include "Capture.h"
#include "Colliders.h"
#include "Preview.h"
#include "../Engine.h"
#include "../Json.h"
#include "../Platform/Window.h"
#include "../Renderer/ModelData.h"
#include <algorithm>
#include <filesystem>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <string>

namespace tato
{
namespace
{
using Json = nlohmann::json;
namespace fs = std::filesystem;

void saveFrame(const fs::path& file, int width, int height)
{
    // SDL's 24-bit RGB rows and GL's default packing both align to four
    // bytes. Read before swapping so the image includes the entire HUD.
    std::unique_ptr<SDL_Surface, decltype(&SDL_FreeSurface)> image(
        SDL_CreateRGBSurfaceWithFormat(0, width, height, 24, SDL_PIXELFORMAT_RGB24), SDL_FreeSurface);
    if (!image) throw std::runtime_error(SDL_GetError());
    glPixelStorei(GL_PACK_ALIGNMENT, 4);
    glReadPixels(0, 0, width, height, GL_RGB, GL_UNSIGNED_BYTE, image->pixels);
    if (const auto error = glGetError())
        throw std::runtime_error("OpenGL render or readback error " + std::to_string(error));

    // GL starts at the bottom left. Flip rows once for SDL's top-left origin.
    auto* pixels = static_cast<Uint8*>(image->pixels);
    for (int y = 0; y < height / 2; ++y)
    {
        auto* top = pixels + y * image->pitch;
        auto* bottom = pixels + (height - 1 - y) * image->pitch;
        std::swap_ranges(top, top + width * 3, bottom);
    }

    // Keep the single generated preview inside the original project, even
    // if the script changed the working directory during startup.
    const auto dir = file.parent_path();
    fs::create_directories(dir);
    if (fs::canonical(dir) != dir || fs::is_symlink(file) ||
        (fs::exists(file) && (!fs::is_regular_file(file) || fs::hard_link_count(file) > 1)))
        throw std::runtime_error("Expected an ordinary file at out/preview.png");
    // SDL_image uses Rich Geldreich's bundled miniz writer for PNG output.
    if (IMG_SavePNG(image.get(), file.u8string().c_str()) != 0)
        throw std::runtime_error(IMG_GetError());
}

Json render(const fs::path& root, const std::string& path, unsigned limit,
            const std::vector<tools::InputChange>& replay, bool colliders)
{
    // Release scripts and physics before actors, then GPU objects before
    // the window. Parsing first also preserves useful errors without a GPU.
    Window window;
    Renderer renderer;
    auto scene = Scene::load(graphics::resolveFile(root, path));
    if (!scene->script.empty()) graphics::resolveFile(root, scene->script);
    window.open(true);
    int width = 0, height = 0;
    SDL_GL_GetDrawableSize(window.get(), &width, &height);
    if (width <= 0 || height <= 0) throw std::runtime_error("No drawable for capture");
    prepareGraphics(root, *scene, renderer);

    // As in the live host, the UI frame must be open before any script runs.
    window.beginUI();
    tools::Preview preview(root, *scene, Vector2(width, height));
    const auto ticks = preview.advance(limit, replay);
    scene->draw(renderer, width, height);
    if (colliders) drawColliders(*scene, renderer.worldToClip());
    preview.draw();
    window.renderUI();
    constexpr const char* output = "out/preview.png";
    saveFrame(root / output, width, height);
    return {{"ok", true}, {"path", output}, {"ticks", ticks}, {"colliders", colliders},
            {"width", width}, {"height", height}};
}
}

int capture(int argc, char** argv)
{
    Json report;
    try
    {
        const bool colliders = argc > 2 && std::string_view(argv[argc - 1]) == "--colliders";
        if (colliders) --argc;
        if (argc > 5)
            throw std::runtime_error("Expected --capture [scene.json] [ticks] [input.json] [--colliders]");
        const auto root = fs::canonical(fs::current_path());
        const unsigned ticks = argc >= 4 ? tools::tickCount(argv[3]) : 0;
        const auto replay = tools::readReplay(root, argc == 5 ? argv[4] : "");
        report = render(root, argc >= 3 ? argv[2] : "assets/scene.json", ticks, replay, colliders);
    }
    catch (const std::exception& e)
    {
        report = {{"ok", false}, {"error", e.what()}};
    }
    std::cout << report.dump(-1, ' ', false, Json::error_handler_t::replace) << '\n';
    return report.at("ok").get<bool>() ? 0 : 1;
}
}
