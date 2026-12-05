# Iteration 40 — Learned memory selection data audit

**Stopped before training.** Set A can measure required-evidence coverage.
Its existing annotations do not provide enough trustworthy examples of
which whole memories can move down together with their dependencies,
with enough separate families left to test that behavior on unseen
conversations. No tree was fitted, calibrated or evaluated.

## What is available

| Registered Set A track | Development cases | Earlier validation cases | What the labels establish |
| --- | ---: | ---: | --- |
| Synthetic | 3,213 | 1,486 | Authored evidence groups, explicit distractors and, where supplied, useful support and dependencies. Scenario variants share source families. |
| ConvoMem | 428 | 72 | Original evidence turns, including ordered changes. The releases supply no explicit irrelevance labels. |
| LUFY and RUMBA | 612 | 279 | LUFY identifies original evidence turns. RUMBA identifies sessions. Neither release labels other turns as irrelevant. |

A RUMBA session hit can be an unrelated turn from the right session.
It is suitable for measuring the registered coverage, with exact-turn
training limited to manually reviewed sources. For updates, an earlier
fact may still be needed for a question about the change or the reason
for it. Supersession is a relationship, and its relevance depends on
the question.

## What is usable for learning a packing decision

- **Iteration 22.** Each archived fold contains 60 natural questions.
  Ten development questions and nine earlier validation questions have
  both a known positive and a known negative somewhere in the unchanged
  pool. Only **two development questions and zero validation questions**
  have both an available required group omitted by Compression and a
  judged irrelevant turn already occupying its packed context. Even
  those two require a separate check for space, dependencies and
  already-represented information.
- **Iteration 29.** The 16 natural question reviews include five
  supersessions, two sets of equivalent originals, five supporting
  turn occurrences, and 16 judged irrelevant turn occurrences. Two
  development questions have both a reviewed original omitted from
  the pack and a reviewed negative already packed. One of those is
  an equivalent-alternatives case. Neither supplies a verified
  successful replacement on its own. The eight earlier validation
  questions supply zero such pairs. Its 22 controlled questions are
  a separate source of narrow contrasts.
- **Other reviewed roles.** Iteration 32 checked 111 paired changes
  and documented cases where an update still needed the original
  explanation or identifying neighbour. Iteration 34 reviewed 37
  wrong-link cases and could distinguish the underlying events in 34.
  A wrong link does not establish whether either endpoint is dispensable
  for a particular question. Iteration 38 reviewed 30 background turn
  occurrences on 16 natural questions, including separately sufficient
  witness sets. This review does not label all material a packer would
  displace. Iteration 39 confirmed one natural redundancy decision in
  16 questions.

These panels overlap, so their counts cannot be added as independent
training examples. Of 56 registered natural source-family components,
54 occur in at least one of the checked Iteration 21, 22, 27, 29, 32,
38 or 39 panels. The two remaining components are conversational.
Absence from these panels does not establish that a family has never
been examined. The audit did not find a separately reviewed natural
calibration and fresh validation set with the needed judgments on
both sides of a replacement. Treating unlabelled turns as negatives
would create labels the evidence cannot support.

## Existing signals and decision

The earlier Iteration 21 audit found that raw cosine differed within
all 938 tied top score tiers and raw BM25 differed within 934. Yet
using raw cosine to break those ties lost 391 previously reachable
groups at the starting-memory stage. Existing relationships expanded
coverage by 192 groups beyond fused top seeds there. This supports
using relationship information to preserve reach and validating old
and new states together, but it does not show which features would
predict a safe replacement. Message size establishes whether an
exchange fits, while the evidence labels must establish what it adds
and what displacing an earlier exchange would cost.

No learned performance, paired gains or losses, latency or RAM result
exists for Iteration 40. The data readiness decision leaves open
whether a small tree could learn useful distinctions from better
supervision. The missing data are reviews of competing whole
exchanges in actual packed contexts, including the support each
exchange needs and the distinct information each contributes.

All 165 existing tests passed. Repository Ruff lint and the
dependency check passed. The [data audit](../outputs/iteration40/data-audit.json)
records the counts, family coverage and hashes of the inputs read.
