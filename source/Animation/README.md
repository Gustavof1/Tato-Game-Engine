# Skeletal animation

For an animated GLB or glTF file, add a scene entity with a mesh visual.
Use your own file and embedded animation name in place of these examples.

```json
{
  "name": "model",
  "visual": {
    "shape": "mesh",
    "mesh": "assets/models/model.glb",
    "animation": { "clip": "Idle", "loop": true, "speed": 1, "paused": false }
  }
}
```

Omitting `animation` keeps the imported rest pose. An empty clip name
selects the first available transform clip. Names are case-sensitive.
A nameless clip becomes `Clip1`, `Clip2` and so on by its one-based file
index. Name collisions gain `#2`, `#3` and so on. Export unique names for
bones and animation targets to prevent ambiguous references. Check
[the scene guide](../Scene/README.md) and [the Lua declarations](../../docs/tato.lua)
before authoring controllers.

## From import to rendering

1. [Assimp](../../notices/assimp.txt) converts the scene, its tracks and
   inverse bind matrices to left-handed coordinates. The renderer preserves
   node transforms, including non-deforming parents and rigid child meshes.
2. `Rig::import` converts the whole hierarchy in depth-first preorder,
   including the root at index zero. Each missing translation, rotation or
   scale channel inherits that node's local rest value. Guillaume Blanc's
   [ozz-animation](../../notices/ozz-animation.txt) builds the runtime
   skeleton and compressed clips in memory. No converter is required.
3. Each `Animator` shares an immutable `Rig` and owns its sampling context,
   clock, fade and pose. Copying an animator reproduces the displayed pose
   and continues independently. Calling `bind` resets it to rest.
4. `pose()[j]` transforms joint-local coordinates into model space. The
   [renderer](../Renderer/README.md) multiplies this by the inverse bind
   matrix for the specific mesh before skinning. For attachments, multiply
   the joint pose by the actor world transform without the inverse bind.

## Playback semantics

- `play(name, loop, speed, fadeSeconds)` restarts at time zero and unpauses.
  Missing clips, negative rates, negative fades and non-finite arguments
  return false and leave playback unchanged.
- A positive fade snapshots the currently displayed local pose and blends
  toward the new moving clip over simulation seconds. Interrupting a fade
  takes a new snapshot from the partially blended pose.
- `update(dt)` advances by `dt * speed` in seconds. Looping wraps time.
  A one-shot reaches `finished()` at its duration and holds its last pose.
  A longer fade still completes. Zero speed holds clip time. `pause(true)`
  freezes both the clip and fade.
- `seek(seconds)` clamps to the clip bounds, cancels the fade and samples
  immediately, including while paused. Use `clips()` for names and
  `rig()->joints()` for indexed nodes after checking that `rig()` is set.
  A missing, empty or ambiguous name returns `-1` from `joint(name)`.

## Import limits

Ozz supports up to 1,024 nodes per animated model, counting all helpers.
Use local translation, rotation and scale transforms. Bake shear before
export. Position and scale use half precision in compressed clips.
The renderer limits skinning to four influences per vertex. Embedded
joint and rigid-node tracks are supported. Morph channels are skipped.
Export distinct mesh data for each skinned node in one file. Multiple
scene entities can reuse that file and play independent clips. Float and
normalized byte or short weights use the same four-influence path. See
[the Assimp compatibility changes](../../cmake/AssimpSkin.cmake).

Ozz interpolates translations and scales linearly and rotations with
normalized quaternion interpolation. For glTF cubic splines the importer
bakes Hermite samples at intervals of at most 1/60 second. Step tracks
approximate a jump with a short hold key immediately before the transition.
A zero-duration pose gets one simulation tick. For exact authored timing,
bake keys at your intended frame rate before export. Root motion remains
visual and does not move a physics body automatically.
