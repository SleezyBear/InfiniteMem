# Iteration 41 — Completed development dataset and remaining validation gap

This expansion packages **500 questions, 490 distinct original history
prefixes, and 88 source-family components**. There are **3,244 distinct
context proposals**. Of those, **1,328 have definitive targets** and
1,916 are excluded from the learning inputs. The 500-question target was
met. The targets of 100 reviewed components and roughly 3,000 meaningful
judged comparisons were not met.

No ranker was trained. Compression's archived scores, candidate identities,
and baseline contexts were used without rerunning inference.

## Provenance and split

| Partition | Questions | Components | Definitive replacement or keep targets |
| --- | ---: | ---: | ---: |
| Training | 315 | 71 | 735 |
| Calibration and development validation | 185 | 17 | 593 |
| Independent final evaluation | 0 materialized | 21 reserved | 0 |

The final reserve carries forward two Set A conversational components
and 19 MemUse participants reserved before the original reviews. Their
evaluation contexts and labels were not prepared in this expansion.
The Set A reserve still requires a provenance check before it can count
as untouched by earlier work. The prior Set A validation fold is used
only for development calibration.

The evaluated workspaces had zero shared registered components, zero
shared archived original IDs, zero exact complete-history duplicates,
and zero exact substantive nonsynthetic exchange matches across
training and calibration. Full-content checks cannot rule out every
paraphrase or shared generator pattern. LoCoMo remains grouped with
its source-derived releases, and LongMemEval Oracle questions remain
previously exposed material. [Pilot ancestry and release audit](ITERATION41.md)

Corpus composition is 178 ConvoMem, 30 LUFY, 28 RUMBA, 254 registered
authored or generated stress cases, two LoCoMo, two LongMemEval Oracle,
three MemUse and three separately authored controls. Thus there are 33
genuine human–assistant questions from LUFY and MemUse. RUMBA's
simulated-user dialogues and the authored stress corpus are distinct
strata. There are reconstructed Compression traces for 490 questions.
The other ten are message-only reviews.

## What the annotations establish

The expansion reused the review work from Iterations 21, 32 and 41.
The coding agent separately judged 97 old/new evidence pairs from their
original wording, distinguishing a current answer, necessary attribution,
historical background, calculations that need both values, and updates
that were merely proposed. The dataset also includes 20 earlier
source-reviewed cases, 80 additional release-annotated evidence cases
and 254 cases with authored fixture supervision. One case uses both the
Iteration 21 and Iteration 32 review. These inherited annotations retain
their provenance. They are not counted as fresh AI semantic reviews.
RUMBA’s session-level labels remain separate from message roles.

| Original-message roles | Occurrences |
| --- | ---: |
| Essential | 1,410 |
| Essential support | 123 |
| Useful background | 211 |
| Redundant in context | 15 |
| Irrelevant | 5,790 |
| Misleading | 54 |
| Uncertain | 13 |

Only authored explicit negatives and specifically reviewed memories
receive an irrelevance label. Absent labels remain unknown. The high
irrelevance count is dominated by authored distractors, so it does not
measure how much natural history can safely be removed.

| Definitive decision | Training | Calibration | Total |
| --- | ---: | ---: | ---: |
| Beneficial | 78 | 20 | 98 |
| Harmful | 330 | 298 | 628 |
| Neutral | 281 | 231 | 512 |
| Keep the existing context | 46 | 44 | 90 |

The sources cover direct and indirect evidence, attribution, nearby
references, reasons and consequences, changed decisions, different
experiences, and already-correct packs. The archived paired evidence
also supplies 24 fully self-contained controls and one confirmed capacity
case. For that case, `inspection-releases`, the exact minimum including
all required originals and their recorded dependencies is **10,178
serialized characters**. All required originals were in the pool.
For natural cases lacking a reviewed minimum, capacity remains unresolved.

The insufficient-evidence controls and review notes distinguish missing
evidence from ambiguous references. These controls have message-level
annotations only.
There are 27 proposals across 16 questions that both add and drop
reviewed useful turns. Fifteen are definitive harmful cases, one was
judged neutral, and eleven remain unresolved. There are 584 proposals
adding multiple original turns, including 14 definitive beneficial
examples. Natural redundancy, ambiguous equal-utility trades, and
natural cases where keeping the current context should win are sparse.
All 90 definitive keep targets are authored cases.

## Operational candidate coverage

The offline generator uses stock ordering, already available candidates,
explicit reply groups, connected exchanges, and measured character
costs. It keeps the baseline as a candidate. It does not receive the
question's expected answer or use evaluator roles. The separately
constructed reviewer alternatives may use those roles to locate
diagnostic comparisons. Both generators are limited to original
in-pool messages.

The operational generator produced **44 definitive beneficial
proposals**. Of **78 reviewer-proposed definitive gains**, it reproduced
the exact same exchange **24 times**. Another 20 gains were unique to
the operational sampling, giving 98 total distinct gains. Only **six
operational gains are from conversational releases**. The main shortfall
for a ranker is finding a good choice to rank among real competing
exchanges. An exact miss can still overlap some members of a reviewer
exchange, and other deterministic proposal rules may expose different
choices.

The feature file keeps sampled before/after membership, character
costs, stock rank, lexical and semantic scores, anchor presence,
chronology, speaker, explicit group size and overlap with retained
messages. Feature rows contain no reviewer labels or partition roles.
Semantic and fused values were available for all 8,312 changed-turn
feature occurrences. BM25 was present on 5,524 and anchors on 11.
Missing channels are stored as nulls. Candidate context rows identify
the full before and after contexts by ordered IDs into the verbatim
original-history table.

## Agreement, quality gates and next experiment

A separate blinded reviewer agreed with the original pilot verdict on
29 of 35 comparisons. Two separately acting blinded reviewers agreed
on 34 of 36 additional comparisons. These are exact verdict agreement
rates on small selected samples, with no human adjudication. Across
both sets, nine conflicted decisions and four unresolved reviewed
decisions were excluded from definitive labels. The remaining unknown
comparisons were also excluded. All 3,244 context pairs and 1,328
admitted targets passed identity, order, exact size, feature separation,
and applicable preservation checks. Most targets derive from the
source-audit rules and have no separate blind review.
All 165 repository tests, Ruff lint, formatting checks for the new
scripts and the dependency check passed.

The dataset is usable for an exploratory learning curve. It is not yet
sufficient for a final generalization or zero-loss claim. The main
missing pieces are operationally discoverable gains and credible
alternatives in natural histories, feature-backed insufficient-evidence
and keep decisions, and a materialized independent evaluation on
genuinely unused histories. Local reserved participants should be
checked first. Expanding by repeating the synthetic templates would
increase row counts without filling those gaps.

After approval to train, fit the same small tree on the saved nested
25%, 50%, 75% and 100% training-component lists, holding the calibration
partition, proposal generator, and 6,000-character limit fixed. Report
paired required gains and losses, useful support, and complete questions
by provenance. Include how often any beneficial option was exposed.
Use the independent evaluation only after design and thresholds are
fixed.

## Deliverables

- [Machine-readable summary](../outputs/iteration41/completed/summary.json)
- [Originals](../outputs/iteration41/completed/originals.jsonl), [case targets](../outputs/iteration41/completed/case-targets.jsonl) and [contexts](../outputs/iteration41/completed/contexts.jsonl)
- [Runtime features](../outputs/iteration41/completed/runtime-features.jsonl), [training targets](../outputs/iteration41/completed/training-targets.jsonl) and [calibration targets](../outputs/iteration41/completed/calibration-targets.jsonl)
- [All decisions and independent votes](../outputs/iteration41/completed/all-decisions.jsonl)
- [Learning-curve components](../outputs/iteration41/completed/learning-curve-components.json), [final reserve](../outputs/iteration41/completed/final-reserve.json) and [verification receipt](../outputs/iteration41/verification.json)
