# Iteration 42 — Lightweight learned memory selection

**The ranker failed the recall gate at every training size.** None of
the four trees selected a labelled beneficial operational replacement.
The full-data tree delivered zero additional required evidence groups,
lost four, and reduced complete questions from 148 to 144 of 180 with
registered evidence. Retain Compression as the reference.

## Frozen design

All four fits used the same depth-three weighted Gini tree and a minimum
of 12 training rows per leaf. Class weights give equal total mass to
each class, equal mass to each family within a class, and equal mass
to each comparison in that family and class. The Python standard
library was used for training on the existing Windows workspace
because scikit-learn was unavailable. The fitted trees are plain JSON.

Training used only definitive labels. Reviewer-proposed examples were
included for supervision using the same available feature fields.
Calibration operation ranked every archived operational alternative,
including those with unreviewed outcomes. Reviewer-only proposals
were available to the separate diagnostic arm. Keeping Compression's
context had utility zero. A change needed to exceed that utility using
the tree's weighted beneficial leaf share minus three times its harmful
share. The decision rule, features, generator, and 6,000-character
limit were fixed before training.

The 315 training questions span 71 families. Of those, 51 contributed
definitive comparison targets. The saved learning-curve lists partition
those 51 families. Their row counts are uneven, so this is a family-level
curve rather than a comparison of equal-sized increments of labels.
Calibration had 185 questions from 17 different families and 593
definitive prediction targets. The replay ranked 1,029 nonbaseline
operational options. Ten calibration questions had archived
Compression contexts and no saved operational replacements.

## Learning curve

| Training family subset | Families | Definitive training comparisons | Prediction accuracy / macro F1 on 593 labels | Required gains / losses | Complete questions, of 180 | Labelled harmful / unreviewed changes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 25% | 13 | 35 | 55.1% / 0.360 | 0 / 1 | 148 | 0 / 46 |
| 50% | 26 | 394 | 85.0% / 0.680 | 2 / 38 | 122 | 28 / 25 |
| 75% | 39 | 427 | 92.6% / 0.729 | 0 / 4 | 144 | 2 / 53 |
| 100% | 51 | 735 | 84.5% / 0.654 | 0 / 4 | 144 | 3 / 52 |

The 50% tree's two gains came with losses on the same questions.
No subset increased the number of complete questions. Prediction
improved through the 75% subset, then declined. The full tree called
7 of 20 labelled gains beneficial, including just 1 of 9 operational
gains. It also called 36 labelled harmful operational comparisons
beneficial at classification time. The utility rule and competition
within a question explain why fewer of those mistakes were actually
selected. There were only five definitive conversational prediction
rows in the operational calibration subset, compared with 575
authored comparisons. The aggregate prediction score mostly measures
the authored cases. [Prediction by corpus](../outputs/iteration42/prediction-by-corpus.json)

## What reached the context

| Condition | Required groups / 656 | Complete / 180 | Conversational groups / 100 | Conversational complete / 72 | Authored groups / 556 | Authored complete / 108 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Compression | 617 | 148 | 65 | 44 | 552 | 104 |
| Full-data tree | 613 | 144 | 64 | 43 | 549 | 101 |
| Best labelled operational option | 622 | 152 | 66 | 44 | 556 | 108 |
| Reviewer-proposed option | 624 | 155 | 68 | 47 | 556 | 108 |

The full-data tree kept the original on 121 questions and changed it
on 64. Nine changes were labelled neutral, three harmful and 52
unreviewed. All 52 unreviewed changes were in the conversational
cohort. It kept Compression on eight of the nine questions with a
labelled beneficial operational option and chose an unreviewed change
on the ninth.

The full-data tree gained one reviewed background turn and lost none
of the separately labelled essential-support or background turns.
It introduced zero recorded dependency breaks. It displaced three
required groups on authored questions and one on a LUFY question.
On the LUFY question, it replaced Sato's short direct answer about
seeing snow with an offer of help about education. The effect on
unreviewed useful support cannot be determined. Compression and the
full tree both delivered the latest state in 9/15 reviewed update
cases and both recorded states in 8/16 paired cases. The 75% tree lost
one latest state. Across four strict no-memory controls, Compression
and every tree still supplied memory on all four.

The full tree added 13 explicitly irrelevant sources and removed ten,
moving the total from 698 to 701. Median context decreased from 5,874
to 5,806 characters. The lower context size did not preserve recall.

## Which limitation mattered

- **Opportunity.** Seven of 73 conversational questions had a reviewer
  replacement with a definitive gain. The exact beneficial exchange
  was absent from the operational choices on all seven. The diagnostic
  reviewer swaps restored the yoga-time update and Mia's complete
  A-level list. These were among the ten calibration cases without
  recorded operational alternatives. That missing coverage is a
  limitation of the frozen candidate inventory. It does not establish
  how the generator would behave if replayed on those cases.
- **Ranking.** The tree selected none of the nine labelled beneficial
  operational options on their questions. The eight authored choices
  were already available to it, including four that recover missing
  groups and four that correctly use no memory. The model's decisions
  therefore remain a separate limitation even with a good choice present.
- **Label quality and current facts.** The one labelled conversational
  operational gain supplies an old Q2 KPI. It does not supply the
  newer Q3 KPI for the current question. The frozen oracle gives it one
  registered group because the prior state is an annotated group.
  Excluding that stale addition leaves no demonstrated current-fact
  recovery in the operational conversational diagnostic. It leaves
  the other four operational oracle gains and four added complete
  questions intact. The label and receipt remain unchanged.
- **Features and training coverage.** The larger trees all split first
  on the fused score of removed material. The full model also uses
  source position and semantic scores. Those distinctions help predict
  a number of authored labels, but they did not reliably identify
  safe conversational replacements. The experiment does not isolate
  inherently insufficient features from sparse natural supervision
  or the shallow tree's limitations. The 25% subset had only two
  harmful examples; 180 were available at 50%. This supports treating
  the curve as uneven coverage, even with class balancing.
- **Capacity.** No genuine capacity failure was confirmed on this
  calibration panel. The one previously proven 10,178-character
  minimum belongs to training. The reviewer recoveries fit in the
  original 6,000-character allowance. The maximum required context
  on the remaining conversational failures is unresolved.

## Computational cost

| Training subset | Tree fit time | Serialized model | Added selection ms median / P95 / max |
| --- | ---: | ---: | ---: |
| 25% | 0.60 ms | 1,954 B | 0.136 / 0.165 / 0.306 |
| 50% | 17.30 ms | 4,532 B | 0.139 / 0.165 / 0.206 |
| 75% | 18.49 ms | 4,625 B | 0.139 / 0.155 / 0.188 |
| 100% | 33.89 ms | 5,951 B | 0.140 / 0.166 / 0.223 |

The timed selection pass aggregates recorded features and scores the
alternatives. It excludes initial retrieval and per-message feature
production. Extra peak traced Python allocation during selection was
1,384 bytes in the separate allocation probe. The offline process
peaked at 184.4 MB working set. Full engine RAM with the embedding
model loaded and total live retrieval latency were not measured.

## Decision and verification

Do not advance this tree to independent evaluation. Consider a
proposal-generation investigation and stricter update labels before
training another ranker. A subsequent experiment should measure
whether the generator can expose reviewer-verified choices on real
conversations while preserving supported context.

All 2,960 context receipts were reconstructed byte-for-byte from
their original sources and checked for selection identity, chronology
and capacity. Model and receipt hashes match the frozen manifest.
All 165 tests, Ruff lint, formatting checks for the new files and
the dependency check passed. The reserved final histories and Set B
were untouched.

- [Frozen design](../outputs/iteration42/protocol.json)
- [Completion manifest](../outputs/iteration42/complete.json)
- [Full model](../outputs/iteration42/model-100.json) and [full evaluation](../outputs/iteration42/evaluation-100.json)
- [Context and coverage audit](../outputs/iteration42/audit.json)
