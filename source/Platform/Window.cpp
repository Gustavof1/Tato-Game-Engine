#include "../Renderer/GL.h"
#include "Window.h"
#include <SDL_image.h>
#include <imgui.h>
#include <imgui_impl_opengl3.h>
#include <imgui_impl_sdl2.h>
#include <stdexcept>

namespace tato
{
void Window::open(bool hidden)
{
    // SDL_MAIN_HANDLED keeps the launcher a regular console application on
    // both platforms, so initialization errors are visible to the developer.
    SDL_SetMainReady();
    if (SDL_Init(hidden ? SDL_INIT_VIDEO : SDL_INIT_VIDEO | SDL_INIT_GAMECONTROLLER) != 0)
        throw std::runtime_error(SDL_GetError());
    constexpr int codecs = IMG_INIT_PNG | IMG_INIT_JPG;
    if ((IMG_Init(codecs) & codecs) != codecs)
        throw std::runtime_error(IMG_GetError());

    SDL_GL_SetAttribute(SDL_GL_CONTEXT_MAJOR_VERSION, 3);
#ifdef __EMSCRIPTEN__
    SDL_GL_SetAttribute(SDL_GL_CONTEXT_MINOR_VERSION, 0);
    SDL_GL_SetAttribute(SDL_GL_CONTEXT_PROFILE_MASK, SDL_GL_CONTEXT_PROFILE_ES);
    constexpr const char* shaderVersion = "#version 300 es";
#else
    SDL_GL_SetAttribute(SDL_GL_CONTEXT_MINOR_VERSION, 3);
    SDL_GL_SetAttribute(SDL_GL_CONTEXT_PROFILE_MASK, SDL_GL_CONTEXT_PROFILE_CORE);
    constexpr const char* shaderVersion = "#version 330 core";
#endif
    SDL_GL_SetAttribute(SDL_GL_DEPTH_SIZE, 24);
    SDL_GL_SetAttribute(SDL_GL_DOUBLEBUFFER, 1);
    // Captures use a fixed drawable without popping a window on screen.
#ifdef __EMSCRIPTEN__
    // CSS scales the fixed design viewport to fit phones and desktop tabs.
    // SDL maps pointer coordinates back into that same drawable.
    const Uint32 flags = 0;
#else
    const Uint32 flags = hidden ? SDL_WINDOW_HIDDEN : SDL_WINDOW_RESIZABLE | SDL_WINDOW_ALLOW_HIGHDPI;
#endif
    window = SDL_CreateWindow("Tato Game Engine", SDL_WINDOWPOS_CENTERED, SDL_WINDOWPOS_CENTERED,
        1280, 720, SDL_WINDOW_OPENGL | flags);
    if (!window) throw std::runtime_error(SDL_GetError());
    context = SDL_GL_CreateContext(window);
    if (!context) throw std::runtime_error(SDL_GetError());
#ifndef __EMSCRIPTEN__
    if (!hidden) SDL_GL_SetSwapInterval(1);
    glewExperimental = GL_TRUE;
    const auto result = glewInit();
    // GLEW 2.2 checks GLX after loading core OpenGL on Linux. Wayland/EGL
    // can supply a complete core context without an X display.
    bool ready = result == GLEW_OK;
#if defined(__linux__)
    ready = ready || result == GLEW_ERROR_NO_GLX_DISPLAY;
#endif
    if (!ready)
        throw std::runtime_error(reinterpret_cast<const char*>(glewGetErrorString(result)));
    if (!GLEW_VERSION_3_3) throw std::runtime_error("OpenGL 3.3 is required");
    // GLEW's extension probe can leave GL_INVALID_ENUM on a core context.
    // Clear it before attributing GL errors to scene rendering or readback.
    glGetError();
#endif

    IMGUI_CHECKVERSION();
    ImGui::CreateContext();
    ImGui::GetIO().IniFilename = nullptr;
    if (hidden) ImGui::GetIO().ConfigFlags |= ImGuiConfigFlags_NoMouseCursorChange;
    ImGui::StyleColorsDark();
    uiPlatform = ImGui_ImplSDL2_InitForOpenGL(window, context);
    if (uiPlatform) uiGraphics = ImGui_ImplOpenGL3_Init(shaderVersion);
    if (!uiGraphics) throw std::runtime_error("Failed to initialize Dear ImGui");
}

void Window::beginUI()
{
    ImGui_ImplOpenGL3_NewFrame();
    ImGui_ImplSDL2_NewFrame();
    ImGui::NewFrame();
}

void Window::renderUI()
{
    ImGui::Render();
    ImGui_ImplOpenGL3_RenderDrawData(ImGui::GetDrawData());
}

void Window::present()
{
    renderUI();
    SDL_GL_SwapWindow(window);
}

Window::~Window()
{
    if (uiGraphics) ImGui_ImplOpenGL3_Shutdown();
    if (uiPlatform) ImGui_ImplSDL2_Shutdown();
    if (ImGui::GetCurrentContext()) ImGui::DestroyContext();
    if (context) SDL_GL_DeleteContext(context);
    if (window) SDL_DestroyWindow(window);
    IMG_Quit();
    SDL_Quit();
}
}
