#include "source/Engine.h"
#include <SDL.h>
#include <memory>

// The installed executable finds its own data. During development pass the
// checkout as argv[1] so F5 reads the exact files being edited.
int main(int argc, char** argv)
{
    std::unique_ptr<char, decltype(&SDL_free)> base(SDL_GetBasePath(), SDL_free);
    const auto root = std::filesystem::u8path(argc > 1 ? argv[1] : (base ? base.get() : "."));
    tato::Game game;
    return tato::run(root, game);
}
