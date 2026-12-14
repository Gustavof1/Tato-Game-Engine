#pragma once
// ---------------------------------------------------------------------------
// Json.h
//
// Thin wrapper around the vendored nlohmann/json single-header library.
// The full library lives at vendor/nlohmann/json.hpp (~25 000 lines) so that
// 3rd-party code stays out of source/. The CMakeLists.txt adds
// vendor/ to the private include path so engine code can use nlohmann::json.
//
// Reference:
//   Lohmann, N. (2022). JSON for Modern C++ (version 3.11.2).
//   MIT License. https://github.com/nlohmann/json
// ---------------------------------------------------------------------------
#include <nlohmann/json.hpp>
