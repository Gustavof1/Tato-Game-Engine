# Choose and prepare game assets

## Match the player's first build

Read the [brief](PROJECT.md) and [design review](DESIGN.md). If the look
is open, ask whether the player wants two or three AI-created examples of
the same scene, would like to send references or prefers to describe it.
Images help compare silhouettes, lighting and detail at play size.
Record what they want to keep. Keep studies separate from shippable art.

- **Blocks first.** The first playable test uses simple shapes, basic
  text and no finished art. When the player requests graphics, replace a
  representative shape and check the result before making a full set.
- **Graphics first.** Skip the block preview. Build the first playable
  scene with the selected visual treatment. Include the main subject,
  environment, interface and feedback needed for that scene. Revisions
  may involve changing both rules and artwork.

List each asset's role, dimensions, pivot, screen size or timing. Preserve
entity names and explicit collider dimensions. Default box sizes follow
the entity scale, so changing the scale can change play.

## Choose a source

| `origin` | What to record in `source` and `rights` |
| --- | --- |
| `user` | A name the supplier is comfortable publishing and the permission or license supplied with the file. |
| `library` | Creator, original item URL, applicable license version and terms link. Check each item, including free downloads. |
| `generated` | In-project procedure, generator or agent used to create the original work, plus the applicable terms for output and inputs. |
| `external-ai` | Provider, model, generation date, and applicable output and input terms. Use only authorized services and budgets. |

Keep reference material, drafts and originals outside `assets/` and `shaders/`. Ship the
optimized outputs and all necessary sidecars. Avoid uploading private assets
to external tools without permission. Keep API keys, signed URLs, private
prompts and personal information out of the checkout and credits.

## Prepare runtime files

Run `python tools/tato.py toolkit` for the [creative guides](TOOLKIT.md).
Use `python tools/tato.py media doctor` to check optional exporters.
The [media commands](MEDIA.md) turn local artwork, frame sequences, models
and audio into PNG, GLB and WAV files. You can also export directly from
your preferred editor. Check the file in Tato before repeating a conversion
across a whole set.

## Record credits with the files

Create `assets/credits.json` when the first media file is added. Start with
[the example](credits.example.json) and replace all sample values. Its
[schema](credits.schema.json) provides editor completion and required fields. Group
files under a single record only when their source, rights and credits match.
Use exact project-relative paths, including filename case and forward slashes.
Write the required credit verbatim in `attribution`. Use JSON `null` only when
no credit is required. Use optional `notes` for modifications or usage details.
Resolve uncertain permissions before including an asset in a release.

Run `python tools/tato.py media check` from the game root for credits
and sizes. The [checker](../tools/asset_manifest.py)
covers common art, model, font and audio formats, including `.bin` and `.mtl`
sidecars. It checks the declared metadata, paths, duplicates and missing credits.
An art-free project needs no manifest. List unusual media formats manually.
This offline check cannot establish ownership, evaluate terms or decode media.

## Verify the replacement

- Use [model inspection](../source/Tools/README.md) to find actual joints
  and clips. Check [supported model formats](../source/Renderer/README.md)
  and [audio formats](../source/Audio/README.md) before importing.
- Replay the same interaction and compare silhouettes, contact points and
  readability in a [playable preview](PREVIEW.md). Compare it with the
  chosen visual reference. Check the result again in each target build,
  including [desktop](BUILD.md#deploy-a-game) or [web](WEB.md).
- The runtime install copies `assets/credits.json`. Display any required
  credits in the appropriate place and include required license text, for
  example in a shipped `.txt` file. The installer excludes Markdown in `assets/`.
