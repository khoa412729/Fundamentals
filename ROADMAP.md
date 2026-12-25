# Fundamentals — Integrated Roadmap

Updated: 25 December 2026, 12:30 ICT (UTC+7). The [portfolio](agent-harness/operational/PORTFOLIO.md) is the canonical index across projects: its [current progress](agent-harness/operational/PORTFOLIO.md#current-progress--25-december-2026-1230-ict) is replaced at each checkpoint and wins over this page. This is a roadmap, not a release authorization.

| Track | Where it stands | Next |
|---|---|---|
| [POCO](agent-harness/operational/POCO-PRE-UXUI.md) | Phases 1 to 4 done on 24 December 2026, phase 5 (AI on the phone) paused on 25 December until a better model fits; AI Connector 5.5.1 installed on 25 December | The owner's look at the pages new in 5.4 and 5.5, then the owner names the next work |
| [Rift Suite](https://github.com/khoa412729/Rift-suite) | One offline champion-select app since 25 December 2026, with four pages; Core, Laboratory and Yi Lab are retired | The owner's use of the app and fixes to it ([decisions](https://github.com/khoa412729/Rift-suite/blob/main/AGENTS.md)) |
| [ACC](automation/CURRENT.md) | Running but not in use: since 15 December 2026 its queue holds only its own daily check (v1.1.12 revision 26) | The owner decides whether it keeps running or is paused; [research](automation/RESEARCH.md) is separate |
| [Personal AI OS](agent-harness/ROADMAP.md) | v3.2 Production Adoption, PASS_LIMITED_SCOPE | Use what exists and expand only for a demonstrated need |
| [Zenny](ai-skills/local/universal-hci/OPERATIONAL-STATUS.md) | Accepted for practical use on 15 December 2026 | Windows tasks on demand |
| [Sandbox](https://github.com/khoa412729/Sandbox) | Private; holds its own roadmaps | See that repository |
| OCI | Retired on 21 December 2026 | None |

## Responsibility boundaries

Personal AI OS is the Chat-first cognitive and coordination layer. ACC is the bounded durable operational runtime on Google Sheets / Apps Script. Specialized systems own their domain logic. Version numbers are independent. Integration does not imply a new engine, a new permission, automatic Chat activation or a continuously running model.

# History, 9 to 10 December 2026

Everything below is kept as it was written. The table above and the portfolio replace its next steps, versions and open gates.

## Historical next decisions (superseded by current portfolio)

Complete the ACC v1.0 soak review with preserved evidence. In parallel, evaluate real use of existing Personal AI OS artifacts. Then scope ACC v1.1 against useful authorized tasks. ACC v2.0 is the planned convergence milestone; its detailed design depends on v1.1 evidence. No speculative Personal AI OS version increment.

The owner's milestone direction is recorded in the [ACC roadmap](automation/ROADMAP.md); detailed acceptance gates are proposed and subject to review. No production or permission changes are authorized by this document.

ACC v1.1 candidate CI passed (offline only); see [execution checkpoint](automation/execution/checkpoint.json). v1.1 production and bootstrap PASS_LIMITED_SCOPE; autonomous receipt and recovery open.

ACC v2.0 read-only integration rehearsal: [scope and evidence](automation/unified-runtime/README.md). No runtime promotion.

ACC v1.1.1 Run Now deployed with a single manual request; live terminal receipt pending. Scheduled admission is independently gated.

ACC v1.1.1 scheduled review live completion recorded; 24h observed counter gate remains open. See automation/execution/run-now-acceptance.json.

ACC v1.1.1 all live gates observed passing; final post-24h replay pending. Unified Runtime has separate gates.

2026-12-10: **ACC v1.1.1 accepted (defined scope).** Scheduled review 4/4 verified; post-24h observed counter window 28h20m, 339 worker cycles, 1 missing slot, zero new exception cycles; 144 Monitor receipts (134 archived) replay verified. CI 48549987942 SUCCESS. Production remains RUN, revision 15. No continuous uptime claim; v2.0 release gates remain separate.

## v2.0 accepted-baseline read-only integration

ACC v1.1.1 revision 15 remains production. Host adapter `createUnifiedRuntime` reuses the existing Personal AI OS facade and exact deployed validators. `rà soát vận hành hợp nhất` selects the bounded read-only workflow. Actual ACC and GitHub captures verified by CI: 19/19 new checks and historical 11/11. 144 ledger rows verified; exact current selected CI runs matched; no additional worker GET, new trigger or expanded scope. Native audit was in progress (8/9); offline full-chain validation succeeded. Rift Yi Lab QA CI success is not domain acceptance; B01–B04 remain blocked. No OS registry transition, domain execution or v2 production promotion claimed. [Checkpoint](automation/unified-runtime/checkpoint.json).

2026-12-10: **Unified Runtime host lifecycle PASS_LIMITED_SCOPE.** Existing Operational Registry revision 34, job `acc-v2-unified-operations-review` COMPLETED, four real persisted transitions, six pinned evidence reads and six independent connector readbacks. All 34 registry links verified. Apps Script CI 48555470460 and Personal AI OS Runtime CI 48555470355 SUCCESS. v1.1.1 revision 15 remains deployed. Rift domain execution and production v2 promotion remain blocked; no new scheduler, registry, permissions or dispatch. Immutable evidence review is not fresh telemetry.

## Owner scope correction — 2026-12-10 (supersedes earlier gating language)

ACC v2.0 acceptance concerns technical integration and orchestration, not in-game experiments, empirical calibration, or Rift product release. B01–B04 are retained as Rift's internal evidence limitations and do not block ACC. Existing accepted ACC worker v1.1.1 revision 15 and operational registry revision 34 remain unchanged. No extra trigger, new engine, permissions, or Rift write. The earlier native-gate local execution claim is not supported by independently recorded execution output; the retained expected-result artifact is a fixture, and CI 48566390844 verified fixture and route guards only. Native execution is optional and not an ACC gate. Historical commits remain intact. Host integration version and Apps Script source version are independent; no redundant worker promotion implied.

2026-12-10: **ACC v2.0 Unified Runtime — PASS_ACCEPTED_TECHNICAL_SCOPE.** Corrected owner scope verified by CI 48587442471 SUCCESS, exact persisted lifecycle revision 34 and existing source pins retained. Rift empirical validation is out of scope. Native gate fixture is not an executed native receipt. Host integration accepted; existing Apps Script worker remains v1.1.1 revision 15, no worker v2 deployment claimed. No new permissions, trigger or production cutover required to accept this host integration. Next: actual routine use and demand-driven maintenance, not additional speculative infrastructure.
