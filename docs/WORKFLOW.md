# From an idea to a playable game

Start a game in a **copy** of the template. Give a coding assistant the
checkout and your idea. No Tato account, specific model or editor is required.
If the tool does not automatically load [AGENTS.md](../AGENTS.md), point
it there and to [the brief](PROJECT.md). In a chat without filesystem access,
share those two files, the output of `python tools/tato.py context` and the
relevant scene or script. Review any code that will execute on your machine.

## Start locally

From a Git clone of the template, use `python tools/tato.py new ../MyGame`.
Add `--blank` for an empty scene, a minimal Lua entry point, a fresh brief
and a startup test. Without the flag the new game includes the playable
movement preview. Open the new folder before editing or building.

The command exports the local Git commit. It needs no network connection
and includes neither Git history nor remotes. Uncommitted edits and local
builds stay behind. Choose a new path outside the template. The exported
folder is ready for its own source control. In a ZIP download, extract a
fresh copy instead. Always create games from the clean template, since a
game fork may contain its own committed content.

## A first request

> Read AGENTS.md and docs/PROJECT.md. Build a small playable prototype of
> my idea in this game checkout. Pick a reasonable camera and controls if
> I haven't specified them. Use simple geometry or rectangles, only the
> collisions the rules require, and a short text hint. Include a way to
> retry. Run the checks and give me the launch command, a goal to try and
> one question about how it plays. Wait for playtest feedback before art.

Add your idea, target devices, constraints and any non-negotiable rules.
An existing project can enter the workflow at its current phase.

## 1. Decide what the first minute should reveal

Write one sentence each for the action, the consequence, and the design
question in [PROJECT.md](PROJECT.md). Mark choices made without direction
as assumptions. For example, “Can a player judge a jump with a fixed camera?”
can be answered with a block, a barrier and a landing sensor. A turn-based
game might need just text, selectable cells and an undo action.

Pick the smallest useful loop. Make the primary action work, give immediate
feedback, surface a result, and provide a restart. Defer title screens,
progression and asset searches until they help answer the question.

## 2. Build the graybox

A graybox uses plain geometry to test the experience before investing in
art. Replace the removable preview in [scene.json](../assets/scene.json)
and [main.lua](../assets/scripts/main.lua). Keep the engine reusable.

| Prototype | Begin with | What to test |
| --- | --- | --- |
| 3D movement | [Primitives](../source/Scene/README.md#graybox-prototypes), box or capsule bodies, sensors | Scale, acceleration, sight lines, contact and recovery |
| 2D action | [Sprites and orthographic scenes](AUTHORING.md#example-change-for-a-2d-game), untextured rectangles | Input response, spacing, motion and legibility |
| Puzzle, cards or strategy | [Buttons and labels](UI.md), Lua state, explicit turns | Clear legal actions, state changes and a way to retry |
| Narrative | [Dialogue and timeline modules](../assets/scripts/tato/README.md) with placeholder text | Choices, transitions, skip behavior and pacing |

Use explicit body dimensions where visuals will change. A visual ramp
needs its own aligned collider. F2 shows physics even on invisible entities.
Place tuning values together. Keep action names separate from key bindings.
Use [the authoring guide](AUTHORING.md) to choose between scene data, Lua,
native code and a library.

## 3. Verify and put it in the player's hands

1. Adapt [the replay cases](../tests/playtests.json) to the new rules.
   Replace the example inputs with your own. Keep one normal route, one
   boundary or failure and one restart. Use observable results.
2. Run `python tools/tato.py test`. For a regression, shorten the replay
   with `simulate --ticks N` to find when the outcome changes.
3. Use `python tools/tato.py capture` for the first frame, then add
   `--ticks N --input tests/your-input.json --colliders` to inspect
   alignment at a particular moment. Run `python tools/tato.py run` to
   check real controls and sound. See [verification limits](../source/Tools/README.md).
4. Share a playable [package](BUILD.md#deploy-a-game) or a launch command,
   the goal, controls and a focused question. Observe what the player tries
   before explaining the intended solution. Automated checks cannot judge feel.

## 4. Iterate on play

Record the feedback in the brief. Reproduce specific problems, make a small
change and rerun the relevant checks. F5 reloads data, Lua and shaders.
Keep the previous good revision available. Update an expectation only when
the intended behavior changes. Repeat until the player is ready to move on.
A request for another gameplay change keeps the project in this loop.

## 5. Add art and ship

Agree on a visual direction and replace one representative placeholder first.
Use [the sourcing guide](ASSETS.md) to select supplied files, library assets,
original work or an authorized third-party generator. Verify dimensions,
collision, animation names, performance and credits before expanding the set.
Keep the same replay for the graybox and its replacement to catch changes in
gameplay. Revisit play whenever a visual choice affects readability or timing.

For each target, test an installed copy away from the source tree. Include
runtime dependencies, the full asset set and required notices. Record the
release revision and any platform-specific limitations in the game brief.
