# Context selector development

## Phase 2 diagnosis

The frozen Phase 2 replay reproduced all 12 scored omissions. Its constructor offered a complete context for each one. The learned sufficiency head ranked a complete offer first in three cases, and adding the hand-weighted coverage score left those same three at the top. The learned score therefore missed nine cases before the guard. In eight cases at least one complete and incomplete offer had effectively identical pooled features.

The guard's mandatory inferred stock witnesses excluded the highest-scoring complete offer for the deep-work calendar and client uptime. A different complete offer survived in both cases, but scored below the selected incomplete alternatives. The vacation case still had a complete winner after the stock-witness check. Its improvement over Compression was **0.14**, below the **0.20** change margin. Some complete option survived the fixed-witness check in all 12 cases. Removing the guard alone would therefore recover at most the original three unguarded winners on these cases.

| Question or missing information | Complete offers | Complete offers surviving fixed-witness guard | Best complete rank from learned head | Best combined rank |
| --- | ---: | ---: | ---: | ---: |
| Average dog walk | 3 | 3 | 7 | 7 |
| Deep-work calendar | 8 | 2 | 1 | 1 |
| Mia's A-levels | 2 | 2 | 22 | 22 |
| Dev's hairstyle | 6 | 3 | 11 | 11 |
| Daughter's birthday dish | 7 | 4 | 35 | 33 |
| Dev's favorite trip | 6 | 4 | 1 | 1 |
| Q3 lead platform | 5 | 2 | 13 | 13 |
| Potluck suggestion | 3 | 3 | 23 | 23 |
| SFMOMA visit | 1 | 1 | 142 | 142 |
| Yoga update | 4 | 4 | 53 | 53 |
| Kyoto plans | 2 | 2 | 222 | 221 |
| Client uptime call | 7 | 3 | 1 | 1 |

A whole set and a partial set can look identical when the feature vector keeps only the top turn for each predicted facet. The dog-walk question has one extracted facet even though several original durations are needed. In the yoga case a strong turn about the class can dominate the supplied features without establishing that it describes the current registration. The diagnosis distinguishes these representation limitations from the loss of alternatives under the guard and from the global decision margin.

[Per-case Phase 2 diagnostic ledger](../outputs/context-selection-selector/phase2-diagnosis.json)

## Training and development

Training used **644 questions**, including 355 spoken Taskmaster questions, 131 new ExplainMeetSum meeting questions, 15 released conversational cases, 122 synthetic cases and 21 authored cases. The 194 development validation questions used separate conversation identities. The meeting corpus includes real ICSI academic meetings and committee proceedings, plus separately labeled AMI product role-play meetings. Author evidence text and speakers were checked inside intact source turns. Test conversations from Topical-Chat used newly reviewed source locators and excluded the previously used article families. Related meeting settings and teams recur across split sessions, so the meeting test is reported as session transfer and the open-topic panel is used for the independent natural-conversation gate.

The source role head was trained on **5,526 labeled turns**. The supervised set inventory records **130,251 contexts**, including 125,550 actual constructor offers, 809 reviewed alternatives, 2,703 matched missing-requirement choices, 462 missing-grounding choices and 727 choices with known confusable substitutes. Explicit reviewed alternatives count as interchangeable when they jointly establish the required facts. Unknown originals are left unlabeled at the source level. Mere absence from a gold set does not identify an irrelevant original. The speaker, chronology, implicit-support and current-versus-historical distinctions are grounded in original text and metadata where assigned. Strong natural examples of late corrective developments and implicit cross-session relationships remain scarce.

The first three fits compared the Phase 2-style pooled decision features against an evidence-set representation and a matched-pair loss. The structured representation scores individual evidence, support and misleading content and records what each offered context adds or removes relative to Compression. It keeps estimated loss, explicit reply breaks, lexical coverage and semantic novelty distinct. It treats similarity as a soft ordering input and uses a learned harm estimate in place of the fixed inferred-witness guard. No test labels, expected answers or case IDs enter runtime selection.

The initial fits recovered zero complete validation contexts. Only six of 35 meeting validation questions had a complete offer on the routed path. A fourth fit reused 495 training questions and **21,335 matched comparisons**. It added partial credit for verifiable progress and offered new combinations of the original candidate units with their explicit reply ancestors. The 140 new recombinations on meeting validation still left complete proposal coverage at **6/35**. At its active operating point it changed 65 validation contexts. Complete validation delivery stayed at **154/194**, with zero complete gains and zero measured losses. The additional construction and objective supplied a distinct test of the failure, with the same final validation limitation.

[Corpus inventory](../outputs/context-selection-selector/corpus-inventory.json) · [Exact training-choice inventory](../outputs/context-selection-selector/training-choices.jsonl) · [Initial fits](../outputs/context-selection-selector/training.json) · [Fourth fit](../outputs/context-selection-selector/refinement.json)

[ExplainMeetSum annotations](https://aclanthology.org/2023.acl-long.731/) · [Taskmaster source](https://github.com/google-research-datasets/Taskmaster/blob/master/TM-1-2019/README.md) · [Topical-Chat source and terms](https://github.com/alexa/Topical-Chat/blob/master/DATALICENSE)

## Acceptance replay on the 46 verified archive cases

| Selector | Complete among 12 known omissions | Preserved among 34 previously sufficient | Changed contexts | Necessary originals gained |
| --- | ---: | ---: | ---: | ---: |
| Compression | 0 | 34 | 0 | — |
| Pooled pointwise | 0 | 34 | 1 | 0 |
| Structured pointwise | 0 | 34 | 1 | 0 |
| Structured matched-pair | 0 | 28 | 17 | 1 |
| Progress-sensitive and joint construction, frozen primary | 0 | 34 | 38 | 0 |

The fourth fit met the archive preservation gate and failed the recovery gate. It changed 11 of the 12 confirmed failure contexts without adding any of the verified missing originals. The known source-verified complete proposal was available on every case. The failure is therefore in judging the offers on this panel. The structured matched-pair arm shows the opposite trade-off. It admitted one missing requirement but left that case incomplete and lost six previously delivered required originals on six other cases. The report keeps these losses separate.

In the fourth fit, the best complete offer received a higher score than the stock context in **12/12** cases. It still ranked below an incomplete alternative on every case, with best complete ranks from **2 to 172**. The learned risk gate excluded every complete offer in two cases. Removing that gate would still leave the wrong top choice in all 12 cases. This isolates a scoring failure even after changing the training objective and removing the Phase 2 inferred-witness lock. A score trained to distinguish a plausible improvement from a damaged context needs stronger examples that rank the complete choice above many plausible incomplete ones from the same conversation.

[All selected original contexts and paired archive outcomes](../outputs/context-selection-selector/archive-evaluation.json) · [Fourth-fit score and risk audit](../outputs/context-selection-selector/contribution-diagnosis.json)

## Frozen context-only evaluation

The active fourth fit was chosen using the development comparison, where it changed contexts while preserving all measured necessary information. Three earlier active fits were frozen as diagnostic comparisons. The test used the actual SQLite and Phase 2 runtime path, with the same Compression incumbent for each selector. No test outcomes were used to choose a model, modify parameters or refit.

| Unfamiliar data | Cases | Complete offers available | Compression complete | Primary complete | Complete gains / losses |
| --- | ---: | ---: | ---: | ---: | ---: |
| Topical-Chat human–human, 19 separate article families | 19 | 19 | 19 | 19 | 0 / 0 |
| Real ICSI academic meetings, separate sessions | 12 | 2 | 1 | 1 | 0 / 0 |
| Committee proceedings, separate sessions | 9 | 6 | 3 | 2 | 0 / 1 |
| AMI product role-play meetings | 41 | 7 | 2 | 2 | 0 / 0 |
| Authored stress controls | 10 | 10 | 10 | 10 | 0 / 0 |
| Total | 91 | 44 | 35 | 34 | 0 / 1 |

The independent human–human sample tested preservation only in practice because Compression delivered every reviewed witness. The threshold of five complete gains in five independent natural families was not demonstrated. Meeting sessions expose nine possible recoveries in the original-context inventory, with zero selected. One query about energy options gained the Industrial Designer's original turn naming batteries, solar power and a dynamo. Other reviewed requirements were still absent, so this is one necessary-original gain and zero complete gains. For the Welsh Baccalaureate question the fourth fit removed Nick Brazil's original firsthand statement about how often universities did not value the qualification. The speaker-specific context went from complete to incomplete. The initial pointwise arms left every test context at stock. The structured matched-pair arm changed seven contexts and gained two individual required originals while yielding zero complete gains or losses on this test.

### Results by capability

Categories overlap. A complete witness is the source-reviewed set of necessary originals or a verified equivalent. The sparse distractor and support annotations limit conclusions about all extra context.

| Capability | Test cases | Compression complete | Primary complete | Complete gains / losses |
| --- | ---: | ---: | ---: | ---: |
| Direct source statement | 7 | 6 | 6 | 0 / 0 |
| Complementary evidence | 62 | 7 | 7 | 0 / 0 |
| Supporting original | 6 | 6 | 6 | 0 / 0 |
| Reasons | 22 | 11 | 11 | 0 / 0 |
| Implicit reference or wording | 27 | 5 | 5 | 0 / 0 |
| Indirect link across conversations | 1 | 1 | 1 | 0 / 0 |
| Explicit correction or changed preference | 4 | 4 | 4 | 0 / 0 |
| Other update language | 14 | 0 | 0 | 0 / 0 |
| Historical state | 5 | 5 | 5 | 0 / 0 |
| Speaker attribution in open-topic or controlled dialogue | 11 | 11 | 11 | 0 / 0 |
| Meeting-specific attribution | 17 | 3 | 2 | 0 / 1 |
| Separate experiences | 5 | 5 | 5 | 0 / 0 |
| User endorsement | 2 | 2 | 2 | 0 / 0 |
| Interchangeable originals | 2 | 2 | 2 | 0 / 0 |
| Long original with a late correction | 1 | 1 | 1 | 0 / 0 |
| Self-contained query | 1 | 1 | 1 | 0 / 0 |
| Explicitly unavailable information | 1 | 1 | 1 | 0 / 0 |

The 14 update-language cases contain change-related wording and lack fully adjudicated old-to-new state labels. The four explicit correction cases all started complete. The missing yoga correction on the known panel remains a demonstrated failure. Dedicated evidence for cancellation, dated states spanning several sessions, safely dropping clutter, and recognizing ambiguity in natural conversations remains limited. The absence of a new broken native reply or identified distractor on this test only covers the relationships and distractors actually labeled.

[Frozen protocol and hashes](../outputs/context-selection-selector/test-freeze.json) · [Complete test outcomes and selected original contexts](../outputs/context-selection-selector/test-evaluation.json)

## Live CPU, RAM and new writes

The frozen primary model ran in two separate SQLite histories on the existing four-logical-CPU Windows host. Each had 25,000 originals before the append and 25,001 after it. Each profile used 384 distinct authored filler texts repeated under separate source identities. The duplicate embedding cache was enabled. This exercises scan, storage and packing at scale, while leaving the rebuild cost and behavior of 25,000 unique long originals unverified.

| Measurement | Mixed | Dense |
| --- | ---: | ---: |
| Compression baseline, median / max | 224 / 363 ms | 298 / 589 ms |
| Full learned companion, median / P95 / max | 348 / 717 / 717 ms | 470 / 816 / 816 ms |
| Median paired cost beyond Compression | 115 ms | 172 ms |
| Companion process CPU per request, median | 359 ms | 438 ms |
| Initial index build | 24.2 s | 24.0 s |
| Previously unseen correction append and indexing | 286 ms | 249 ms |
| Original and correction delivered by companion | 7/7 | 7/7 |
| Original and correction delivered by Compression | 7/7 | 7/7 |
| Contexts with new correction delivered standalone | 0/7 | 0/7 |
| Preidentified separate fair shipment also delivered by companion | 7/7 | 5/7 |

Peak working set was **142.8 MB**, within both RAM gates. MiniLM used CPU only and took about **370 ms** to load. P95 equals the maximum in these seven-request profiles. The standalone trial produced empty contexts on all 14 requests. Its timing cannot establish retrieval feasibility. Compression indexed and delivered the new correction without retraining, and the companion retained it. The learned component showed no additional immediate-update benefit. The inference read barrier held in both profiles.

The learned path adds routing, construction and selection after Compression. At 25,000 sources it loaded a median of 273 original messages in mixed history and 226 in dense history for detailed work, across roughly 714 and 591 context offers. Median selector judgment itself took 20 and 17 ms. Most overhead occurred before that step. The measured overhead remains substantial given the lack of a complete recovery.

[Full resource receipt](../outputs/context-selection-selector/resources-25000.json)

## Gate verdict

| Mandatory gate | Result |
| --- | --- |
| Recover all 12 known failures | **Failed.** Zero complete recoveries despite accessible complete offers in every case. |
| Preserve all 34 previously sufficient contexts | **Passed for the primary on the verified archive.** The structured matched-pair diagnostic lost six. |
| Substantial independent natural-conversation improvement with zero required losses | **Failed.** The independent open-topic panel preserved 19/19 and demonstrated no gains. The broader session-transfer panel lost one required attributed original. |
| Evidence across all previously identified failure categories | **Unmet.** Results separate tested categories and show unresolved issues with exact event, support, state and attribution. Natural tests of ambiguity, cancellation and long-duration dependencies remain limited. |
| 250 MB RAM target and 500 MB ceiling | **Passed on both measured loads.** Peak was 142.8 MB. |
| Efficient CPU retrieval and updates | **Partially met.** CPU-only and immediate indexing worked, while the learned companion added 115–172 ms median overhead and 717–816 ms worst observed end-to-end latency. Standalone delivery failed. |
| Newly stored originals usable without retraining | **Passed through the Compression-backed path.** The standalone learned policy returned empty contexts on these probes. |

**The selector is not ready for deployment.** This program isolated two separate weaknesses. For the known panel, complete sets are available and the scorer prefers plausible incomplete alternatives. For long meeting transcripts, complete offers often never reach the scorer. A further expansion of the same data or another threshold adjustment has no demonstrated path to passing both gates. A credible next technical milestone is to measure whether a small, source-grounded model can tell that a particular fact or its antecedent is missing from an otherwise plausible context, on matched alternatives from independent natural conversation families. Keep that unit judgment separate from the inventory test so improvements can be attributed correctly.

Zero answering-model calls were made. Production and protected evaluations were untouched. [Code and reproduction instructions](../research/context_selector/README.md) · [Verification and artifact hashes](../outputs/context-selection-selector/verification.json)
