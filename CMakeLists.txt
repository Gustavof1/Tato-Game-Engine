cmake_minimum_required(VERSION 3.28)
project(TatoGameEngine VERSION 0.4.0 LANGUAGES C CXX)

# Use a predictable default for single-configuration generators on Linux.
if(NOT CMAKE_CONFIGURATION_TYPES AND NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Release CACHE STRING "Build configuration" FORCE)
endif()
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
option(TATO_TOOLS "Enable F1 inspector, F2 colliders and F5 reload" ON)
set(TATO_APP_NAME "Tato" CACHE STRING "Executable name without extension")

if(EMSCRIPTEN)
    # Lua, asset importers and the engine report recoverable errors using
    # exceptions. Compile the dependencies and the host with the same ABI.
    add_compile_options(-fexceptions)
    add_link_options(-fexceptions)
    set(TATO_TOOLS OFF)
else()
    find_package(Threads REQUIRED)
    find_package(OpenGL REQUIRED)
endif()
include(cmake/Dependencies.cmake)

add_library(tato_engine STATIC
    source/Engine.cpp
    source/Localization.cpp
    source/Actors/Actor.cpp
    source/Animation/Animation.cpp
    source/Audio/AudioSystem.cpp
    source/Components/Physics/PhysicsWorld.cpp
    source/Components/Particles/Particles.cpp
    source/Platform/Input.cpp
    source/Platform/Window.cpp
    source/Renderer/Renderer.cpp
    source/Renderer/ModelData.cpp
    source/Renderer/Environment.cpp
    source/Renderer/ShadowMap.cpp
    source/Renderer/Resources.cpp
    source/Scene/Scene.cpp
    source/Scripting/Script.cpp
    source/Scripting/Motion.cpp
    source/Scripting/Services.cpp
    source/Storage/Storage.cpp
    source/Threading/ThreadPool.cpp)
add_library(Tato::Engine ALIAS tato_engine)
target_compile_features(tato_engine PUBLIC cxx_std_17)
target_compile_definitions(tato_engine PRIVATE TATO_APP_NAME="${TATO_APP_NAME}")
# Include from the project root. Adding source/ itself would let Math.h
# shadow the system math.h on case-insensitive filesystems.
target_include_directories(tato_engine
    PUBLIC "${CMAKE_CURRENT_SOURCE_DIR}"
    PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/vendor" "${CMAKE_CURRENT_SOURCE_DIR}/vendor/miniaudio")
target_link_libraries(tato_engine
    PUBLIC SDL2::SDL2-static tato_glm
    PRIVATE SDL2_image assimp::assimp ozz_animation_offline ozz_animation
            Jolt::Jolt tato_lua tato_imgui)
if(NOT EMSCRIPTEN)
    target_sources(tato_engine PRIVATE source/Tools/Capture.cpp
        source/Tools/Colliders.cpp source/Tools/Inspect.cpp source/Tools/Preview.cpp)
    target_link_libraries(tato_engine PRIVATE tato_glew Threads::Threads ${CMAKE_DL_LIBS})
endif()
if(CMAKE_SYSTEM_NAME STREQUAL "Linux")
    target_link_libraries(tato_engine PRIVATE m)
endif()
if(WIN32)
    target_compile_definitions(tato_engine PUBLIC NOMINMAX WIN32_LEAN_AND_MEAN)
endif()
if(MSVC)
    target_compile_options(tato_engine PUBLIC /utf-8 /bigobj)
endif()
if(TATO_TOOLS)
    target_compile_definitions(tato_engine PRIVATE TATO_TOOLS=1)
endif()

# Keep all game-specific native sources on this small host target.
add_executable(tato_app app/Main.cpp)
target_link_libraries(tato_app PRIVATE Tato::Engine)
set_target_properties(tato_app PROPERTIES
    OUTPUT_NAME "${TATO_APP_NAME}"
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}/bin/$<CONFIG>"
    VS_DEBUGGER_COMMAND_ARGUMENTS "\"${CMAKE_CURRENT_SOURCE_DIR}\"")
set_property(DIRECTORY PROPERTY VS_STARTUP_PROJECT tato_app)

if(EMSCRIPTEN)
    # An ordinary static host needs no cross-origin isolation headers.
    # The game loop yields after each frame. Content is packed separately
    # by tools/web.py, so editing a scene never relinks the WebAssembly.
    set_target_properties(tato_app PROPERTIES OUTPUT_NAME "game" SUFFIX ".js")
    set(tato_web_options
        -sMIN_WEBGL_VERSION=2 -sMAX_WEBGL_VERSION=2
        -sALLOW_MEMORY_GROWTH=1 -sINITIAL_MEMORY=67108864 -sSTACK_SIZE=4194304
        -sFORCE_FILESYSTEM=1)
    target_link_options(tato_app PRIVATE ${tato_web_options} -sENVIRONMENT=web -lidbfs.js
        "-sEXPORTED_RUNTIME_METHODS=callMain,ccall,FS,IDBFS,FS_createPath,FS_createDataFile,addRunDependency,removeRunDependency")

    # Offline playtests, quick web exports and automated checks share one
    # portable engine. Only an explicit refresh builds this extra target.
    add_executable(tato_preview EXCLUDE_FROM_ALL app/Main.cpp
        source/Tools/Inspect.cpp source/Tools/Preview.cpp)
    target_link_libraries(tato_preview PRIVATE Tato::Engine tato_lua assimp::assimp)
    target_include_directories(tato_preview PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/vendor")
    target_compile_definitions(tato_preview PRIVATE TATO_PORTABLE=1)
    set_target_properties(tato_preview PROPERTIES OUTPUT_NAME "portable" SUFFIX ".js"
        RUNTIME_OUTPUT_DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}/bin/$<CONFIG>")
    target_link_options(tato_preview PRIVATE ${tato_web_options}
        "-sENVIRONMENT=web,node" -sMODULARIZE=1 -sEXPORT_NAME=createTato -lidbfs.js
        "-sEXPORTED_RUNTIME_METHODS=callMain,ccall,FS,IDBFS,addRunDependency,removeRunDependency")
    return()
endif()

# Install a relocatable folder. The host looks beside itself for content
# unless a developer supplies an explicit project root on the command line.
install(TARGETS tato_app RUNTIME DESTINATION . COMPONENT Runtime)
install(DIRECTORY assets shaders DESTINATION . COMPONENT Runtime
    PATTERN "*.md" EXCLUDE PATTERN "*.schema.json" EXCLUDE)
install(DIRECTORY notices DESTINATION . COMPONENT Runtime)
install(FILES LICENSE THIRD_PARTY.md DESTINATION . COMPONENT Runtime)
