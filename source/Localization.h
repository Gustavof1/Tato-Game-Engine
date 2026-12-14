// Translate from the source string at the point of display. Each language is
// a table keyed by that string, so a missing entry always has a usable fallback.
// See assets/localization/README.md for the manifest and JSON format.
#pragma once

#include <string>
#include <vector>
#include <unordered_map>

class Localization
{
public:
    // One selectable language as declared in the manifest. `file` is empty for
    // the source language (English), which needs no translation file.
    struct LanguageInfo
    {
        std::string code;   // short id, e.g. "en", "pt-BR"
        std::string name;   // human-readable name shown in the UI dropdown
        std::string file;   // strings file name ("" => source language)
    };

    Localization() = default;

    // Load the manifest and every language's strings file. `manifestPath` is
    // the path to localization.json (e.g. "assets/localization/localization.json").
    // Returns false if the manifest could not be read; the object is still
    // usable in that case (it just behaves as English-only).
    bool Initialize(const std::string& manifestPath);

    // Re-read the manifest and all strings files from disk. Wired to the
    // engine's F5 "hot reload JSON" path so translators can edit a file and see
    // the result without restarting the game. Keeps the current language if it
    // still exists after the reload.
    bool Reload();

    // Switch the active language by code (e.g. "pt-BR"). An unknown code is
    // ignored (the current language is kept) so a stale language setting can
    // never leave the game in a broken state.
    void SetLanguage(const std::string& code);
    const std::string& GetLanguage() const { return mCurrent; }
    const std::string& GetDefaultLanguage() const { return mDefault; }

    // Every language declared in the manifest — used to populate the language
    // dropdown in the main menu.
    const std::vector<LanguageInfo>& GetLanguages() const { return mLanguages; }

    // Human-readable name for a language code, or the code itself if it is not
    // in the manifest.
    std::string GetLanguageName(const std::string& code) const;

    // True if `code` is a language declared in the manifest.
    bool HasLanguage(const std::string& code) const;

    // Translate one English source line into the active language. Returns the
    // source unchanged when the active language is the source language, when no
    // strings file maps this line, or when the mapped value is empty — so the
    // caller can ALWAYS draw the returned string safely.
    std::string Get(const std::string& source) const;

private:
    bool LoadManifest();
    void LoadLanguageFile(const LanguageInfo& lang);

    // Directory portion of mManifestPath (with trailing slash), so per-language
    // files are resolved next to the manifest.
    std::string ManifestDir() const;

    std::string mManifestPath;            // path passed to Initialize()
    std::string mCurrent = "en";          // active language code
    std::string mDefault = "en";          // source / fallback language code

    std::vector<LanguageInfo> mLanguages; // declared languages (manifest order)

    // language code -> ( English source line -> translated line )
    std::unordered_map<std::string,
                       std::unordered_map<std::string, std::string>> mTables;
};
