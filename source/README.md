# Engine lifecycle

[Engine.h](Engine.h) is the application-facing entry point. [Engine.cpp](Engine.cpp)
connects the systems. The executable in [app/Main.cpp](../app/Main.cpp) owns
the game hooks and calls `tato::run(root, game)`. CMake links the launcher to
`Tato::Engine`. Add native game files to `tato_app` and reusable source files
to `tato_engine`.

## Frame order

1. SDL events go to [input](Platform/README.md) and Dear ImGui. The engine
   resolves queued scene changes outside simulation and rendering.
2. A replacement first loads JSON, compiles shaders, prepares visuals and
   [animators](Animation/README.md), checks joint attachments and
   [audio cues](Audio/README.md), then loads script definitions. Only then
   does the host replace bodies, sounds and actors.
   Native `start` and Lua `start` run once. An error in a callback is reported
   after activation and does not roll back the scene.
3. Each fixed tick advances existing [particles](Components/Particles/README.md),
   runs native `update` then Lua `update`, advances each actor's components,
   animation and sprite sheet, then steps Jolt physics.
   A maximum of 0.1 seconds of wall time is accumulated per
   frame to limit catch-up. Input edges clear after each tick.
4. Audio follows the camera. The renderer draws optional sun shadows, the
   3D world, postprocessing and sprites.
   Native `draw` and Lua `draw` submit overlays, then the inspector and
   ImGui finish the frame. The window swaps buffers. See [diagnostics](Tools/README.md)
   for the timing and draw counters.
5. On exit, physics detaches its bodies, scripts and GPU resources are released,
   and the window closes last.

## Native example

This class can go above `main` in the launcher. Replace `tato::Game game;`
with `PreviewHooks game;` there. Each update resolves the named actor again
so a script can remove it safely. To try this isolated example, omit the
scene's `script` field. The starter Lua controller writes velocity each
tick. Keep one owner for movement. The [headless tools](Tools/README.md)
exercise the Lua controller and skip custom game subclasses.

```cpp
class PreviewHooks final : public tato::Game
{
public:
    void update(tato::Context& context, float) override
    {
        auto* item = context.scene.find("preview");
        if (item && context.input.pressed("Space"))
            context.physics.setVelocity(item->actor, Vector3(0, 4.5f, 0));
    }
};
```

Use `context.nextScene = "assets/level2.json";` to request another scene or
`context.quit = true;` to exit. A successful reload invalidates scene references.
Store long-lived game state on your `Game` subclass. Use [storage](Storage/README.md)
for data that must survive application restarts. Keep edits to the entity
list outside component iteration. Calling `Scene::remove` destroys the actor
immediately. See [actor ownership](Actors/README.md) and [components](Components/README.md).

The [GLM wrapper](Math.h) sets handedness before the first GLM include.
Use it in new translation units. See the [rendering guide](Renderer/README.md)
for coordinate systems and [physics](Components/Physics/README.md) for body scaling.
