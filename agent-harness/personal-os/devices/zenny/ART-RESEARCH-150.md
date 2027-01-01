# Production source review · 1.5.0

This is a selective reinspection of mechanisms at pinned Git trees. Terms below describe the inspected source. Check bundled assets, builds and libraries independently before redistribution. The studies and local receipts stay private. For host results see the [device record](../ZENNY.md).

* H01 [painting, color and perception](ART-PAINT-150.md)
* H03, H04 and H06 [anatomy, modeling and materials](ART-FORM-150.md)
* H05 and the Three.js portion of H07 [interactive production](ART-PLAY-150.md)

## H02 · Vector and visual memory

The previous path relied primarily on imported plates, basic pixel observations and a small layout descriptor. Use the installed production adapter for vector proofs, art note for contextual evidence and art related for retrieval. The agent still needs to inspect the actual curves, lettering and negative space.

| GitHub tree | Terms and evidence | Decision and proof boundary |
|---|---|---|
| arlinamid/draw-better-svg @5e65ee36fb4a | MIT. scripts/path_audit.py checks adjacent handles. lib/contrast.mjs and contrast.test.mjs depend on understood paint styles. | Independent shared tangents, bounds and rendered ground checks in art_vector.py. Inkscape tested on editable paths and boolean results. No arbitrary CSS evaluation. |
| syi0808/svg-skills @61265b82d780 | MIT. image-to-svg/scripts/compare_render.py and moon-flight comparison data expose compositing errors against white and black. | Independent multi-size grounds, raster trace and delivery comparisons in art_vector.py and art_direction.py. Avoid inherited pixel cap and judging fidelity by error alone. Tested on poster, Windows and Linux. |
| GVCLab/SketchDirector @682936a9565a | No general reuse license identified. sketchdirector/agent/memory.py and experience_knowledge.py use experience signatures, overlap and success records. pyproject brings external model dependencies. | Knowledge only. ArtProject.cs uses local verified records, evidence before correction, context and image features. No source copied, model service or imported relevance cutoff. |

## H07 · Timing, mixing and delivery

| GitHub tree | Terms and evidence | Decision and proof boundary |
|---|---|---|
| audacity/audacity @22b01d1d1cae | GPL-3.0. au3/libraries/au3-wave-track/WaveClip.cpp trim boundaries, au3-project-file-io/ProjectFileIO.cpp sample blocks. | Existing independent art_audacity.py writer now paired with local PCM cues, envelopes and trims via art_media.py. Verify database and mix separately. Native UI round-trip still needs listening and edit tests. |
| FFmpeg/FFmpeg @9394096ec4ae | LGPL-2.1+ with optional GPL components. libavfilter/af_afade.c fade_gain, fftools/ffmpeg_mux.c write_packet and tests/fate/filter-audio.mak. | Previously separate encode. Use pinned local FFmpeg and FFprobe for video delivery, independent cue interpolation. Windows stereo and variable sequence tested. No binaries redistributed. |
| LMMS/lmms @66f72b7bd762 | GPL-2.0. src/core/Song.cpp loops, EnvelopeAndLfoParameters.cpp LFO attack. | Retain sequencing knowledge. MIDI instrument editing could add value for scores. No need to install an untested DAW for PCM effects, no native bridge claimed. |
| grimfang4/sfxr @48ce8f1ee395 | MIT. sfxr/source/main.cpp envelope stages, phaser buffer and frequency slide. | Independent procedural effects retained in art_play.py. Layer custom cues via art_media.py. No preset or engine port. |
| tomeyro/godot-sfxr @359243b38ed0 | MIT. addons/godot_sfxr/SfxrGenerator.gd and SfxrStreamPlayer3D.gd separate cutoff evolution and spatial playback. | Keep playback knowledge. Night Ferry uses rendered WAV cues. No spatial plugin installed or validated. |

## Additional candidates

The following are design references only. None is an installed dependency of these adapters.

| GitHub tree | Source, terms and decision |
|---|---|
| FreeCAD/FreeCAD @d95be81f1876 | LGPL-2.1. src/Mod/PartDesign/App/FeatureLoft.cpp links profile sections. Keep exact CAD work separate from art_blender.py mesh construction. |
| solvespace/solvespace @3fb73acef150 | GPL-3.0. src/group.cpp workplane normals inform extrusion. A geometric solver needs explicit engineering constraints absent in the visual plans. |
| openscad/openscad @15b25a09fd66 | GPL-2.0 with exceptions. src/core/LinearExtrudeNode.h tracks twist and slices. Use authored sections for controllable detail without an additional runtime. |
| CadQuery/cadquery @5d71e5f8fefd | Apache-2.0. cadquery/cq.py and Ex018_Making_Lofts.py retain pending wires for loft. Consider for exact solids only when an OCCT dependency is justified. |
| AcademySoftwareFoundation/OpenTimelineIO @8d601ce3c859 | Apache-2.0. src/opentimelineio/timeline.cpp distinguishes timeline and clip ranges. Keep seconds and frame rate explicit. No interchange adapter yet. |
| AcademySoftwareFoundation/OpenColorIO @3bbdb9a5771c | BSD-3-Clause. src/OpenColorIO/Processor.cpp caches transforms by bit depth. Prefer existing Blender color management. No separate color processor. |
| AcademySoftwareFoundation/OpenImageIO @61891b5210c1 | Apache-2.0. src/python/py_colorconfig.cpp exposes named spaces. Revisit for multichannel EXR work beyond current PNG proofs. |
| synfig/synfig @83317696ffcb | GPL-3.0. synfig-core/src/synfig/keyframe.cpp key identity. Keep knowledge for curve editing. No duplicate timeline host. |
| opentoonz/opentoonz @2ea5a69a8797 | Modified BSD terms, assets separate. toonz/sources/common/tparam/tdoublekeyframe.cpp ease and linked handles. Retain as drawing animation knowledge pending a native sheet workflow. |
| mltframework/mlt @6287c49b5ef8 | LGPL-2.1 core, check modules individually. src/modules/core/filter_luma.c period and duration. Existing single-sequence delivery works via FFmpeg. No multi-track video editor claimed. |
