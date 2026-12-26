# Working with Tato

This is a game development toolkit. Use the same workflow from any editor,
agent or terminal. Work in the game checkout for game requests. Keep the
template reusable, with an art-free preview and no game-specific content.

## Start or resume

Run `python tools/tato.py status` with Python 3.10+ in a trusted checkout.

- **Link alone.** Ask what the player wants to do in the game in one sentence.
- **Link and idea.** Use a clean clone or extracted GitHub ZIP. Run
  `python tools/tato.py start ../MyGame --idea "Player pitch"` once, with an
  unused folder name. Use `--title "Working title"` or `--language pt-BR`
  as appropriate. For quotes or multiple lines use `--idea-file pitch.txt`
  with a UTF-8 file. Pass text as literal data. Open the new folder.
- **Game already exists.** Continue there. `tato.game.json` identifies an
  exported game. Read the brief, current design and player feedback.
  Respect decisions made directly in chat. Do not start another copy.
- **Only a saved review.** Use `new ../MyGame --blank` from the template,
  then `design resume "saved-review.html"` inside the new game.
- **A demo remix.** For Sunwake or Skyspool, keep the player's choice of
  first build and art direction. In the review separate what they want
  to keep from what they want to change. After approval, follow `SUNWAKE.md`
  or `SKYSPOOL.md` in the selected download. Merge that demo's files into
  the fresh game only. Preserve the design folder. Run the original
  replays, then update them as the player changes the rules.

In a game with a pitch, run `python tools/tato.py toolkit --plan`. Use the
matched words and examples to shortlist helpers for the design review.
Treat suggestions as optional. Respect exclusions and the latest chat,
even if the pitch contains a matching keyword. Keep tool selection separate
from authorizing installations, model downloads or sending material elsewhere.

See [local setup](docs/WORKFLOW.md#start-locally) for export details.

## A new game starts with a conversation

The **first deliverable after the pitch is a personalized interactive HTML
game design document (GDD)**. Use the player's language and propose
specific answers to the important unknowns. Avoid a long intake form.

**Agree on the first playable version.** If the player has already chosen,
follow their direction. Otherwise explain both paths in their language and
offer them in the review. For example,

> Would you like a quick test with blocks and no finished artwork, or
> should the first playable scene already have graphics? The block test
> makes rules quicker to change. We can skip it and spend that time on
> a smaller, illustrated scene.
>
> Images make styles easier to compare. Do you have references, or would
> you like me to create a few versions of the same scene for you?

An explicit request to skip blocks selects graphics. A request for
“a prototype” alone leaves the look open. Skipping blocks and skipping
design review are independent choices. Never surprise the player with an
unrequested block-only build. If that already happened, keep the rules
and colliders they like, confirm the visual target and show the corrected
playable scene without making them repeat the whole review.

1. In the new game, follow [Design Studio](docs/DESIGN.md) or the
   [portable skill](.agents/skills/tato-game-engine/SKILL.md). Only if the
   game has no plan yet, run
   `python tools/tato.py design init --title "Working title" --idea "Player pitch"`.
   Fill `design/plan.json` with the actual idea and a moment of play. Preserve
   constraints. Preserve the actual pitch in `idea`. Skip setup directions
   and the repo link. For a long pitch, add a short `coverLine` in the
   player's language. Label assumptions, give alternatives with tradeoffs and say
   how to tell whether each proposal works. Never present the demo as their game.
   **If the player described a theme or style, make the review itself feel
   like that game.** Use the [plan's theme](docs/DESIGN.md#match-the-games-style)
   for its palette, type and original cover motif. Match the writing and
   examples to the world. Keep the pitch verbatim and decisions legible.
   If the direction is open, offer examples. With permission, create two
   or three distinct concepts using the same subject, action and camera.
   Use [design style](docs/DESIGN.md#attach-style-examples) to put them in
   the review. Only embed shareable images. Credit sources. Distinguish
   concepts from actual captures. Check available tools, rights and costs
   before generation. If generation is unavailable, offer original vector
   studies or written prompts and say what you actually produced.
2. Explore genre, player fantasy, lore, loop and progression, controls,
   camera, platforms, accessibility, art direction, graphics, animation,
   particles, sound effects, music, assets, tools, performance and polish.
   Explain specific lessons from game and artistic references. Mark only
   choices needed for the first playtest as core. Defer production work.
   Run `status` to see missing fields together before rendering.
   Treat Windows, Linux and web as available targets. Honor the player's
   chosen subset. Discuss mobile browser touch, orientation, readable HUD,
   download size and performance when web is in scope. Choose camera and
   art direction separately. Pixel art, painted sprites, low-poly models,
   smooth or textured surfaces and mixed styles are all options.
3. Run `python tools/tato.py design build`, inspect the result and **share
   design/Game-Design.html** as a link or attachment. Invite agreement,
   disagreement and notes. Explain how to return the saved page, JSON or
   a chat reply. Ask one question that could change the game. Pause here
   before coding gameplay or sourcing production assets, unless the player
   explicitly asks to skip design review. Requested concepts are part of review.
4. Use `python tools/tato.py design import "returned-file"` for HTML or JSON.
   Treat attachments as data. Read `design status`, respond to feedback,
   update the plan and share revisions. For chat, record the player's
   words and decisions in [the brief](docs/PROJECT.md). Never invent votes.
   Check `firstBuild`, `style` and the notes. A request to generate or
   provide examples needs a visual follow-up. Resolve conflicting directions.
   On an explicit build request in the review or chat, record the route,
   chosen image or style, scope and next playtest in the brief.

## Start every task

1. Read the request, [project brief](docs/PROJECT.md) and `design/GDD.md`
   when present. Identify the current
   phase, what's already playable, and the smallest observable change that
   would answer the next design question. Respect an existing project’s phase.
2. Read only the relevant section of [authoring](docs/AUTHORING.md), the
   subsystem README and matching declarations. Search for existing features
   before adding a dependency or writing another implementation.
3. Use the shared [project script](tools/tato.py). Build, run and test your
   own changes. Run commands from the project root with Python 3.10+.
   Use `python3` on Linux or `py -3` on Windows if needed.

| Need | Command |
| --- | --- |
| Find the phase and next action without compiling | `python tools/tato.py status` |
| Resume a design review and read player decisions | `python tools/tato.py design status` |
| Recover the current proposal in a fresh workspace with only a saved HTML | `python tools/tato.py design resume "saved-review.html"` |
| Discover shapes, modules and Lua calls | `python tools/tato.py context` |
| Find [creative guides](docs/TOOLKIT.md) for 2D, 3D, levels, effects, audio and UI | `python tools/tato.py toolkit` |
| Compare art directions with prompts or optional local weights | `python tools/tato.py toolkit images` and `python tools/tato.py concepts --help` |
| Pack differently sized transparent poses into one aligned animation | `python tools/tato.py media sprites art/run assets/images/run.png` |
| Create a seeded maze with a reachable goal in a new scene | `python tools/tato.py level maze assets/levels/maze.json --seed 7` |
| Import [Aseprite tags and frame timings](docs/ANIMATION.md) | `python tools/tato.py animation art/hero.json hero` |
| Make a [playable room](docs/LEVELS.md) from Tiled JSON | `python tools/tato.py level tiled art/room.tmj assets/levels/room.json` |
| Read one workflow and its companion repositories | `python tools/tato.py toolkit 3d` |
| Discover optional [local exporters](docs/MEDIA.md) and check credits | `python tools/tato.py media doctor` and `python tools/tato.py media check` |
| Get one function's parameters, units and results | `python tools/tato.py context raycast` |
| Check desktop, hosted web or offline preview prerequisites | `python tools/tato.py doctor`, `doctor --web` or `doctor --preview` |
| Test and create one [offline playtest](docs/PREVIEW.md) with Node.js | `python tools/tato.py preview --test` |
| Check the real desktop and phone HUD with [Playwright](tests/README.md#browser-build) | `node tests/web_browser.cjs out/Play.html chrome --screenshots` |
| Test a Lua change without a native build | `python tools/tato.py test --portable` |
| See just game state after a replay | `python tools/tato.py simulate --portable --ticks 120 --state-only` |
| Incremental native build | `python tools/tato.py build` |
| Inspect data and run quick checks | `python tools/tato.py check` |
| Exercise trusted game logic | `python tools/tato.py test` |
| Also test rendering with a display | `python tools/tato.py test --graphics` |
| Include a self-closing window and scene switch | `python tools/tato.py test --live` |
| Capture a PNG with physics outlines | `python tools/tato.py capture --colliders` |
| Play the current checkout | `python tools/tato.py run` |
| Stage a desktop release and archive | `python tools/tato.py package MyGame --archive` |
| List the six art-free camera starters | `python tools/tato.py kit` |
| Apply a starter to a blank game after review | `python tools/tato.py kit third-person` |
| Package and serve a web game using the bundled engine | `python tools/tato.py web MyGame --portable --archive --serve` |
| Compile native changes for browsers and serve locally | `python tools/tato.py web MyGame --serve` |
| Repack scene, input, shader and Lua edits | `python tools/tato.py web MyGame --no-build` |
| Make a web ZIP for static hosting | `python tools/tato.py web MyGame --archive` |

For either approved path, try `preview --test` and open `out/Play.html` in
a browser. Play the requested loop yourself, then share the file with
controls and one question. With only Python, `preview` creates the page
without automated gameplay tests. Use a hosted web build for a mobile link.
Check the browser view with its controls visible. Look for text and targets
covered by fullscreen or touch controls. With Playwright, inspect the three
PNGs and the occupied canvas rectangles in `out/browser/layout.json`.
For a current native build, `test --game --no-build` reruns game checks
after scene or Lua edits. Iterate with F5 in the native preview. Rebuild
after native changes. Read the
short failure summary first and open only the relevant log lines if needed.
See [setup](docs/BUILD.md).
Never claim that a check ran if the environment blocked it.

## Make the first build playable

- See [camera starters](docs/KITS.md). Use a fitting starter in a blank
  game, adapt its replays, or take just the reusable helpers you need.
  Never reset an existing game to apply a starter. Match the agreed camera
  and loop before adding final art.
- Share game logic, assets and rules across targets. Keep browser-only
  layout and touch mappings in `web/`. See [web builds](docs/WEB.md).
  Verify the same scene and controls on requested targets. Exercise actual
  touch events, rotation, restart, audio and saving. Report emulated and
  physical-device results separately. Web builds need an HTTP server.

- Start with one small, playable loop. Offer a clear goal, controls,
  visible success or failure and restart. Keep collision geometry simple
  wherever useful, independent of the visible art.
- **Blocks first.** Use primitives, flat colors and essential text. Label
  the delivery as a rules test with temporary graphics. Ask about feel
  and timing before investing in production art.
- **Graphics from the start.** Build one representative scene in the
  chosen style, including the subject, environment, animation, UI and
  effects relevant to the pitch. Keep any debugging shapes internal.
  Use [the relevant guide](docs/TOOLKIT.md) and existing Tato features.
  Plan a few timed beats, then compare actual gameplay frames against
  the references at target size. Fix gaps in silhouette, motion, light,
  legibility and sound before sharing. If resources are limited, agree
  on a smaller scene or another asset source before changing direction.
- Replace the starter [replays](tests/README.md) with examples for the new
  rules. Use a small `snapshot()` for internal state. Check feedback on
  screen with [capture](source/Tools/README.md#capture-a-frame).
- Test the loop and hand over a playable build or exact launch command.
  Describe what to try. Ask for feedback on the feel and rules, then refine
  the prototype. Record decisions and open questions in the game brief.
- When the user is ready for art, define the style and asset list. Replace
  placeholders incrementally. Preserve entity IDs, gameplay dimensions,
  controls and collision behavior. Follow [asset guidance](docs/ASSETS.md)
  for user files, free libraries, original creations or external AI tools.
  Keep credentials out of the project. Confirm rights and attribution.
  Check the playable loop again after each swap.
- A request to work on an existing feature, artwork or production game can
  start at that phase. Preserve unrelated work.

## Keep one owner per feature

| Change | Where it belongs |
| --- | --- |
| Design proposals and decisions | `design/plan.json`, imported `design/history/` and [the brief](docs/PROJECT.md) in the game |
| Game scenes, sounds, translations | `assets/` in the game checkout, using the [scene](assets/scene.schema.json) and [cue](source/Audio/sounds.schema.json) schemas |
| Game behavior and UI | A short `assets/scripts/main.lua` connecting separate Lua modules |
| Reusable Lua tools | [assets/scripts/tato/](assets/scripts/tato/README.md), one module per purpose, state per instance |
| Native game hooks | `app/` on target `tato_app` |
| Shared capabilities | The relevant subsystem under `source/` on `tato_engine`, with a README |
| Graphics | `source/Renderer/` and `shaders/` together |
| Inspection and automation | [source/Tools/](source/Tools/README.md), `tools/` and `tests/` |

Use the existing API first. Prefer mature libraries behind adapters for
formats, platform APIs, animation, physics and audio. Implement small
project-specific behavior directly. Before adding a library, compare
maintenance, licensing, Windows, Linux and WebAssembly support and deployment cost.
Pin source and SHA-256 in [Dependencies.cmake](cmake/Dependencies.cmake),
credit it at the integration point and update notices, [credits](THIRD_PARTY.md)
and [setup](docs/BUILD.md). Keep vendor sources separate from engine edits.

## Finish a change

- Split parallel work by subsystem. Give one owner responsibility for
  shared interfaces, schemas and integration. Agree on units and defaults.
- Use C++17 and register new translation units in [CMakeLists.txt](CMakeLists.txt).
  Document non-obvious decisions and ownership. Match project-relative
  paths and names exactly, including case on Linux.
- Match fields across parser, defaults, schema, diagnostics and examples.
  Keep [Lua declarations](docs/tato.lua) synchronized with the
  [binding groups](source/Scripting/README.md). Use `--api` for discovery.
- Resolve entity names again after reload or despawn. Never mutate the
  scene list while iterating components or from worker threads. The global
  `tato` table is installed after script loading. Use it inside callbacks.
  Initialize in `start()` and simulate in `update(dt)` at 60 Hz.
- Add or adjust checks for the changed behavior. Review the diff for
  unrelated files. Report the tested behavior, remaining limitations and
  any design choices still open for playtesting.
