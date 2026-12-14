# Tato Game Engine working agreements

Gustavo compiles and tests the project. Unless he explicitly asks in the current
message, do not install a toolchain, configure, build, run the app or run tests.
Verify changes by reading the edited files, checking names, call sites, dependency
declarations and paths. State which behaviors remain unverified.

## Start here

1. Identify the target. This template ships reusable systems and a removable
   primitive preview. Put a game's content, rules, named characters, levels,
   controls, tuning and save format in the game repository made from the template.
   Do not copy game assets, saves, generated content or credentials here.
2. Read [the authoring guide](docs/AUTHORING.md) and the relevant subsystem
   README. Search for an existing owner before creating a module. Check
   [scene fields](assets/scene.schema.json), [cue fields](source/Audio/sounds.schema.json)
   and [Lua signatures](docs/tato.lua). Match paths and names exactly, including
   case on Linux. Use forward slashes from the project root.
3. Write down the expected result and affected interfaces. If multiple agents
   work together, split by subsystem and designate one owner for shared
   registration tables, schemas, CMake and integration. Exchange the signatures,
   defaults, units and failure behavior before connecting their work.

## Keep one owner per feature

| Change | Where it belongs |
| --- | --- |
| Game scene, sound bank or translations | Data under `assets/` in the game repo |
| Game behavior, animation choices or UI layout | A small `assets/scripts/main.lua` wiring separate Lua modules together |
| Reusable script helper without game concepts | [assets/scripts/tato/](assets/scripts/tato/README.md), one module per purpose, state per instance |
| Native game code | `app/` on target `tato_app` |
| Reusable native capability | Its subsystem under `source/` on `tato_engine`, with a README |
| GL resources or effects | `source/Renderer/` and `shaders/` together |
| Project inspection | [source/Tools/](source/Tools/README.md), sharing the runtime loaders |

Prefer an existing Tato function, then an existing library behind its adapter.
Use mature libraries for formats, platform APIs, animation math, simulation
and audio. Write small, explainable functions for Tato-specific composition.
Before adding a dependency, document the gap, maintenance and licensing cost,
Windows and Linux support, and how it ships. Pin source and SHA-256 in
[Dependencies.cmake](cmake/Dependencies.cmake). Credit it where used, add the
notice and update [THIRD_PARTY.md](THIRD_PARTY.md) and [setup](docs/BUILD.md).
Keep vendor files and downloaded sources separate from engine edits.

## Finish a change

- Use C++17. Register new translation units in [CMakeLists.txt](CMakeLists.txt).
  Keep platform details in adapters. Explain non-obvious choices and ownership.
- Scene format changes need a default, parser allowlist, validation, schema,
  loader diagnostics and an example. Review spawn, removal and F5 behavior.
  Put new Lua calls in the appropriate [binding group](source/Scripting/README.md)
  and synchronize declarations and docs. Keep registration as the source of
  truth for `--api`.
- Resolve entities by name after reload or despawn. Keep scene mutations out
  of component iteration and worker threads. Top-level Lua prepares definitions.
  Call `tato` only once the scene is active. Keep simulation in `update(dt)`.
- Read back the changes. Compare headers, implementations, call sites, paths,
  schema defaults and shipped files. Check the diff for unrelated files.
  Report what changed, how to use it, assumptions and what remains unverified.
  Even JSON inspection commands execute the app, so the rule above applies.
