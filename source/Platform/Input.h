#pragma once

#include "../Math.h"
#include <SDL_events.h>
#include <SDL_gamecontroller.h>
#include <SDL_video.h>
#include <array>

namespace tato
{
// One gameplay window and one optional SDL2 controller. Construct after
// SDL_Init and destroy before SDL_Quit so the controller can be released.
class Input
{
public:
    Input();
    ~Input();
    Input(const Input&) = delete;
    Input& operator=(const Input&) = delete;

    void handle(const SDL_Event& event);
    void refresh(SDL_Window* window, bool captureKeyboard, bool captureMouse);
    void finishTick();

    bool down(const char* key) const;
    bool pressed(const char* key) const;
    float axis(const char* name) const;
    Vector2 mouse() const { return cursor; }
    Vector2 size() const { return drawable; }

private:
    struct Buttons
    {
        std::array<Uint8, SDL_NUM_SCANCODES> keys{};
        std::array<Uint8, SDL_CONTROLLER_BUTTON_MAX> pad{};
        Uint32 mouseMask = 0;

        bool test(const char* key) const;
    };

    void connectController();
    SDL_GameController* controller = nullptr;
    SDL_JoystickID instance = -1;
    Buttons held;
    Buttons pending;
    std::array<float, SDL_CONTROLLER_AXIS_MAX> axes{};
    Vector2 cursor{0.0f};
    Vector2 drawable{0.0f};
};
}
