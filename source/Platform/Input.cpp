#include "Input.h"
#include <SDL_keyboard.h>
#include <SDL_mouse.h>
#include <algorithm>
#include <stdexcept>
#ifdef __EMSCRIPTEN__
#include <emscripten.h>
#endif

namespace tato
{
#ifdef __EMSCRIPTEN__
namespace
{
// Touch buttons and real keyboards may hold the same key at the same
// time. Keep separate states and merge only when updating the game.
std::array<Uint8, SDL_NUM_SCANCODES> touchHeld{}, touchPressed{};
}

extern "C" EMSCRIPTEN_KEEPALIVE int tato_key(const char* key, int down)
{
    const auto code = SDL_GetScancodeFromName(key);
    if (code <= SDL_SCANCODE_UNKNOWN || code >= SDL_NUM_SCANCODES) return 0;
    if (down && !touchHeld[code]) touchPressed[code] = 1;
    touchHeld[code] = down != 0;
    return 1;
}
#endif

Input::Input()
{
#ifdef __EMSCRIPTEN__
    // The host decides once per launch whether it actually shows controls.
    // A laptop with a touchscreen can also opt out of the on-screen pads.
    hasTouchControls = EM_ASM_INT({ return Module["touchControls"] ? 1 : 0; }) != 0;
#endif
    connectController();
}

Input::Input(Vector2 virtualSize) : drawable(virtualSize) {}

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
        if (event.window.event == SDL_WINDOWEVENT_FOCUS_LOST)
        {
            pending = {};
#ifdef __EMSCRIPTEN__
            touchHeld = touchPressed = {};
#endif
        }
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
#ifdef __EMSCRIPTEN__
        touchPressed.fill(0);
#endif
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
#ifdef __EMSCRIPTEN__
        for (size_t i = 0; i < held.keys.size(); ++i)
        {
            held.keys[i] |= touchHeld[i];
            pending.keys[i] |= touchPressed[i];
        }
#endif
    }
#ifdef __EMSCRIPTEN__
    touchPressed.fill(0);
#endif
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

namespace
{
// Decode both physical queries and recorded buttons through SDL's name tables.
// For a valid key exactly one of these fields identifies an input.
struct Button
{
    SDL_Scancode code = SDL_SCANCODE_UNKNOWN;
    SDL_GameControllerButton pad = SDL_CONTROLLER_BUTTON_INVALID;
    Uint32 mask = 0;
};

Button decode(const char* key)
{
    Button button;
    if (!key || !*key) return button;
    // Keep the public left/right/middle order independent of SDL's IDs.
    if (SDL_strcasecmp(key, "Mouse1") == 0) button.mask = SDL_BUTTON_LMASK;
    else if (SDL_strcasecmp(key, "Mouse2") == 0) button.mask = SDL_BUTTON_RMASK;
    else if (SDL_strcasecmp(key, "Mouse3") == 0) button.mask = SDL_BUTTON_MMASK;
    else if (SDL_strncasecmp(key, "Pad:", 4) == 0)
        button.pad = SDL_GameControllerGetButtonFromString(key + 4);
    else button.code = SDL_GetScancodeFromName(key);
    return button;
}
}

bool Input::Buttons::test(const char* key) const
{
    const auto button = decode(key);
    if (button.mask) return (mouseMask & button.mask) != 0;
    if (button.pad >= 0 && button.pad < SDL_CONTROLLER_BUTTON_MAX) return pad[button.pad];
    return button.code > SDL_SCANCODE_UNKNOWN && button.code < SDL_NUM_SCANCODES && keys[button.code];
}

void Input::replay(const std::vector<std::string>& buttons, Vector2 mousePosition, const Axes& values)
{
    Buttons next;
    for (const auto& name : buttons)
    {
        const auto button = decode(name.c_str());
        if (name.find('\0') != std::string::npos) throw std::invalid_argument("Invalid button name");
        if (button.mask) next.mouseMask |= button.mask;
        else if (button.pad >= 0 && button.pad < SDL_CONTROLLER_BUTTON_MAX) next.pad[button.pad] = 1;
        else if (button.code > SDL_SCANCODE_UNKNOWN && button.code < SDL_NUM_SCANCODES)
            next.keys[button.code] = 1;
        else throw std::invalid_argument("Unknown button '" + name + "'");
    }
    for (size_t i = 0; i < next.keys.size(); ++i) pending.keys[i] = next.keys[i] && !held.keys[i];
    for (size_t i = 0; i < next.pad.size(); ++i) pending.pad[i] = next.pad[i] && !held.pad[i];
    pending.mouseMask = next.mouseMask & ~held.mouseMask;
    held = next;
    cursor = mousePosition;
    axes = values;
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
