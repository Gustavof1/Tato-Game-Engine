# Project brief

**Phase** — Template preview

**Question** — Can a first-time player understand the goal and choose a route?

This example describes only the engine preview. For a new game in a separate
checkout, start in **Design**. Follow [Design Studio](DESIGN.md) to review the
idea together. Replace this example with the pitch, constraints, decisions,
remaining questions and next playtest. Link the generated GDD when available.
Keep the brief short enough to read at the beginning of each session.

## Capture the player's direction

For a new game, record what the player actually requested. The preview
below is only an example.

- **First build** — Blocks with basic text and no finished art, or skip
  blocks and include graphics in the first playable scene. Mark the choice
  open when unclear. Explain the difference and ask before building.
- **Style** — If the look is open, offer two or three AI-created images
  of the same moment, the player's own references or a description alone.
  Note any selected example, what to preserve and what to change.
- **Scope** — State which action, environment, art, sound and controls
  the player expects in the next build. Link the relevant
  [creative workflow](TOOLKIT.md). Record any agreed deferrals.

## Playable now

The movement preview starts at [assets/scene.json](../assets/scene.json).
Reach the yellow pad with the teal cube. Walk around the barrier or jump
over it. The marker disappears when the sensor activates. Falling off
restarts the scene. Press R to try again at any time.

| Decision | Current choice |
| --- | --- |
| Target and perspective | Desktop keyboard or controller, fixed orthographic camera |
| Actions | WASD or arrows, Space to jump, R to restart. A controller uses the left stick or D-pad, A and Y. |
| Rules and measurements | 4 m/s ground speed, 5.6 m/s initial jump speed, 0.75 m barrier |
| Interface | One goal and a control hint. Color and marker visibility indicate success. |
| Entry points | [Scene](../assets/scene.json), [script](../assets/scripts/main.lua), [playtests](../tests/playtests.json) |

## Feedback and next step

- **Observed** — No player feedback recorded yet.
- **Try next** — Compare going around the barrier with jumping it. Ask which
  route felt natural and whether the jump timing matched expectations.
- **Change after feedback** — Record the decision, reason and next check
  here. Keep guesses separate from what the player actually said.
- **Art in this template preview** — Simple shapes only. No external
  assets or generation budget required.

## Handoff checklist

- Keep the current phase, one unresolved design question and the smallest
  change that would answer it. Link to the relevant files.
- Update replay inputs and expectations when intended behavior changes.
  Record known issues and checks that are still missing.
- For production art, list each placeholder's role, size, pivot, collision
  envelope and source constraints. Keep actual credits in the
  [asset manifest](ASSETS.md). Store no credentials or private prompts here.
