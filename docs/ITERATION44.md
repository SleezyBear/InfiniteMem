# Iteration 44 — Decision on learned memory selection

**Infeasible within the project's constraints. Discontinue ranker
development and retain Compression.** The grouped search completed
132 development fits and 1,408 model, objective, feature, inventory and
policy cells. All five frozen model families were evaluated on 185
calibration questions. None passed the gate to open the reserve. The
program demonstrated that some better replacements exist, and it
failed to turn them into reliable natural-conversation recovery.

## Candidate coverage

The generators used already discovered original messages and their
explicit reply components. They tested a single victim component or
combinations of up to three, with the same 6,000-character allowance.
Absent verified labels remained unknown. The table reports the best
known safe required-group gain per question summed over calibration.
Its optimistic column includes additional unreviewed choices that
preserved recorded evidence and support. This column does not establish
that those swaps preserve every useful message.

| Inventory | Nonbaseline choices | Unreviewed | Verified natural groups recoverable | Optimistic natural groups | Verified authored groups recoverable |
| --- | ---: | ---: | ---: | ---: | ---: |
| Existing | 1,029 | 466 | 0 | 1 | 4 |
| Reviewed diagnostic union | 1,044 | 466 | 3 | 4 | 4 |
| Supported omissions, single victim | 3,952 | 2,096 | 3 | 20 | 4 |
| Supported omissions, combined victims | 6,447 | 3,571 | 3 | 26 | 4 |

The supported generator made known good natural choices available for
Mia's subjects, Dev's current weight and the Allied Innovations
reassignment. Combined victims exposed six additional conversational
questions with a possible required gain under existing labels, with
zero additional verified recoveries. The important gap was both
generation and supervision. A larger candidate inventory increased
the pool of unreviewed options faster than it increased verified choices.

The offline coding agent reviewed 24 targeted conversational
comparisons, 14 for training and ten for calibration scoring only.
The training review added seven beneficial, two harmful and three
neutral judgments, with two still uncertain. The calibration review
gave three beneficial and four neutral judgments, with three still
uncertain. Decisions on the disputed options stayed uncertain unless
an explicit preservation failure supplied independent evidence of
harm. The correction ledger retains the original labels. It records
77 inherited verdict changes, including the label that rewarded an
older KPI without recovering the current KPI.

## Frozen model results

Compression completed **148 of 180** questions with registered evidence,
including 44 of 72 conversational questions and 104 of 108 authored
questions. The table uses each family's grouped-development winning
policy and deployable experimental inventory. All families were also
replayed across the other inventories, including the reviewer diagnostic
union. The term conversational includes both simulated and original
human–assistant source releases.

| Frozen family | Changes | Required gains / losses | Conversational gains / losses | Complete questions | Known harmful / unreviewed changes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Regularized linear | 0 | 0 / 0 | 0 / 0 | 148 | 0 / 0 |
| Decision tree | 4 | 0 / 2 | 0 / 0 | 147 | 1 / 0 |
| Random forest | 0 | 0 / 0 | 0 / 0 | 148 | 0 / 0 |
| Boosted trees | 0 | 0 / 0 | 0 / 0 | 148 | 0 / 0 |
| Pairwise ranker | 0 | 0 / 0 | 0 / 0 | 148 | 0 / 0 |
| Direct bundle prioritization | 74 | 5 / 42 | 5 / 42 | 120 | Changed contexts lack complete replacement review |

The depth-four recall-weighted tree was the strongest non-abstaining
development candidate. It gained one natural required group with zero
registered losses in grouped CV, with seven unreviewed changes. On
calibration it recovered no required group and lost two authored
groups. Its three labelled beneficial choices removed irrelevant
context without recovering missing evidence. The authored complete
count fell from 104 to 103. The full calibration context volume fell
from 843,453 to 840,366 characters.

The direct learner used a separate supervised bundle score before the
existing fallback assembly. It gained five conversational groups and
lost 42, including two known essential supporting turns and 25 useful
background turns, and broke one reviewed dependency. Latest-state
delivery fell from nine to six, and both-state delivery from eight
to one. Explicit reply components were enforced separately from these
evaluator-only support judgments.

The initial direct replay mapped the archived `possible_continuation`
edge into the structural phase. The corrected replay restored its
graph phase using the same four frozen direct models. One development
context changed, removing one previously reported background loss.
No calibration context changed. The original and corrected receipts
both remain available.

## Objectives, features and learning curve

Ordinary and recall-sensitive objectives used the same groups and
inventories. Comparing the matched 704 policy cells, recall weighting
reduced required losses in 86, increased them in 40, and left 578
unchanged. It reduced known harmful choices in 88 cells, increased
them in 32, and tied in 584. It reduced registered gains in 111 cells
and increased none. This usually bought safety by declining changes.
The strongest pairwise policy preserved recall by retaining context
and recovered nothing.

For the selected tree and supported inventory, tightening the risk
limit from 0.40 to 0.20 at penalty 3 and margin 0.08 reduced grouped
development changes from 40 to 29 and removed the one required gain.
Raising the margin to 0.25 left nine changes, no required gain and
three unreviewed selections. Raising the harm penalty to seven also
eliminated that gain. A no-change policy cannot satisfy the recovery gate.

The chronology and relationship additions reproduced the base tree's
zero gains and two losses. Adding retained-content signals, alone or
with chronology, produced four authored gains and 12 losses, and
three unreviewed conversational changes with zero conversational
gains. In grouped development, the full cheap feature set increased
the number of loss-free cells with a natural gain from two to ten.
Every one of those cells still had unreviewed changes. These features
affected decisions but did not reliably distinguish useful additions
from removals that damage the answer.

| Saved training-family subset | Definitively labelled choices | Required gains / losses on calibration |
| --- | ---: | ---: |
| 25% | 382 | 0 / 0 |
| 50% | 2,507 | 0 / 1 |
| 75% | 2,846 | 0 / 5 |
| 100% | 4,226 | 0 / 4 |

These nested sets used 13, 26, 39 and 51 components. The full development
winners used 61 components and 4,271 labelled choices because the
expanded dataset added supervision in families absent from the older
curve roster. More labelled choices did not produce a natural recovery
trend. Of the 4,271 definitive training comparisons, only 94 were
beneficial, including 58 conversational positives. An additional
8,352 conversational training choices were unreviewed. These counts
are choices, with correlated choices held in the same grouped fold.
They do not establish adequate supervision for a definitive rejection
of all possible lightweight rankers.

## Cost, gate and verification

The complete grouped CV search took 34.3 seconds. Frozen refits took
84–237 ms per model. The serialized models were 4.2–15.0 KB. Median
selection on already calculated features was 0.08–1.24 ms, with P95
0.16–1.58 ms. The trace measured roughly 85 KB peak incremental
Python allocation for the selected scorer. The offline driver peaked
at 479.4 MB during data and replay work. Its footprint includes saved
experimental tables and is not the online engine's RAM.

The two bounded generators together took 66 ms median, 173 ms P95 and
265 ms maximum on already indexed calibration histories. Those numbers
exclude live search and feature preparation. No configuration earned a
full engine profile or independent evaluation. The calibration gate
required two-family natural recovery, at least 20% of known recoverable
natural failures, zero observed evidence or support losses, and no
unreviewed changes claimed as safe. Every candidate failed before the
resource qualification. The 21 reserved families and Set B stayed
untouched.

The replay reopened selected original contexts and verified exact size,
required-evidence deltas and dependency breaks. All 165 existing tests,
Ruff, formatting and dependency checks passed. The approved development
phase is complete. Continuing would require substantially more reliable
review of natural replacements, a safer candidate mechanism and evidence
that the available signals can establish the answer-bearing relation.
The current results do not justify allocating more iterations to that work.

- [Frozen program](../outputs/iteration44/program.json)
- [Development ledger](../outputs/iteration44/development-ledger.json) and [saved development models](../outputs/iteration44/development-models.jsonl.gz)
- [Frozen winners](../outputs/iteration44/frozen-winners.json), [calibration receipts](../outputs/iteration44/calibration-receipts.json) and [corrected bundle replay](../outputs/iteration44/direct-replay-corrected.json)
- [Consolidated results](../outputs/iteration44/summary.json), [diagnostics](../outputs/iteration44/diagnostic-summary.json) and [opportunity bounds](../outputs/iteration44/opportunity-bounds.json)
