# Character, machine and environment studies

Read when the task calls for anatomy, a working mechanism, edited 3D surfaces or staging for motion. These are original construction methods for the existing [Blender job](../ART-STUDIO.md). Keep the brief, a source image or a few descriptive references, and the selected key pose with the working copy. Direction, scale and continuity are creative decisions.

## Start with the question the image must answer

* **Gesture.** Draw one line from the planted foot through pelvis to the crown. Check shoulders against hip tilt and look direction against the hand. An adult standing pose often spans roughly seven to eight heads. Change that deliberately for stylization, then check the depth of the rib cage, pelvis, knee line and heel contact from the side. For a reach, inspect the negative shape between forearm and torso. A palm pointed at camera may read as a stump. Shift the elbow or hand out of the tangent before adding detail. Follow the gaze with a delayed hand movement. Keep the head moving through the beat.
* **Construction.** Draw the load path from payload through bearing centers to the footprint. Plot the travel envelope before skinning a boom. Size the piston bore for the shortest stroke, review pin centers in profile and look for intersections in plan. Repeat fasteners on the mounting strip. Save one conspicuous asymmetry for function, such as a service pod or counterweight. On a vehicle keep fenders clear of steering, on a walking machine shift the pelvis above the supporting foot, on a building carry each truss into a pier. Reuse the section, plate, turned stack and actuator functions in [art_blender.py](../art_blender.py).
* **Material.** Compare silhouette in matte light, then slide a broad reflection across the rim. A painted dielectric and exposed metal need different specular response. Keep scratches localized to contact and maintenance paths. A roughness and bump variation alone conveys surface grain. It does not establish damage history. Inspect scale and specular highlights before painting chips.
* **Shot.** Hold a quiet patch of sky behind the moving silhouette. A cable can lead toward the subject or cut a bright disk in half. Check the thumbnail at the start, at reversal and on the return. Stage one human or familiar object at the same depth as the machine. Match the sunset rim to the source direction. Keep a plate of the earlier framing when changing it.

## Edit a copy of a plan

Submit the UTF-8 JSON and SHA-256 through the existing Art Studio plan, run and export commands. The same installed worker handles the GUI and MCP. Use a new job for a variation. Reopen the verified `editable.blend` with scripts disabled and use Save As to preserve receipt files. For a manual edit, work on that copy and retain the original plan and source digest. Plan regeneration rebuilds the modeled scene, so it will not replay unrecorded manual changes.

| Starting plan | Controls under optional `design` | What to inspect |
| --- | --- | --- |
| [pilot](../studies/pilot.json) | `height` in metres scales a 1.8 m rig. `look` is head yaw in degrees. `reach` is the left wrist target in unscaled rig space XYZ. | A clothed stylized human with a single weighted skin, 15 bones, facial landmarks, hair, gloves, pilot gear and animated gaze. Move Wrist target for two-bone IK. Reduce the forearm constraint influence and rotate bones for FK. Inspect at frames 1, 23, 48 and 81. |
| [courier](../studies/courier.json) | Pilot with `uniform` (pilot or courier), `hair` (cap, crop or braid), `stance` (ankle spacing in unscaled metres) and independent performance tracks below. | Stage a recognition beat. Turn away, blink on the turn, raise the brows before the greeting, then let the fingers relax. Compare frames 14, 16, 42 and 54. Check the braid against the scarf and separate the open hand from the face. |
| [gantry](../studies/gantry.json) | Root `lengths` are pivot distances. `ribs` controls vent count. Each `poses` entry is [frame, shoulder pitch, relative elbow pitch, pendant swing from plumb], angles in degrees around Y. | Allow an initial counter-movement, accelerate the lift, then stagger braking, load overshoot and settling. Frame 81 returns to the start for the example. The worker bakes each piston against its moving pin. Edit the plan for a revised path or re-bake the rams after moving a joint in Blender. |
| [damper](../studies/damper.json) | Optional `pendulum` pair on gantry or quay, giving effective length in metres and damping ratio, both positive. | For a hanging load, set authored swing to zero and match poses 1 and 81. Compare the delayed reversal at several speeds. Keep small angles and ease the stop. |
| [gantry_game](../studies/gantry_game.json) | `cage: true` exports the control meshes to GLB for the four new assemblies. The default applies modifiers for GLB. | The source retains bevels. Compare seam readability, triangle cost, pivot positions and playback with the rendered version. Profile draw calls before instancing many machines. |
| [alloy](../studies/alloy.json) | `profile` is a list of [ascending Z, radius] pairs for a turned shroud. `blades` controls the impeller array. | Match the flange at the final station. Check twisted vanes, coating, bronze and steel together. Procedural noise and sky lighting remain in Blender. Bake textures for a corresponding game material. |
| [quay](../studies/quay.json) | Gantry controls plus `seed` for distant shapes. The crew uses the pilot rig. | Perspective hero and orthographic alternatives. Check silhouettes, separation, pier contact and the water reflection. This is a staged vista for one camera. |

Use increasing frame numbers on each performance track. All angles are degrees.

* `acting` rows contain frame, yaw offset from `look` (default zero here), nod, spine lean, smile, blink, brow raise and left grip. The last four are weights from 0 to 1. This adds three independent facial shape keys and a bone for each non-thumb finger. The GLB retains morph targets by exporting the unmodified mesh, even when `cage` is omitted.
* `gesture` replaces the default reach path. Each row gives frame, wrist target XYZ in the original 1.8 m rig, IK influence (0 for FK, 1 for IK) and local X rotations of upper and lower arm. Blend over several frames and match the FK endpoint to the target before taking over a held prop. The solver has no stretch or automatic snapping.
* `wrist` rows give frame and the left hand’s local XYZ Euler angles. Rotate the thumb into view if the palm reads as a narrow edge. Verify the sign of a curl in profile.

The pendulum bake adds a periodic small-angle response to the authored swing, using the horizontal acceleration of the sampled boom tip. Changing `seconds` changes the forcing frequency. Static previews use a five-second loop. This assumes a rigid line, omits vertical forcing and collisions, and cannot model a slack cable.

All assemblies accept a hero `direction` vector from target to camera, `center` XYZ and `scale` for field width. Larger values pull back. Length fields remain present for v1 compatibility. They affect the arm, sentinel and crane links. A zero `seconds` skips frame rendering but animated sources retain their keys. Omitting fps keeps the original 80-frame timeline. For a new animation set top-level positive fps and seconds. The frame count rounds seconds × fps to the nearest whole frame (ties to even). Authored keys use absolute frames, with the optional loop return at count + 1. Default motion adapts to the timeline. A top-level height controls output pixel height independently of design.height. Keep the image sequence and use [art_video.py](../art_video.py) to encode the verified job. A game clip may include an extra starting frame depending on the exporter. Use the imported duration for playback.

Cycles uses the CPU by default. For `engine` set to `cycles`, add `"compute": "oneapi"` inside `design` to probe Intel devices in the isolated worker. Read `done.json` → `compute` for selected mode, device names or fallback reason. The worker keeps preferences unsaved. Missing devices fall back to CPU. A render error still fails the job. The original `engine` value `oneapi` remains strict.

The worker checks raw mesh closure, signed volume and material presence, reopens the file and hashes exports. Those checks cannot establish anatomy, swept clearances or physically accurate dynamics. Hand proportions, garment clipping and expression need visual inspection. The base pilot retains mitten hands and a rigid head. The courier uses simplified single-joint fingers, rigid hair and no cloth simulation. The crane uses authored motion and a rigid linkage. It is not an engineering design. New profiles, poses and camera overrides can clip or self-intersect. Inspect the resulting image and compare actual proportions and load travel before accepting it.

## Compose an original model

Copy a Blender plan and set assembly to `compose`. A six-digit sRGB hex finish works on all assemblies. Example design object for a transit bearing, with a two-second, 24 fps timeline set at the top level.

```json
{
  "center":[0,0,0.6], "scale":3,
  "materials":{"rim":{"color":"ee9955","metal":0.84,"rough":0.27}},
  "parts":[
    {"name":"pivot","kind":"joint","at":[0,0,0.5],"spin":[[1,0,0,0],[49,0,0,360]],"interpolation":"LINEAR"},
    {"name":"rotor","parent":"pivot","kind":"gear","radius":0.6,"tooth":0.05,"teeth":18,"depth":0.2,"caps":"rim","bevel":0.009},
    {"name":"hub","parent":"pivot","kind":"turn","profile":[[-0.5,0.2],[0.2,0.2],[0.24,0.17]],"material":"rim"}
  ]
}
```

* Define parents before children. Transforms `at` and `rotate` are local XYZ, rotations in degrees. Tracks `move` and `spin` take [frame,x,y,z] rows. Interpolation can be BEZIER, LINEAR or CONSTANT. Keep the return pose for a loop. Inspect direction changes and speed across the seam.
* Use `extrude` with a counterclockwise XY outline and positive depth, `loft` with rings of equally many XYZ points in consistent winding, `turn` with ascending [z,radius] pairs, or `sweep` with an XYZ path and radius. Round sweeps use parallel transport. A `copy` references source geometry by name and has its own transforms, finish and modifiers. A named earlier mesh in `cut` becomes a hidden Boolean cutter. Check openings from both sides.
* Select a named material with `material` and a separate end material with `caps`. Optional material fields include `glow` strength and `grain` [frequency,height]. Each mesh has an editable side strip and cap UVs. Check cap distortion on concave shapes. Optional `lod` adds an editable decimation ratio. Inspect the actual export, especially if cage export omits modifiers.
* Use `lights` rows [offsetX,offsetY,offsetZ,power,size,r,g,b] relative to center. A `camera` path uses [frame,x,y,z,targetX,targetY,targetZ,lensMillimeters]. Planned `clearance` pairs of mesh names yield [frame,name,name] surface overlaps in contacts. This omits full containment and contact between frames. Narrow the pairs to plausible risks and inspect the result.
* For an installed MPFB actor use assembly `character`, design.rig `game_engine` or `rigify.human`. In `bones` key local XYZ angles by exact bone name, e.g. `{"head":[[1,6,20,-4],[29,0,-12,5]]}`. Use the same format for `offsets` in local metres, for example on Rigify's `hand_ik.L`. Choose a portrait scale around 2.14. Verify the installed extension against the reviewed source before use. The worker recognizes MPFB 2.0.18 and 2.0.19 in Blender's standard local repositories. Blender remains offline and does not save preferences. Rigify provides detailed editable controls. Prefer game_engine for runtime transfer.

See [source decisions and measured limits](../ART-FORM-150.md).

## Evidence and repeatable tests

Run from the Zenny source folder with trusted binaries and a fresh local job directory containing only a copied `plan.json`. Direct worker tests use the same Python source as the embedded worker. Only the installed Art Studio path records native job custody.

```sh
python -B -m unittest art_form_test art_observe_test
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P art_form_test.py
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P art_blender.py -- JOB_DIRECTORY
godot --headless --script art_form_test.gd -- pilot ABSOLUTE_PATH_TO_GENERATED_GLB
godot --headless --script art_form_test.gd -- courier ABSOLUTE_PATH_TO_COURIER_GLB
godot --headless --script art_form_test.gd -- gantry ABSOLUTE_PATH_TO_GENERATED_GLB
```

Linux Blender 4.3.2 built and reopened working studies. The form tests exercise control mesh closure, normalized skin weights, wrist tracking, piston endpoints across the loop and return pose. Godot 4.7.2 imported and sampled separate rigged and mechanical GLBs. The pilot wrist traveled about 0.08 m and the hanging load about 1.15 m across the sampled poses. The gantry GLB had 68,912 indexed triangles with modifiers and 13,188 in the control mesh variant. The latter played in Godot for exactly five seconds after aligning the first key to time zero. The gantry VSE encode read back as 80 H.264 frames at 480 × 360 over five seconds. These are tool checks on a cloud CPU. Debian Cycles lacked built-in denoising. Separate previews used [Open Image Denoise 2.5.1](https://github.com/RenderKit/oidn/releases/tag/v2.5.1) (Apache-2.0, official CPU binary, external only). Retain untouched render files for hash checks.

For the courier, Blender 4.3.2 and the Blender 5.3.1 Python module checked the gesture endpoints, shape displacement, digit curl and weights. The 5.3.1 test also rendered with reported CPU fallback when oneAPI was absent. Godot 4.7.2 sampled both exports with a five-second clip, three blend shapes, the blink at frame 14 and 0.566 m of wrist travel in skeleton space. The damper clip moved its payload 1.082 m over sampled poses. The form tests check a sinusoidal forcing case for gain and phase, and a looping bake for continuity at the return pose.

## Source audit and decisions

The existing arm and sentinel already had tapered shells, joint pivots and studio views. They lacked a weighted human, solved telescoping rams, configurable section profiles and a staged environment. The following are source references for independent implementations. No upstream add-on, code or art is redistributed here.

| Snapshot and terms | Inspected mechanism and decision |
| --- | --- |
| [brianchenanimator/blendsmith](https://github.com/brianchenanimator/blendsmith/tree/b46f037aa8c9596fc40c2eafb2c782ed9c0d63ac) GPL-3.0-only | Skill references cover seam support, mechanical joins, grazing light and delivery review. Its Python validator checks documentation. Retain the visual review methods above. Skip upstream process rules and use actual reopened files. |
| [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills/tree/b41afe28b202d88502666979493aaf093e3fccef) MIT | `loop_check.py` samples evaluated poses and angular change. `tests/test_rigging.py` exercises binding and skeleton transfer. Implemented independent pin, pose and weighting checks in `art_form_test.py`. `shapekeys.py` also informed the test for actual vertex displacement relative to Basis. Seam velocity diagnostics and automatic retargeting remain references. |
| [makehumancommunity/mpfb2](https://github.com/makehumancommunity/mpfb2/tree/113dd36d0fc07068651ce4a9b12e9afd437e0f8e) GPL-3.0-or-later code, bundled assets CC0 | `humanservice.py`, `rigservice.py`, game-engine Rigify helpers, sample 04 and rig service tests separate targets, outfit, skeleton, pose and weights. `faceservice.py` separates expression units from a composed stack. The courier keys separate units directly. `clothesservice.py` interpolates clothing weights from triangles. Here the suit uses authored joint weights and rigid accessories. Keep MPFB optional for detailed humans. Check external asset rights separately. `pilot` constructs original sections, blended vertex groups and an editable pose without an external asset library. |
| [a1studmuffin/SpaceshipGenerator](https://github.com/a1studmuffin/SpaceshipGenerator/tree/0fe0149c9d033ac53829c3ace8dddef97209f53c) MIT software, CC BY 3.0 for generated content | `spaceship_generator.py` extrudes ribbed faces, classifies orientation and aspect, then mirrors detail. Implemented explicit mounting planes, paired webs, independent rings and asymmetric functional details. Avoid importing generated ships or normal maps. |
| [prenex/SpaceshipGenerator_2025](https://github.com/prenex/SpaceshipGenerator_2025/tree/a87fad8c161544dfd7ebb03c51fe6cb9bcdb2e6f) same license split | Compared the scripts directly. Changes include BMesh diameter-to-radius migration and segment typing. Use the current radius API in `primitive`. No second generator dependency. Check scale after migration. |
| [blender/blender-addons](https://github.com/blender/blender-addons/tree/b42d68627734cb18af0e6f41537063984313a284) inspected files GPL-2.0-or-later | Rigify’s `limb_rigs.py` combines an IK/FK slider, pole controls and snapping. Here a keyed constraint uses the opposite slider convention, with 1 for IK. Node Wrangler previews, Bool Tool cutter management, F2 quad extension, TinyCAD VTX intersections, LoopTools bridge sections and Extra Objects gear construction are useful interactive options. The background worker uses Blender's native API directly. This historical source audit does not verify extension availability in a live installation. |
| [KhronosGroup/glTF-Blender-IO](https://github.com/KhronosGroup/glTF-Blender-IO/tree/18ed65a97898dd0d45f31ffca26513cf3460c2a6) Apache-2.0 | Export options, scene animation dispatch and skinned animation fixtures support a single sampled timeline. Use the local Blender exporter via its public operator and verify playback in Godot. `sampled/shapekeys/keyframes.py` evaluates morph channels over time, motivating a playback check after export. No separate exporter install. |
| [godotengine/godot](https://github.com/godotengine/godot/blob/ed1daf0bf/modules/gltf/gltf_document.cpp) MIT | Import maps named morph targets and animation weights. `art_form_test.gd` seeks the imported clip and checks the named blink on the actual mesh. |
