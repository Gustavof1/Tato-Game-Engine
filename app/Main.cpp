#include "source/Engine.h"
#include "source/Tools/Capture.h"
#include "source/Tools/Inspect.h"
#include <SDL.h>
#include <memory>
#include <string_view>

// The installed executable finds its own data. During development pass the
// checkout as argv[1] so F5 reads the exact files being edited.
int main(int argc, char** argv)
{
    // Change this one type to install game hooks on every target. Browser
    // callbacks keep using this instance after main returns.
    using ProjectGame = tato::Game;
#ifdef __EMSCRIPTEN__
#ifdef TATO_PORTABLE
    // The portable build can also run the same read-only inspection and
    // fixed-tick tests as desktop. A regular web compilation omits them.
    if (argc > 1 && std::string_view(argv[1]).substr(0, 2) == "--")
        return tato::inspect(argc, argv);
#endif
    static ProjectGame game;
    return tato::run("/", game);
#else
    if (argc > 1 && std::string_view(argv[1]) == "--capture")
        return tato::capture(argc, argv);
    if (argc > 1 && std::string_view(argv[1]).substr(0, 2) == "--")
        return tato::inspect(argc, argv);
    std::unique_ptr<char, decltype(&SDL_free)> base(SDL_GetBasePath(), SDL_free);
    const auto root = std::filesystem::u8path(argc > 1 ? argv[1] : (base ? base.get() : "."));
    ProjectGame game;
    return tato::run(root, game);
#endif
}
