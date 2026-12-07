# Shared-encoder context selection prototype

## Decision standard

To justify full development, the prototype must preserve necessary information and support, add sufficient contexts on unfamiliar cases, distinguish events and temporal scope, and keep the complete CPU memory subsystem within its budget. The evidence below separates a working implementation from a demonstrated deployment path.

**Decision. Do not commit to full development on this evidence.** The prototype recovered no held-out context that Compression missed, and the learned companion dropped nine already-delivered witnesses on unfamiliar human dialogue. A fixed stock-preservation rule avoided those losses without improving the contexts. The live implementation made a new correction immediately usable and stayed below 500 MB, but missed the 250 MB target and retained substantial query overhead on 25,000-message stores.

## What was implemented

The isolated selector uses the existing pinned CPU MiniLM for both indexed conversation text and the incoming question. It keeps original messages and source identities verbatim. It has three supervised components totaling **365 parameters** apart from MiniLM and fixed feature projections:

- An evidence head predicts direct evidence, support and misleading content from lexical overlap, cached embedding interactions and original metadata.
- A relation head predicts support, chronological updates, reasons, endorsements and same-event relationships. It scores sparse candidates during retrieval. The existing explicit reply chain constrains packing independently. Unverified learned links are never written as confirmed facts.
- A set head compares complete candidate contexts. It receives aggregate evidence and sparse pair features plus the original context cost. It can use an unchanged Compression incumbent, or run as a standalone selector. An independently measured conservative variant preserves every stock original.

The unit of delivery is an intact original message. The engine uses the original 6,000-character serializer and validates each selected payload against the accounting function. The prototype stores and queries a separate SQLite database. The existing guarded index updates make newly stored original text searchable and encode it synchronously. The prototype’s relation head runs at query time, so new relations can be tested without fitting weights. It does not implement the proposed persistent typed relationship index or a full multi-hop missing-role search. The sparse candidate graph primarily links a strong starting point to peers from earlier packed paths and local neighbours. These are material limits when support requires another event anchor or two indirect links.

[Research source and reproduction commands](../research/context_selection/README.md)

## Data and method

- **Development.** Verified Iteration 41 release hashes and exact source IDs before joining supervision. The base archive includes 315 training and 185 calibration questions from 71 and 17 disjoint source components. This material includes genuine human–assistant, generated, and authored cases, with limited natural set and relation coverage. The initial run added seven training and two calibration authored families. Later training added 14 controlled relation families. Unreviewed turns are unknown rather than negative examples. Candidate preferences use the definitive released comparisons. Genuine source support and contextual usefulness cannot be inferred from a session hit alone.
- **Unfamiliar test.** The authors’ Topical-Chat test data was downloaded, hash-pinned and used for source-reviewed probes of original human–human dialogue. The questions and required offsets were checked against verbatim turns by one reviewer. Independent second annotation was unavailable. The author article identifiers were distinct in the selected panel, though topics and public facts can overlap. Topical data never entered training or calibration. Authored tests use separate scenario families. This is a source-separated feasibility panel, with limited power to establish longitudinal human–assistant generalization. Pretraining ancestry of public text was not established.
- **Exposed regression.** Use actual archived Compression IDs and verified original candidate histories from Iteration 65. These questions are stress and preservation controls. Some families were used in earlier development. Where exact reconstruction or reviewed requirement IDs are missing, the case does not contribute a binary sufficiency outcome.
- **Judgment.** Count when a complete reviewed witness set appears in the serialized context, or an independently reviewed equivalent appears. Count gains and losses in pairs. Also record selected distractors, essential support, broken native replies, and alternatives generated but rejected. For reviewed witness subsets, report evidence coverage rather than a claim that all useful context was established. A distractor flag indicates exposure to a confusable original. It does not make every such inclusion harmful. Zero answering-model inference calls were made.

[Source rights and acquisition](https://github.com/alexa/Topical-Chat/blob/master/DATALICENSE) · [Released development data](ITERATION41_DATASET.md) · [Stock regression source](ITERATION65.md)

## Corrective attempts before the holdout run

The initial candidate set model trained on compact verified sufficient contexts and their exact necessary-turn removals. The second fit added stronger natural weighting and learned preferences from reviewed complete-context comparisons. The third added authored relation support focused on reasons, endorsements and distinguishing separate experiences. The fourth taught the model about whole incumbents containing reviewed witnesses and matched contexts with a necessary turn removed. It also compared unrestricted changes against a preservation mode.

| Calibration model | Stock complete witnesses | Prototype | Gains / losses |
| --- | ---: | ---: | ---: |
| Baseline evidence and set heads | 106/113 | 30/113 | 0 / 76 |
| Add context comparisons and natural weighting | 106/113 | 25/113 | 0 / 81 |
| Add targeted relation supervision | 106/113 | 31/113 | 0 / 75 |
| Train on full-context matches and removals | 106/113 | 32/113 | 0 / 74 |

The fourth fit proposed a context with the reviewed witness in **111/113** calibration cases, and selected one in **32**. This is strong evidence of a set-judgment or offer-selection problem on this mostly authored panel. It is not a claim that inventory coverage is adequate on natural failures. The three rare relation types had **1, 1 and 2** positives initially and **6, 6 and 6** after targeted additions, still too few to substantiate natural accuracy. Free-text temporal scope and distinguishing two similar episodes need explicit, independently reviewed comparisons. The current set representation pools the strongest roles and some relation features. It has no persistent or named slot for each of several necessary facts, so scoring a covered and a partially covered set reliably remains difficult.

## Frozen unfamiliar-context evaluation

The fourth model was frozen after calibration. The separate panel contained **12 human–human conversations and nine authored scenarios**. Exact development-history overlap was checked against the authorized archive. The test had no examples where stock lacked the reviewed witness. It directly tests preservation, deliberate shortening and confusable alternatives. It cannot independently estimate a recovery rate on natural omissions.

| Variant | Complete reviewed witnesses, human dialogue | Complete reviewed witnesses, authored | Paired gains / losses |
| --- | ---: | ---: | ---: |
| Compression | 12/12 | 9/9 | Reference |
| Learned companion | 3/12 | 9/9 | 0 / 9 |
| Companion with learned relations disabled at query time | 6/12 | 9/9 | 0 / 6 |
| Standalone learned selector | 2/12 | 9/9 | 0 / 10 |
| Protected Compression plus optional additions | 12/12 | 9/9 | 0 / 0, zero contexts changed |

Every human case had a proposed context containing its witness. In the score-compilation example, Compression gave both the 3–3 tie and when the second speaker stopped watching at 13–3. The learned companion kept the tie and dropped the 13–3 original. Disabling learned relation features preserved both. Also, the two-team question needed the earlier running-back identity, the question naming the Patriots and the later Bengals confirmation. The learned context omitted all three. In the author-written fundraiser case stock and the prototype both retained the circuit-Q correction. The prototype also retained the endorsement and original reason about fabric badges, but scored the pair above threshold for four different types. One actual support edge was missed and two same-event edges were also scored as updates. Correct context delivery on those fixtures does not establish typed link reliability.

On the nine authored cases, the standalone selector introduced one preidentified confusable original. The historical test and meaningful-world context distinction require stronger evidence than apparent lack of lost witness items in this authored panel. Natural suitable support was often embedded in a short follow-up, which tended to be among the first things the selector dropped.

[Frozen test manifest](../outputs/context-selection/frozen-test-panel.json) · [Held-out contexts and relation scores](../outputs/context-selection/coverage-heads-test.json)

## Exposed Compression regressions

Replayed all 58 previously reconstructable cases: 14 confirmed failures and 44 previously sufficient contexts. In the sufficient cohort, 34 cases had an explicit auditable witness subset. The other 10 do not have a binary witness judgment in this replay.

| Variant | Complete known witnesses on 34 previously sufficient contexts | Confirmed omissions recovered |
| --- | ---: | ---: |
| Archived Compression | 34/34 | Reference |
| Learned companion | 5/34 | 0/12 scored |
| Standalone learned selector | 2/34 | 0/12 scored |
| Protected stock | 34/34 | 0/12 scored, zero changes |

The other two confirmed cases concerned a version or a subscription rather than the exact omitted-witness test used here. Another 22 confirmed cases and 65 sufficient contexts lacked exact authorized snapshots in the earlier Iteration 65 replay and remain outside the binary comparison.

For the 12 scored failures, the available source-reviewed witness subsets alone would occupy **452–1,116 characters**. This proves the witnesses fit. It says nothing about whether all unreviewed surrounding context could be preserved. The companion generated only **one** sufficient witness proposal, for Dev's favorite vacation destination, and then rejected it. No archived omitted original entered the chosen learned contexts. This includes all six of the most recent traceable failures.

| Iteration 65 omission | Necessary original still absent |
| --- | --- |
| Q3 lead generation | LinkedIn leads count double |
| Average dog walk | Firsthand 90-minute walk, needed alongside the 30- and 60-minute records |
| Client uptime call | Firsthand Acknowledge, Align, Assure method |
| Lead-scoring project calendar | Firsthand 7–10 AM deep-work instruction |
| Yoga registration | Firsthand studio-confirmed change from 7 AM to 6 PM |
| Dev's hairstyle | Firsthand perm and curly-hair description |

In the exposed recovery panel, **proposal construction and decision quality both failed**. The set scorer cannot select witnesses it never sees together. In the unfamiliar preservation panel, all witness sets were available and the predominant error was **the learned preference among complete candidate contexts**. This pattern makes either more proposals alone or more pairwise relevance training alone an incomplete remedy.

[Exact exposed-regression payloads and verdicts](../outputs/context-selection/coverage-heads-regression.json)

### Requirement-by-requirement verdict

| Requirement | Observed evidence and remaining gap |
| --- | --- |
| Explicit retrieval | Failed preservation on the wartime-radio original. It was in the stock context, and the prototype had a sufficient proposal. |
| Implicit retrieval | The learned companion retained two of four tagged witnesses. It missed the engineering reference and the reason the first speaker usually watched Netflix. |
| Indirect semantic relationships | One of three tagged witnesses survived. The cross-conversation allotment case retained the two originals, but its support pair was below threshold. No learned cross-conversation recovery was demonstrated. |
| Complementary memories, arithmetic inputs and jointly sufficient context | One of four tagged witness sets survived. A complete natural context was available for every held-out question. Set judgment is a demonstrated failure point. |
| Necessary supporting originals | Two of six tagged witnesses survived. The basketball question lost the framing question and its yes/no response. The native reply closure held on fixtures, a narrower property. |
| Reasons and preferences | Three of four tagged witnesses survived. The correct call-centre reason survived, while the no-cable explanation for Netflix was lost. Natural reason-edge accuracy remains unverified. |
| Corrections, cancellations and updates | All tested authored witnesses were preserved, and the appended live update was delivered. Calibration recognized four of eleven reviewed update links at the chosen threshold in the frozen fit. Not enough to trust broad update behavior. |
| Historical versus current state | Two of three tagged witnesses survived. The original deadline survived the authored extension probe. The evidence does not validate as-of or ambiguous-time reasoning in unfamiliar natural histories. |
| Separate experiences and attractive distractors | Five deliberately distinct authored pairs emitted no relation above threshold. This small test cannot establish natural discrimination. The first speaker's exact Alec Baldwin experience was dropped. Two same-event examples also received false update types. |
| Speaker attribution | Three of six tagged witnesses survived. The primary childhood Disney preference was dropped despite correct storage roles. Verified identity bridging beyond these inputs is untested. |
| User-endorsed assistant reasoning | The badge example preserved the proposal and endorsement as whole originals. The model confused their relation types and had no independent natural endorsement panel. |
| Redundancy and alternate witnesses | The authored balcony gift still had a valid rosemary witness. No comparable natural reduction was demonstrated. Preservation of source attribution and qualifiers across interchangeable originals remains unverified. |
| Crowding and useful context | The authored crowded fundraiser case retained the answer under both systems. The natural companion did not preserve already sufficient original evidence even on short inputs. Larger budget or stricter caps are unsupported fixes. |
| Self-contained or insufficient history | The math fixture retained unnecessary context, which is acceptable on its own. The school fixture preserved explicit uncertainty. There is no demonstrated calibrated abstention capability. |
| Growing history and immediate updates | The 25,000-message live profiles indexed and searched the full histories, and delivered the new correction immediately without retraining. Diverse natural long-history selection and targeted associative write-time updates remain untested. |
| Original message integrity and answering isolation | Exact intact-message serialization and the live inference barrier passed the sampled checks. No generative model ran. |
| CPU, RAM and latency | CPU-only and 500 MB ceiling passed on the measured profiles. The 250 MB target and low-overhead criterion were not established. |

## Live resources

Separate CPU-only processes built mixed and dense 25,000-original SQLite histories. These are authored load tests, with 384 distinct filler texts per profile reused across separate source IDs and real serialized contexts. Each built history had 25,000 originals before the append and 25,001 after it. The test exercised a similar shipment that should remain distinct from the newly updated one. Exact duplicate embedding reuse is a valid local optimization, but this workload does not establish rebuild cost for 25,000 unique long messages. Every query processed all 25,001 sources. Seven timed queries per profile followed an unsimulated, persisted append. P95 is the maximum at this sample size.

| Component | Mixed profile | Dense profile |
| --- | ---: | ---: |
| Initial implementation warm median / max | 1,795 / 2,098 ms | 2,127 / 2,306 ms |
| Optimized warm median / max | 723 / 815 ms | 737 / 1,096 ms |
| Optimized append of one new correction | 238 ms | 275 ms |
| Optimized initial index, including SQLite transactions | 92.5 s | 95.2 s |
| Optimized database size | 124.5 MB | 126.4 MB |
| New firsthand correction delivered after write | 7/7 | 7/7 |
| Read blocked while inference barrier active | Yes | Yes |

The optimized path cached exact token sets and scalar JSON costs and reduced vector accumulation work. Budget accounting reproduced the original serializer on **255** sampled original messages, including Unicode and escaped characters. Peak working set fell from **292.5 MB to 270.6 MB**, above 250 MB and below 500 MB. The process loading the shared encoder took about **378 ms**. The optimized dense profile still spent a median of approximately **286 ms** reading originals and scoring the vector stream, **165 ms** preparing features, **128 ms** scoring evidence, **66 ms** building proposals and **8 ms** deciding and rendering context. The full dense CPU query therefore cannot be described by the set head’s runtime alone.

The stock Compression stage was timed after the shared discovery work as a comparison in the same store. Its logged stage does not include all scanning and is not interchangeable with the selector’s end-to-end number. The support/update relation computation occurs on demand during retrieval. The write timing contains original storage and derived indexing and does not measure hypothetical persistent learned relation writes.

Increasing only the research rebuild transaction from 128 to 1,024 originals reduced index time to **23.1 s mixed and 24.8 s dense**, versus 92.5 s and 95.2 s. Internal encoder batch sizing was held constant. Warm medians remained **696 ms and 751 ms**, and peak working set was **269.9 MB**. All 14 post-append checks still delivered the update, and the inference read barrier held on both histories. This isolates a rebuild transaction cost without solving interactive latency or RAM.

[Initial profile](../outputs/context-selection/coverage-heads-resources-initial.json) · [Optimized profile](../outputs/context-selection/coverage-heads-resources.json) · [Larger rebuild transactions](../outputs/context-selection/coverage-heads-resources-bulk.json)

## Remaining feasibility conditions

The **training-data gap** is real. The natural calibration subset with both sufficient witnesses and an exact stock comparison is small. Reason, endorsement and same-event supervision remains mostly authored. Independent longitudinal human–assistant examples with corrections, support and similar episodes are still needed. The **learning problem** also appears separately. Full-context matching and exact missing-witness contrasts improved the calibration outcome by only one witness over the preceding fit. The current objective and aggregate features can rate two messages highly without establishing that they cover distinct required information. A useful subsequent study would first require source-reviewed per-role witness sets paired with contexts of comparable length, and would verify that the resulting score distinguishes full coverage from “one good-looking fact” in unseen natural data. It would also need a proposal inventory that actually combines all low-scoring support where it fits. An always-preserve rule is a useful fallback and proved unproductive as the improvement policy.

The **resource problem** is in the representation and scan path as much as in model size. An evidence-scoring stream with disk-resident derived features, without materializing a full text and vector matrix per request, is a credible engineering hypothesis. Its ability to meet the target and retain coverage remains unmeasured. Model training should not be scaled until natural supervision and independent preservation are established. The results disqualify these artifacts, while leaving the broader architecture unproven.

Verification included the projected JSON cost comparison, frozen source/model checks, 16 focused existing assembly/correction tests, Ruff and dependency checks. No production source, protected contents, or previous benchmark artifacts changed.

[Model and data pins](../outputs/context-selection/artifact-pins.json) · [Frozen training receipt](../outputs/context-selection/coverage-heads-training.json) · [Trained CPU heads](../outputs/context-selection/coverage-heads.npz)
