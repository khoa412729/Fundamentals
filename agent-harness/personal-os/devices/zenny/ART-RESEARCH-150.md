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

## January 2027 · Pen, perception, type and expression

* [NVlabs/flip](https://github.com/NVlabs/flip/blob/6540b718977062a930874cd054e82b866a2e8a70/src/cpp/FLIP.h)
  (BSD-3-Clause, FLIP-LICENSE.txt). Adapted the CPU LDR color, point and edge
  filters in art_flip.py with existing NumPy and OpenCV. Compare the embedded
  adapter against reference means in art_production_test.py. No CUDA or HDR.
* [perfect-freehand](https://github.com/steveruizok/perfect-freehand/blob/176e00f2399f4969e1b0965c5921d96a3e50ce9f/packages/perfect-freehand/src/getStrokeOutlinePoints.ts)
  and [fit-curve](https://github.com/soswow/fit-curve/blob/ac27af13e8cb17c119a9147a819eb75ab6910762/src/fit-curve.js)
  (MIT) supplied comparison implementations. art_vector.py independently
  computes elliptical nib offsets and fits handles with chord parameters
  and iterative subdivision after Schneider (Graphics Gems, 1990).
* [Typst](https://github.com/typst/typst/blob/172df910adba27499c471d187b2b4461ea109828/crates/typst-layout/src/inline/linebreak.rs)
  (Apache-2.0) informed paragraph-wide selection. Independent Inkscape
  measurement and balancing use live text and protected phrases.
* [VRM Addon](https://github.com/saturday06/VRM-Addon-for-Blender/blob/589393c875c454b11cd4ba399db4ebfd2b46caea/src/io_scene_vrm/common/human_bone_mapper/mpfb_mapping.py)
  (MIT or GPL-3.0-or-later) provided a role cross-check for MPFB game.
  art_blender.py validates the game skeleton and selected expressive morphs.
  Full Rigify retargeting and learned muscle models remain separate work.
* [scikit-image](https://github.com/scikit-image/scikit-image/blob/52119f7c079d200725812d32f4c8cfe7be1d2d74/src/_skimage2/feature/texture.py)
  (BSD-3-Clause for this part) informed regional contrast in art_compare.py.
  ArtProject.cs lessons retain the viewing context and a human or agent reading.
  Other tracing, palette, brush and rig libraries remain research candidates.

## Performance and review follow-up

Source decisions below build on manual bone tracks, three expression channels,
raw pressure and comparison by region. The implementations use existing hosts.
Private studies and host verification stay separate from source evidence.

| Source at revision | Evidence and disposition |
|---|---|
| makehumancommunity/mpfb2 113dd36d0fc0 | GPL-3.0-or-later, bundled assets CC0. services/humanservice.py, faceservice.py and standard rig data. Keep the installed extension. art_blender.py uses stock HM08 loops and editable accessories. |
| saturday06/VRM-Addon-for-Blender 589393c875c4 | MIT or GPL-3.0-or-later. common/vrm1/expression_preset.py and editor/vrm1/property_group.py informed separate gaze and blink channels. No VRM exporter. |
| PieroFra/FlexForge 815d8379f895 | GPLv3. tests/test_muscle_anim_bake.py informed GLB weight checks. Retain native keys and verify playback instead of a muscle dependency. |
| DanielSWolf/rhubarb-lip-sync db4fcbfa0c51 | MIT. json-exporter.cpp, animation-rules.cpp and tweening.cpp. art_speech.py reads inline drawings and implements continuous transitions. No recognizer bundled. |
| Premik/blender_rhubarb_lipsync_ng 482830340f1e | MIT. mouth_cues.py and mouth_shape_info.py. Independent absolute-time sampling with short closures. |
| espeak-ng/espeak-ng dd0b123d3975 | GPL-3.0-or-later interface. speak_lib.h and vi_rules. External Linux speech test with phoneme timing, corrected against the intended transcription. No runtime dependency. |
| vrm-c/vrm-specification 94e82dd346fa | VRMC_vrm_animation-1.0. Reference only, no blanket license assumed. art_retarget.py recognizes humanoid hints. |
| pixiv/three-vrm d381848d37a6 | MIT. VRMHumanoidRig.ts and VRMHumanBoneName.ts. Semantic chains and normalized motion informed independent mapping. |
| godotengine/godot b729a56c8996 | MIT. scene/3d/retarget_modifier_3d.cpp. Rest-frame compensation and target hierarchy checks in art_retarget.py. Test both source and game playback. |
| KhronosGroup/glTF af88c0b9fedc | CC BY 4.0 specification/2.0/Specification.adoc. Independent packed buffer, channel and sampler reader including cubic splines. No external URI resolution. |
| google/ink 1d4be1fb10e5 and google/ink-stroke-modeler 5e12994d5054 | Apache-2.0. brush_tip_modeler_helpers.cc and stylus_state_modeler.cc. art_vector.py filters pressure bidirectionally by travel while retaining lifts. No pointer prediction or C++ runtime. |
| DaltonLens/DaltonLens-Python 3cba5e6a7c8f | MIT. simulate.py, Machado endpoint matrices in art_critique.py with DaltonLens-LICENSE.txt. Proofs in linear light. |
| JohannesBuchner/imagehash 60556dfd72fb | BSD-2-Clause. imagehash/__init__.py, dhash. Independent regional directional comparisons. |
| jwagner/smartcrop.js 0e207ed91062 | MIT. smartcrop.js importance and crop generation. Prefer explicit subject coverage and boundary cuts to inferred saliency. |
| facelessuser/coloraide 73347d6acf22 | MIT. contrast/wcag21.py. Compare median linear luminance of stated pairs. This cannot certify text contrast. |
| material-foundation/material-color-utilities 8423f34a2301 | Apache-2.0. cpp/quantize/wsmeans.cc. Fixed palette roles in Lab for cross-shot comparisons. No cluster learning or theme generation. |

Run art_face_test.py, art_retarget_test.py and art_gesture_test.py in offline
Blender for host cases. Run art_speech_test, art_compare_test, art_vector_test
and art_production_test with unittest for timing, review and adapter checks.
