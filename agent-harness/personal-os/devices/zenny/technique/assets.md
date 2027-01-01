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
python art_assets.py find font Abel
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
- **Google Fonts** searches the public family metadata locally by designer,
  family name, category and subset. The suggested lowercase ID is a directory
  hint. Confirm the actual OFL directory in google/fonts with list/get. Both
  the font and OFL.txt must match their Git blob IDs. Keep OFL.txt beside the
  font. Check reserved names before modifying. Use a relative @font-face URL
  for an offline page or import the TTF as a local font in Godot. No
  system-wide font installation.
- **Blender Extensions** uses the official catalog and archive checksum.
  Verify host version and provenance before installing with Blender. Download
  alone never enables code. Inspect bundled Rigify and Node Wrangler first.
  Use Rigify for reusable controls and Node Wrangler for look development.
  For an actual need, Bool Tool assists cuts, F2 fills topology, TinyCAD
  resolves intersections and MPFB supplies editable human assets. Inspect
  each asset pack license separately. Avoid duplicate LoopTools and Extra Mesh.
- **Kenney** resolves the free, no-donation ZIP on CC0 asset pages.
  The temporary download URL and anonymous session stay out of receipts.
- **Quaternius** lists public Drive files linked by CC0 packs. Choose a
  returned subfolder ID with list and use the exact variant for get. A
  single model may require companion textures or MTL files. Keep the same
  layout and inspect dependencies. The explicit --mirror listings for
  Modular Streets and Farm Animal use the [community archive](https://github.com/tilakpatell/tilakverse-assets/tree/85064399bbdacc0e8cc50807179490314bc4ff1c/quaternius)
  with checked pack-specific CC0 notices. Each FBX comes with License.txt.
  The worker checks both Git blob IDs. This is independent of Drive availability.
  For store-only packs like Universal
  Animation Library, follow the store link and choose the free Standard
  edition there. Use add with the supplied terms.
- **Krita Artists** lists named KPP, bundle, ABR and ZIP attachments from
  the original Brushes and Bundles post, including named public Drive
  files. The index covers the current category page. Use a topic ID for
  other posts. Read the author's terms before use or redistribution.
  Keep any notices and the author's credit. Use Krita's resource import
  on a reviewed copy. Nothing is installed by the downloader.
- For these providers the first download records observed size and
  SHA-256 for repeat use. They do not publish a checksum in the listing.
  A quota message, login screen or other HTML response is not a model.
  If a listing or free link is unavailable, use the original page and
  local add when permitted.

- OpenGameArt list reads the author, stated license choices, credit and
  supported art attachments. Select a file ID, check the item terms and
  keep the chosen license, changes and any share-alike obligations.
- Material searches MIT example graphs at a fixed upstream revision.
  Get retains LICENSE.md and checks both Git blobs. Community graphs can
  carry other terms. Inspect dependencies separately before opening.
- In the installed CLI, for example

```text
art assets list kenney space-kit
art assets get kenney space-kit space-kit.zip
art assets list quaternius animatedfish
art assets list quaternius animatedfish--fbx
art assets get quaternius animatedfish--fbx Fish1.fbx
art assets list krita 17170
art assets get krita 17170 "1)_Realistic_Standard_Ballpoint_EXPER_PressureB.kpp"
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

## Recover a stalled transfer

A blocked network operation times out after 30 seconds. Active transfers may
run much longer. If get reports a timeout or incomplete response, check reuse
for a verified hit before repeating the same get. For known sizes, a provider
digest or strong ETag allows a checked prefix to survive a socket interruption.
The worker stores a SHA-256 with the prefix, issues a byte range on the next
get and checks the returned range, length and identity before joining bytes.
A full server response starts at zero. A changed range or inconsistent hash
fails verification. Do not promote a partial to the cache manually. Killing a
process outright may leave an uncommitted folder without recovery metadata.
Anonymous session links and unsized responses restart from the beginning.

## Review credits and dependencies together

Keep the `cacheId` from each get, also the final 64-character folder name.
Supply the chosen IDs separated by commas without spaces. These operations
recheck the selected files locally.

```text
art assets credits local ID1,ID2
python art_assets.py credits ID1,ID2
```

For `zenny_art_assets` use action `credits`, source `local`, key `ID1,ID2` and
an empty variant. Save the resulting credits with the project and include
the required notices and changes in the export. Multiple license choices
still require a selection. A missing license is not permission to redistribute.

The inventory reads references in glTF/GLB images, buffers and required
extensions, simple OBJ and MTL declarations and common Material Maker path
fields. ZIP entries identify possible notices and PBR maps by name. The scan
never opens a reference or downloads a dependency. Check unresolved files
against the author-provided pack, inspect binary formats in their hosts and
verify the images on the actual surface. Use a NormalGL map for Blender
unless a shader explicitly converts DirectX's green-channel orientation.
Complex MTL options, encoded data, procedural references and archive internals
can require a native inspection.
