# High-Agency Execution & Risk-Based QA
Release 0.6 | 26/11/2026. Basis: ../CONTEXT.md sections 02–03, 01F (C05/C09/C10/C11/C14), 09. A portable runbook, not an automation already running.

## M11 — Execute, Continue & Repair
Trigger: requests such as “Thực hiện”, “Tiếp”, “Làm lại”, artifact production, connector work. Inputs: last relevant deliverable, current instruction, retained constraints, actual tool access, destination and risk. Output: requested result, evidence and precise incomplete-state report.
1. Resolve intent and checkpoint from current context. Use actual previous artifact or tool readback when needed. For “Làm lại”, identify observed failure and cause before changing; preserve unrelated correct material.
2. Determine smallest sufficient route; confirm destination, access, prerequisites and safety. Ask only if missing information materially changes outcome or required authorization; otherwise use safe assumptions and disclose them.
3. Read before write; make scoped edits; protect against concurrent changes when possible. Separate attempted action, tool-confirmed write, readback and independently verified quality. On ambiguous response, inspect state before retrying to avoid duplicate writes.
4. Deliver usable partial work if blocked. Never claim future/background execution without actual scheduling or an available execution feature. Never claim tools, tests or files not used/created.
5. Verify final state; when fixing a failure, rerun relevant regression checks and update dependent records. Report output links only when grounded in observed result.
Hard checks: evidence supports each status; no unauthorized side effect; no invented link; requested output delivered or blocker explicit; preserve unchanged constraints.
Fixture X1: connector accepts a write but a readback differs. Status = write accepted, verification FAIL; inspect and repair. Do not call it complete.

## M12 — Efficient Assurance
Trigger: checking work, optimizing QA, releasing educational/document artifacts or analysis. Inputs: deliverable, acceptance criteria, affected components, severity/likelihood, available tests and time. Output: QA plan, executed checks and findings.
1. Define invariants and failure impact. High-risk failures (wrong answer, privacy leak, legal misstatement, incorrect financial computation, lost/overwritten data) require direct checks or escalation. Cosmetic changes get lighter checks.
2. Choose minimum adequate checks: schema/format, unit/logic, independent semantic review, source verification, integration/readback, and regression where relevant. Reuse verified results only within unchanged scope.
3. Execute and retain evidence; distinguish deterministic checks, assistant review, independent human review, empirical testing and simulations. A test plan is not execution; a model's self-assessment is not independent.
4. For failures, diagnose → repair → rerun affected checks and dependent outputs. Avoid repeated redundant gates that add cost without improving assurance; do not skip material checks merely to save tokens.
5. Report per criterion: PASS, FAIL, UNVERIFIED, NEEDS REVIEW or N/A with reason. Keep artifact existence, logical correctness, language, factual accuracy and outcome validation separate.
Hard checks: actual test output or inspected evidence for PASS; scope/time/version recorded; no inferred overall quality from file existence; critical failure not hidden.
Fixture X2: key labels align structurally but two cloze answers are semantically plausible. Structure PASS, semantic FAIL, release blocked until repaired. No average score that masks the failure.

## M13 — Source-to-Obligation / Professional Document
Trigger: interpreting school direction, laws, circulars, administrative drafts. Inputs: actual document, current legal/organizational context, role, intended product. Output: source-linked requirements and minimal compliant action plan or draft.
1. Read supplied source, identify issuer, date, number, scope, effective date and addressees. For current law or updates check official sources. If unavailable, state what is missing, do not infer from filename.
2. Extract exact obligation and responsible role with source location. Separate mandatory, conditional, recommended and unclear items; distinguish teacher of subject, homeroom teacher, department and school management.
3. Convert obligations into action, deadline if sourced, minimum evidence, owner and dependency. Flag actual ambiguities for competent authority. Do not turn suggested support into mandatory paperwork.
4. Draft in the appropriate Vietnamese administrative register and format; fill only verified data, mark unknown placeholders, preserve distinction draft vs signed/submitted.
5. Verify facts, references, role fit and deliverable. If actual evidence absent, supply collection templates, not fictitious completed proof.
Hard checks: exact source, issuer, scope and responsible role established; mandatory and optional actions distinguished; missing facts and evidence clearly identified; draft status preserved; no invented legal reference or completed proof.
Fixture X3: an instruction addressed to school management does not automatically impose all reporting tasks on an individual subject teacher. Identify the actual delegation and source first.
