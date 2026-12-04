# Benchmarking protocol v1.1
Goal: a portable, chat-native simulation framework, not feature parity with commercial games. Keep the GM lean. This is a proposed internal rubric; no external game has been empirically scored.

## Reference systems
Dwarf Fortress: independent world/history and multiscale simulation.
RimWorld: causal events, pacing and emergent stories.
Crusader Kings III: character incentives, asymmetric relationships and institutions.
Football Manager: delegation, organization and development.
Red Dead Redemption 2 / The Sims: routines, believable everyday life and contextual reactions.
AI Dungeon / Versu: natural-language agency and social narrative.
Generative Agents (Park et al. 2023, https://arxiv.org/abs/2304.03442): memory, reflection, planning and evaluation by ablation.
These are design reference points, not claims of equal architecture or numerical comparisons. Verify specific features before quantitative comparisons.

## Maturity
0 absent; 1 specified; 2 executable or demonstrably playable in an isolated scenario; 3 integrated and repeatably tested; 4 robust across genres and long runs; 5 validated longitudinal experience plus maintained regression suite. No maturity promotion from prose alone. Assign unknown when evidence is missing. Report distribution, evidence and blockers, not an arbitrary completion percentage.

24 capabilities: world autonomy, LOD, clock/agenda, causality; traits, NPC autonomy, directional relationships, memory; event generation, eligibility/RNG, cascade, emergence, pacing, immersion; economy, progression, delegation, player agency; transaction integrity, RNG replay, persistence, visibility, portability, context efficiency. Rate each separately. Do not average unknowns as zero.

## Experience rubric
Weights (provisional): immersion 20, emergence 15, agency 15, human believability 15, continuity 15, progression 10, replayability 5, interaction fluidity 5. Each rated 0–5 with transcript excerpts: 0 destructive/absent, 1 frequent breakdowns, 2 inconsistent, 3 adequate, 4 convincing, 5 consistently excellent. Report weighted score only after all dimensions are observed; use at least two reviewers where possible; separate subjective ratings from invariant failures. No score without playtests.

## Experimental protocol
Compare A plain AI, B same AI + GM protocol, C B + kernel, D C + campaign adapter/checkpoint. Keep model/version, prompt, initial state, player script, seed policy and sampling settings matched; log differences. Use at least 3 independent trials per narrative scenario per configuration, report counts and variation, no claim of statistical significance from small samples. Measure critical canon/agency/ledger/visibility violations, needless tool calls and context volume per 100 turns, save/load equivalence, and player ratings. Run 200-turn actual chat replay separately from 200 kernel transactions. Use Blackridge, esports management, agent management and a non-management exploration campaign; do not mutate canonical saves. Read-only turns do not advance. Stop at material decisions. Preserve failed tests and evidence. No test run during ordinary play unless warranted; run benchmark at development checkpoints.
