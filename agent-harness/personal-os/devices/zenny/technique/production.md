# Local production

Select a saved JSON recipe in Art Studio → Production. The CLI is
`art produce FILE SHA256` and full local MCP is `zenny_art_produce`
with source and sha256. Use the absolute path and lowercase SHA-256 of
the reviewed file. An input is an object with path and sha256. Each
operation creates a fresh directory under the private edits folder.
Use handoff.json, recipe.json and the returned summary for continuity.
The status covers the generated files. Inspect the actual delivery.

* For **vector** set inputs.svg to plain SVG using presentation attributes,
  local gradients, clips, masks, text, groups, transforms and paths.
  Or supply inputs.trace for a silhouette from a PNG using simplify in pixels.
  Set widths to the desired pixel widths and grounds to RGB hex strings.
  Optional curves contain name, stroke, width, points and optional tension.
  Each point is [x,y]. Shared tangents smooth joins. Optional booleans
  contain op (union, intersection, difference or exclusion) and ids.
  Keep the source for optical corrections. Check bounds, negative spaces and
  text at actual size on both grounds. Pass the selected PNG to art plate.
* For **mix**, key inputs by plain WAV names. Set mix.cues to an array with
  file, offset, optional in and out times in seconds, fade_in, fade_out,
  automation as [seconds, dB, pan] triples. Use PCM16 mono or stereo at one
  common rate. Optional tracks supplies one object per cue with name,
  offset, gain, mute, pan and envelope pairs in seconds and linear gain.
  These last controls affect the editable AUP4 only. Listen to the stereo
  mix separately and export any manual changes from Audacity.
* For **video** select job from a verified Blender animation and optional
  inputs.sound WAV. The MP4 includes a checked H.264 stream and optional
  AAC audio. Compare start, impact, recovery and end against the beat sheet.
* For **playtest**, supply the generated Godot job. Choose exportPack or
  exportWindows for a distribution. Set capture true only on a suitable
  desktop. A game window can take focus. Hash and template checks precede
  replay in a fresh copy. Manual project scripts stay outside this path.
* For **surface** set inputs.color, optionally model (GLB), normal,
  metallic, roughness and hdri. Choose object and slot and normal-format
  (gl or dx). Check the edited Blender file and exported GLB.
* For **package** set assets to cache folder IDs returned by asset lookup
  and optionally extractMaps to true. Retain credits.json including authors,
  URLs, notices and licenses. A package cannot grant usage rights.

Use art doctor before relying on imports or tools. Bind trusted installed
godot, inkscape, ffmpeg and ffprobe by name in tools.json in ZennyHarnessArt
using the same path and sha256 fields. Never put executables in a recipe.
Use art layers JOB INDEX OPACITY ORA SHA256 or art edit JOB ORA SHA256 for
a selected revision, including a manually saved compatible ORA. Recheck
the hash after saving. Preserve original and intermediate files.
