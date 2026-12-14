#include "Input.h"
#include <SDL_keyboard.h>
#include <SDL_mouse.h>
#include <algorithm>

namespace tato
{
Input::Input()
{
    connectController();
}

Input::~Input()
{
    if (controller) SDL_GameControllerClose(controller);
}

void Input::connectController()
{
    // SDL device indices can change on hotplug. Keep the opened device's
    // instance ID for button events and rescan only when a slot is free.
    const int count = SDL_NumJoysticks();
    for (int i = 0; i < count; ++i)
    {
        if (!SDL_IsGameController(i)) continue;
        controller = SDL_GameControllerOpen(i);
        if (!controller) continue;
        instance = SDL_JoystickInstanceID(SDL_GameControllerGetJoystick(controller));
        return;
    }
}

void Input::handle(const SDL_Event& event)
{
    // A tap may begin and end between two simulation ticks. Keep its press
    // even when polling at the end of the frame reports the button released.
    switch (event.type)
    {
    case SDL_KEYDOWN:
        if (!event.key.repeat && event.key.keysym.scancode > SDL_SCANCODE_UNKNOWN
            && event.key.keysym.scancode < SDL_NUM_SCANCODES)
            pending.keys[event.key.keysym.scancode] = 1;
        break;
    case SDL_MOUSEBUTTONDOWN:
        if (event.button.button >= SDL_BUTTON_LEFT && event.button.button <= SDL_BUTTON_RIGHT)
            pending.mouseMask |= SDL_BUTTON(event.button.button);
        break;
    case SDL_CONTROLLERBUTTONDOWN:
        if (controller && event.cbutton.which == instance && event.cbutton.button < SDL_CONTROLLER_BUTTON_MAX)
            pending.pad[event.cbutton.button] = 1;
        break;
    case SDL_CONTROLLERDEVICEADDED:
        if (!controller) connectController();
        break;
    case SDL_CONTROLLERDEVICEREMOVED:
        if (controller && event.cdevice.which == instance)
        {
            SDL_GameControllerClose(controller);
            controller = nullptr;
            instance = -1;
            pending.pad.fill(0);
            connectController();
        }
        break;
    case SDL_WINDOWEVENT:
        if (event.window.event == SDL_WINDOWEVENT_FOCUS_LOST) pending = {};
        break;
    }
}

void Input::refresh(SDL_Window* window, bool captureKeyboard, bool captureMouse)
{
    // Mouse events use window coordinates. Sprites are drawn in physical
    // pixels, which can have a different scale on a high-DPI display.
    int w = 0, h = 0, pixelW = 0, pixelH = 0, x = 0, y = 0;
    SDL_GetWindowSize(window, &w, &h);
    SDL_GL_GetDrawableSize(window, &pixelW, &pixelH);
    const Uint32 mask = SDL_GetMouseState(&x, &y);
    drawable = Vector2(pixelW, pixelH);
    cursor = w > 0 && h > 0 ? Vector2(x, y) * drawable / Vector2(w, h) : Vector2(0.0f);

    held = {};
    axes.fill(0.0f);
    if (SDL_GetKeyboardFocus() != window)
    {
        pending = {};
        return;
    }

    // Resolve capture after the UI has processed the full event batch.
    // Discard captured presses so closing an editor cannot replay a click.
    if (captureKeyboard) pending.keys.fill(0);
    else
    {
        int count = 0;
        const Uint8* state = SDL_GetKeyboardState(&count);
        std::copy_n(state, (std::min)(count, int(SDL_NUM_SCANCODES)), held.keys.begin());
    }
    if (captureMouse) pending.mouseMask = 0;
    else held.mouseMask = mask;

    if (!controller) return;
    for (int i = 0; i < SDL_CONTROLLER_BUTTON_MAX; ++i)
        held.pad[i] = SDL_GameControllerGetButton(controller, static_cast<SDL_GameControllerButton>(i));
    for (int i = 0; i < SDL_CONTROLLER_AXIS_MAX; ++i)
    {
        const Sint16 raw = SDL_GameControllerGetAxis(controller, static_cast<SDL_GameControllerAxis>(i));
        // The signed range has one extra negative value. Leave dead zones
        // to the project so analog controls can be tuned per action.
        axes[i] = raw < 0 ? raw / 32768.0f : raw / 32767.0f;
    }
}

void Input::finishTick()
{
    // Clear once per simulation tick so catch-up steps see a press only once.
    pending = {};
}

bool Input::Buttons::test(const char* key) const
{
    if (!key || !*key) return false;
    // Keep the public left/right/middle order independent of SDL's IDs.
    if (SDL_strcasecmp(key, "Mouse1") == 0) return (mouseMask & SDL_BUTTON_LMASK) != 0;
    if (SDL_strcasecmp(key, "Mouse2") == 0) return (mouseMask & SDL_BUTTON_RMASK) != 0;
    if (SDL_strcasecmp(key, "Mouse3") == 0) return (mouseMask & SDL_BUTTON_MMASK) != 0;
    if (SDL_strncasecmp(key, "Pad:", 4) == 0)
    {
        const auto button = SDL_GameControllerGetButtonFromString(key + 4);
        return button >= 0 && button < SDL_CONTROLLER_BUTTON_MAX && pad[button];
    }
    const auto code = SDL_GetScancodeFromName(key);
    return code > SDL_SCANCODE_UNKNOWN && code < SDL_NUM_SCANCODES && keys[code];
}

bool Input::down(const char* key) const
{
    return held.test(key);
}

bool Input::pressed(const char* key) const
{
    return pending.test(key);
}

float Input::axis(const char* name) const
{
    if (!name || !*name) return 0.0f;
    const auto index = SDL_GameControllerGetAxisFromString(name);
    return index >= 0 && index < SDL_CONTROLLER_AXIS_MAX ? axes[index] : 0.0f;
}
}
