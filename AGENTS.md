# Tato Game Engine working agreements

Gustavo compiles and tests the project. Unless he explicitly asks in the current
message, do not install a toolchain, configure, build, run the app or run tests.
Verify changes by reading the edited files, checking names, call sites, dependency
declarations and paths. State which behaviors remain unverified.

## Work from the project root

- Read [the authoring guide](docs/AUTHORING.md) and the relevant subsystem README.
  Keep a game's behavior in `assets/scripts/` or native code under `app/`.
  The reusable library lives in `source/` and GLSL in `shaders/`. Extend those
  directly when an engine feature is needed.
- Check [scene.schema.json](assets/scene.schema.json) and [tato.lua](docs/tato.lua)
  before using a field or function. Keep both files in sync with their C++ implementations.
  Use unique, case-sensitive entity names and forward-slash paths relative to the root.
- Explain non-obvious design decisions in short comments. Keep examples and README
  links current. Credit third parties at the integration point and in
  [THIRD_PARTY.md](THIRD_PARTY.md). Keep headers in `vendor/` separate from engine edits.
- Native targets use C++17. Add new translation units to the appropriate target in
  `CMakeLists.txt`. Preserve the Windows and Linux presets. Keep generated files out
  of version control. Put assets that must ship under `assets/`.
- An F5 reload replaces the scene and Lua state. Resolve references again in
  `start`. Never keep actor pointers across despawns, reloads or background work.
  A component update must not add or erase entities during iteration.
