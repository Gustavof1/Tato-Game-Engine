#pragma once

#include "../Math.h"
#include <SDL_events.h>
#include <SDL_gamecontroller.h>
#include <SDL_video.h>
#include <array>
#include <string>
#include <vector>

namespace tato
{
// One gameplay window and one optional SDL2 controller. Construct after
// SDL_Init and destroy before SDL_Quit so the controller can be released.
class Input
{
public:
    Input();
    // A virtual device has a fixed viewport and never opens real hardware.
    explicit Input(Vector2 virtualSize);
    ~Input();
    Input(const Input&) = delete;
    Input& operator=(const Input&) = delete;

    void handle(const SDL_Event& event);
    void refresh(SDL_Window* window, bool captureKeyboard, bool captureMouse);
    void finishTick();
    using Axes = std::array<float, SDL_CONTROLLER_AXIS_MAX>;
    // Replace held inputs at a simulation tick, synthesizing only new presses.
    void replay(const std::vector<std::string>& buttons, Vector2 mousePosition, const Axes& values);

    bool down(const char* key) const;
    bool pressed(const char* key) const;
    float axis(const char* name) const;
    Vector2 mouse() const { return cursor; }
    Vector2 size() const { return drawable; }
    bool touchControls() const { return hasTouchControls; }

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
    Axes axes{};
    Vector2 cursor{0.0f};
    Vector2 drawable{0.0f};
    bool hasTouchControls = false;
};
}
