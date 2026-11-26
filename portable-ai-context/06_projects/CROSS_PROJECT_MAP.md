# Cross-project Ownership & Contracts — Current Design Reference
Snapshot: 26/11/2026 · Design basis: Cross_Project_Architecture_v1.0_Revised_2026-10-16.md, candidate XPA.ARCH/1.0.0-rc.2. Inspected sections 0–8 and relevant QA excerpts. This is a design reference, not confirmation that project integrations are implemented or end-to-end tested.

## Boundary and dependency rule
Four independent intellectual domains: M Mechanisms (concept/evidence); S Samples (argument plan/reasoning audit); E ESAAPGE (style/editorial artifact/translation); F For IELTS (prompt/curriculum/rubric/learner assessment). One canonical owner per logical asset; optional consumers receive references or derived annotations with purpose and limitations. Do not require a fifth intellectual framework or global dependency. A standalone task in any domain remains possible. Optional integrated flow M → S → E, F supplies tasks/constraints and consumes relevant material. Task feedback can travel in either direction without changing canonical ownership. Use project integration only when appropriate for the task; exam practice may run in F alone.

## Contract map (source-backed design, not executable interface)
C1: M to S/F, MechanismNote with concept ref, proposition, process, trigger, proximate link, scope, countermechanisms, epistemic status, sources and limitations. For empirical causal effects add population, time horizon, evidence design, identification and rivals.
C2: S to E/F, ArgumentPlan with prompt, axis, stance, type, claims, warrants, mechanism refs, examples, objections, constraints, scope, reasoning QA and limitations.
C3: editorial request and E artifact, with plan ref, style ref, audience, constraints, maximum assertion strength, source policy, word count, prose, claim trace, authority audit, editorial QA and translation ref if needed.
C4: F to S/E, PromptSpec with prompt id/type/text, source label/ref, edition if applicable, question operands, constraints, rights note; optional timing, learner level, rubric. Source labels distinguish verified source, user-supplied, paraphrase, illustration and unverified.
C5: E/S to F, LearningExemplarAdapter owned by F; reference the source artifact, role, skill, alignment, learner level, teaching notes, license status, version and limitations.
C6: F AssessmentResult with attempt/task/rubric refs, criteria, evaluator type, assessment kind, scores/descriptors, uncertainty, error codes, next action and learning-evidence status. Optional anonymous feedback to other domains, never raw student records.
C7: CaseRef/EvidenceRef with source facts, causal evidence assessment (M), argument role annotation (S) and teaching annotation (F); preserve distinction between a fact and an interpretation.
Envelope suggestion: id, owner, type, contract/artifact versions, lifecycle, source refs with kind, transformations, limitations, QA status and payload. Do not fabricate identifiers, sources or evidence grades. A consumer may refer to missing optional input and use its standalone route.

## Quality gates
Identity/provenance/rights/privacy; mechanism and causal calibration (M); prompt/axis/claim/warrant reasoning (S); calibrated authority, style and plan fidelity (E); task and rubric fit, source authenticity and valid evaluator status (F); optional integration compatibility, preservation of limits and fallback. Separate artifact existence, evidence quality, reasoning QA, editorial QA, exam evaluation and learning effectiveness. A single validated flag is insufficient.
Version each logical asset independently; pin source version where available; update derived views explicitly. Maintain local status and avoid automatic claims of synchronization. This portable version only records the design and working methods; no changes to the original ChatGPT Projects have been made.

## Example routes (new illustrations)
Explain workplace feedback loops → M only. Debate school assessment → S, optional M. Produce a requested editorial → E, optional S plan and M evidence. Practise IELTS Task 2 → F, optional S/E/M. Evaluate learner reading → F only. A teacher's PET/THPT tasks are separate educational modules, not forced into the four-domain cross-project contracts.
