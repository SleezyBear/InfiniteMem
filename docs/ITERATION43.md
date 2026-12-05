# Iteration 43 — Separate replacement generation from ranking

Giving the saved full-data tree better choices recovered **two required
evidence groups** that it missed with the original options. It still
lost **four groups Compression had delivered**. Complete questions
rose from 144 to 146 against the original-options replay. Compression
answered 148 of the 180 questions with registered groups completely.
None of the four saved trees met the zero-loss gate with expanded choices.

## Fixed comparison

All 185 calibration cases reproduced for each saved Iteration 42 tree.
The original choices, scores, source identities, serialized contexts and
paired metrics matched their archived receipts. The expanded run scored
the same 1,029 operational options plus 15 distinct reviewer-only
options. All 19 reviewer-tagged options, including four already offered
by the generator, reproduced their saved runtime features using the
existing feature builder and vectorizer. Zero were unrepresentable.

The reviewer-only additions included 11 definitive beneficial choices,
two definitive harmful choices, one disputed harmful judgement, and
one uncertain choice. This calibration inventory had no reviewer-only
neutral choice. The existing 231 definitively neutral nonbaseline
operational choices were offered in both arms. Disputed and uncertain
options were eligible for selection. Their annotations stayed outside
the ranker. The original context kept its existing zero-utility
option, and the trees, thresholds, original option order and
6,000-character allowance were unchanged.

## Results

| Saved tree | Labelled gains selected, original → expanded | Required gains / losses, original → expanded | Complete questions, original → expanded | Harmful / neutral / unreviewed selected, expanded |
| --- | ---: | ---: | ---: | ---: |
| 25% | 0 → 2 | 0 / 1 → 2 / 1 | 148 → 150 | 1 / 53 / 46 |
| 50% | 0 → 1 | 2 / 38 → 3 / 38 | 122 → 123 | 28 / 0 / 25 |
| 75% | 0 → 3 | 0 / 4 → 3 / 5 | 144 → 146 | 3 / 0 / 54 |
| 100% | 0 → 4 | 0 / 4 → 2 / 4 | 144 → 146 | 3 / 9 / 51 |

The expanded inventory had 20 labelled beneficial options on 16
questions, up from nine options on nine questions. The full-data tree
chose four of the 20. It stayed with Compression on ten of the 16
questions with a known gain, leaving 14 beneficial options unused.
Two other beneficial options ranked below unreviewed selections.
The four accepted beneficial swaps changed four conversational
contexts relative to the original-options run.

| Full-data tree | Compression groups / complete | Original options groups / complete | Expanded options groups / complete | Expanded required gains / losses |
| --- | ---: | ---: | ---: | ---: |
| Conversational, 73 questions | 65 / 44 | 64 / 43 | 66 / 45 | 2 / 1 |
| Authored, 112 questions | 552 / 104 | 549 / 101 | 549 / 101 | 0 / 3 |

Conversational gains included Mia's full A-level list and a more
grounded set of low-cost weeknight hobby ideas. The earlier Sato
snowy-landscape answer loss remained. The authored contexts selected
by the full-data tree were identical with either inventory, including
their three required losses. The full-data expanded arm gained six
reviewed useful-background occurrences and lost zero, compared with
one gain and zero losses with the original options. It gained and
lost zero separately labelled essential supporting turns and introduced
zero known dependency breaks. Both inventories kept 9/15 known latest
updates and 8/16 recorded old/new pairs. At 75%, expansion recovered
one latest update and still lost one. The 51 unreviewed full-data
changes leave their other usefulness effects unresolved.

## What prevented recovery

- **Missing choices.** Across the 28 incomplete conversational
  Compression contexts, 24 still had no labelled beneficial expanded
  option. This includes unreviewed candidates and gaps in the saved
  inventory. It does not establish that a useful swap was impossible.
  There was no confirmed true capacity failure on calibration. Among
  all 73 conversational questions, eight had a known beneficial
  expanded option and four of those were selected by the full tree.
- **Conservative rejection and competing options.** The full tree
  gave the safe yoga-time replacement negative utility and kept the
  old context. Its accepted reviewer choices show that generation
  matters. Its remaining missed or regressive choices show why adding
  options alone cannot meet the recall requirement.
- **Feature resolution.** In 32 same-question comparisons between
  definitively beneficial and harmful choices, there were zero
  identical input vectors. The 25% tree assigned all 32 comparisons
  to the same leaf and utility. The 50% tree ranked the harmful
  alternative above the beneficial one in ten comparisons. The 75%
  and 100% trees ranked all 32 beneficial alternatives above the paired
  harmful one, but the baseline or a different option could still
  win. These counts are pairs and may share a question. The available
  features express chronology, overlap and similarity. They do not
  explicitly encode a later statement superseding a fact about the
  same experience, or whether a short reply carries the actual answer.
  The diagnostic does not establish that additional features or data
  would fix those mistakes.
- **Questionable labels.** The original operational inventory includes
  the previously identified KPI proposal that gets registered credit
  for adding the old Q2 KPI without recovering the current Q3 KPI.
  Its label was left intact. The sensitivity report removes that
  question and four questions with disputed or unresolved comparisons
  from evaluation after selection. The full-data expanded result
  remains two gains and four losses, and all four trees still lose
  required evidence. For example, the 25% expanded result moves from
  two gains and one loss to one gain and one loss.

**Decision.** Better replacement generation has demonstrated value on
some conversational questions. It is worth investigating only alongside
a way to protect already-delivered required evidence and distinguish
the current answer from an old state. The existing ranker plus a larger
candidate inventory is insufficient on this panel.

The reports are retrospective. The reserved families and Set B were
untouched. No ranks were retrained, recalibrated or changed. All 165
tests, Ruff lint, formatting of the diagnostic script and the dependency
check passed.

- [Frozen comparison](../outputs/iteration43/protocol.json)
- [Model-by-model summary](../outputs/iteration43/summary.json)
- [Full-tree context receipts](../outputs/iteration43/evaluation-100.json)
- [Opportunity and feature audit](../outputs/iteration43/choice-audit.json)
- [Replay verification](../outputs/iteration43/replay-verification.json)
