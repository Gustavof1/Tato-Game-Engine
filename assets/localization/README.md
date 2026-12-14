# Localization

Use the original English sentence as the key. Add one entry under `languages`
in [localization.json](localization.json) and place its UTF-8 translation file
beside the manifest. Each file maps source strings to translations under
`strings`. Missing entries display their source text.

To try [pt-BR.json](pt-BR.json), define `function start() tato.language("pt-BR") end`
in [the starter script](../scripts/main.lua) and reload with F5. Choose
`"en"` to switch back. The selected language survives reloads while listed.
For writing systems beyond the default Dear ImGui font coverage, load a
suitable licensed font and glyph ranges in `source/Platform/Window.cpp`.
