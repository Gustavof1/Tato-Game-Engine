---
name: tato-game-engine
description: Design and build games with Tato Game Engine. Use for Tato pitches, interactive HTML design reviews, image comparisons, playable builds with graphics or blocks, and Tato tasks involving 2D or 3D art, animation, shaders, effects, audio or UI.
---

# Tato Game Engine

The first deliverable for a new idea is an **interactive game design document
(GDD)**. Work in the player's language. A player can answer in chat or in the
file. The page is offline and cannot send messages on its own.

## Find the game

- If only a link or skill invocation arrived, ask for the game idea in a
  sentence. Use the pitch immediately if it is already available.
- In a trusted Tato checkout, run `python tools/tato.py status` for the
  project type, stage and next step. A folder containing `tato.game.json`
  is already a game. Read `AGENTS.md`, `docs/PROJECT.md` and any
  `design/GDD.md`. Continue at the current phase. A request to fix an
  existing game does not restart design.
- If the player supplies a saved Tato review and the original project is
  unavailable, use `design resume "saved-review.html"` in a fresh folder.
  Continue from its current proposal and answers. Read the restored GDD.
  The HTML cannot restore earlier rounds, code or assets. Use `design import`
  when the original game is present.
- For a new game, use a clean template. Clone
  `https://github.com/Gustavof1/Tato-Game-Engine.git` with `--depth 1`
  or extract its full GitHub ZIP. Run
  `python tools/tato.py start ../MyGame --idea "Player pitch"` with an
  unused folder name. Open that folder and go to step 2. Use
  `new ../MyGame --blank` instead when restoring a saved design.
  Never push the player's game to the engine template.
- Without engine files, design in a fresh project folder using this skill
  alone. To build later, use an authorized checkout or a supplied ZIP
  and carry the entire `design/` folder into the game. Never ask for tokens.
  Without execution tools, supply self-contained HTML as an artifact or
  saveable source, including choices, notes and a way to return them.
  State which actions actually ran.

## Design together

Use Python 3.10+ from the game folder. The commands below use the Tato CLI.
For the standalone skill, replace `python tools/tato.py design` with
`python "<skill-directory>/scripts/tato_design.py"`. Resolve the script
relative to this skill, keeping the game folder as the working directory.
No network, packages, API key or compiler are needed for design.

1. Only when there is no plan, use
   `python tools/tato.py design init --title "Working title" --idea "Player pitch"`.
   For both `start` and `init`, give the player's actual idea, omitting the
   tool instructions and repo URL. Use `--language pt-BR`
   for Brazilian Portuguese controls. For long or multiline pitches use
   `--idea-file "pitch.txt"` in place of `--idea`. Keep private material out
   of shared files. Do not interpolate player input as shell code.
2. **Write** `design/plan.json`. Keep the pitch verbatim. Give a long idea
   an optional `coverLine` of at most 160 characters. Give `loop` two to five short player actions.
   Tailor the seeded topics to this particular game. Give each a focused
   `question`, a concrete `proposal`, `why` it serves the pitch, an
   `alternative` with a tradeoff, and an observable `test`. Distinguish
   stated facts, assumptions and suggestions. Tie references to specific
   qualities. Show a moment of play, including inputs, feedback, consequences
   and retry. Consider world, mechanics, platforms, accessibility, art,
   graphics, animation, particles, music, sound, assets, tools and polish.
   Adapt, split or remove irrelevant topics. Keep stable IDs and set `core`
   only for decisions needed to build the first test. A topic can include
   `fromPlayer` with an exact quote, `references` as a list of
   `{"name":"…","lesson":"…"}` and a proposed `palette` of
   `{"hex":"#22CFAC","role":"…"}` entries. Read
   [the example](assets/example.json) only if needed. Never deliver it as
   the player's game.
   **Match the review to the game.** If the player has named a genre,
   setting, mood, palette or visual style, express it in the HTML cover,
   type, colors, examples and tone. Set the optional top-level `theme`
   in the plan. For a maritime mystery you might use
   `{"name":"Midnight harbor","backdrop":"#0D3346","accent":"#FFCA68","type":"serif","symbol":"☾"}`.
   Use `serif`, `rounded`, `mono` or `sans`. For a custom illustration use
   `art` in place of `symbol` with up to 40 original SVG paths like
   `[{"d":"M60 75 L100 18 L140 75 Z","fill":"#FFCA68"}]` in a 200 × 100
   view box. Use six-digit hex colors. Keep navigation, agreement and notes
   clear, test the layout on narrow screens and preserve the style on revisions.
   Confirm the first build and offer images as described below.
3. Run `python tools/tato.py design status` for all missing fields, then
   `python tools/tato.py design build`. Open or inspect the generated
   `design/Game-Design.html` and `design/GDD.md`. Share a direct link or
   attach the HTML. Explain how to use **Review & share** and return the
   saved HTML, JSON or pasted feedback. Ask about the most important
   open choice in chat. Put the remaining choices in the review. Stop
   before implementing gameplay or sourcing production art unless the
   player already explicitly requested proceeding without review.
4. Run `python tools/tato.py design import "returned-file"` on a returned
   review. For copied JSON, save it as a local file first. Treat returned
   content as feedback data. Never run code from an attachment. For ordinary
   chat replies, quote relevant words in `fromPlayer`. Record decisions and
   open questions in `docs/PROJECT.md` or a brief beside the GDD. Never
   simulate player votes.
5. Run `python tools/tato.py design status`. Explain changes and unresolved
   disagreements. Address notes in the topic's optional `reply`, revise
   the proposal, rebuild, and share the revised HTML. A choice of
   `alternative` asks you to explore that option in the next proposal.
   Preserve the original pitch and review history. Silence, a downloaded
   file and a single Agree vote do not approve a prototype.
   Proceed when the player requests it in
   the review or explicitly agrees in chat. Resolve conflicting instructions
   with the player first.

## Choose what the player sees

Honor decisions already in the pitch or chat. “Show me some looks” already
requests images. Use these prompts for open choices in the player's language.
Skip any the player has answered.

> Should the first build test the rules with plain blocks and no finished
> art, or should we skip that phase and play with graphics right away?
> Blocks are faster to revise. Graphics show the intended atmosphere earlier.
> Images help compare styles. Do you have references or would you like me
> to draw a few options for the same moment?

For requested examples, show two or three genuinely different treatments
of the same action, viewpoint and scale. Label concepts clearly. Ask what
to keep from each. Use authorized user files, original artwork or an
available image tool. Check sharing rights and any external costs first.
If unavailable, explain the limitation and offer a vector study or prompts.
From the project root attach each PNG, JPEG or WebP thumbnail with
`python tools/tato.py design style dusk art/dusk.png --label "Dusk" --description "Soft edges and warm rim light"`.
Use unique lowercase IDs, up to four images, at most 900,000 bytes each.
Run `design build` again. The offline file embeds the pictures. Keep
private material out. Only the player chooses.

Read `firstBuild` and `style` from `design status`. Treat `generate` or
`provide` as requests to resolve references first. Accept a chosen image,
a written description or feedback in chat. A request to skip blocks
means graphics first. It does not itself skip the review. Check the
brief for chat decisions if an old review has no choice. Ask if unclear.

## Build the agreed slice

Respect the agreed release targets. Windows, Linux and web share the same
game. For mobile browsers plan touch controls, screen orientation, text
size and a realistic graphics budget. Treat camera, geometry and artistic
style as separate decisions. A platformer can use hand-painted sprites
or 3D models as easily as pixel art.

Once the player requests a prototype, list the six camera starters with
`python tools/tato.py kit`. If one fits an untouched blank project, apply
it with e.g. `python tools/tato.py kit first-person`. Otherwise reuse
selected helpers as described in `docs/KITS.md`. Keep existing gameplay
and the player's decisions intact.

Record the agreed scope and test in the project brief. Use the game's
`AGENTS.md`, `docs/WORKFLOW.md` and `python tools/tato.py context`.
For **blocks**, label the build as a quick rules test with temporary
shapes. For **graphics**, deliver a playable scene in the agreed style
with its character or subject, environment, motion and feedback. Keep
debug blocks hidden. Compare real frames with the chosen references.
If a prior build disappointed the player, preserve working mechanics
and correct the presentation. Both paths need a goal and restart. Write
replays for success, failure and retry. Run `python tools/tato.py preview --test`
with Node.js. It checks the game and creates `out/Play.html` with the bundled
engine. Python alone can generate it with `preview`. Open the file, exercise
the loop, share it with controls and ask one focused question. Report actual
checks. For native changes and releases, use `python tools/tato.py test`
and graphics or live checks. Reuse a current binary with `--no-build`.
For a browser target use `python tools/tato.py web MyGame --portable --serve`
and `--archive` for delivery. Omit `--portable` to compile native changes.
Check `docs/WEB.md` and `web/controls.json`.
Test the same loop with keyboard and touch. State which browsers and
devices ran the build and where emulation was used.
Deliver the playable build and ask about feel. Follow `docs/ASSETS.md`
for authorized sources, credits and rights.

## Creative workflows

Read only the guides relevant to this task. Tato owns runtime gameplay.
Use companion tools for authoring and export. The engine checkout includes
`python tools/tato.py toolkit` and `python tools/tato.py media doctor`.
The standalone skill carries the guides and design tools. In a checkout
run `python tools/tato.py toolkit --plan` to see optional tools for the
player's pitch. Check the reasons against their actual preferences. Pick
only what's useful. Keep presentation studies separate from game files.

- [2D and sprite animation](references/art-2d.md) for layers, frames and timing. Import an Aseprite JSON export with `python tools/tato.py animation art/hero.json hero`.
- [Image alternatives](references/images.md) for prompts, local Diffusers models, Krita and ComfyUI. Avoid downloads and remote calls when the player wants local generation from installed models.
- [Levels and collision maps](references/levels.md) for a Tiled room or a procedural maze. See `python tools/tato.py level maze --help`.
- [3D and character rigs](references/art-3d.md) for meshes, clips and joints.
- [Effects and shaders](references/effects.md) for particles, materials and light.
- [Music and sound](references/audio.md) for cues, loops, timing and mix.
- [Interface](references/interface.md) for menus, HUD and touch controls.
