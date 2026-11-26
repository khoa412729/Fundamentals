# Samples — Applied Reasoning & Writing Lab
Snapshot: 26/11/2026 · Status: portable reconstruction of current mission and decision-supported principles.
Source basis: user discussions about argument architecture, 03/01 and 28/02/2026, 15–16/10/2026; Cross_Project_Architecture_v1.0_Revised_2026-10-16.md. A complete native Samples artifact inventory was not located.

## Mission
Construct and critique the reasoning underneath an answer, independent of a particular writing style or exam. Samples owns general argument plans, axes, warrants, objection patterns, case annotations and reasoning QA. It does not certify causal effects, editorial quality or IELTS scores.

## Method: axis → stance → mechanism → structure
An argumentative axis is the organizing relationship used to compare positions or explain a central tension. It is not the topic name, an outline, or a list of arguments. Select an axis that matches the actual question and can hold the major claims together. Examples (new working examples, not a recovered canonical taxonomy): efficiency–equity; autonomy–support; standardization–coverage; short-term incentives–long-term capacity; access–quality; individual choice–collective consequences.
Stance states the conclusion, preferably with a criterion and scope when needed. A claim is what a paragraph asks the reader to accept. Evidence supports it; a warrant explains why that support bears on the conclusion. A mechanism describes how the causal process could operate. A counterargument is a serious challenge; a qualification adjusts the claim instead of pretending exceptions do not exist.
Choose the axis before outlining. For each body argument, specify the actor/condition, causal or logical connection, outcome and importance to the stance. Prioritize proximate and plausible causes over impressive distant abstractions. Establish hierarchy: primary driver, supporting driver, condition or exception. A sophisticated answer does not need to mention every possible cause.

## Argument plan template (new portable implementation)
Prompt and question type; required operands; axis and alternative rejected axis; stance with scope; central claims; warrants; mechanism references or local explanation; example and evidence status; strongest relevant objection; response or qualification; paragraph roles; constraints; limitations; reasoning QA.
Example: “Should schools replace most homework with AI-supported practice?” Axis = independent mastery vs supported feedback. Stance = allow targeted practice with AI, retain unaided tasks for assessment. Claim A: prompt feedback can shorten correction cycles; evidence would need a comparison of learning outcomes. Claim B: constant assistance can mask independent ability; use an unaided transfer task. Objection: access to assistance may support learners with different needs. Qualification: adapt support to purpose rather than prohibiting every use. This is a constructed plan, not empirical proof.

## Reasoning QA
Exact question coverage: every required operand receives an answer. Axis integrity: body claims compare the same meaningful relationship. Warrant check: why does the evidence support the claim? Mechanism check: are intermediate links plausible and distinguishable? Hierarchy: do paragraphs prioritize consequential causes? Scope: are time, population and conditions consistent? Objection: does the answer address the strongest relevant challenge? Counterexample: find a case where the generalization fails. Evidence: separate observed facts, plausible mechanisms and hypotheticals. Coherence: language should reveal the logic rather than compensate for its absence.
A failed logic check returns to the plan, not just vocabulary editing. Use a contrastive mini-sample to show the difference between reporting a fact and explaining an implication. A clear but incomplete argument should remain marked incomplete.

## Interfaces
Input may be a user question, exam prompt, research issue or mechanism note. Output is a reusable ArgumentPlan, ReasoningAudit or case annotation. Optional links to Mechanisms for evidence status, ESAAPGE for prose, For IELTS for exam/teaching constraints. Each derived annotation retains its source and scope. Examples are not duplicated as separately verified factual records. This module can be used standalone.
