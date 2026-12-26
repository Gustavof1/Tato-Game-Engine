# 3D modeling, rigging and animation

## Choose the handoff

Use [Blender](https://github.com/blender/blender) for a reusable mesh, rig
and actions. For a fixed isometric view with no camera rotation, rendering
a [sheet](art-2d.md) from the same scene can save work on mobile. Choose
a mesh if the player should see changing angles, moving shadows or joint
attachments. Keep the editable scene outside `assets/`.

1. Check a silhouette at play distance. Set scale in meters, choose an
   origin that matches the existing actor and preserve explicit collider
   dimensions. Tato uses Y up and +Z forward. Its importer converts glTF
   coordinates, so check a known facing direction before adding rotations.
2. Put base color on UV channel 0. Bake visual detail that depends on
   editor-only material nodes. Tato reads the base color or diffuse map.
   [Material Maker](https://github.com/RodZill4/material-maker) can author
   tileable textures. Export the base color and check its scale on the
   model under the actual game light. Try `smooth`, `flat`, `cel` or
   `unlit` shading in the real scene.
3. For a rig, use unique joint and action names, at most four influences
   per vertex and at most 1,024 nodes including helpers. Bake constraints
   to local transform keys. Tato skips morph channels. Use in-place motion
   for a moving physics body and drive displacement from the game.
4. Export a GLB with the intended actions and embedded textures. Keep a
   simple, uncompressed export for diagnosis. Check its structure with
   [glTF-Validator](https://github.com/KhronosGroup/glTF-Validator).
   Its `--stdout` flag keeps the report out of shipping files. An existing
   [Three.js](https://github.com/mrdoob/three.js) preview can independently
   inspect the same file using [GLTFLoader](https://threejs.org/docs/pages/GLTFLoader.html).

## Check the actual import

For a trusted, self-contained Blender scene, export to a new path with
`python tools/tato.py media model art/actor.blend assets/models/actor.glb`.
For a more complex export, choose the actions, objects and bake settings in
the editor. Record the GLB and any sidecars in `assets/credits.json`.
From the game root with Python and Node.js, run

```sh
python tools/tato.py model --portable assets/models/actor.glb
```

Read exact names from the output. Set `visual.shape` to `mesh`, `visual.mesh`
to the GLB path and `visual.animation.clip` to a reported clip. Omit
`animation` for the rest pose. Call `tato.animate(name, clip, true, 1, 0.12)`
once on state entry for a 120 ms transition. Repeating it every tick restarts
the clip. For a one-shot pass `false` and check `tato.animation(name).finished`.

Inspect the first pose, contact and transition in a running build. Compare
`tato.joint_position(name, joint)` against the attachment point. Check a
second instance with different timing, desktop collider overlays and web
skinning. A valid GLB alone cannot establish an accurate game pose.
