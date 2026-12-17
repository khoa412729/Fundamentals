# POCO — Pre-UX/UI Consolidation: Clean Foundation

Owner direction: 2026-12-17. Status: ACTIVE, implementation incomplete.
Canonical POCO development plan, linked from the Fundamentals portfolio. This consolidates former Packaging & Storage and Runtime & Knowledge phases; it is not a new runtime, scheduler, permission system or automatic job.

## Objective and scope

Complete the unfinished DroidPilot, Termux and NOVA consolidation before the UX/UI overhaul. Preserve verified useful capabilities, remove unnecessary duplication and discretionary restrictions, absorb reusable knowledge, unify POCO identity, resolve existing defects and produce an integrated, tested foundation. Optimize useful capability versus complexity, not APK size or test count for its own sake.

POCO is the Android agent; Zenny is the Windows agent; ACC coordinates supported operational jobs; ChatGPT remains the primary reasoning/interface. [POCO source](https://github.com/khoa412729/POCO) owns implementation and release evidence. Fundamentals owns shared planning and handover. Preserve existing authorizations, required platform/security permissions, production data and concurrent commitments. Apply the latest owner direction and existing minimal-necessary-constraints guidance; do not add arbitrary hardcode, refusal rules, approval gates, policy engines, extra orchestration layers or a separate scheduler. Reuse existing components. Evaluate inherited constraints against actual user requirements and technical/security necessities rather than automatically preserving them.

## Current verified checkpoint (historical evidence, not live telemetry)

- POCO 5.2.8-poco, version code 127, package/update identity retained. Source baseline [022ee9d](https://github.com/khoa412729/POCO/commit/022ee9d44318e40252f8145fa25cb4bd1107cf92); main and rebirth matched at last verification. Signed APK 88,695,840 bytes versus 125,895,712 bytes previously (29.55% smaller); installed SHA-256 matched. Android 68/68, repository Python 29/29, Node transport 13/13. Actual generic isolated Settings navigation passed on retest; all six observed physical foreground samples unchanged and display released. The initial post-naming test observed a physical foreground difference of undetermined origin.
- Slim packaging, Linux-only package/source-map removal, retired llama.cpp/SmolLM2, Tasker adapter/local checkout, AVF Bridge V1, and trial cache cleanup completed in verified scope. About 1.04 GiB reclaimed across the two cleanup rounds. Keep historical evidence; do not repeat passed work merely for a new phase.
- Champion workflow retired; eight shared primitives extracted (isolated surface, region OCR, ordered navigation, transition recovery, document picker, artifact integrity, parallel pipeline, knowledge). General Settings example verified; not proof of every novel workflow.
- POCO application, GitHub repository, active RDC identity, canonical CLI, release artifact naming and local repository renamed; remaining internal/infra/docs/contract naming incomplete. Prior audit found 93 tracked files containing NOVA; distinguish historical references and compatibility identifiers from unwanted active names.
- Runner restored and verified by smoke workflow. [Naming release](https://github.com/khoa412729/POCO/actions/runs/50065848554): build/sign/install artifact independently verified; last observed CI install-verification step had not reached a terminal receipt. Re-read current outcome before acting.
- Sharp WASM PNG generation timeout also existed before slimming. Debian I/O stall recovered by VM restart; root cause unverified. Stale Wireless ADB endpoint corrected once; durable recovery still to assess. Current production status must be checked live.

## Execution evidence — 2026-12-17 UTC

- **Baseline reconciled.** Both GitHub branches and the clean Debian checkout were at [022ee9d](https://github.com/khoa412729/POCO/commit/022ee9d44318e40252f8145fa25cb4bd1107cf92). The signed CI artifact and installed base APK independently hashed to `e167601fae8720f8ec78c62e2c6a09a9154728204473506d90da93c66122d1ad` (88,695,840 bytes). The authenticated listener returned 5.2.8-poco/127, package-update startup, bound accessibility and working embedded shell. The pinned guest SSH route and both RDC devices responded. Wireless ADB was off at the later connectivity observation. No closed ACC grant was reused.
- **Release failure isolated.** [Run 50065848554](https://github.com/khoa412729/POCO/actions/runs/50065848554) ended in failure after signing. The Android event log records package replacement at 13:45:32 UTC, removal of the Terminal task with its display at 13:45:33 and restart by PackageUpdateReceiver. The guest worker lost its channel at 13:45:35, with a different guest boot and no deploy receipt afterwards. This explains why in-place installation succeeded but its own guest could not attest it. The earlier I/O incident is a separate question. Do not reinstall this build to manufacture a receipt.
- **Remaining drift.** Of 79 tracked companion files, only ACC-mobile-contract.json differed in the live directory. Both copies still advertised 5.1.57-nova. The six payload roots include two links back to the 5.2.7 dependency trees. Preserve unique native and signing recovery inputs during consolidation. Runner registration, legacy connectivity and obsolete device enrollment still require reconciliation.

## A. Architecture Consolidation — OPEN
Map actual entrypoints, callers, state, contracts and evidence for Unified, Universal, Autonomous, Adaptive, Goal Agent/Goal Runtime, Agent Gateway, Execution Engine, Reliability, Recipe Runner, Graph Learning, Multimodal and ACC Mobile. Consolidate overlapping implementation at the appropriate existing responsibility boundary; preserve useful execution, perception, navigation, recovery, knowledge and persistence. One coherent execution surface, not necessarily one source file. Remove redundant intermediary layers where evidence supports it. Keep native Android and Debian roles distinct. No new framework solely to unify existing frameworks.

## B. Legacy & Constraint Elimination — OPEN
Assess Peer Bridge, AVF Vision V2, old Termux connectivity, bootstrap trials, old acceptance/backup scripts, deprecated entrypoints and fixture-only implementations. Trace actual callers and data dependencies before removing; preserve reusable code and unique evidence. Audit inherited and agent-added hardcode, guards, refusal/stop conditions and fixture assumptions. Remove or adapt discretionary limitations that do not serve owner requirements or mandatory security/technical correctness. Do not turn audit into a new policy engine. Preserve necessary OS/account permissions and explicit owner choices.

## C. Dependency & Storage Consolidation — OPEN
Consolidate the six build-payload trees, redundant slim build checkout, native libraries/binaries (hash, ABI and usage), npm/Python dependencies, build intermediates and workspace backup duplicates. Reuse validated build inputs and preserve useful recovery artifacts. Verify actual storage reclaimed and production usability; do not impose arbitrary size target. Investigate Sharp WASM PNG timeout, fix or use suitable existing backend. Retain validated Slim and completed physical cleanup.

## D. Capability & Knowledge Harvest — OPEN
Verify/reuse the eight shared primitives from completed champion capture/upload. Extract missing practical mechanisms from recovery incidents, previous DroidPilot/NOVA history, game-automation, Android-automation and remote-execution repositories already researched, ACC and Zenny where relevant. Distinguish inspected, extracted, integrated and live-verified evidence; do not import whole repositories or their arbitrary constraints by default. Integrate useful knowledge into existing implementations and demonstrate reuse on non-specialized tasks. Retire task-specific implementations only after preserving useful general capabilities and necessary evidence. Research does not automatically authorize a new product or new transport deployment.

## E. Identity Consolidation — OPEN
Finish NOVA -> POCO across active app text, CLI, runner and infrastructure names, npm/embedded packages, release/build environments and configuration, workspace, ACC contract, documentation, notifications and scripts; handle obsolete offline enrollments through supported authorized mechanisms. Inventory remaining references, not blind string replacement. Preserve historical receipts and Git history; migrate identifiers only with consistent readers/writers and continuity of signing/package identity, enrollment, credentials and private data. Keep compatibility where genuinely needed and document it. No need to erase historic spelling. Application, repo, active RDC and primary CLI already renamed; runner display registration, other active names and cross-runtime contract remain incomplete.

## F. Infrastructure & Defect Resolution — OPEN
Resolve existing Debian I/O stall/root cause and practical recovery, Wireless ADB endpoint changes, GitHub runner and release verification receipt, Sharp WASM timeout, source/runtime divergence, virtual display lifecycle, native input reliability, duplicate job logic and measured runtime latency. Diagnose actual failures rather than add speculative restrictions or layers. Retain accepted transport; full RDC Independence and future reliability expansion remain subsequent roadmap phases.

## G. Contract & UX/UI Readiness — OPEN
Unify existing capability catalog, health, connectivity (RDC/ADB/embedded shell/Debian), job lifecycle and receipts, artifact and knowledge metadata, error/recovery reporting, configuration and ACC interface as needed for truthful future UX. Reuse actual state, not parallel display-only state. No new dashboard, UX overhaul or speculative functionality in this phase. Ensure implementation and contract align; distinguish capability discovery from real task acceptance.

## H. Integrated Production Acceptance — OPEN
Build from synchronized source, sign with the existing identity, install in place and verify artifact identity. Verify relevant existing functions, device observation/OCR/input/navigation, isolated background execution, recovery, files/artifacts, knowledge reuse on different work, ACC interoperability and performance versus baseline. Compare source, live runtime and deployed artifact. Use risk-proportionate regression and actual end-to-end evidence; fixtures alone are not production acceptance. Close verified work, report unresolved actual limitations without creating arbitrary gates. Do not reset accepted capabilities or replay uncertain external effects.

## Execution grouping and roadmap
A+B (architecture and legacy) with D (harvest) as appropriate; C+E (storage and naming); F+G (defects and contracts); H (integrated production acceptance). Independent items can proceed in parallel, not a mandatory serial gate chain. Update evidence/disposition here as work is actually performed. Continue feasible authorized actions in the same task, rather than stop at interim diagnoses. User determines goals and scope; agents choose technical implementation.

1. Pre-UX/UI — Clean Foundation (current active plan).
2. UX/UI Overhaul (after consolidation; retain the existing UX design documents as inputs).
3. RDC Independence.
4. Reliability & Persistent Execution.
5. Native Intelligence & Adoption (AICore/HyperAI and practical use).

This supersedes the POCO-only maintenance disposition from 2026-12-15 and previous phase 1/2 ordering. Zenny and ACC retain their independently established directions. Existing defects in scope may be fixed now; do not expand into full future phases without owner direction.

## Discovery and handover
Agents working on POCO should read this plan from the Fundamentals portfolio, inspect current source and live state, resume outstanding work and record verified results with evidence links. Use the current registry/receipt interfaces for actual supported ACC jobs; planning rows are not queued jobs and must not be inserted as fake runtime receipts. The plan itself grants no extra permissions, starts no autonomous model session and does not imply all AI clients automatically load repository context.
