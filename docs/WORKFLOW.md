# From an idea to a playable game

Start a game in a **copy** of the template. Give a coding assistant the
checkout and your idea. See [assistant setup](ASSISTANTS.md) for Git,
skill, plugin and chat options. If the tool does not automatically load
[AGENTS.md](../AGENTS.md), point it there and to [the brief](PROJECT.md).
Review any code that will execute on your machine.

## Start locally

From a trusted template clone or extracted [GitHub ZIP](https://github.com/Gustavof1/Tato-Game-Engine/archive/refs/heads/main.zip),
use Python 3.10+ and choose an unused folder outside the template.

```sh
python tools/tato.py start ../MyGame --idea "I want to steer boats by ringing bells."
cd ../MyGame
python tools/tato.py status
```

The folder name supplies the working title. You can pass `--title`,
`--language pt-BR` or a UTF-8 `--idea-file` instead of typing a long pitch.
The game has its own README, brief, empty scene, startup test and editable
`design/plan.json`. Keep working there. The assistant writes the proposals
and shares the review. A new assistant can use `status` to find the next
step, then `design status` for detailed decisions. Keep chat agreements
in the brief and update its phase when proceeding.

For a saved HTML from another chat, use `python tools/tato.py new ../MyGame --blank`
instead of `start` and [resume](DESIGN.md#switch-assistants) from that game.
Omit `--blank` to study the movement example in its own folder.

The game keeps its own [web shell](WEB.md) and [camera toolkit](KITS.md).
The engine's promotional site and public gallery stay in the source repo.
After the player approves a prototype, choose a starter if it fits. For
example, `python tools/tato.py kit isometric` fills the blank scene,
controls and playtests while preserving the GDD and brief. Keep one set
of rules for desktop and web. Record input and HUD differences per device.

A clone exports the local commit. An extracted ZIP copies only the
[listed files](../tools/template-files.txt) from disk. Use a clean source,
including the hidden `.agents` folder. Git history, remotes, the marketing
site and build outputs stay behind. The game can have its own repository.

## A first request

> Read AGENTS.md and docs/PROJECT.md. I want a quiet puzzle game where I
> guide boats through fog using bells. Make an interactive HTML design
> proposal. Compare two ways to control the bells. Show the same crossing
> in two styles so I can pick the look. Let me respond before you build.

Add your idea, target devices, constraints and any non-negotiable rules.
An existing project can enter the workflow at its current phase.

## 1. Review the game together

Use [Design Studio](DESIGN.md) to turn the pitch into a proposal, share
the HTML and discuss changes. Consider the whole game, including the world,
platforms, visuals, sound, references and production constraints. Separate
the first playtest from later choices. A player can request revisions without
answering every question. Revise and share again as needed.

**Agree on what the first playable version will look like.** Use the
player's existing instructions. If the choice is open, ask in the review
or in chat.

> Would you like a quick test with plain blocks and no finished art, or
> should we skip that step and play the first scene with graphics?

Images help people compare visual styles. If the direction is still open,
offer to create two or three examples of the same moment and camera angle.
The player can also send references or describe the look in words. If they
request images, show those options and get their response before committing
to a style. A picture can settle the look while the first playable test
still uses blocks. See [how to compare styles](TOOLKIT.md).

When the player requests a build, update [PROJECT.md](PROJECT.md) with
their choice, the agreed scope and the questions that can wait. A saved
review from an earlier version may lack this choice. If the answer is
missing from the brief, the review and chat, ask before building.

Write one sentence each for the action, the consequence and the design
question. Mark choices made without direction as assumptions.
For example, “Can a player judge a jump with a fixed camera?”
can be answered with a block, a barrier and a landing sensor. A turn-based
game might need just text, selectable cells and an undo action.

Pick the smallest useful loop. Make the primary action work, give immediate
feedback, surface a result and provide a restart.

## 2. Build the agreed first scene

- **Blocks first.** A graybox is a quick test of the rules using plain
  geometry, simple colliders and basic text. It is quick to revise. Explain
  what each shape represents when sharing it. Save production work for the
  player's next request.
- **Graphics first.** Go straight to a playable scene with the agreed art,
  character or pieces, background and readable controls. Allow extra time
  for creating and revising the art. Keep simple collision shapes behind
  the visuals. Use [the creative toolkit](TOOLKIT.md) and
  [credited assets](ASSETS.md). Check a real frame against the chosen
  look before sharing it. If a key asset is unavailable, explain the gap
  and agree on a substitute before changing direction.

Both approaches use the same game files. Adapt [scene.json](../assets/scene.json)
and [main.lua](../assets/scripts/main.lua) inside the game folder. A
[starter](KITS.md) can supply controls and a camera for either approach.

| Game | Possible starting point | What to test |
| --- | --- | --- |
| 3D movement | [Primitives](../source/Scene/README.md#graybox-prototypes) or [animated meshes](AUTHORING.md#add-an-animated-model), box or capsule bodies, sensors | Scale, acceleration, sight lines, contact and recovery |
| 2D action | [Sprites and orthographic scenes](AUTHORING.md#example-change-for-a-2d-game), simple rectangles or painted sheets | Input response, spacing, motion and legibility |
| Puzzle, cards or strategy | [Buttons and labels](UI.md), Lua state, explicit turns | Clear legal actions, state changes and a way to retry |
| Narrative | [Dialogue and timeline modules](../assets/scripts/tato/README.md) with text and optional portraits | Choices, transitions, skip behavior and pacing |

Use explicit body dimensions where visuals will change. A visual ramp
needs its own aligned collider. F2 shows physics even on invisible entities.
Place tuning values together. Keep action names separate from key bindings.
Use [the authoring guide](AUTHORING.md) to choose between scene data, Lua,
native code and a library.

## 3. Verify and put it in the player's hands

1. Adapt [the replay cases](../tests/playtests.json) to the new rules.
   Replace the example inputs with your own. Keep one normal route, one
   boundary or failure and one restart. Use observable results.
2. For game data and scripts, `python tools/tato.py preview --test` uses
   Python and Node.js to check the game and create [one playable file](PREVIEW.md).
   Open it, try the controls, inspect the picture and check sound if present.
   For a regression, shorten a replay with `simulate --portable --ticks N`.
3. For native changes run `python tools/tato.py test` and try the game with
   `python tools/tato.py run`. To check contact at a particular moment, use
   `python tools/tato.py capture --ticks N --input tests/your-input.json --colliders`.
   See [verification limits](../source/Tools/README.md).
4. Share `out/Play.html`, a [package](BUILD.md#deploy-a-game) or the
   requested [web build](WEB.md). Name the chosen approach, goal, controls
   and one question. Explain what visuals remain temporary. Automated checks
   cannot judge feel.

## 4. Iterate on play

Record the feedback in the brief. Reproduce specific problems, make a small
change and rerun the relevant checks. F5 reloads data, Lua and shaders.
Keep the previous good revision available. Update an expectation only when
the intended behavior changes. Repeat until the player is ready to move on.
A request for another gameplay change keeps the project in this loop.

## 5. Finish the art and ship

If the player started with blocks and now wants art, try one representative
replacement first. If they started with graphics, refine the existing style
and address feedback before producing more levels or assets.
Use [the sourcing guide](ASSETS.md) to select supplied files, library assets,
original work or an authorized third-party generator. Verify dimensions,
collision, animation names, performance and credits before expanding the set.
Replay the same inputs before and after visual changes to catch changes in
gameplay. Revisit play whenever a visual choice affects readability or timing.

For each target, test an installed copy away from the source tree. Include
runtime dependencies, the full asset set and required notices. Record the
release revision and any platform-specific limitations in the game brief.
