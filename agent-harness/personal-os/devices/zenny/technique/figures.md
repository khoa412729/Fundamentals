# Figures and cinematic scenes

Set the adult pose from balance over the feet, rib cage and pelvis tilt. Measure lengths in head units adjusted for foreshortening. Wrap the eye line around the skull, align the nose to the center plane and compare jaw angles, eyelid thickness, cheeks, ear position and gaze. Vary adult facial structure intentionally. Keep the hair grouped before adding a few directional strands. Check anatomy separately from stylization.

For large scenes establish foreground occluders, a middle-distance event and a quiet far plane. Preserve the hero silhouette and readable motion. Layer smoke behind the subject before painting sparks. Let light from an explosion touch only facing planes. Check the thumbnail with effects hidden. Do not let repeated silhouettes substitute for scale or story.

## Blocking an adult gesture with MPFB and Rigify

With the offline MPFB extension available, use the Blender worker's `character` assembly. Begin with a verb and a line of action. For someone warning a vessel, plant a heel, translate the pelvis toward that side, then turn the sternum against the pelvis. Keep the elbow away from the ribs and leave space beyond the pointing finger. Read the outline reduced to a thumbnail. Check again in profile for a bent wrist, a locked knee, floating soles or a skirt cutting through a thigh.

An example `design` fragment for a weight shift and a rising hand follows.

```json
{
  "rig": "rigify.human",
  "targets": {
    "torso": [[1,-0.08,0.012,0.85]],
    "foot_ik.R": [[1,-0.13,0.022,0.069]],
    "foot_ik.L": [[1,0.125,-0.137,0.069]],
    "hand_ik.L": [[1,0.35,-0.26,1.3],[20,0.41,-0.23,1.45]]
  },
  "bones": {"hips":[[1,0,4,-6]],"chest":[[1,4,-6,9]],"head":[[1,-4,33,6]]},
  "point": {"L":[[1,0.71,-0.35,0.55,6]]},
  "curl": {"L":[[1,17,4,63,97,120]]},
  "figure": {"coat":"1b565c","scarf":"bf3523","hem":0.76,"wind":-0.57,"gaze":[11,-3],"brow":-0.002}
}
```

- `targets` use [frame, x, y, z] in metres relative to the default rig root. Positive X goes to the actor's left, negative Y forward and positive Z up. Use torso, hand_ik.L/R or foot_ik.L/R. Locations refer to control origins at the torso, wrist and ankle. Moving the root moves these local goals too.
- `point` uses [frame, dx, dy, dz, rollDegrees] for a nonzero hand axis and twist from rest. `curl` distributes [frame, thumb, index, middle, ring, pinky] flexion in degrees over the three joints. Each side has its own tracks. Use raw `bones` for independent joint angles, or `offsets` for control translations. Avoid writing the same channel twice.
- Only Rigify has these high-level tracks. Both rigs accept optional `figure` styling on MPFB's stock proportions. Omit it to retain the original armour. Skin, hair, coat, scarf and trousers take six hex digits under lowercase keys. `hem` adds a flared panel from the given height up to the hip seam at 0.88 m. Signed `wind` extends the two scarf tails along X in metres. `gaze` gives yaw and elevation in degrees and `brow` shifts the inside edge in metres. These are editable sculptural accents. Large gaze changes need a head turn. Cloth uses bone attachments and requires visual clearance checks in extreme poses.
- Inspect `done.json` under `actor.ik`. For each requested target frame, compare `errorMetres` at the evaluated hand or foot joint (torso control for torso), and `lengthRatio` against the rest lengths of both limbs. A stretched arm can hit an impossible target exactly. Move the torso closer or reblock the elbow. Inspect in-betweens, wrist direction and contacts in the reopened blend before approving a shot.

## Editable game expressions

For a character with design.rig set to game_engine choose glb in exports and
add the desired tracks inside design. Keys are increasing frame numbers and
weights from zero through one. Edit the source shape keys to tune the acting.

```json
{"expressions":{"Smile":[[1,0],[19,1],[57,0]],"BrowRaise":[[1,0],[24,0.85],[57,0]],
 "JawOpen":[[1,0],[35,1],[57,0]]}}
```

The game derivative bakes the body mask on a copy, checks the hierarchy,
and exports the selected shapes without the MPFB construction keys.
Inspect actor.gameMorphs in done.json, then check the imported animation in
Godot. Watch silhouettes, brow clearance and lip contact at the peaks and
the return. JawOpen is a stylized deformation with no teeth or tongue.
