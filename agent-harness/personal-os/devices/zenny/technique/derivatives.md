# Rigid mesh derivatives

Use a verified embedded GLB of a prop, structure or rigid animated mechanism.
Keep the high-resolution original and its license. In Production select
`derive`, provide `inputs.model` with the absolute local path and SHA-256
and set `ratio` to the fraction of triangles to retain, strictly between
zero and one. The default is 0.5. Start each alternative from the original.
The equivalent direct Blender worker takes a new destination directory.

```text
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P art_surface.py -- OUTPUT --derive --model SOURCE.glb --ratio 0.5
```

* Use game.blend for editing and game.glb for the lower-detail visual asset.
  Check game.png and game.json. The latter lists triangle counts, generated
  UVs, hull coverage and animation durations. Compare the exported silhouette
  from the closest gameplay camera, at joints, in profile and in backlight.
  Preserve contact edges and inspect highlights for faceting. Increase the
  ratio when an important curve or bevel breaks. Decimation preserves the
  set of used material indices per object by keeping the original mesh if
  a material would disappear. A requested ratio is approximate.
* Smart UV projection fills missing maps per mesh. Check seams with a grid
  and inspect the UV islands before baking. Existing UVs are interpolated.
  Skinning and morphs require a separate transfer workflow and are rejected
  before import. Working with rigid objects does not establish retopology,
  animation fidelity or a lightmap atlas.
* collision.glb contains independent hull meshes from the original points.
  Keep the visual GLB visible and use the proxy meshes only for physics.
  In Godot, match each MeshInstance3D and its local transform, call
  `mesh.create_convex_shape(true, false)`, assign it to a CollisionShape3D
  on a suitable physics body, and test gameplay. Drive moving bodies from
  the same animation. A hull closes holes and concavities. Separate moving
  parts and doorway jambs first. Rows with zero hull triangles need an
  authored proxy. Detailed spherical hulls can exceed the visual mesh
  triangle count. Simplify and measure actual physics costs before shipping.
* Run the Blender command above with `-P art_derivative_test.py` and no
  following arguments for synthetic tests. For Godot use a fresh project,
  import both GLBs and run play_study/check_model.gd on them. Verify each
  expected animation and contact separately. The worker compares clip counts
  and sorted durations to within one scene frame and checks GLB triangle
  counts, UV presence and the reopened Blender geometry.
