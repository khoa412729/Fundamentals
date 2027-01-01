# Local assets and media

Choose the smallest useful variant for layout, then inspect seams, UV density,
normal convention, license and scale before a final render. Send only a public
search term or catalog ID to the named service. Keep projects and credits
private. Online searches and missing variants contact the provider. Repeated
get calls verify cached bytes locally. Use a fresh project destination.

## Library

In Art Studio choose Assets. Search for a term, enter the returned ID to list
variants, then enter one exact variant to download it. The same workflow runs
via `art assets` or `zenny_art_assets` (action, source, key, variant, all strings,
empty variant for find/list). The pinned interpreter needs TLS access.
Run these source commands from the Zenny source folder. The default Windows
cache is under LocalAppData in ZennyHarnessArt/assets.

```text
python art_assets.py find poly "brown planks"
python art_assets.py list poly studio_small_08
python art_assets.py get poly studio_small_08 hdri/1k/hdr
python art_assets.py get ambient Wood099 Wood099_1K-JPG.zip
python art_assets.py reuse Wood099
python art_assets.py use CACHE_FOLDER NEW_MAP_DIR --maps
python art_assets.py get font abel Abel-Regular.ttf
python art_assets.py list extension mpfb
python art_assets.py add PACK SOURCE_PAGE LICENSE "Author and required credit"
```

- **Poly Haven** supplies CC0 HDRIs, maps and models. The API client identifies
  Zenny Harness and preserves included texture paths. Its MD5 field is a transfer
  check. All receipts record SHA-256 for reuse.
- **ambientCG** supplies CC0 materials. Use --maps to extract images from ZIP
  without importing scripts or scenes. Check the file size, channel convention
  and physical scale. Preserve credit.json and the archive for repeat work.
- **Google Fonts** opens a discovery link through find. Use the lowercase OFL
  directory name in google/fonts for list/get. Keep OFL.txt beside the font.
  Check reserved names before modifying. No system-wide font installation.
- **Blender Extensions** uses the official catalog and archive checksum.
  Verify host version and provenance before installing with Blender. Download
  alone never enables code. Inspect bundled Rigify and Node Wrangler first.
  Use Rigify for reusable controls and Node Wrangler for look development.
  For an actual need, Bool Tool assists cuts, F2 fills topology, TinyCAD
  resolves intersections and MPFB supplies editable human assets. Inspect
  each asset pack license separately. Avoid duplicate LoopTools and Extra Mesh.
- Search Kenney, Quaternius and Krita Artists with find. Use list for the
  original pack page or brush topic. Choose the file there and use add
  with the actual license and credit. The brush index covers the current
  category page. Do not infer redistribution rights from availability.
- OpenGameArt list reads the author, stated license choices, credit and
  supported art attachments. Select a file ID, check the item terms and
  keep the chosen license, changes and any share-alike obligations.
- Material searches MIT example graphs at a fixed upstream revision.
  Get retains LICENSE.md and checks both Git blobs. Community graphs can
  carry other terms. Inspect dependencies separately before opening.
- In the installed CLI, for example

```text
art assets find opengameart rock
art assets list opengameart rock-tileset
art assets get opengameart rock-tileset 26492
art assets list material bricks
art assets get material bricks bricks.ptex
art assets reuse material brick
```

Reuse verifies matching cached files offline and reports skipped entries.
The standalone Python reuse command is a path index only. Run use to verify
and copy into a new project. Treat every downloaded asset as untrusted.

## Bridges from source

- Convert a trusted vector with `python art_media.py vector SOURCE.svg NEW.png WIDTH`.
  Keep the SVG. Pass the pinned PNG to art plate with a matching Krita canvas,
  OpenCV plan or a Godot plan with horizontal sprite frames.
- For trusted Material Maker graphs run the installed art material exporter.
  Keep the .ptex and exact profile. Inspect the output files. For separate
  sRGB base color, linear roughness/metal and OpenGL tangent normals use
  `blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P art_surface.py -- NEW --color BASE --roughness ROUGH --normal GL --metallic METAL --hdri HDR`.
  Omit absent options. Use --model for a trusted UV-mapped GLB. This replaces
  mesh materials only in a new study. It packs a .blend, renders a PNG and
  exports a GLB. Unpack packed channels first. Inspect seams and reflections.
  Import GLB in Godot and check texture slots and scale. Use the play guide
  for animation checks and Three.js.
- Encode numbered PNGs starting at 0001 with
  `python art_media.py movie FRAMES NEW.mp4 80/5 --sound MIX.wav`.
  Use frames divided by seconds. FFprobe checks decoded frame count and the
  requested sound stream. Inspect sync and loop seams. Preserve the frames.
- Create a portable Audacity track layout with
  `python art_media.py tracks NEW --cue 0 HIT.wav --cue 0.22 TAIL.wav`.
  For editors with LOF support, import tracks.lof with the copied PCM files
  beside it. Audacity 4.0.2 on Zenny rejected LOF. Use
  `python art_media.py tracks NEW --aligned --cue 0 HIT.wav --cue 0.22 TAIL.wav`
  and import the resulting PCM files together at zero. Each file includes
  leading silence rounded to its own sample rate. Negative cues shift the
  whole timeline just enough for the earliest cue to start at zero.
  Listen for clipping, check offsets and fades, save a new project and
  export the approved WAV.
  Use `python art_play.py game NEW_GAME --sound MIX.wav` to wire it to pickup.
  No pipe server or foreground keystrokes. LMMS remains optional for sequencing.
