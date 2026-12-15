# Keep the same game libraries across platforms. Each archive is verified
# before extraction into the build tree. Only desktop needs a GL loader.
include(FetchContent)

# All nine archives have distinct filenames. The CLI shares downloads
# across development and packaging builds. CMake verifies URL_HASH before
# reuse and extracts a separate working copy into each build directory.
set(TATO_DOWNLOAD_DIR "${CMAKE_CURRENT_BINARY_DIR}/downloads" CACHE PATH
    "Location for Tato's checksum-verified dependency archives")

# Scope upstream build options here so a game including Tato can still set
# its own library defaults. Expose the source paths for packaging notices.
block(PROPAGATE sdl2_SOURCE_DIR sdl2_image_SOURCE_DIR assimp_SOURCE_DIR jolt_SOURCE_DIR)
    # SDL2 predates CMP0077. Honour normal variables for its option() calls
    # without forcing project-specific settings into the user's CMake cache.
    set(CMAKE_POLICY_DEFAULT_CMP0077 NEW)
    set(BUILD_SHARED_LIBS OFF)
    set(SDL_SHARED OFF)
    set(SDL_STATIC ON)
    set(SDL_FORCE_STATIC_VCRT OFF)
    set(SDL_TEST OFF)
    set(SDL_TESTS OFF)
    set(SDL2_DISABLE_INSTALL ON)
    set(SDL2_DISABLE_UNINSTALL ON)
    set(SDL2_DISABLE_SDL2MAIN ON)
    FetchContent_Declare(sdl2
        URL https://github.com/libsdl-org/SDL/releases/download/release-2.32.2/SDL2-2.32.2.tar.gz
        DOWNLOAD_DIR "${TATO_DOWNLOAD_DIR}"
        URL_HASH SHA256=C5F30C427FD8107EE4A400C84D4447DD211352512EAF0B6E89CC6A50A2821922
        EXCLUDE_FROM_ALL)
    FetchContent_MakeAvailable(sdl2)
    # The application owns main() and calls SDL_SetMainReady before SDL_Init.
    target_compile_definitions(SDL2-static INTERFACE SDL_MAIN_HANDLED)

    # Resolve SDL2_image against the static target above. Its bundled stb_image
    # decoder keeps PNG and JPEG loading independent of extra codec packages.
    set(SDL2IMAGE_BACKEND_STB ON)
    set(SDL2IMAGE_BACKEND_WIC OFF)
    set(SDL2IMAGE_PNG ON)
    set(SDL2IMAGE_JPG ON)
    # SDL_image uses its bundled miniz for portable capture output.
    set(SDL2IMAGE_PNG_SAVE ON)
    set(SDL2IMAGE_JPG_SAVE OFF)
    set(SDL2IMAGE_TIF OFF)
    set(SDL2IMAGE_WEBP OFF)
    set(SDL2IMAGE_AVIF OFF)
    set(SDL2IMAGE_JXL OFF)
    set(SDL2IMAGE_SAMPLES OFF)
    set(SDL2IMAGE_TESTS OFF)
    set(SDL2IMAGE_INSTALL OFF)
    FetchContent_Declare(sdl2_image
        URL https://github.com/libsdl-org/SDL_image/releases/download/release-2.8.8/SDL2_image-2.8.8.tar.gz
        DOWNLOAD_DIR "${TATO_DOWNLOAD_DIR}"
        URL_HASH SHA256=2213B56FDAFF2220D0E38C8E420CBE1A83C87374190CBA8C70AF2156097CE30A
        EXCLUDE_FROM_ALL)
    FetchContent_MakeAvailable(sdl2_image)

    # Additional formats can be opted in alongside OBJ and glTF (including
    # binary GLB). Use Assimp's bundled zlib consistently across platforms.
    set(ASSIMP_BUILD_ALL_IMPORTERS_BY_DEFAULT OFF)
    set(ASSIMP_BUILD_GLTF_IMPORTER ON)
    set(ASSIMP_BUILD_OBJ_IMPORTER ON)
    set(ASSIMP_NO_EXPORT ON)
    set(ASSIMP_BUILD_ZLIB ON)
    set(ZLIB_FOUND FALSE)
    set(ASSIMP_BUILD_ASSIMP_TOOLS OFF)
    set(ASSIMP_BUILD_SAMPLES OFF)
    set(ASSIMP_BUILD_TESTS OFF)
    set(ASSIMP_BUILD_DOCS OFF)
    set(ASSIMP_INSTALL OFF)
    set(ASSIMP_INSTALL_PDB OFF)
    set(ASSIMP_WARNINGS_AS_ERRORS OFF)
    set(ASSIMP_IGNORE_GIT_HASH ON)
    set(ASSIMP_BUILD_USE_CCACHE OFF)
    set(USE_STATIC_CRT OFF)
    FetchContent_Declare(assimp
        URL https://github.com/assimp/assimp/archive/refs/tags/v6.0.5.tar.gz
        DOWNLOAD_DIR "${TATO_DOWNLOAD_DIR}"
        URL_HASH SHA256=EDF3749559C2B7D1F758FFB66FC5BEC62186221E623B7F2E8969F17EE46ECB6F
        PATCH_COMMAND "${CMAKE_COMMAND}" -P "${CMAKE_CURRENT_LIST_DIR}/AssimpSkin.cmake"
        EXCLUDE_FROM_ALL)
    FetchContent_MakeAvailable(assimp)
    if(EMSCRIPTEN)
        # poly2tri's headers declare std::ostream without including it.
        # Scope the libc++ compatibility include to those translation units.
        file(GLOB_RECURSE poly2tri_sources "${assimp_SOURCE_DIR}/contrib/poly2tri/*.cc")
        set_source_files_properties(${poly2tri_sources} TARGET_DIRECTORY assimp
            PROPERTIES COMPILE_OPTIONS "-include;ostream")
    endif()

    # Assimp handles file interchange. Ozz builds runtime tracks in memory
    # and samples/blends them, so artists need no external conversion tools.
    foreach(feature tools fbx gltf data samples howtos tests)
        set(ozz_build_${feature} OFF)
    endforeach()
    set(ozz_build_msvc_rt_dll ON)
    FetchContent_Declare(ozz
        URL https://github.com/guillaumeblanc/ozz-animation/archive/refs/tags/0.15.0.tar.gz
        DOWNLOAD_DIR "${TATO_DOWNLOAD_DIR}"
        URL_HASH SHA256=9E84C87BCBC9DC57FE028E64C9D0344972E88841DF138E2519E0A8970C5AFDE1
        EXCLUDE_FROM_ALL)
    FetchContent_MakeAvailable(ozz)
    # Upstream sets -Werror or /WX unconditionally, including on newer
    # compilers. Keep warnings visible without promoting them to errors.
    foreach(lib ozz_base ozz_animation ozz_animation_offline)
        if(MSVC)
            target_compile_options(${lib} PRIVATE /WX-)
        else()
            target_compile_options(${lib} PRIVATE -Wno-error)
        endif()
    endforeach()

    # Jolt publishes CPU flags to its consumers. Target baseline x86-64
    # (SSE2) so distributing the executable does not require AVX or SSE4.
    foreach(feature SSE4_1 SSE4_2 AVX AVX2 AVX512 LZCNT TZCNT F16C FMADD)
        set(USE_${feature} OFF)
    endforeach()
    # Match Tato's C++ runtime, exception handling and build configurations.
    set(USE_STATIC_MSVC_RUNTIME_LIBRARY OFF)
    set(CPP_RTTI_ENABLED ON)
    set(CPP_EXCEPTIONS_ENABLED ON)
    set(OVERRIDE_CXX_FLAGS OFF)
    set(INTERPROCEDURAL_OPTIMIZATION OFF)
    set(ENABLE_ALL_WARNINGS OFF)
    set(ENABLE_INSTALL OFF)
    set(DEBUG_RENDERER_IN_DEBUG_AND_RELEASE OFF)
    set(PROFILER_IN_DEBUG_AND_RELEASE OFF)
    set(JPH_ENABLE_VULKAN OFF)
    FetchContent_Declare(jolt
        URL https://github.com/jrouwe/JoltPhysics/archive/refs/tags/v5.3.0.tar.gz
        DOWNLOAD_DIR "${TATO_DOWNLOAD_DIR}"
        URL_HASH SHA256=E7F9621E480646C434150E1FBE3A9410F4EC4B04FFE54791E0678326B741B918
        SOURCE_SUBDIR Build
        EXCLUDE_FROM_ALL)
    FetchContent_MakeAvailable(jolt)
    if(EMSCRIPTEN)
        # Jolt 5.3 uses std::is_trivial in its umbrella header. Recent
        # libc++ versions no longer include <type_traits> transitively.
        target_compile_options(Jolt PRIVATE "SHELL:-include type_traits")
    endif()
endblock()

# For the remaining archives, a deliberately absent SOURCE_SUBDIR makes
# FetchContent download only. The targets below select the files Tato uses.
FetchContent_Declare(glew
    URL https://github.com/nigels-com/glew/releases/download/glew-2.2.0/glew-2.2.0.tgz
    DOWNLOAD_DIR "${TATO_DOWNLOAD_DIR}"
    URL_HASH SHA256=D4FC82893CFB00109578D0A1A2337FB8CA335B3CECCF97B97E5CC7F08E4353E1
    SOURCE_SUBDIR tato_download_only
    EXCLUDE_FROM_ALL)
FetchContent_Declare(glm
    URL https://github.com/g-truc/glm/archive/refs/tags/1.0.1.tar.gz
    DOWNLOAD_DIR "${TATO_DOWNLOAD_DIR}"
    URL_HASH SHA256=9F3174561FD26904B23F0DB5E560971CBF9B3CBDA0B280F04D5C379D03BF234C
    SOURCE_SUBDIR tato_download_only
    EXCLUDE_FROM_ALL)
FetchContent_Declare(lua
    URL https://www.lua.org/ftp/lua-5.4.7.tar.gz
    DOWNLOAD_DIR "${TATO_DOWNLOAD_DIR}"
    URL_HASH SHA256=9FBF5E28EF86C69858F6D3D34ECCC32E911C1A28B4120FF3E84AAA70CFBF1E30
    SOURCE_SUBDIR tato_download_only
    EXCLUDE_FROM_ALL)
FetchContent_Declare(imgui
    URL https://github.com/ocornut/imgui/archive/refs/tags/v1.91.8.tar.gz
    DOWNLOAD_DIR "${TATO_DOWNLOAD_DIR}"
    URL_HASH SHA256=DB3A2E02BFD6C269ADF0968950573053D002F40BDFB9EF2E4A90BCE804B0F286
    SOURCE_SUBDIR tato_download_only
    EXCLUDE_FROM_ALL)
FetchContent_MakeAvailable(glm lua imgui)
if(NOT EMSCRIPTEN)
    FetchContent_MakeAvailable(glew)
    add_library(tato_glew STATIC EXCLUDE_FROM_ALL "${glew_SOURCE_DIR}/src/glew.c")
    target_include_directories(tato_glew PUBLIC "${glew_SOURCE_DIR}/include")
    target_compile_definitions(tato_glew PUBLIC GLEW_STATIC GLEW_NO_GLU)
    target_link_libraries(tato_glew PUBLIC OpenGL::GL)
endif()

add_library(tato_glm INTERFACE)
target_include_directories(tato_glm INTERFACE "${glm_SOURCE_DIR}")

# The pinned archive places the Lua interpreter and compiler entry points
# beside the library sources. Exclude both so the host defines the only main.
file(GLOB lua_sources "${lua_SOURCE_DIR}/src/*.c")
list(REMOVE_ITEM lua_sources "${lua_SOURCE_DIR}/src/lua.c" "${lua_SOURCE_DIR}/src/luac.c")
add_library(tato_lua STATIC EXCLUDE_FROM_ALL ${lua_sources})
target_include_directories(tato_lua PUBLIC "${lua_SOURCE_DIR}/src")
if(CMAKE_SYSTEM_NAME STREQUAL "Linux")
    target_compile_definitions(tato_lua PRIVATE LUA_USE_LINUX)
    target_link_libraries(tato_lua PRIVATE m ${CMAKE_DL_LIBS})
endif()

# Dear ImGui's desktop GL backend embeds its own function loader.
add_library(tato_imgui STATIC EXCLUDE_FROM_ALL
    "${imgui_SOURCE_DIR}/imgui.cpp"
    "${imgui_SOURCE_DIR}/imgui_draw.cpp"
    "${imgui_SOURCE_DIR}/imgui_tables.cpp"
    "${imgui_SOURCE_DIR}/imgui_widgets.cpp"
    "${imgui_SOURCE_DIR}/backends/imgui_impl_sdl2.cpp"
    "${imgui_SOURCE_DIR}/backends/imgui_impl_opengl3.cpp")
target_include_directories(tato_imgui PUBLIC "${imgui_SOURCE_DIR}" "${imgui_SOURCE_DIR}/backends")
target_link_libraries(tato_imgui PRIVATE SDL2::SDL2-static)
if(EMSCRIPTEN)
    target_compile_definitions(tato_imgui PRIVATE IMGUI_IMPL_OPENGL_ES3)
else()
    target_link_libraries(tato_imgui PRIVATE OpenGL::GL ${CMAKE_DL_LIBS})
endif()
