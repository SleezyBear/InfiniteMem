# Iteration 41 — Training data for memory selection

The later expansion and its learning inputs are in the
[completed development dataset report](ITERATION41_DATASET.md).

The first annotation batch contains **50 questions, 50 distinct original
history prefixes and 44 source-family components**. The coding agent
reviewed 248 original message occurrences and 35 actual Compression
replacement proposals. All proposed contexts fit the existing
6,000-character allowance. The verdicts are AI-reviewed and await
independent review.

## Supplementary releases

| Release | Provenance, annotation and license | Use for this project |
| --- | --- | --- |
| StratMem-Bench | The 657 examples derive from LoCoMo. Generated queries and factual memory roles were checked by annotators. Its Apache-2.0 repository labels short fact records as `must`, `nice` or `irr`. The upstream LoCoMo conversations are CC BY-NC 4.0. | Useful as a review guide. A fact record has no reliable turn ID and may combine or paraphrase several originals. A reviewer would have to trace it to complete turns and check the surrounding exchange. Its LoCoMo ancestry makes it unsuitable as a fresh family source here. [Release](https://github.com/seucoin/StratMem-Bench) · [Paper](https://aclanthology.org/2026.acl-long.1491/) · [LoCoMo license](https://raw.githubusercontent.com/snap-research/locomo/main/LICENSE.txt) |
| LoCoMo-Conv | The release rewrites LoCoMo questions while retaining gold evidence `dia_ids`. The local supportive-memory file points to `dia_id` and records the retrieval systems that surfaced it. The README attributes the LoCoMo base and describes added annotations without a specific license grant for them. | Exact turn mapping is possible within each source conversation. The supplemental labels remain pooled and incomplete. All ten local base conversations match the corresponding LoCoMo-Conv conversation objects exactly, and InfiniteMem previously evaluated those ten families. The pilot used two originals from the licensed base release. [Release](https://github.com/MiuLab/LoCoMo-Conv#license--attribution) · [Upstream release](https://github.com/snap-research/LoCoMo) |
| MemUse | The release contains original, pseudonymized human–assistant diary turns and participant, session and trigger identifiers. Its fact targets and matched negatives apply at the answer level. Data are CC BY-NC 4.0. | Useful for manual original-turn review and participant-level splitting. It lacks evidence IDs for direct label transfer, and its negative scenarios do not make every historical turn irrelevant. Three participant histories were used here; 19 other participant groups in the local positive release were reserved before review. [Dataset card](https://huggingface.co/datasets/RuiSumida/memuse) |
| MADial-Bench | Model-generated dialogues and separate event memories were reviewed and edited by people. Release IDs connect test turns to ranked memory-archive records. The repository carries an MIT license. | Useful for studying proactive recall in its own format. The archive IDs identify standalone event records with time, emotion, scene and event fields. The documented schema provides no mapping back to a complete prior utterance. Its construction does not cite LoCoMo as a source. Exact overlap was unverified. [Release](https://github.com/hejunqing/MADial-Bench) · [Paper](https://aclanthology.org/2025.naacl-long.499/) |

The project already had LoCoMo, LoCoMo-Conv, MemUse and LongMemEval.
LongMemEval Oracle questions were previously evaluated, so the two
selected originals add role examples without adding fresh validation
families. Its evidence sessions are simulated and human-edited.
StratMem-Bench and MADial-Bench were reviewed through their public
documentation. No additional datasets were downloaded. [LongMemEval paper](https://arxiv.org/abs/2410.10813) · [Existing dataset ancestry](ITERATION8.md)

## Pilot composition

| Provenance | Questions | Data |
| --- | ---: | --- |
| Generated conversations | 30 | 26 ConvoMem, two LoCoMo, two LongMemEval Oracle |
| Original human–assistant conversations | 11 | Eight LUFY, three MemUse |
| Human-authored simulated-user dialogue with generated assistant responses | 6 | RUMBA |
| Authored synthetic stress tests | 3 | Self-contained arithmetic, missing booking reference and a deceptively similar appointment |

The Set A roster was frozen before reading the review cards. It includes
the 16 prior Iteration 38 natural cases and 24 selected from archived
results, favoring available evidence omissions while also selecting
successful contexts. Two registered natural components absent from the
checked prior panels were reserved. Their absence is not proof of never
having been evaluated. Prior panels share families, so the total of 44
components describes diversity within the annotation batch and does not
establish a fresh validation suite. [ConvoMem](https://github.com/SalesforceAIResearch/ConvoMem) · [LUFY](https://huggingface.co/datasets/RuiSumida/LUFY) · [RUMBA](https://huggingface.co/datasets/ai-forever/RUMBA)

## Memory labels and replacements

| Memory judgment | Count |
| --- | ---: |
| Essential | 43 |
| Essential support | 18 |
| Useful background | 70 |
| Redundant in context | 15 |
| Irrelevant | 66 |
| Misleading | 28 |
| Uncertain | 8 |

These are reviewed occurrences for a particular question. Other turns
remain unjudged. Each label links to an original ID and review rationale.
Where independently sufficient sources or supporting dependencies were
identified, the annotation records their original IDs separately.

The original archived Compression candidate pool and final pack were
reconstructed for 40 questions. The ten supplementary cases provide
message judgments without a matching Compression receipt. Replacement
decisions add whole messages already in the pool and name the previously
packed turns to remove. The existing serializer checks exact size and
preserves chronology. Retrieval features stay in separate files.

| Fitting replacement | AI-reviewed count |
| --- | ---: |
| Beneficial | 27 |
| Harmful | 6 |
| Uncertain | 2 |

The 35 replacements span 29 components. Beneficial examples span 24
components and include 22 ConvoMem, four LUFY and one RUMBA case.
Fourteen make a reviewed sufficient set newly available. The other
beneficial proposals add useful information such as provenance, a reason
or a relevant constraint. None dropped an original marked essential,
essential support or useful background, or broke a known explicit reply
or reviewed dependency. Beneficial contexts occupied 5,308–5,996
serialized characters. These are diagnostic swaps selected with review
labels and cannot be used to estimate how often an automatic ranker
would find one.

For SFMOMA, adding the full crowd-timing exchange and retaining the
user's quiet-visit preference is beneficial. Adding only the answer
fragment while dropping its identifying context and that preference
is harmful even though it fits. In the food-brand test, replacing the
current switch with an old order detail would leave the stale brand
as the basis of the answer. Two fitting swaps remain uncertain. A
name change does not independently prove marriage, and the dated hair
and nail actions may not fully describe the procedures the user intended.

## Quality and readiness

The coding agent read the original messages and judged the reviewed
changes semantically. Automated checks verified identity, pool
membership, size, retained turns and recorded dependencies. They
cannot adjudicate usefulness. The blinded packet presents all 35
context pairs in masked order, with the key stored separately. No
second reviewer has completed that packet, so inter-rater agreement
and the rate of disputed beneficial decisions are unknown. Keep the
two uncertain replacement verdicts and the eight uncertain turns out
of supervised training until reviewed.

This batch provides useful development examples for the proposed tree.
It does not yet support an independent assessment of generalization or
the zero-loss requirement. Six harmful examples provide limited
coverage, and the original human–assistant stratum contributes only
four beneficial replacements with verified Compression receipts.
Expansion toward 200–300 was deferred at this audit boundary. More
questions from the same exposed families would increase the row count
with limited independent coverage. The missing work is adjudicating the
blinded packet, then collecting feature-backed controls and positive and
harmful whole-exchange comparisons across genuinely unused source
families, with calibration and validation assigned before annotation.
No ranker was trained.

## Artifacts

- [Frozen roster](../outputs/iteration41/roster.json)
- [Original-message annotations and replacement labels](../outputs/iteration41/annotations.json)
- [Archived retrieval features](../outputs/iteration41/retrieval-features.json) and [replacement features](../outputs/iteration41/replacement-features.json)
- [Blinded review packet](../outputs/iteration41/blinded-review.json)
- [Summary](../outputs/iteration41/summary.json)

Run `scripts/iteration41_prepare.py` against the pinned local datasets
and then `scripts/iteration41_finalize.py` against the saved
`review-decisions.txt` to rebuild and cross-check the artifacts.
