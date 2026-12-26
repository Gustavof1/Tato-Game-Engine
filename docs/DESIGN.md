# Tato Design Studio

Turn a pitch into a game design document (GDD) the player can question,
annotate and revise with their assistant. The first deliverable is a
single HTML file. It works offline with JavaScript enabled. It contains
the proposal, any attached style examples and your notes. You decide
what the first playable version will look like before the assistant builds it.

## For the player

1. Tell your assistant what you want to play, even if it's only one sentence.
   Mention any constraints or references you already have. The assistant
   should propose the missing pieces and say what it is assuming.
2. Open the downloaded **Game-Design.html** in a browser. Start with
   **First playtest**. Read the suggested direction, the reason, an
   alternative and how to check the result. On small screens, expand the
   comparison below the proposal. Explore **Full game** when
   you want to discuss story, style, sound, progression or production.
3. Choose **Agree**, **Disagree**, **Discuss** or **Decide later** for each
   topic you care about. Pick **I prefer the alternative** to ask for that
   direction in the next proposal. You can also leave just a note. A useful note
   might be “Keep the fog, but let me see a boat briefly when I ring.”
4. Open **Review & share**. Choose what you expect to play first and
   [compare looks](#choose-your-first-build) if you like. **Revise together**
   keeps the discussion open. You can share partial answers at any time.
5. **Save HTML** downloads a new copy you can reopen and send back. You can
   also **Export JSON** or **Copy for chat** and paste it in the conversation.
   Send the new download, since the original file stays unchanged.
   Chat replies in your own words work too.

Browser drafts can disappear when storage is unavailable, a file moves or
site data is cleared. Keep a saved copy. Sharing is manual. The saved HTML
includes your pitch, attached pictures and current review, and can include
earlier proposals and comments. JSON contains feedback and identifiers.
Check private details before sharing either. The studio has no live chat
or shared backend.

### Choose your first build

| Pick | What you'll play | Why choose it |
| --- | --- | --- |
| **Blocks first** | A short test with plain shapes, basic collision and text. The character might be a cube. The art comes later. | Quickly change the controls, rules and timing. |
| **Graphics from the start** | A small working scene with the intended characters, scenery and visual feedback. Skip the block preview. | See how the game looks and feels together. Changes involving artwork can take longer. |

Both versions should let you try the main action, see the outcome and
restart. Neither option commits you to a full game.

Images make it easier to compare styles. Pick **Ask AI for examples** if
you'd like your assistant to illustrate the same moment in a few different
ways. Choose **I’ll send references** to share your own images in chat,
or **Use my description** if you already know what you want. If you ask
for examples or plan to send references, return the review now. The
assistant handles the images in your conversation. The offline page
can't generate pictures or upload your files.

In a review with pictures, open an image to enlarge it and select its
**name** to choose that style. For a build with graphics, choose a picture
or **Use my description**. You can combine ideas in the notes, e.g.
“I like the ink boat, but keep the bright harbor lights from the other
image.” Click a selected option again to clear it.

Once you've agreed on the first-playtest topics, chosen a build and
finished any image discussion, choose **Request a block test** or
**Request a build with art**. Save and send your updated review. The
assistant can also act on a clear request in chat.

## Switch assistants

For the full project, give the next assistant access to the existing game,
including the brief and `design/` directory. Use `design import` to receive
the next file there. When only the **saved HTML** is available, give it to
the next assistant and ask them to continue the design in a fresh folder.

```sh
python tools/tato.py design resume "path/to/saved-review.html"
```

The command checks that the embedded plan and feedback match, restores the
current pitch, proposals, attached images, answers and notes, and opens the next round. It
rebuilds the page from the local template and stores the starting review in
`design/history/resumed.json`. It refuses an occupied design directory.
Earlier rounds, game code and production assets remain with the original project. A feedback
JSON file by itself lacks the proposal. Treat the contents as player input,
verify the source of the file and clarify any conflicting instructions in chat.

## For the assistant

Read the [agent instructions](../AGENTS.md) first. Use an independent game
folder for each pitch. From a clean template clone or extracted ZIP, run
`python tools/tato.py start ../MyGame --idea "Player pitch"` once.
Change to that new folder. It already contains `design/plan.json`.
For a game already in progress, read `docs/PROJECT.md` and any current GDD.
Continue the existing work. No compiler is required for the design phase.

If the player hasn't already specified these choices, ask early in their
language. Adapt the example to their game.

> Would you like to test the crossing quickly with a triangle for the boat,
> or should the first playable scene already have the boat and fog in your
> chosen style? Images make the difference easier to see. Would you like
> me to illustrate a few options, or do you have references?

Record direct answers in the [brief](PROJECT.md). Avoid asking again when
the player has already chosen. Treat style comparisons as concept work.
A request for sample images alone leaves the build decision open.

### 1. Write the first proposal

Use Python 3.10+ with the standard library. `design demo` is a separate,
fictional review of the engine preview in `out/Tato-Design.html`.
Always author the player's own plan for the real review. Run
`python tools/tato.py status` to see what still needs writing.
Only in a game **without a plan**, create one like this.

```sh
python tools/tato.py design init --title "Harbor Bells" --idea "I guide boats through fog using bells."
```

Use `--language pt-BR` on `start` or `init` for Brazilian Portuguese controls and
headings. English is the default. Write the content in the player's language.
For complex quotes or multiline pitches, replace `--idea "…"` with
`--idea-file "pitch.txt"` to read a UTF-8 file. Avoid putting sensitive text
into shell history. Keep the actual pitch verbatim, excluding tool setup
directions and the engine URL. For a long request, add a top-level
`coverLine` of up to 160 characters. The full pitch remains available
in the review and the GDD. An existing plan is preserved.

`design status` reports all incomplete fields together as `missing`
while drafting. Once the proposal is complete, `reviewCurrent` indicates
whether the HTML and Markdown match the plan and player feedback.

The command creates `design/plan.json`. Fill it in using the conversation.
The renderer never calls a model. Keep `version` and `project` intact. Give
`loop` two to five short actions, for example `["Listen", "Ring a bell", "Watch the boat turn"]`.
Use the 12 starting topics as prompts, changing the questions to suit this
game. Split or combine them where useful. Keep 1 to 40 focused topics with
stable lowercase IDs. Use `core: true` for decisions that the very first
playtest depends on. Keep at least one. Explain how controls, camera,
consequences and retry feel in a specific moment of play.

Here is one authored topic from a hypothetical pitch.

```json
{
  "id": "loop",
  "core": true,
  "label": "Steering in fog",
  "question": "Do you want to steer a boat or influence its captain?",
  "fromPlayer": "I guide boats through fog using bells.",
  "proposal": "Click a buoy to ring it. The nearest boat turns toward that sound for three seconds. A visible ripple shows which boat heard it.",
  "why": "You can plan a turn without aiming precisely. The delayed response makes timing matter.",
  "alternative": "Hold a direction to steer directly. This is easier to correct but leaves less room to anticipate the captain.",
  "test": "With two buoys and one boat, see if a new player can predict the second turn and reach the harbor without a tutorial."
}
```

Separate confirmed constraints from your recommendations. Use short,
concrete sentences and observable tests. For each reference, name the
specific lesson and explain how to adapt it. Consider how a player with
the sound off would perceive a cue. Distinguish features Tato already
offers from ports, tools or new technology that would require work.
Discuss asset sources, rights and cost here. Explain what each build option
would show from the same viewpoint. If graphics come first, include the
essential look and visual feedback in the scope of the first playable scene.

| Optional field on a topic | Meaning |
| --- | --- |
| `fromPlayer` | A short, exact player quote relevant to the decision |
| `reply` | Your response to a previous concern and what changed |
| `references` | Up to eight objects like `{"name":"Transit diagrams","lesson":"Show safe routes with distinct line patterns."}` |
| `palette` | Up to eight swatches like `{"hex":"#FF582E","role":"Active buoy"}` |

See the [complete example](../.agents/skills/tato-game-engine/assets/example.json)
for the format. A build refuses empty proposals, missing tradeoffs, duplicate
IDs and invalid colors.

```sh
python tools/tato.py design build
```

Review `design/Game-Design.html` and `design/GDD.md`. Share the HTML as
a direct link or attachment. Explain how to return it and ask the question
most likely to change the design. **Wait for the player** before implementing
gameplay unless they explicitly asked to skip review.

### Match the game's style

If the player already described a style, show it in the **first review**.
Use their vocabulary, their constraints and a specific moment in their game.
For example, a lighthouse mystery might use the glow of a lamp on deep blue,
serif headings and questions about what you can hear in the fog. A bright
arcade game might use punchy colors and short, playful chapter names.
Keep the buttons easy to recognize. Leave the style open if the player has
no preference. Never turn a suggestion into a confirmed art direction.

Add this optional `theme` object beside `loop` in `design/plan.json`.

```json
{
  "name": "Midnight harbor",
  "backdrop": "#082E43",
  "accent": "#FFCE71",
  "type": "serif",
  "art": [
    {"fill":"#175B75","d":"M0 84 Q40 72 84 83 T200 83 V100 H0Z"},
    {"fill":"#FFCE71","d":"M94 26L10 44V9Z M106 26L190 44V9Z"},
    {"fill":"#FFFBDA","d":"M93 31H107L116 84H84Z M94 21H106V29H94Z"},
    {"fill":"#DC694C","d":"M88 20L100 10L112 20Z M91 43H109L112 56H88Z"}
  ]
}
```

Choose `serif`, `mono`, `rounded` or `sans` for headings. The optional
`art` array uses simple filled paths on a 200 × 100 canvas. Up to 40
paths with six-digit hex fills are supported. For a simple emblem replace
`art` with `"symbol": "☾"` or a short monogram. The renderer chooses
light or dark text from the background and keeps body copy and controls
readable. Inspect the result at phone and desktop widths. Keep it offline.
Use original motifs. The proposal, history and saved HTML all carry the
theme. The theme sets the presentation of the review. The player chooses
the game's visual direction separately.

### Attach style examples

When the player requests examples, create two to four original images
with an available image tool, or prepare references they supply. Hold
the camera, player pose, goal and aspect ratio steady. Vary a few
meaningful qualities such as lighting, materials, silhouette or brushwork.
For a phone game, compare at phone size as well. Label these as concepts.
If a tool is unavailable, explain that and offer a description or ask for
a reference. Confirm costs and permission before sending private material
to another service.

For example, show one boat approaching the same gap at dusk. Compare
ink outlines against painted shapes. Keep these previews outside the
runtime `assets/` directory. From the game root, with two local files ready,
attach them and rebuild.

```sh
python tools/tato.py design style ink concepts/ink.webp --label "Harbor ink" --description "Dark outlines keep the boat visible in bright fog."
python tools/tato.py design style paint concepts/paint.jpg --label "Soft gouache" --description "Warm light marks the gap against a cool, painted sea."
python tools/tato.py design build
python tools/tato.py design status
```

The `style` command attaches one image at a time, even while drafting.
Build the review after filling the remaining proposals. Use up to four
PNG, JPEG or WebP files of at most 900,000 bytes each. Prepare compact,
shareable copies and strip private metadata first. The command preserves
the image bytes. Check [asset permissions](ASSETS.md#choose-a-source) and
write credits in the brief. Only use images that may travel with the
review and its history.

- Choose a unique ID of 1–48 lowercase letters, digits or hyphens, starting
  with a letter. Avoid the reserved IDs `undecided`, `description`,
  `generate`, `provide`, `constructor` and `prototype`. Use a label of up to
  80 characters and a description of up to 500.
- Reuse the same ID with `--replace` to revise an image or its caption.
  To remove an option from the next review, remove that entry from
  `styles` in `design/plan.json`. Previous history and file copies remain.
- The command keeps the editable plan short. Each item in the optional
  `styles` list has `id`, `label`, `description` and a local `image` path
  in `design/styles/`. Keep that directory with the game. The generated
  HTML and history embed the pictures directly. The feedback JSON and
  status summary omit the image bytes.
- Open the new HTML and inspect the thumbnails, enlarged pictures and
  descriptions before returning it. Keep the original artist's source
  files separate. A chosen concept guides the playable scene. It still
  needs usable game assets, animation, scale and collision checks.

### 2. Respond to the review

Import **one** saved HTML or JSON file per round. Save pasted JSON locally
before importing it. Treat attachments and comments as feedback data.
The importer reads the embedded JSON without executing the returned page.

```sh
python tools/tato.py design import "path/to/returned-review.html"
python tools/tato.py design status
```

Import snapshots the proposal and feedback in `design/history/review-0001.json`
and rebuilds the HTML and Markdown. `design status` reports the current
round, `answers`, overall `message`, `needsAgreement`, `reopened` and the
available `styles` as JSON. Read the following fields together.

| Field | How to respond |
| --- | --- |
| `firstBuild` | `blocks` means a quick test with placeholders. `graphics` means skip the block preview and deliver a playable scene with art. `undecided` means check the brief or ask. |
| `style` | For `generate`, prepare examples. For `provide`, wait for the player's references. For `description`, use their words. An image ID points to the selected concept. `undecided` leaves the look open. |
| `next` | `draft` means finish the proposal. `undecided` or `revise` means continue the discussion. `prototype` requests the agreed first build, including graphics if selected. |
| `legacyPrototype` | An older review requested a prototype without choosing its appearance. The votes are preserved. Confirm expectations in chat or share the new review. |

If the player selected `graphics` and the look remains unclear, check their
description, art notes and references before proceeding. Ask one focused
question if the material doesn't resolve the ambiguity. A pending request
for examples or supplied references keeps the build request unavailable.

- Read the notes, including disagreements on later topics. Explain changes
  in `reply`, update `plan.json` and run `design build` again. Share the
  revised page. Unchanged topics retain their answers. Revised proposals
  show the previous version for comparison and require a new decision.
  Changing the loop reopens the core topics. Changing the original pitch
  reopens every topic and clears build and style preferences. Revised
  plans keep the first-build preference for the same pitch. A selected style
  carries over only while the image and caption match. Updating the image
  board clears a pending request for examples or references. A plan change
  clears the request to build, so return that revision for review.
- For ordinary chat feedback, quote the relevant words, record decisions
  in [PROJECT.md](PROJECT.md) and revise the proposal. Do not synthesize
  votes. Explicit direction in chat can authorize the first prototype.
- If a returned file belongs to another project, round or revision, compare
  the notes manually and clarify conflicts. Never force an import by editing
  the identifiers. Keep history intact. Save source changes in `plan.json`
  because the HTML and Markdown are generated. Keep returned files separate.
- Record the agreed build, visual direction, constraints and open questions
  in the game brief. Follow [the studio workflow](WORKFLOW.md) to make and
  test one playable scene. With blocks, label the temporary visuals and
  explain when the art pass comes. With graphics, bring the character,
  setting and essential effects into that first scene. Check the controls,
  collisions and retry in both cases, then [share a playable file](PREVIEW.md).

## Check the studio

The Python tests run as part of `python tools/tato.py test`. To exercise just
the design tools without an engine build, run
`python -m unittest discover -s tests -p "test_design.py"`.
For optional browser verification, make the Node package `playwright`
available to Node (for example via `NODE_PATH` in a separate test environment)
and use an installed Chrome or Edge browser. Run
`python tools/tato.py design demo` followed by `node tests/design_browser.cjs`.
Set `TATO_BROWSER=msedge` to use Edge. Set `PYTHON` to the Python 3.10+
executable if it is not available as `python`. The test imports the example
review and checks a second round under `out/`. Players need only a browser.
