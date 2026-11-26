# THPT English Item Production & Quality Assurance
Release 0.6 | 26/11/2026. Basis: ../06_projects/THPT_ENGLISH.md and the three theory files referenced there. These instructions operationalize teaching content; they do not establish a new official exam format.

## M07 — Sentence Rearrangement Builder
Trigger: dialogue, email/letter or paragraph exercises. Inputs: genre, grade, length, number of items, difficulty, answer format and applicable blueprint. Output: student version, key and rationale, QA ledger.
1. Write coherent source in intended order; identify function of each sentence and central topic. For dialogue set role alternation only where the chosen item format calls for it. For emails map communicative moves.
2. Mark strong reference, Given–New, adjacency, precedence, causal and discourse constraints. Distinguish A before B from A immediately before B. Use substantive links rather than repetitive markers.
3. Shuffle sentences and create distinct answer permutations. Each distractor should fail a documented constraint or overall communicative progression; avoid giving the key away by obvious formatting.
4. Solve the displayed item without relying on the intended key. Try alternative plausible orders, especially those satisfying local links but changing global progression. If two displayed choices work, revise or reject. When feasible, enumerate option orders for formal constraints; semantic coherence still needs review.
5. Record correct permutation, decisive evidence and why other choices fail. Verify answer-label mapping after shuffling. Assemble the requested count and export student/teacher versions if requested.
Hard checks: each option contains every sentence exactly once; distinct options; one defensible best answer; correct key after shuffle; clear rationale; no duplicated item. Difficulty and psychometric quality remain unverified without learner data.
Fixture I1: A introduces a school recycling scheme; B describes its collection points; C says these points reduced travel for students. With constraints A before B and B before C, ABC is the sole topological order. This only tests formal ordering of the illustrative constraints.

## M08 — Cloze & Reading Item Builder
Trigger: word-level cloze, phrase/clause/sentence completion or passage-dependent reading questions. Inputs: skill, text, grade/level, item count, source/rights and blueprint. Output: items, answer key, rationale, rejection log.
1. Choose authentic permitted text or create original practice text; preserve genre and scope. Identify intended construct before writing answer options. For reading record supporting passage span.
2. Word cloze: check required word class, inflection, collocation, idiomatic use, meaning and context. Long-unit cloze: check finite verb, clause function, reference, logical progression, parallelism and both sides of gap. Reading: distinguish literal detail, inference, main idea, vocabulary, reference and writer purpose as appropriate.
3. Construct plausible alternatives comparable in length/register when possible. Every distractor must have a specific reason to fail. Avoid ambiguity from legitimate alternative usage. Do not require unprovided background facts.
4. Independently answer from the final passage and options; audit modality, quantifiers and scope (some/all, may/must, suggest/prove), reference and grammar. If two answers defensible, reject or rewrite.
5. Verify count, unique IDs, option labels, key mapping, duplicates, no answer leaks, blueprint alignment. Balance answer distribution only after item quality; do not force arbitrary distributions.
6. For a full paper provide student copy without answers and teacher key/rationales; inspect actual exported artifact if requested. Distinguish structural QA from independent linguistic review and pilot data.
Hard checks: one defensible best answer in context; evidence span or lexical/grammar rationale recorded; every distractor has a reason to fail; answer mapping correct; no unsupported inference, leakage or duplicate item; empirical difficulty remains unverified.
Fixture I2: “The survey suggests that some participants may benefit.” An option “All participants will benefit” fails scope/modality. An inference “The benefit is possible for some” preserves the original strength. The pair illustrates scope testing, not a validated exam item.
Item record: id, construct, passage_ref, stem, options[{label,text}], answer, support_span, distractor_reasons, source_status, review_status, revision. Use student anonymity and no invented official provenance.
