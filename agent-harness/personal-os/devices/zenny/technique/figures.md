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
the return. Use the stock HM08 topology. With figure, check eyelid coverage,
glint clearance and the tooth line in side as well as front views.

## Speaking and moving

For a speaking game rig add a design fragment like this.

```json
{
  "rig":"game_engine","figure":{},
  "expressions":{"Blink":[[1,0],[8,1],[11,0]],"LookLeft":[[1,0],[15,0.4]]},
  "speech":{"blend":0.05,"cues":[
    {"start":0,"end":0.09,"ipa":"m"},
    {"start":0.09,"end":0.31,"ipa":"ɯə"},
    {"start":0.36,"end":0.46,"viseme":"LipBite"}]}
}
```

Use absolute seconds in ordered non-overlapping intervals. Supply one IPA
segment per cue or use MouthClosed, MouthOpen, MouthWide, MouthRound,
MouthPucker, LipBite or TongueUp. Alternatively copy the Rhubarb JSON
object into speech (mouthCues with start, end and value A–H or X).
Optional offset and blend use seconds. Strength uses 0–1. Set fps and
seconds on the plan. Keep the voice as an authorized separate source
and mux against the same clock. There is no audio recognition step.
Speech drives seven shapes including jaw motion. Leave those and JawOpen
out of expressions. Check m/b closure before release, lip against upper
teeth on v, and transitions into vowels. BlinkLeft, BlinkRight and
LookLeft/Right/Up/Down can be keyed independently. Avoid doubling Blink
and one-sided closures. Turn the head before reaching the eye limits.

To replace manual bones and offsets use design.retarget. Set sha256 to the
lowercase SHA-256 of a local animated GLB and path to its absolute path.
Alternatively omit path and pass its verified Blender job as the parent.
Specify clip and skin by zero-based index if needed. Use map to disambiguate
a source joint, for example {"hand_l":"Armature:LeftHand"}. Keep hips,
head and full arm and leg chains. Normalize axes and bake the selected clip
over the target duration. Source morphs stay out of the transfer. Add speech
and expressions independently. Inspect the seam at frame N+1.

For contact, use intervals such as "contacts":[[1,12,"foot_l"],[9,20,"foot_r"]].
Review rawDriftMetres and driftMetres for each ankle in actor.retarget.
Use lock false to measure uncorrected motion. Inspect knee direction, shoe
roll, pelvis arcs and floor penetration in the game export. An ankle anchor
alone cannot establish sole contact. If both legs cannot reach, change the
pose or contact times. Use dense float channels and a packed GLB with no
external URIs. Keep the staged motion.glb and plan for reuse. After a
cancelled transfer retry creates a fresh job. Leave uncertain output intact.
