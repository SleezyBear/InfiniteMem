# Context selection representation learning

## What changed

The previous selector used frozen, mean-pooled MiniLM vectors. Its strongest complete offer scored above Compression in all 12 scored known omissions and still lost to an incomplete alternative in every case. The score audit recorded effective pooled-feature ties between complete and incomplete sets in eight of the 12 Phase 2 cases. A text-only encoder also produces the same representation for identical text attributed to different speakers or stored at different dates. Speaker, source and chronology therefore need to travel with the representation.

This experiment keeps the existing constructor, reply closure, source budget, word index and quantized candidate discovery. The modified MiniLM graph exposes the input and residual at its final feed-forward projection. A rank-32 update learns an additive change to that projection for the selector branch. It uses a fixed input basis and a learned output factor of 12,288 coefficients. The factor is applied to linearly pooled full-text and final-span suffix activations before normalization and low-dimensional readout. This is parameter-efficient last-layer adaptation for the readout. The rest of MiniLM and its original candidate-discovery output stay frozen. The maximum absolute difference in the checked original semantic vectors was **8.94 × 10⁻⁸**, across eight spans including a long input.

The collective ranker receives multiple query views, per-context evidence peaks, a second evidence signal, pooled evidence mass, speaker and temporal cues, lexical coverage, and explicit reply obligations. It compares several intact originals together. It uses only the original question and source records at runtime. The same model and candidate sets support frozen pooled, frozen multi-window, trained adapter, and adapter-disabled comparisons. The native-reply safety check is fixed across the representation variants. There is no margin grid.

[Pinned MiniLM model](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) · [Encoder parity and provenance](../outputs/context-selection-representation/encoder-provenance.json)

## Supervision and hard-negative construction

The new source inventory adds **208 source-checked meeting training questions** and 35 questions from separate meeting validation sessions. The additions include 60 actual ICSI research-meeting questions, 15 committee questions and 133 AMI role-play questions. Each accepted human-annotated evidence span is located inside the original speaker's full turn. The prior released training cases and explicitly controlled material remain separate strata. The new Topical-Chat panel has **16 distinct article families**, with human-written conversations and natural same-topic donor conversations. Previously evaluated articles were excluded. Related meeting projects can recur across sessions, so the unseen meetings are reported as session transfer rather than the independent article-level gate.

Mining uses the previous selector's actual high-scoring constructor outputs. It also retains examples close to complete when they omit one reviewed requirement. A complete set may be any verified alternative that preserves the required source facts. Whole originals with uncertain usefulness remain unjudged individually. The training phase refreshes competing incomplete choices under the current model within this mined inventory. Source-verified paired contrasts and controlled examples explicitly cover old values, incorrect event association, repeated confirmations, speaker identity, missing antecedents and complementary facts. Data-derived meeting sets use the authors' conservative complete-evidence annotations, which can have valid unreviewed alternatives. Constructor outputs and matched diagnostic source kinds remain distinct in the receipts.

| Mined supervision | Training | Validation |
| --- | ---: | ---: |
| Questions represented | 731 | 168 |
| Questions with a reviewed complete constructor offer | 483 | 112 |
| Actual high-scoring incomplete offers from the constructor | 8,993 | 1,893 |
| Missing-requirement matched examples | 948 | — |
| Missing-grounding matched examples | 180 | — |
| Known confusable substitutes or reviewed distractor choices | 295 | 239 |

The 731-question ledger is supplemented by 36 authored contrast questions from 12 disjoint scenario families. The controlled test uses four different families. Training compares positive sets against incomplete choices sharing a question and history. Whenever a complete original constructor offer exists, the miner uses it as a positive. Matched reference offers supply training contrasts where the existing constructor lacks a complete one. Of 483 training questions with both complete and incomplete original offers, the highest-scoring incomplete rival beat the highest-scoring complete offer in 89. The two leading alternatives had the same number of originals in 53 cases, and the incomplete choice contained at least half of a reviewed witness in 279. The entire inventory should not be interpreted as a set of single-turn counterfactuals. Deployment validation uses real constructor offers. Validation scores on the mined subset can differ from live scores on a full inventory.

[ExplainMeetSum source and annotation protocol](https://aclanthology.org/2023.acl-long.731/) · [ExplainMeetSum release](https://github.com/hkim-etri/ExplainMeetSum) · [Topical-Chat licensing](https://github.com/alexa/Topical-Chat/blob/master/DATALICENSE) · [Data inventory](../outputs/context-selection-representation/data-inventory.json)

[Mined training examples](../outputs/context-selection-representation/mined-train.jsonl) · [Mining receipt](../outputs/context-selection-representation/mining.json) · [Hard-negative audit](../outputs/context-selection-representation/hard-negative-audit.json) · [Controlled population](../outputs/context-selection-representation/controlled-inventory.json) · [Partition checks](../outputs/context-selection-representation/independence.json)

## Representation and learning diagnostics

In a controlled reading-group example, frozen MiniLM rated the original mentioning a time slightly closer to the question asking **why** than the original giving the reason. Identical statements assigned to different speakers produced identical text vectors. The scorer could distinguish the speaker examples only when given source metadata. On a cancellation pair, the two statements differed by a negation but had a cosine similarity of **0.916**. This demonstrates why similarity alone is a poor test of equivalence. These controlled probes diagnose the inputs and are separate from context delivery metrics.

Each training arm used the same 604 questions with both a positive and a negative available after mining, across ten epochs. The adapted branch learned nonzero final-layer parameters. Its analytic derivative agreed with a finite-difference check. It achieved a lower pair loss on the training choices without improving delivered validation contexts.

| Representation | Final training pair loss | Complete validation contexts out of 168 | Paired complete gains / losses |
| --- | ---: | ---: | ---: |
| Compression | — | 99 | — |
| Frozen pooled vectors | 0.494 | 75 | 4 / 28 |
| Frozen full-text and suffix windows | 0.494 | 74 | 4 / 29 |
| Trained final-layer adapter | 0.484 | 73 | 3 / 29 |
| Same trained scoring head, adapter disabled | — | 74 | 3 / 28 |

The old omissions motivated direct supervision against real hard alternatives. The fitted adapter still had little impact in the controlled score differences, and disabling it increased the validation total by one case. This separates the measured benefit of feature conditioning from the effect of the learned projection. A six-epoch auxiliary check trained the projection directly on **16,379** semantic context comparisons per epoch while keeping the main scoring head fixed. Its final validation delivered **76/168** complete contexts, with **four gains and 27 losses** against Compression. This is a small gain over the main adapter with the preservation failure still present. The auxiliary weights remain development-only and the independent model freeze is unchanged.

[Fit curves and comparison artifacts](../outputs/context-selection-representation/training.json) · [Auxiliary development check](../outputs/context-selection-representation/auxiliary-development.json) · [Controlled representation and gradient probes](../outputs/context-selection-representation/controlled-probes.json) · [Constructor parity](../outputs/context-selection-representation/constructor-parity.json)

## Frozen context delivery

| Selector | Known omissions repaired, out of 12 | Previously sufficient archive cases preserved, out of 34 | Fresh crowded conversations, complete gains / losses |
| --- | ---: | ---: | ---: |
| Compression | 0 | 34 | — |
| Prior learned selector | 0 | 34 | 0 / 0 |
| Frozen pooled comparator | 2 | 22 | 0 / 8 |
| Frozen window comparator | 2 | 23 | 0 / 7 |
| Trained adapter | 3 | 22 | 0 / 8 |
| Same trained scoring head, adapter disabled | 3 | 22 | 0 / 8 |

The trained branch recovered Mia's A-levels, Dev's hairstyle and Dev's favorite trip on the known panel. The same three cases recovered with the adapter disabled. Across the archive the adapter changed selected originals in three cases, and across the fresh panel it changed selected originals in two. None of those five differences changed complete delivery. The new architecture enabled some known recoveries, but the learned projection earned no additional complete recovery on either panel. The strongest available complete proposal had a median raw rank of **64** over the 12 known omissions with the adapter active, compared with **66.5** with it disabled and **35** in the prior selector.

On the 16 independent crowded conversations, Compression delivered 13 complete contexts and the adapter delivered five. The constructor offered a complete context for all 16. The three open recovery opportunities could not by themselves meet the frozen five-gain target, and the eight observed losses independently fail the preservation requirement. All eight lost cases selected an intact episode from another conversation on the same article and delivered zero turns from the actual source conversation. This includes the speaker's rotary phone recollection, their reasons for preferring rural driving and the two facts about Queen and Brian May's guitar. Whole-episode coherence, common subjects and speaker labels such as “the second speaker” failed to establish which conversation contained the requested experience. The test did not label every same-topic donor message as irrelevant.

| Source-checked capability | Cases | Compression complete | Adapter complete | Complete gains / losses |
| --- | ---: | ---: | ---: | ---: |
| Independent crowded recollections and explanations | 16 | 13 | 5 | 0 / 8 |
| Source attribution within that independent panel | 3 | 3 | 1 | 0 / 2 |
| Complementary facts within that independent panel | 2 | 1 | 0 | 0 / 1 |
| Supporting originals within that independent panel | 3 | 3 | 2 | 0 / 1 |
| Historical details within that independent panel | 2 | 2 | 0 | 0 / 2 |
| Reasons within that independent panel | 2 | 1 | 0 | 0 / 1 |
| Implicit reference within that independent panel | 1 | 0 | 0 | 0 / 0 |
| Session transfer across meeting conversations | 38 | 3 | 1 | 0 / 2 |
| Controlled corrections, attribution, related events, reasons and repetition | 12 | 12 | 12 | 0 / 0 |

Capability rows overlap. In meeting transfer the constructor offered only nine complete sets. The adapter selected one complete context, gained four individual required originals and lost 41 previously delivered required originals, including partial evidence from already incomplete contexts. Controlled same-topic, attribution and correction cases preserved existing completeness. They did not demonstrate independent natural recovery on those distinctions. Coverage of cancellation, genuine ambiguity, useful background and multi-session temporal dependencies remains limited. The tested contexts introduced no new missing native reply parents on any panel.

[Frozen evaluation inputs](../outputs/context-selection-representation/evaluation-freeze.json) · [Known case outcomes](../outputs/context-selection-representation/archive-results.json) · [Independent human-conversation outcomes](../outputs/context-selection-representation/test-results.json) · [Wrong-conversation audit](../outputs/context-selection-representation/crowded-failure-audit.json) · [Meeting transfer](../outputs/context-selection-representation/transfer-results.json) · [Controlled delivery](../outputs/context-selection-representation/controls-results.json)

## Measured runtime

The 25,000-message mixed and dense profiles used 384 repeated filler texts per workload with distinct original identities. The separate 2,500-message profiles used unique source strings to check indexing cost and the additional derived state. All measurements used the real local SQLite store and CPU execution. The model profile includes Compression, construction and learned selection. Each profile timed seven new question phrasings, so P95 equals the maximum.

| Measured path | Compression median | Learned companion median | Companion P95 / max | Paired median overhead | New correction append |
| --- | ---: | ---: | ---: | ---: | ---: |
| 25,000 mixed | 226 ms | 345 ms | 441 ms | 106 ms | 312 ms |
| 25,000 dense | 228 ms | 408 ms | 3,961 ms | 139 ms | 306 ms |
| 2,500 unique mixed | 342 ms | 452 ms | 563 ms | 95 ms | 253 ms |
| 2,500 unique dense | 343 ms | 417 ms | 532 ms | 76 ms | 280 ms |

Peak working set was **213.5 MB** in the 25,000-message process and **170.5 MB** in the unique-string process. The new adapter cache used 0.65 MB of vector payload in each unique-string profile. Index builds took 23.7–26.2 seconds in the large repeat-rich histories and 19.7–23.4 seconds in the smaller unique histories. The dense 3,961 ms outlier spent **3,659 ms in Compression** and about 302 ms in the experimental second pass. The receipt identifies the slow stage, with no repeated run to confirm the underlying cause.

Both the original and newly appended correction were delivered in **28/28** probes across all four profiles, without retraining. Compression already delivered both in all 28. The separate fair shipment was sometimes retained as well. The existing inference barrier blocked memory reads in all profiles.

[Scale profile and component times](../outputs/context-selection-representation/resources-25000.json) · [Unique-input profile](../outputs/context-selection-representation/resources-2500-unique.json)

## Acceptance verdict

| Gate | Result |
| --- | --- |
| Recover all 12 known omissions | Failed. Three recovered, including the same three with adapter weights disabled. |
| Preserve all 34 previously sufficient contexts | Failed. Twelve complete archive contexts were lost. |
| Substantial gains with zero necessary-information losses on fresh natural conversations | Failed. Zero complete gains and eight complete losses. |
| Demonstrate every known capability | Unmet. Tested attribution, supporting evidence, temporal state and linked facts still fail on some real conversations. Natural cancellation, ambiguous requests and cross-session dependencies remain sparsely supervised. |
| CPU-only and 250 MB RAM target | Passed on the measured workloads. The largest observed peak was 213.5 MB. The unique-string scale check used 2,500 originals. |
| Newly stored originals usable without retraining | Passed in the measured two-pass runtime. The Compression comparator already passed those update probes. |

The candidate constructor still supplies strong recovery opportunities on the known archive and the crowded independent conversations. The clearest remaining problem is attaching a question to the right source episode or speaker before comparing how much information each proposal supplies. The experiment found this failure directly in eight independent losses. The fit learned to prefer some useful contexts in the training inventory, and the representation ablations show that the modest learned update did not overcome that event-identification problem. The deployment gates remain unmet.

The experiment used context-only scoring, with zero answering-model calls. Production and protected evaluations were untouched. [Reproduction commands](../research/context_representation/README.md) · [Artifact and result verification](../outputs/context-selection-representation/verification.json)
