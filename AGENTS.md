# Working with Tato

This is a game development toolkit. Use the same workflow from any editor,
agent or terminal. Work in the game checkout for game requests. Keep the
template reusable, with an art-free preview and no game-specific content.
To start a new game from a template clone, use
`python tools/tato.py new ../MyGame` or add `--blank` for an empty scene.
Open the new folder before editing. [Local setup](docs/WORKFLOW.md#start-locally)
explains what gets copied. Continue existing games in their own checkout.

## Start every task

1. Read the request and [project brief](docs/PROJECT.md). Identify the current
   phase, what's already playable, and the smallest observable change that
   would answer the next design question. Respect an existing project’s phase.
2. Read only the relevant section of [authoring](docs/AUTHORING.md), the
   subsystem README and matching declarations. Search for existing features
   before adding a dependency or writing another implementation.
3. Use the shared [project script](tools/tato.py). Build, run and test your
   own changes. Run commands from the project root with Python 3.10+.
   Use `python3` on Linux or `py -3` on Windows if needed.

| Need | Command |
| --- | --- |
| Discover shapes, modules and Lua calls | `python tools/tato.py context` |
| Get one function's parameters, units and results | `python tools/tato.py context raycast` |
| Check prerequisites | `python tools/tato.py doctor` |
| Incremental native build | `python tools/tato.py build` |
| Inspect data and run quick checks | `python tools/tato.py check` |
| Exercise trusted game logic | `python tools/tato.py test` |
| Also test rendering with a display | `python tools/tato.py test --graphics` |
| Include a self-closing window and scene switch | `python tools/tato.py test --live` |
| Capture a PNG with physics outlines | `python tools/tato.py capture --colliders` |
| Play the current checkout | `python tools/tato.py run` |
| Stage a desktop release and archive | `python tools/tato.py package MyGame --archive` |

Reuse the script and the existing build tree. For script and scene edits,
iterate with F5 in the preview or add `--no-build` to test, simulate or
capture with the current binary. Rebuild after native changes. Read the
short failure summary first and open only the relevant log lines if needed.
See [setup](docs/BUILD.md).
Never claim that a check ran if the environment blocked it.

## Make the first build playable

- Start with one small, playable loop. Use primitives, flat colors, simple
  colliders where needed, plain text for essential feedback and a way to
  restart. Offer a clear goal, controls and visible success or failure.
  Skip art searches, generation, polish and paid services in this phase.
- Replace the starter [replays](tests/README.md) with examples for the new
  rules. Use a small `snapshot()` for internal state. Check feedback on
  screen with [capture](source/Tools/README.md#capture-a-frame).
- Test the loop and hand over a playable build or exact launch command.
  Describe what to try. Ask for feedback on the feel and rules, then refine
  the prototype. Record decisions and open questions in the game brief.
- When the user is ready for art, define the style and asset list. Replace
  placeholders incrementally. Preserve entity IDs, gameplay dimensions,
  controls and collision behavior. Follow [asset guidance](docs/ASSETS.md)
  for user files, free libraries, original creations or external AI tools.
  Keep credentials out of the project. Confirm rights and attribution.
  Check the playable loop again after each swap.
- A request to work on an existing feature, artwork or production game can
  start at that phase. Preserve unrelated work.

## Keep one owner per feature

| Change | Where it belongs |
| --- | --- |
| Game scenes, sounds, translations | `assets/` in the game checkout, using the [scene](assets/scene.schema.json) and [cue](source/Audio/sounds.schema.json) schemas |
| Game behavior and UI | A short `assets/scripts/main.lua` connecting separate Lua modules |
| Reusable Lua tools | [assets/scripts/tato/](assets/scripts/tato/README.md), one module per purpose, state per instance |
| Native game hooks | `app/` on target `tato_app` |
| Shared capabilities | The relevant subsystem under `source/` on `tato_engine`, with a README |
| Graphics | `source/Renderer/` and `shaders/` together |
| Inspection and automation | [source/Tools/](source/Tools/README.md), `tools/` and `tests/` |

Use the existing API first. Prefer mature libraries behind adapters for
formats, platform APIs, animation, physics and audio. Implement small
project-specific behavior directly. Before adding a library, compare
maintenance, licensing, Windows and Linux support and deployment cost.
Pin source and SHA-256 in [Dependencies.cmake](cmake/Dependencies.cmake),
credit it at the integration point and update notices, [credits](THIRD_PARTY.md)
and [setup](docs/BUILD.md). Keep vendor sources separate from engine edits.

## Finish a change

- Split parallel work by subsystem. Give one owner responsibility for
  shared interfaces, schemas and integration. Agree on units and defaults.
- Use C++17 and register new translation units in [CMakeLists.txt](CMakeLists.txt).
  Document non-obvious decisions and ownership. Match project-relative
  paths and names exactly, including case on Linux.
- Match fields across parser, defaults, schema, diagnostics and examples.
  Keep [Lua declarations](docs/tato.lua) synchronized with the
  [binding groups](source/Scripting/README.md). Use `--api` for discovery.
- Resolve entity names again after reload or despawn. Never mutate the
  scene list while iterating components or from worker threads. The global
  `tato` table is installed after script loading. Use it inside callbacks.
  Initialize in `start()` and simulate in `update(dt)` at 60 Hz.
- Add or adjust checks for the changed behavior. Review the diff for
  unrelated files. Report the tested behavior, remaining limitations and
  any design choices still open for playtesting.
