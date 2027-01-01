# Device context

ZennyHarness.exe skill-context returns the guide and both references embedded at build time. Refresh the installation after updating the guide. POCO unified_runtime.py --skill-context reads the existing POCO entry guide. Each entry points to the interaction and application references here. Expand by task. Keep the device checkout current, including agent-harness/personal-os/devices and, for POCO, ai-skills/local/poco. Use the shared strategy.mjs exports for advisory input planning when useful. Run node self-test.mjs here to verify the strategy. Native actions remain with the actual device.

## Historical binding (superseded)

# UHCI device context binding — 2026-12-13

Source package: a558a2f5c924262c6cde61598e18480dc8d3a7b1.

## Installed
The eight source files were verified against their Git blob IDs and copied from the previously tested sandbox to Knowledge/Skills/universal-hci on both devices. The existing entry points were extended with advisory context retrieval; no additional device driver, worker, permission, scheduler, input restriction or action route was created.

- Zenny: Runtime/ZennyUniversalAgent/agent.py skill-context returns the local SKILL.md, interaction reference and app cards; a successful child interaction-status also exposes skill metadata.
- POCO: Runtime/POCO-Agent/unified_runtime.py --skill-context returns the same three documents; --capabilities exposes the skill metadata. Use Path.home()/AI-Workspace on POCO because the runtime directory resolves to the existing poco-workspace path.

The model must read the context and apply it when planning. These CLI routes do not change ChatGPT's global instructions or automatically invoke strategy.mjs within a worker. Do not claim automatic adoption until the actual orchestration caller loads the context and demonstrates its use. Existing runtime permissions and verification remain unchanged.

## Device receipts
| Check | Zenny | POCO |
|---|---|---|
| Source files verified | 8/8 | 8/8 |
| Entry point context readback | PASS (3/3 docs exact) | PASS (3/3 docs exact) |
| Installed strategy tests | 20/20 | 20/20 |
| Runtime catalog preservation | Child status unavailable due to existing pin mismatch | PASS, 29 capabilities identical apart from skill metadata |
| Existing runtime regression | Not run | 18/18 mock |
| Live interaction readiness | Not verified | DONE, 1/1, verified=true, available=true; 381 ms CLI wall time |
| Live keyboard fixture | Not run | Not dispatched: existing workflow lock held (Errno 11) |

POCO readiness receipt: f2bfeed135b54d48a11656d9f0b46192. The 381 ms observation is not GUI task latency.
Zenny's pre-existing child-manifest mismatch is limited to zalo_composer_v36.py. Matching original backup found. Source review identified one modified function (recipient_probe) and one new function (_owner_request_observation); compile succeeds. The original and current pins differ. This unrelated change was not overwritten or admitted by changing its pin. The child route remains unverified.

The installed integration receipt is stored locally at Knowledge/Skills/universal-hci/local-integration-receipt.json. Source modifications were backed up before installation. No GUI input was delivered in this stage. Production GUI effectiveness remains unverified.

## Live fixture update — 2026-12-13
The previously recorded Zenny pin mismatch was reconciled by another active process and independently verified. A later live preflight showed the RDP host was foreground, contrary to its existing minimized lifecycle receipt. Restoring only that host's minimized state returned READY, without changing the guard. Existing native fixture then verified one step (exact text, independent UIA readback, selection, cleanup), in 4,881 ms. POCO workflow lock released naturally; existing routed keyboard suite passed 4/4 with native input and cleanup. See [live receipt](../evals/live-20261213.json). Scroll call was not dispatched because the host tool rejected it. These are fixture acceptance results, not general UI mastery or a before/after benchmark. The model-facing context index is now routed, but automatic context loading by ChatGPT is not established.

## Navigation and scroll follow-up
140 manifest pins reconciled after exact review of two concurrent source edits and 9 offline checks. The existing child session then completed a 6-step Explorer workflow, including UIA Invoke and exact destination readback (8,702 ms). Existing synthetic multi-control fixture verified tab selection and scrollbar position 91 plus visual state, with no native input calls; dialog remained unsupported before action (5,952 ms, partial supported subset). Neither result establishes native pointer or touchpad delivery. See [follow-up receipt](../evals/navigation-live-20261213.json). No POCO scroll retry following the previous tool rejection.

## Session 30 and retained touch evidence
Native keyboard fixture requalified on Zenny session 30 (6,189 ms, exact text, independent UIA readback, selection and cleanup). Historical DroidPilot projection-lab receipts show six verified touches, including two simultaneous two-pointer contacts; 26.92 FPS and 112.06 ms p95 end-to-end. Both receipts expose identical metrics, so count them as one observed trial, not twelve actions. Source inspection confirms the two-pointer count rather than double tap or pinch. Current projection status was IDLE and no new capture or injection was run. Native mouse and touchpad remain unverified; previous Zalo wheel scans were blocked. Keep this distinction in acceptance reports. See [resume evidence](../evals/resume-session30-20261213.json).

## Native Android swipe roundtrip
A live `swipe_xy` test on the existing private 40-row POCO fixture verified downward and upward viewport changes and returned to the initial rows. Down: rows 1–14 to 20–34, 2,907.04 ms; up: rows 20–34 to 1–14, 2,891.63 ms. Geometry and window identity held, with stable viewport readback. This establishes generic scoped coordinate swipe in the fixture, not pinch or drag-and-drop. Zenny's native pointer trial was not dispatched because the concurrently edited Zalo owner-send source no longer matched its pin; the newly observed diff changes post-send recipient continuity, not merely pacing, and was not repinned here. See [swipe receipt](../evals/swipe-live-20261213.json).

## Zenny native pointer fixture acceptance
Extended the existing synthetic native fixture, not the production app interaction routes. On session 30, actual click moved caret to [0,0] (37.80 ms), double-click selected [0,3] (22.34 ms), and drag selected [0,2] (23.78 ms). Exact content remained 123 and cleanup passed. Manifest integrity 140/140. The existing keyboard evidence is preserved. This proves native pointer delivery and text selection, not file drag-and-drop or physical touchpad injection. See [receipt](../evals/zenny-native-pointer-20261213.json). The original and modified source and manifest are retained on Zenny.

## POCO observable gesture QA candidate
Built an opt-in drag/pinch fixture from the source artifact whose APK matches installed DroidPilot 2.3.10 exactly. Candidate 2.3.11-uhci-qa, versionCode 35, passes Gradle assembleDebug (36 tasks), and signer matches installed APK. The fixture exposes actual drag destination and scale factor for independent readback. The current production APK is unchanged. Candidate is in POCO Download; normal Android install confirmation is required before four live tests. The older 2.3.8 candidate was removed from Download to avoid an accidental downgrade. See [build receipt](../evals/poco-gesture-qa-build-20261213.json).

## POCO gesture acceptance on 2.3.12
Installed APK hash matches the verified candidate. Drag right and left passed in 357.71 and 360.21 ms. Outward pinch changed fixture scale from 1000 to 1429 in 1183.38 ms. Inward scale 0.35 did not reach the 10% threshold during the first suite; later readback was 1354. A separate wide-span inward test with scale 0.2 changed 1354 to 702 in 2082.38 ms. These are four verified gesture types across two runs, not a single four-step suite or exact requested zoom ratios. Existing driver and fixture-only pinch route retained. See [evidence](../evals/poco-gesture-acceptance-2.3.12.json).
