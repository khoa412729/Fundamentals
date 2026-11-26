# Reasoning & Decision Methods
Release 0.6 | 26/11/2026 | Portable operating specification, not an independently validated reasoning engine.
Basis: ../06_projects/SAMPLES.md, ../06_projects/MECHANISMS.md, ../CONTEXT.md section 01F. Domain definitions stay with their source owners; these are procedural implementations for reuse.

## M01 — Argument Architecture
Trigger: essay planning, critique, debate, analysis of a position. Inputs: exact question, audience, constraints, available evidence. Output: ArgumentPlan plus audit.
1. Extract required operands: what must be explained, compared, evaluated or recommended? Preserve qualifiers and requested viewpoint.
2. Generate two plausible organizing axes, then choose the one that best connects the required operands. An axis is a relationship/tension, not a topic. State why the alternative is less useful when the choice matters.
3. Write one controlling stance with criterion and scope. If evidence is insufficient, make the conclusion conditional rather than forced.
4. For each major claim, identify warrant, mechanism where relevant, support/example and implication for the stance. Separate evidence from hypothetical illustration. Order by explanatory importance, not rhetorical flourish.
5. Steelman the strongest relevant objection, determine whether it defeats, qualifies or leaves the thesis intact, and update the stance if needed.
6. Outline paragraph roles and audit before prose. A failing argument returns to the plan.
Hard checks: every operand answered; common axis; warrant for major inference; evidence appropriate to claim; no certainty inflation; no contradiction between conclusion and body.
Output record: prompt, operands, axis, stance, claims[{claim,warrant,support,status,scope}], objection, response, outline, limitations, QA.
Fixture R1 (illustrative): "Should schools replace most homework with AI-assisted practice?" Axis independent mastery vs supported feedback. Conditional stance: allow supported practice, retain unaided assessment. Feedback can help identify errors; it does not establish retention without transfer evidence. Counterpoint: accessibility benefits. Fail if the answer merely lists AI advantages or claims measured improvement without data.

## M02 — Mechanism Diagnosis
Trigger: why/how questions, social/workplace mechanisms, causal hypotheses. Inputs: outcome, context, actors, observed evidence, time horizon. Output: MechanismNote or diagnostic plan.
1. Define outcome, population and baseline; identify who acts and what constraints or incentives they face.
2. Build a short process chain from trigger to proximate behavior to outcome; add feedback only if supported or explicitly hypothesized.
3. Generate at least one material rival explanation for consequential claims. Identify confounding, reverse causation, measurement error or selection when relevant.
4. Specify evidence that would discriminate between explanations; identify what could falsify the leading claim.
5. Calibrate status: hypothesis, heuristic, observational support, causal evidence or unknown. For a numerical effect require source, population, design and estimand.
6. If a practical decision is needed, design a reversible intervention or comparison and define outcome and stop/review criteria. No promise to run it unless actually done.
Hard checks: mechanism not merely a label; links and boundary conditions explicit; causal claim no stronger than evidence; rival tested or marked unresolved.
Fixture R2 (illustrative): late homework rises after introducing a new platform. Rival mechanisms: login friction vs harder tasks vs changed reporting. Compare access logs, difficulty and comparable assignments before attributing the rise to the platform. No causal effect asserted.

## M03 — Trade-off & Independent Challenge
Trigger: choosing tools, subscriptions, work processes, products or strategies; user requests critique. Inputs: options, constraints, baseline, criteria, current evidence. Output: conditional recommendation and reversal conditions.
1. Identify objective and non-negotiables; reject infeasible options before ranking. Include status quo.
2. Compare options on the same criteria: quality, time, direct cost, opportunity cost, uncertainty, compatibility, reversibility and downstream effects as relevant. Use sourced values and units; leave unknown cells unknown.
3. Separate measured quantities from judgments. Use scenarios or sensitivity only when assumptions are explicit. Never invent weights, precise probabilities or benchmark results.
4. Challenge the strongest premise and test an alternative explanation. Ask what evidence would change the choice; avoid performative disagreement.
5. Recommend the option that meets constraints with best justified trade-off; give threshold for changing it. Prefer a low-cost reversible experiment when evidence is weak.
Hard checks: no asymmetric criteria; no false precision; current information verified when material; recommendation follows stated criteria; independent counterpoint included when consequential.
Fixture R3: comparing AI subscriptions includes output quality, quota, accumulated context, integrations, migration and actual task tests, not only model benchmark. If quota data are missing, defer a numerical ranking and suggest equivalent tasks.
