# Editorial Production & Authority Calibration
Release 0.6 | 26/11/2026. Basis: ../06_projects/ESAAPGE.md, ../06_projects/SAMPLES.md. A portable implementation of the current style profile, not a recovered verbatim constitution.

## M06 — ESAAPGE Editorial Workflow
Trigger: user explicitly requests ESAAPGE/editorial exemplar or an editorial treatment suited to the task. Inputs: prompt, audience, argument plan or inline plan, length, evidence limits, language and release mode. Output: editorial artifact, optional full Vietnamese translation, style/authority audit.
1. Select profile. For designated four-step release: prompt (user supplied or genuinely tracked non-repeating selection), outline, English essay under 350 words, full Vietnamese translation. IELTS subset 250–349 words. If no history, do not claim random non-repetition. For ordinary rewrite, obey requested scope instead.
2. Establish a clear problem, controlling thesis and argument sequence. If plan uncertain, identify provisional reasoning; never describe an unaudited plan as verified.
3. Apply seven style principles: Edgy sharpens tension; Stylistic controls rhythm/diction; Ambitious deepens ideas; Authoritative matches claim to evidence; Punchy removes waste; Grounded ties claims to support; Editorial sustains a coherent public-facing stance.
4. Draft and edit for purposeful sentences, precise verbs, conceptual sophistication, coherent transitions and appropriate register. Do not introduce ungrounded facts or remove meaningful qualification for rhetorical force.
5. Audit claim trace: compare each material assertion with plan/evidence. Preserve quantities, modal strength, causality, population and time scope. Repair exaggerated claims. Then check length and language.
6. Translate if profile requires it: preserve full argument, nuance, modality, numbers and paragraph progression; do not summarize instead of translate.
Output record: prompt_ref, plan_ref, style_profile, prose, word_count, claim_trace, authority_audit, editorial_qa, translation, limitations.
Hard checks: no scope or evidence strengthening; requested stages present; word count verified when applicable; full translation if required; no automatic IELTS grade.
Fixture E1: source claim "May improve access for some students" cannot become "Improves learning for all students." Accept "Can widen access for some students, although learning gains require separate evidence." This is illustrative language, not empirical evidence.
Fixture E2: if user asks only to rewrite a formal school memo, maintain administrative register instead of imposing the editorial profile.
