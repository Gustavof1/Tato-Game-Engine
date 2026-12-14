// ============================================================================
// Localization.cpp — see Localization.h for the full explanation of the design
// ("the English text is the key", per-language JSON files, English fallback).
// ============================================================================

#include "Localization.h"
#include "Json.h"          // vendored nlohmann/json (see source/Json.h)

#include <SDL.h>           // SDL_Log — matches the rest of the engine's logging
#include <fstream>
#include <filesystem>

// ----------------------------------------------------------------------------
// Initialize / Reload
// ----------------------------------------------------------------------------

bool Localization::Initialize(const std::string& manifestPath)
{
    mManifestPath = manifestPath;
    return Reload();
}

bool Localization::Reload()
{
    // Remember which language was active so we can restore it after reloading
    // (the player should not be bumped back to English just because a
    // translator edited a file and the game hot-reloaded).
    const std::string previous = mCurrent;

    mLanguages.clear();
    mTables.clear();

    if (!LoadManifest())
    {
        // No manifest => behave as an English-only game. Get() will simply
        // return every source string unchanged.
        mLanguages.push_back({ "en", "English", "" });
        mDefault = "en";
        mCurrent = "en";
        return false;
    }

    // Load each language's strings file (the source language has none).
    for (const LanguageInfo& lang : mLanguages)
        LoadLanguageFile(lang);

    // Restore the previously active language if it still exists; otherwise fall
    // back to the manifest's default.
    mCurrent = HasLanguage(previous) ? previous : mDefault;
    return true;
}

// ----------------------------------------------------------------------------
// Manifest (the list of languages)
// ----------------------------------------------------------------------------

bool Localization::LoadManifest()
{
    std::ifstream f(std::filesystem::u8path(mManifestPath));
    if (!f.is_open())
    {
        SDL_Log("Localization: manifest not found at %s", mManifestPath.c_str());
        return false;
    }

    nlohmann::json doc;
    try
    {
        doc = nlohmann::json::parse(f);
    }
    catch (const std::exception& e)
    {
        SDL_Log("Localization: parse error in %s — %s",
                mManifestPath.c_str(), e.what());
        return false;
    }

    // A translator may save an incomplete object during F5. Validate types
    // before value() so malformed metadata cannot abort the main loop.
    if (!doc.is_object() || (doc.contains("defaultLanguage") && !doc["defaultLanguage"].is_string()))
        return false;
    mDefault = doc.value("defaultLanguage", std::string("en"));

    if (doc.contains("languages") && doc["languages"].is_array())
    {
        for (const auto& l : doc["languages"])
        {
            if (!l.is_object() || !l.contains("code") || !l["code"].is_string()
                || (l.contains("name") && !l["name"].is_string())
                || (l.contains("file") && !l["file"].is_string()))
                continue;
            LanguageInfo info;
            info.code = l.value("code", std::string(""));
            info.name = l.value("name", info.code);
            info.file = l.value("file", std::string(""));
            if (!info.code.empty())
                mLanguages.push_back(info);
        }
    }

    if (mLanguages.empty())
    {
        SDL_Log("Localization: manifest %s declared no languages",
                mManifestPath.c_str());
        return false;
    }

    // Guarantee the default language is one we actually know about; if not,
    // adopt the first declared language as the default so the game still works.
    if (!HasLanguage(mDefault))
        mDefault = mLanguages.front().code;

    SDL_Log("Localization: loaded %zu language(s); default = %s",
            mLanguages.size(), mDefault.c_str());
    return true;
}

// ----------------------------------------------------------------------------
// Per-language strings file
// ----------------------------------------------------------------------------

void Localization::LoadLanguageFile(const LanguageInfo& lang)
{
    // The source language (and any language whose "file" is blank) carries no
    // translation table — Get() returns the original English for it.
    if (lang.file.empty())
        return;

    const std::string path = ManifestDir() + lang.file;

    std::ifstream f(std::filesystem::u8path(path));
    if (!f.is_open())
    {
        SDL_Log("Localization: strings file for '%s' not found at %s",
                lang.code.c_str(), path.c_str());
        return;
    }

    nlohmann::json doc;
    try
    {
        doc = nlohmann::json::parse(f);
    }
    catch (const std::exception& e)
    {
        SDL_Log("Localization: parse error in %s — %s", path.c_str(), e.what());
        return;
    }

    // The real translations live under "strings" so the file can also carry
    // documentation/metadata keys (e.g. "_doc") at the top level without them
    // being mistaken for translatable text.
    const nlohmann::json& strings =
        doc.contains("strings") ? doc["strings"] : doc;

    if (!strings.is_object())
    {
        SDL_Log("Localization: '%s' strings block is not an object (%s)",
                lang.code.c_str(), path.c_str());
        return;
    }

    auto& table = mTables[lang.code];
    for (auto it = strings.begin(); it != strings.end(); ++it)
    {
        // Skip documentation keys (anything starting with '_') and any
        // non-string value, so a malformed entry can't crash the load.
        if (!it.key().empty() && it.key()[0] == '_') continue;
        if (!it.value().is_string())                 continue;
        table[it.key()] = it.value().get<std::string>();
    }

    SDL_Log("Localization: '%s' loaded %zu string(s) from %s",
            lang.code.c_str(), table.size(), path.c_str());
}

// ----------------------------------------------------------------------------
// Language selection / queries
// ----------------------------------------------------------------------------

void Localization::SetLanguage(const std::string& code)
{
    if (!HasLanguage(code))
    {
        SDL_Log("Localization: ignoring unknown language code '%s'", code.c_str());
        return;
    }
    mCurrent = code;
    SDL_Log("Localization: active language set to '%s'", code.c_str());
}

bool Localization::HasLanguage(const std::string& code) const
{
    for (const LanguageInfo& l : mLanguages)
        if (l.code == code)
            return true;
    return false;
}

std::string Localization::GetLanguageName(const std::string& code) const
{
    for (const LanguageInfo& l : mLanguages)
        if (l.code == code)
            return l.name;
    return code;
}

// ----------------------------------------------------------------------------
// The translation lookup itself
// ----------------------------------------------------------------------------

std::string Localization::Get(const std::string& source) const
{
    // Source language => no translation needed, return the original text.
    if (mCurrent == mDefault)
        return source;

    // Find the active language's table.
    auto tableIt = mTables.find(mCurrent);
    if (tableIt == mTables.end())
        return source;   // language declared but has no (loaded) strings file

    // Find this specific line.
    auto strIt = tableIt->second.find(source);
    if (strIt == tableIt->second.end() || strIt->second.empty())
        return source;   // untranslated line => fall back to English

    return strIt->second;
}

// ----------------------------------------------------------------------------
// Helpers
// ----------------------------------------------------------------------------

std::string Localization::ManifestDir() const
{
    const auto slash = mManifestPath.find_last_of("/\\");
    if (slash == std::string::npos)
        return std::string();             // manifest in the current directory
    return mManifestPath.substr(0, slash + 1);
}
