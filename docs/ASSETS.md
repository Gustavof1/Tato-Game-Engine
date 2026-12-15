# From a playable prototype to game assets

Keep the first playtest art-free. Use primitive visuals, simple colliders and
plain text until feedback settles the controls, camera, timing and scale.
In the game repository, list the roles that need art or sound. For each one,
record its dimensions, pivot, screen size or timing, then replace one placeholder
at a time. Preserve entity names and explicit collider dimensions. Default box
sizes follow the entity scale, so changing the scale can change play.

## Choose a source

| `origin` | What to record in `source` and `rights` |
| --- | --- |
| `user` | A name the supplier is comfortable publishing and the permission or license supplied with the file. |
| `library` | Creator, original item URL, applicable license version and terms link. Check each item, including free downloads. |
| `generated` | In-project procedure, generator or agent used to create the original work, plus the applicable terms for output and inputs. |
| `external-ai` | Provider, model, generation date, and applicable output and input terms. Use only authorized services and budgets. |

Keep reference material, drafts and originals outside `assets/`. Ship the
optimized outputs and all necessary sidecars. Avoid uploading private assets
to external tools without permission. Keep API keys, signed URLs, private
prompts and personal information out of the checkout and credits.

## Record credits with the files

Create `assets/credits.json` when the first media file is added. Start with
[the example](credits.example.json) and replace all sample values. Its
[schema](credits.schema.json) provides editor completion and required fields. Group
files under a single record only when their source, rights and credits match.
Use exact project-relative paths, including filename case and forward slashes.
Write the required credit verbatim in `attribution`. Use JSON `null` only when
no credit is required. Use optional `notes` for modifications or usage details.
Resolve uncertain permissions before including an asset in a release.

Run `python tools/tato.py check` from the root. The [checker](../tools/asset_manifest.py)
covers common art, model, font and audio formats, including `.bin` and `.mtl`
sidecars. It checks the declared metadata, paths, duplicates and missing credits.
An art-free project needs no manifest. List unusual media formats manually.
This offline check cannot establish ownership, evaluate terms or decode media.

## Verify the replacement

- Use [model inspection](../source/Tools/README.md) to find actual joints
  and clips. Check [supported model formats](../source/Renderer/README.md)
  and [audio formats](../source/Audio/README.md) before importing.
- Replay the same interaction and compare silhouettes, contact points and
  readability. Check the result again in the [installed build](BUILD.md#deploy-a-game).
- The runtime install copies `assets/credits.json`. Display any required
  credits in the appropriate place and include required license text, for
  example in a shipped `.txt` file. The installer excludes Markdown in `assets/`.
