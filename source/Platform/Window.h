#pragma once
#include <SDL.h>

namespace tato
{
// Keep the context current until all scene, UI and renderer resources have
// been released. Construction is split so cleanup also covers partial startup.
class Window
{
public:
    Window() = default;
    ~Window();
    Window(const Window&) = delete;
    Window& operator=(const Window&) = delete;

    void open(bool hidden = false);
    void beginUI();
    // Capture needs the composed back buffer before the presentation swap.
    void renderUI();
    void present();
    SDL_Window* get() const { return window; }

private:
    SDL_Window* window = nullptr;
    SDL_GLContext context = nullptr;
    bool uiPlatform = false;
    bool uiGraphics = false;
};
}
