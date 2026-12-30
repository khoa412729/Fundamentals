# Methodology Library — v0.6
26/11/2026 | Portable procedural reference for user-authorized AI work.
This directory operationalizes the knowledge in ../06_projects/ and the personal/interaction model in ../CONTEXT.md. It does not create a new intellectual project, replace the underlying knowledge owners or assert external validation. The method IDs M01–M13 are new local identifiers for this library.

## Use
Read Bootstrap and the relevant user preferences, choose the smallest matching method and consult its source module if needed. Preserve task-specific instructions. Methods are instructions for a model or human operator, not automatically executable software. Follow source rights, privacy and authorization. Do not run every method for every task.
- 01_REASONING.md: M01 argument architecture, M02 mechanism diagnosis, M03 trade-offs and challenge.
- 02_IELTS.md: M04 Task 2 production, M05 feedback and transfer.
- 03_EDITORIAL.md: M06 ESAAPGE editorial and authority calibration.
- 04_ASSESSMENT_ITEMS.md: M07 rearrangement, M08 cloze/reading.
- 05_TEACHING_RESEARCH.md: M09 PET teaching, M10 education research.
- 06_EXECUTION_QA.md: M11 execution/repair, M12 risk-based QA, M13 source-to-obligation.

## Common run record
Use only where useful: run_id, method_id, version, objective, inputs and source_refs, constraints, assumptions, step outputs, actual tool evidence, QA criterion/result/evidence, blockers, deliverable and next action. A missing field may mean unknown or not applicable; do not fabricate. For a quick chat answer, use the method silently and return relevant reasoning rather than exposing unnecessary paperwork.
Status semantics: PASS requires a performed check, FAIL an observed failed check, UNVERIFIED a check not run, NEEDS REVIEW unresolved qualitative judgment, N/A a justified non-applicability. Independently record delivery/write/readback vs semantic quality vs real-world effectiveness.
Fixture tests embedded in method files are examples and acceptance specifications. A deterministic structural check of them is not cross-model, linguistic, psychometric or empirical validation. Cross-platform evaluation requires actual model outputs with matched inputs and a reviewer.
## Routing examples
IELTS essay → M04, optionally M01/M02; editorial → M06; explain mechanism → M02; compare subscriptions → M03; create exam items → M07/M08 plus M12; PET lesson → M09; study design → M10; document interpretation → M13; create/update/repair artifact → M11 and M12 proportional to risk.
When updating, change the underlying project knowledge first if its meaning changes. Revise the affected method and tests; maintain current-state instructions only. No automatic synchronization is claimed.

## Device-control skill
For device GUI work, use [device interaction guide](../../agent-harness/personal-os/devices/interaction-guide.md) alongside M11/M12. Prefer the existing entry-point skill-context command when connected to a device; use the skill's advisory strategies and inspect actual capability metadata before planning. This routes a model when it reads this index; it does not install a global ChatGPT setting or add an execution gate.
