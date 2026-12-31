# Realtime source review | 30 December 2026

Static review of selected files at pinned commits. License identifiers are repository metadata at inspection time. No upstream code, binaries, models or service defaults imported. Recheck file and dependency terms before direct reuse. Windows measurements apply only to our implementation.

| Source | SPDX | Evidence | Decision |
|---|---|---|---|
| [lymvista/DeskDive](https://github.com/lymvista/DeskDive/tree/68349a83f7df0d822dd96dd9ac20d9a7d2ed553c) | Apache-2.0 | [realtime.md](https://github.com/lymvista/DeskDive/blob/68349a83f7df0d822dd96dd9ac20d9a7d2ed553c/docs/realtime.md), [qwen_omni_realtime.rs](https://github.com/lymvista/DeskDive/blob/68349a83f7df0d822dd96dd9ac20d9a7d2ed553c/src/models/brain/qwen_omni_realtime.rs), [vision.rs](https://github.com/lymvista/DeskDive/blob/68349a83f7df0d822dd96dd9ac20d9a7d2ed553c/src/models/motor/vision.rs) | Separate media, cancellation and stale model events. Adapt the explicit stop channel now. Keep provider sessions separate from capture and bind future tool results to a generation. |
| [MiG-NJU/MiniSkydive](https://github.com/MiG-NJU/MiniSkydive/tree/463eaf46f43e0b141344f137e2e68cae5b82947e) | Apache-2.0 | [ScreenCaptureEngine.swift](https://github.com/MiG-NJU/MiniSkydive/blob/463eaf46f43e0b141344f137e2e68cae5b82947e/app/Sources/MiniSkydiveKit/Capture/ScreenCaptureEngine.swift), [skydive_session.py](https://github.com/MiG-NJU/MiniSkydive/blob/463eaf46f43e0b141344f137e2e68cae5b82947e/src/skydive_agent/api/skydive_session.py) | Swift grid sampling and display bounds inform change detection. Use exact PNG comparison initially to preserve small UI edits. Evaluate dirty tiles before encode at desktop resolutions. Avoid transplanting HUD exclusions. |
| [colonelpanic8/freefall](https://github.com/colonelpanic8/freefall/tree/59fddf69cab75d13418d34fae347e0b5cc537115) | MIT | [ScreenFrame.kt](https://github.com/colonelpanic8/freefall/blob/59fddf69cab75d13418d34fae347e0b5cc537115/android/app/src/main/java/io/github/colonelpanic8/freefall/skydive/ScreenFrame.kt), [SkydiveSession.kt](https://github.com/colonelpanic8/freefall/blob/59fddf69cab75d13418d34fae347e0b5cc537115/android/app/src/main/java/io/github/colonelpanic8/freefall/skydive/SkydiveSession.kt), [ScreenWebRtcFactory.kt](https://github.com/colonelpanic8/freefall/blob/59fddf69cab75d13418d34fae347e0b5cc537115/android/app/src/main/java/io/github/colonelpanic8/freefall/skydive/ScreenWebRtcFactory.kt) | Sequence and timestamps distinguish post-input frames. Keep monotonic capture time and sequence. Add action acknowledgments before invoking a model. WebRTC audio remains a separate transport decision. |
| [Nexting-ai/open-skydive](https://github.com/Nexting-ai/open-skydive/tree/a18c810c3d083f09224dac0765cf5818c19d8714) | MIT | [StreamingPlanner.swift](https://github.com/Nexting-ai/open-skydive/blob/a18c810c3d083f09224dac0765cf5818c19d8714/Sources/AssistantCore/StreamingPlanner.swift) | Async byte parsing emits incremental planner output. Port event boundaries for partial output, interruption and final action validation when a streaming client is bound. No provider dependency for observation. |
| [Mars-CRM-Agent/OpenSkydive](https://github.com/Mars-CRM-Agent/OpenSkydive/tree/25d75584eecaaecdde91b9ac43999f5646d7b30a) | MIT | [capture.rs](https://github.com/Mars-CRM-Agent/OpenSkydive/blob/25d75584eecaaecdde91b9ac43999f5646d7b30a/native-win/src/win/capture.rs), [realtime-turn.js](https://github.com/Mars-CRM-Agent/OpenSkydive/blob/25d75584eecaaecdde91b9ac43999f5646d7b30a/src/agent/realtime-turn.js), [capture-token.js](https://github.com/Mars-CRM-Agent/OpenSkydive/blob/25d75584eecaaecdde91b9ac43999f5646d7b30a/src/capture-token.js) | Windows capture prefers WGC with PrintWindow fallback. Implement client-only PrintWindow now. Test WGC next for GPU windows, compare client offsets and reject stale capture tokens before action. |
| [vercel-labs/agent-desktop](https://github.com/vercel-labs/agent-desktop/tree/433a9ca3624e44ebdd56827e9b5017fb19803a32) | Apache-2.0 | [observed_effect.rs](https://github.com/vercel-labs/agent-desktop/blob/433a9ca3624e44ebdd56827e9b5017fb19803a32/crates/core/src/actions/observed_effect.rs), [adapter_session.rs](https://github.com/vercel-labs/agent-desktop/blob/433a9ca3624e44ebdd56827e9b5017fb19803a32/crates/core/src/adapter/adapter_session.rs) | Keep element handles local to one observation. Separate delivered action from observed effect. Test pixel readback now and bind future UIA results to the target and frame. |
| [microsoft/Hybrid-Computer-Use](https://github.com/microsoft/Hybrid-Computer-Use/tree/3dce91a97018837ea4bf5522924e6851ec2cb4a0) | MIT | [NativeDesktop.StableCapture.cs](https://github.com/microsoft/Hybrid-Computer-Use/blob/3dce91a97018837ea4bf5522924e6851ec2cb4a0/computer-use/native/windows/ComputerUse.Windows.Runtime/NativeDesktop.StableCapture.cs), [NativeDesktop.Capture.cs](https://github.com/microsoft/Hybrid-Computer-Use/blob/3dce91a97018837ea4bf5522924e6851ec2cb4a0/computer-use/native/windows/ComputerUse.Windows.Runtime/NativeDesktop.Capture.cs) | Compare layout before and after acquisition. Drop resized samples. Extend the check to monitor geometry and UIA coordinates before enabling pointer mapping. |
| [zerotap-app/agent](https://github.com/zerotap-app/agent/tree/e1fb4be360a59e5ef20c72f7689cbd77fdb93946) | GPL-3.0 | [AccessibilityScreenReader.kt](https://github.com/zerotap-app/agent/blob/e1fb4be360a59e5ef20c72f7689cbd77fdb93946/agent/src/main/kotlin/com/inscode/zerotap/agent/accessibility/AccessibilityScreenReader.kt) | Accessibility cache invalidation and node bounds suggest fresh Windows UIA queries near actions. Android APIs are not portable. No source copied. |
| [Silung/OpenDroid](https://github.com/Silung/OpenDroid/tree/626239e9bfbba0586e5e47d8626ad3e1dd5e809d) | GPL-3.0 | [ChatSessionRepository.kt](https://github.com/Silung/OpenDroid/blob/626239e9bfbba0586e5e47d8626ad3e1dd5e809d/app/src/main/kotlin/dev/opendroid/app/session/ChatSessionRepository.kt) | Session index and individual chat state suggest separating local task summaries from full payloads. No Android storage or provider code needed. |
| [zephyr7030/DroidBridge](https://github.com/zephyr7030/DroidBridge/tree/57d0753f305202db366b42a9f93187360f07d1fa) | Apache-2.0 | [SecondScreenWindowProvider.kt](https://github.com/zephyr7030/DroidBridge/blob/57d0753f305202db366b42a9f93187360f07d1fa/root-frontend/src/main/java/com/droidbridge/root/SecondScreenWindowProvider.kt) | Second-display provider tracks its binding. Recheck PID and thread for each window. Display isolation still needs independent Windows evidence. |
| [Sanuu7/AndroidHarness](https://github.com/Sanuu7/AndroidHarness/tree/afc5fce1ee764500e4356a50109a28689bad3c7e) | MIT | [StreamRetrier.kt](https://github.com/Sanuu7/AndroidHarness/blob/afc5fce1ee764500e4356a50109a28689bad3c7e/app/src/main/java/com/androidharness/app/agent/StreamRetrier.kt) | Conflated signals and cancellation-aware retries inform a single pending frame. Keep uncertain side effects out of automatic retries. |
| [MadeAgents/TopoClaw](https://github.com/MadeAgents/TopoClaw/tree/f0c5c9385ebe8f17a73392cbadebff4de4f0b6e2) | Apache-2.0 | [session_keys.py](https://github.com/MadeAgents/TopoClaw/blob/f0c5c9385ebe8f17a73392cbadebff4de4f0b6e2/TopoClaw/topoclaw/agent/session_keys.py) | Agent and thread scoped session keys can separate local jobs and client reconnects. Do not equate a new peer with the same live session. |
| [barry-ran/QuickDesk](https://github.com/barry-ran/QuickDesk/tree/d17035010160cb4ac9061926bcc81a28410d3a36) | MIT | [VideoFrameProvider.cpp](https://github.com/barry-ran/QuickDesk/blob/d17035010160cb4ac9061926bcc81a28410d3a36/QuickDesk/src/component/VideoFrameProvider.cpp) | Video sink and frame-rate instrumentation suggest separating the producer from consumers. Use local pipe and counters now. Evaluate shared memory for sustained local preview before any remote transport. |
| [FunkusBangru/Mobile-Harness](https://github.com/FunkusBangru/Mobile-Harness/tree/69043f0376ce05a01ba8e8d217506acf69bd84f3) | MIT | [AgentDriver.kt](https://github.com/FunkusBangru/Mobile-Harness/blob/69043f0376ce05a01ba8e8d217506acf69bd84f3/app/src/main/java/com/jarves/mh/runtime/AgentDriver.kt) | Driver registry uses stable IDs. Reuse client capability discovery for future adapters instead of bundling Android terminal components. |
| [wuhene/freefall-windows](https://github.com/wuhene/freefall-windows/tree/a43194b5eaf116c5cff2f49af93f2d7764d1d64e) | MIT | [freefall-session.rs](https://github.com/wuhene/freefall-windows/blob/a43194b5eaf116c5cff2f49af93f2d7764d1d64e/native/freefall-session.rs) | WPF lifetime adapter delegates media and control to upstream. Keep UI lifecycle separate from capture. Check transitive licenses and transport grants before importing any client. |

### 0.8.0 review

Rechecked pinned MiniSkydive ScreenCaptureEngine (Swift, ScreenCaptureKit,
changed rectangles), ZeroTap AccessibilityScreenReader (Android accessibility)
and DeskDive realtime material. GitHub marked all three repositories unarchived.
MiniSkydive is a related implementation, not proof of the original SkyDive
source. No code or dependency imported. WinEvent and DOM MutationObserver
address local invalidation with the existing Windows and Edge stacks. No new
GPU capture or audio claims.

### 0.9.0 source adaptations

Tiles.cs ports two functions at the revisions linked above. MiniSkydive
FrameDiffEstimator.computeChangedMetrics uses our exact 128 px dirty cells,
including the top row and clipped edges, instead of sampled luma. See
MiniSkydive-LICENSE.txt. DeskDive src/models/motor/vision.rs image_url
contributes longest-edge sizing and rounding. GDI+ renders PNG locally.
See DeskDive-LICENSE-APACHE.txt, DeskDive-LICENSE-MIT.txt and DeskDive-NOTICE.txt.
These adaptations use Apache-2.0. Ship notices and license texts with binaries.
The browser snapshot is original DOM code. ZeroTap's Android AccessibilityService
is not a DOM provider.

### Windows 0.10.0

Gpu.cs directly calls Windows.Graphics.Capture through IGraphicsCaptureItemInterop,
IDirect3D11CaptureFramePoolStatics2 and D3D11 device/context COM methods.
See [Microsoft WGC interop](https://learn.microsoft.com/windows/win32/api/windows.graphics.capture.interop/nf-windows-graphics-capture-interop-igraphicscaptureiteminterop-createforwindow).
Zenny has workspace-local Microsoft.Windows.SDK.CPP and .x64 packages
10.0.26100.9457 under SDK/Windows-10.0.26100.9457. Both author signatures
verified with NuGet. These provide reference headers, WinMD and import libraries.
No SDK binaries bundled or required by build.ps1. No global SDK registration.

The original offscreen test returned entirely black PNGs despite successful
hardware setup. A small, nonactivating bottom window in the composed desktop
produced independently verified RGB changes. Cold initialization on Zenny was
over 200 ms. Use a shared pool for multiple changes and measure against the
existing CPU route per workload. No general GPU speedup claim.
