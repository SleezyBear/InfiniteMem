# Historical source index

These are contemporaneous experiment records. Each link retains the full scope, methods, result tables, artifact paths and caveats available for that phase. The canonical handover calls out superseding results.


## [Iteration 10 — Unified retrieval selectivity diagnosis](../docs/ITERATION10.md)

This diagnostic phase examines the individual-message unified configuration from Iteration 9. The evaluator uses the frozen calibrated-weighted scoring rule and its production-independent cutoff of `0.2`. The two-seed BM25 default and whole-bundle assembly remain the production path. The replay takes its Set A inventory, case identities and evidence labels from the frozen Checkpoint 2 protocol and original history builders. It verifies all five published p

Topics in the record ? Scope and frozen inputs, Method, Frozen score definition, Synthetic admission, expansion, and the large-history ceiling, All 51 matched large histories, Matched score discrimination, Recall versus candidate volume, Synthetic pre-packing loss and unresolved crowding, Strict no-memory activation, Five external pre-packing losses, Full Set A coverage and selectivity ceiling, Context-dependent evidence and strict activation

## [Iteration 11 — Admission and prioritization decoupling](../docs/ITERATION11.md)

The experiment keeps the frozen Iteration 9 individual unified control and evaluates two changes separately. The first changes which fused-score blocks enter retrieval. The second changes how sources admitted by the weak-vote rescue are prioritized. Both use the original candidate paths, graph extender, and provenance-aware 6,000-character comparison assembler. The production two-seed BM25 configuration remains in effect. The frozen Set A assignment contai

Topics in the record ? Protocol, Residual admission hypothesis, Admission and priority comparisons, Why Iteration 10 A fell short, Grouped development selection, How priority affects expansion and packing, Development replay, The six original misses, Complete Set A results, Fixed-membership and packing traces, Matched history sizes and broad retrieval, Strict no-memory

## [Iteration 12 — Evidence rescue and assembly integrity](../docs/ITERATION12.md)

Iteration 12 uses the existing frozen unified experimental control and the exact Iteration 11 Compression policy. The production two-seed BM25 configuration keeps its original assembly path. Set B remains sealed. Compression starts from the frozen `calibrated-weighted` fused score. With available channels `P(s)` for source `s`, the score is `Σ[p∈P(s)] w[p] c[p](s) / Σ[p∈P(s)] w[p]`. The calibrated votes `c[p]` come from the pinned 20-bin BM25, unique-ancho

Topics in the record ? Frozen compression candidate, The three packing regressions, Assembly ablations, Development selection, Full Set A evidence outcomes, Strict no-memory diagnosis, Fresh parity and performance, Acceptance and next experiment, Reproduction

## [Iteration 13 — Unnecessary memory retrieval](../docs/ITERATION13.md)

**Decision. Retain Iteration 12's frozen Compression with weak-vote rescue and Tiered fallback.** The available signals distinguish parts of the short synthetic cohort, but the observed overlap and cohort imbalance leave insufficient evidence for a recall-safe context-withholding rule. The three reference policies were checked on all 6,090 Set A cases. Internal validation is an exposed part of Set A. Production uses its original default, and Set B remains

Topics in the record ? Why strict no-memory cases receive context, Can the current signals separate necessity from relatedness?, Query wording and historical context, Exact collisions and development-to-validation behavior, Four rescued groups that remain unpacked, Reference measurements and acceptance, Fresh parity and resource measurements, Next experiment, Reproduction

## [Iteration 14 — Evidence delivery and prioritization](../docs/ITERATION14.md)

The experiment starts from Iteration 12's corrected rescue. Discovery, Compression, weak-vote rescue, graph and structural expansion, and the 6,000-character experimental condition are pinned. All ordering changes are confined to offline fallback assembly. The original frozen unified control and Iteration 11 Compression remain reference policies. Set A has been extensively exposed, including its internal-validation fold. Production defaults remain unchange

Topics in the record ? Where the available evidence is lost, Broader development audit, The unresolved RUMBA admission miss, Packing ablations and acceptance, Grouped development, Complete Set A evaluation, Resource measurements, Acceptance, Independent validation readiness, Proposed independent acceptance and execution, Reproduction

## [Iteration 17 — Question-specific priority](../docs/ITERATION17.md)

**Decision. Retain Compression as the experimental reference.** The new rule recovered 4 packed required groups and displaced 17 that Compression had delivered. It did not reduce explicitly irrelevant context. The experiment used the original Set A split.

Topics in the record ? What ran, Measured results, Matched examples, Cost, Files and reproduction

## [Iteration 18 — Subject matching diagnosis](../docs/ITERATION18.md)

**Decision. Keep the diagnostic separate from memory selection.** Reading the subject of the fact-bearing clause reduced false matches in controlled dialogue. It did not recognize any available required evidence group in the sampled Set A archive. Compression discovery,

Topics in the record ? Methods and scope, Controlled subject accuracy, Set A evidence diagnostic, Cost, Files and reproduction

## [Iteration 19 — Do accurate relationships help deliver useful memories?](../docs/ITERATION19.md)

Existing links serve different purposes. Explicit reply relationships can carry an antecedent into context with the reply. The structural expander also includes nearby turns in the same conversation. The experimental association graph uses

Topics in the record ? Prior evidence, Method, Reproduction and retained data, Measured results, Set A, archived benchmark questions, Controlled conversations, fixed pool, Cost, Decision

## [Iteration 20 — Finding a starting memory and following its relationships](../docs/ITERATION20.md)

[Iteration 19](ITERATION19.md) found no overlap between the hand-checked links in six original histories and their benchmark questions' selected starting points. Iteration 20 tests the two operations separately on original Set A messages.

Topics in the record ? Study design, Comparisons, Reproduce and inspect, Results, When given the starting memory, When the starting memory had to be found, What failed first, Costs and limitations, Decision

## [Iteration 21 — Ranking the starting memory](../docs/ITERATION21.md)

[Iteration 20](ITERATION20.md) isolated the starting-memory problem with authored questions. This iteration uses the original natural questions and does not run a packer. Normal Compression discovery, admission,

Topics in the record ? Design, Ranking conditions, Reproduce, What makes the scores tie, Evidence reach, before delivery, Runtime, Which turns were useful?, Decision

## [Iteration 22 — A specialized CPU relevance model](../docs/ITERATION22.md)

The experiment uses the official quantized AVX2 ONNX export of [ms-marco-MiniLM-L2-v2](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L2-v2/tree/f5f4b747a632df48bdc5572fc23e8fd991714edb) at revision `f5f4b747a632df48bdc5572fc23e8fd991714edb`.

Topics in the record ? Model and scope, Method, Performance pilot, Reproduction, Representative failures and successes, Relevance results, Offline delivery changes, Truncation, Latency and resources, Full-pool assessment, Already indexed histories, Decision

## [Iteration 23 — Selective relevance assessment](../docs/ITERATION23.md)

This diagnostic reuses the two 100-question Set A folds in [Iteration 22](ITERATION22.md). It reconstructs unchanged Compression pools from the original histories and archived raw retrieval channels.

Topics in the record ? Scope and procedure, Why the seven recoveries and two losses occurred, Which signs predicted difficulty?, Selective replay results, Estimated latency and RAM, Decision and reproduction

## [Iteration 24 — Live assessment of directly competing memories](../docs/ITERATION24.md)

This offline experiment uses the existing pinned CPU MiniLM embedder and the pinned quantized MiniLM-L2 cross-encoder from [Iteration 22](ITERATION22.md). For every request, the live discovery path

Topics in the record ? Scope, Four conditions, Performance method, Pilot results, Reproduction, Fresh relevance results, Actual indexed request costs, Assessment, Verification

## [Iteration 27 — Answer scoring with retrieved context](../docs/ITERATION27.md)

This offline experiment compares the pinned MiniLM-L2 passage ranker with the publisher's AVX2 QNLI DistilRoBERTa export. Each run loads one relevance model. The existing embedding engine is resident for RAM accounting. The

Topics in the record ? Frozen criteria, Execution decision, MiniLM results, Reproduction

## [Iteration 28 — Candidate contribution](../docs/ITERATION28.md)

**Decision.** Retire marginal contribution inferred from the current MiniLM passage scorer. The failure was judgment quality. CPU and RAM passed the frozen gates for this small workload.

Topics in the record ? Frozen design, Results, Implications for Iterations 15–28, Reproduction

## [Iteration 29 — Architecture and evidence understanding](../docs/ITERATION29.md)

Keep Compression as the experimental reference. It is suitable for practical answer testing. The independent retrieval evidence does not justify production promotion or training a separate evidence model today.

Topics in the record ? Decision, What is established, Architectural review, Prepared answer experiment, Investment decision, Research, Artifacts and checks, Pavilion execution, Completed Pavilion results, Verifier audit, Final investment decision

## [Iteration 30 — Context allowance and changing information](../docs/ITERATION30.md)

This retrospective replay uses the frozen 6,090-case Set A Compression roster, original messages, and archived BM25, anchor and semantic channels. It compares 3,000, 6,000, 12,000 and 24,000 serialized

Topics in the record ? Method, Allowance results, Changing information, Preparing an LLM-triggered retrieval test, Artifacts and checks

## [Iteration 31 — Cross-conversation relationships and memory requests](../docs/ITERATION31.md)

The previous relation experiments established that identifying the right starting event is a distinct problem from following a correct link. Iteration 20 recovered 57 of 58 groups when manually supplied with

Topics in the record ? Part A — Relationship experiment, Part B — Completed requester feasibility pilot, Receipt verification and request decisions, Delivered evidence and answer quality, Part C and recommendation

## [Iteration 32 — What accurate memory connections buy](../docs/ITERATION32.md)

Compression delivered both recorded states in **107 of 111 ConvoMem change cases**, up from **79 of 111**, with the same 6,000-character allowance. The supplied connections restored both states in **28 of the 32**

Topics in the record ? Comparison, Supporting messages and available space, Four remaining change cases, Decision

## [Iteration 33 — Can existing search establish reliable memory connections?](../docs/ITERATION33.md)

Iteration 19 found that existing links mostly represented adjacency or possible continuation. Iteration 20 showed why selecting the right event matters even when the link is accurate. Iteration 27 found that adding

Topics in the record ? What was tested, Delivery, Link accuracy and what was missed, Cost and decision, Reproduce and inspect

## [Iteration 34 — Explicit references between memories](../docs/ITERATION34.md)

Original messages provided enough evidence for a retrospective reviewer to identify **105 of 114** missed links. A narrower check found **46** with literal evidence worth testing with an exact lookup. In **15** of those

Topics in the record ? Audit scope, What the original text supports, Which incorrect links could be prevented, Proposed next test

## [Iteration 35 — Explicit reference matching](../docs/ITERATION35.md)

The experimental matcher recovered one required evidence group and lost none. Both states reached context in **80 of 111** change cases, compared with **79** for unchanged Compression and **107** with the verified

Topics in the record ? Method, Delivery and link accuracy, Nearby references, Cost and decision

## [Iteration 36 — Why nearby memories separate during assembly](../docs/ITERATION36.md)

**All six failures occurred in packing.** Every update and its identifying neighbour was in an existing Compression bundle. The whole-bundle pass delivered eight of the ten pairs. The fallback

Topics in the record ? What the assembler actually does, The ten traces, Capacity and equivalent sources, Recommended correction to test

## [Iteration 37 — Local exchanges in fallback assembly](../docs/ITERATION37.md)

**The correction failed the pilot's zero-loss gate.** It recovered three required original turns and displaced two. It delivered more complete exchanges, while dropping the only statements naming the

Topics in the record ? Comparison, What was useful, and what was lost

## [Iteration 38 — Memory selection and answer quality](../docs/ITERATION38.md)

The frozen answering experiment is complete. All 57 unique answer receipts passed schedule, configuration and hash verification. They cover 72 condition results, with 48 new Qwen responses and nine exact

Topics in the record ? Answer quality, Why answers changed, Frozen comparison, Evidence and space before answering

## [Iteration 39 — Redundancy-aware memory selection](../docs/ITERATION39.md)

The pilot failed the useful-recovery gate. It removed one genuinely redundant acknowledgement, recovered zero required evidence groups, and restored zero of the five previously missing sufficient contexts.

Topics in the record ? Frozen comparison, Pilot results, Cost and decision

## [Iteration 40 — Learned memory selection data audit](../docs/ITERATION40.md)

**Stopped before training.** Set A can measure required-evidence coverage. Its existing annotations do not provide enough trustworthy examples of which whole memories can move down together with their dependencies,

Topics in the record ? What is available, What is usable for learning a packing decision, Existing signals and decision

## [Iteration 41 — Training data for memory selection](../docs/ITERATION41.md)

The later expansion and its learning inputs are in the [completed development dataset report](ITERATION41_DATASET.md). The first annotation batch contains **50 questions, 50 distinct original

Topics in the record ? Supplementary releases, Pilot composition, Memory labels and replacements, Quality and readiness, Artifacts

## [Iteration 41 — Completed development dataset and remaining validation gap](../docs/ITERATION41_DATASET.md)

This expansion packages **500 questions, 490 distinct original history prefixes, and 88 source-family components**. There are **3,244 distinct context proposals**. Of those, **1,328 have definitive targets** and

Topics in the record ? Provenance and split, What the annotations establish, Operational candidate coverage, Agreement, quality gates and next experiment, Deliverables

## [Iteration 42 — Lightweight learned memory selection](../docs/ITERATION42.md)

**The ranker failed the recall gate at every training size.** None of the four trees selected a labelled beneficial operational replacement. The full-data tree delivered zero additional required evidence groups,

Topics in the record ? Frozen design, Learning curve, What reached the context, Which limitation mattered, Computational cost, Decision and verification

## [Iteration 43 — Separate replacement generation from ranking](../docs/ITERATION43.md)

Giving the saved full-data tree better choices recovered **two required evidence groups** that it missed with the original options. It still lost **four groups Compression had delivered**. Complete questions

Topics in the record ? Fixed comparison, Results, What prevented recovery

## [Iteration 44 — Decision on learned memory selection](../docs/ITERATION44.md)

**Infeasible within the project's constraints. Discontinue ranker development and retain Compression.** The grouped search completed 132 development fits and 1,408 model, objective, feature, inventory and

Topics in the record ? Candidate coverage, Frozen model results, Objectives, features and learning curve, Cost, gate and verification

## [Iteration 44 — Frozen development protocol](../docs/ITERATION44_PROTOCOL.md)

Use the Iteration 41 training and calibration components and their archived Compression pools. Keep the reserved evaluation families and Set B out of this development run. The original published targets are immutable.

Topics in the record ? Inventories and targets, Finite fit matrix, Gate for independent evaluation

## [Iteration 45 — Overnight evaluation of unchanged Compression](../docs/ITERATION45.md)

This study compares answers from the qualified Pavilion Qwen3.5-4B Q4_K_M model. InfiniteMem prepares all memory contexts before the answering run. Production BM25 and experimental Compression use the existing policies under the same 6,000-character assembly allowance. The roster contains **258 questions and 1,290 condition slots**. Exact prompt deduplication reduces this to **1,017 distinct inputs**. The qualified model configuration has **82 matching pri

Topics in the record ? Frozen panel and planning estimate, Initial retrieval observations, Conditions and references, Launch and resume, Post-run reporting

## [Iteration 46 — Context-aware memory representations](../docs/ITERATION46.md)

The 41-case pilot completed all nine arms with the pinned CPU MiniLM. Both contextual tie-break arms passed the frozen gate. Message-level tie-breaking was selected by the development-family rule and completed the 6,050-case expansion in 13.22 hours. All 1,017 completed Iteration 45 receipts were preserved. The expanded arm gained **85 required groups** and lost **22**, displaced **six** verified useful background instances, and introduced **one** broken d

Topics in the record ? Status, Pilot results, Controlled contextual contamination, Pilot computational costs, What changes in this experiment, Frozen program, Execution and isolation

## [Iteration 47 — Representation comparison and joint memory selection](../docs/ITERATION47.md)

Both comparisons completed on all 6,050 permitted cases. Contextual exact ties gained 70 required groups and lost 33 versus standalone exact ties. On LUFY human–assistant conversations that comparison gained one and lost one. Joint coverage gained 132 groups and lost 313 versus Compression. The joint selector failed the preservation requirement and was rejected. The [consolidated analysis](../outputs/iteration47/final-analysis.md) includes paired attributi

Topics in the record ? Frozen comparison, Difference from earlier experiments, Reproduction and artifacts

## [Iteration 48 — Extractive answer-support selection](../docs/ITERATION48.md)

All 95 pilot cases completed. Independent extraction lost 27 required groups with individual messages and 33 with exchanges. Complementary selection gained two registered groups and lost none with messages, while exchanges gained seven and lost one. The family-separated audit found only one genuine exchange recovery among two apparent session matches. Expansion stopped after four additional receipts, preserved separately. No configuration was integrated. T

Topics in the record ? Model and qualification, Frozen comparison, Reproduction and results

## [Iteration 49 — Selective recursive graph traversal and late interaction](../docs/ITERATION49.md)

Both comparisons completed all 95 pilot questions. Unlimited traversal reached zero required groups outside the original Compression pools. The development-selected companion graph policy gained six required groups and lost 14. ColBERT gained 16 and lost ten as an independent selector, and gained two and lost one as a complementary exact-tie scorer. None passed the expansion gate. The [consolidated report](../outputs/iteration49/final-analysis.md) includes

Topics in the record ? Comparison and scope, Traversal and thresholds, Late interaction, Reproduction

## [Iteration 5 candidate selection](../docs/ITERATION5.md)

semantic candidate paths. If the first broad candidate is already a Combined seed or the broad path is empty, the existing seed order and provenance are preserved. Otherwise the first broad candidate takes the first slot and

Topics in the record ? LoCoMo10, Synthetic regression, LongMemEval chronology, Resource measurement, Reproduction

## [Iteration 50 — Memory graph construction and relationship quality](../docs/ITERATION50.md)

**Verified cross-conversation edges improve reach and sometimes delivery. The way the assembler uses those edges determines whether the result preserves evidence.** The existing graph had no path between the endpoints of any of the 114 reviewed cross-conversation pairs. Adding verified edges to the leading-seed traversal recovered 50 required groups in its graph-only context, but that context still lost 21 groups relative to unchanged Compression. The earl

Topics in the record ? What the graph stores, What the releases actually supply, Actual links and missing paths, Fixed-pool delivery comparison, What earlier attempts establish, Proposed next test, Reproduction

## [Iteration 51 — Parser-assisted memory graph and selective traversal](../docs/ITERATION51.md)

All four arms completed the 243-case pilot. The frozen all-seed setting gained and lost zero required groups in every arm. The parser proposed 1,152 cross-conversation links and recovered six of 114 exact reviewed pairs, all in development. Of 20 additional stratified predictions reviewed from the original text, one connected the correct event, 16 were wrong and three were uncertain. The one correct event match had the wrong relation type. Selective develo

Topics in the record ? Why this comparison, Experimental boundary, Update, traversal and packing, Reproduction

## [Iteration 52 — Provenance-aware evidence selection](../docs/ITERATION52.md)

Verified speaker metadata restored the missing **name-to-speaker link in all 15 short Iteration 45 references**, without adding a message. Fourteen of the archived reference answers failed to connect the supplied fact to the person in the question. The fifteenth repeated the relevant facts and disagreed with the rubric about what counted as blindness. Restoring the speaker name does not address that decision. The four-way replay changed **zero selected ori

Topics in the record ? What Iteration 45 established, Comparison and safeguards, Results, How much context speaker attribution needs, Cost and verification

## [Iteration 53 — Lossless context serialization and capacity optimization](../docs/ITERATION53.md)

The original Iteration 45 payload used a median of **5,941 characters**. The compact payload carried the same ordered originals in **3,355 characters**, slightly below the earlier 3,469-character projection. The median paired saving was **2,558 characters**, measured by subtracting within each question. Across 217 archived natural-conversation cases with complete candidate pools, using the reclaimed room recovered **34 required groups and 27 complete quest

Topics in the record ? What the existing allowance measures, Wire representation and the five arms, Evidence and attribution in the prioritized cases, Broader Set A replay, Computational cost, Decision, Evaluation integrity, Prepared answer verification

## [Iteration 54 — Answer quality and residual crowding](../docs/ITERATION54.md)

The approved panel completed. It contained **18 questions and 90 condition slots**. Exact-input deduplication yielded 85 unique receipts, of which 31 were reused and **54 were newly generated**. The prequalified Qwen3.5-4B Q4_K_M model ran with its frozen 8,192-token configuration, temperature zero, reasoning off and the original system prompt. The runner verified all 54 new payload checksums and all 31 archived receipt checksums. Completed requests were p

Topics in the record ? Answering results, Actual Qwen token counts and response times, Packing diagnosis, Confirmed mechanisms, in order of measured prevalence, Why reclaimed room admitted irrelevant messages, Proposed follow-up, subject to approval, Evaluation integrity

## [Iteration 55 — Direct-first packing and serialization regression diagnosis](../docs/ITERATION55.md)

**A** is unchanged Compression. **B** is Iteration 53's compact extension without attribution, previously named C. **C** holds the same compact wire and candidate pool constant while giving direct seeds their first packing opportunity before optional neighbours. **D** adds the exact source-verified attribution available in the scoped archives. Attribution consumes the same allowance and cannot evict A originals. The direct-first packer starts with all A or

Topics in the record ? Frozen comparison, The 46 previously diagnosed omissions, Serialization and attribution regressions, Five overlooked speaker names, Prepared answer verification, Full authorized replay, Unnecessary expansion, Computational costs, Decision

## [Iteration 55 — Formatting answer verification](../docs/ITERATION55_ANSWER_VERIFICATION.md)

All **12 approved requests** completed using the same frozen Qwen3.5-4B Q4_K_M instance and settings as Iteration 54. The panel re-used **24 verified responses** as controls and kept the original text, order, timestamps and relationships fixed. Each new answer was graded with condition names hidden before comparison with the existing controls. The seven attribution probes were selected to include five known failures and two prior successes. The five field-

The source carries the original methodology and measurements.

## [Iteration 56 — Where retrieval scores lose necessary memories](../docs/ITERATION56.md)

**The clearest loss of information is in calibration.** Against the 430 higher-ranked direct seeds that actually used space before a missing target's offer, raw cosine favored the required original in 352 comparisons. Calibration tied the two semantic votes in 309 of those comparisons. Most of those ties crossed different bins, because the fitted table maps several bins to the same value. Raw cosine still preferred some wrong alternatives, and the ranking

Topics in the record ? Scope and exact replay, Exact failure mechanisms, Why “I really love lungo” ranked 137th, When the signal itself points the wrong way, The five optional-only originals, Diagnostic counterfactuals and trade-offs, Preserved attribution result

## [Iteration 57 — Preserve semantic discrimination during score fusion](../docs/ITERATION57.md)

**Preserving raw semantic order across calibrated plateaus recovered 16 of 28 diagnosed direct originals. It also lost evidence and reviewed support already delivered by ordinary compact expansion.** The combined correction avoided validation losses but gained no validation evidence. None of the tested configurations passed the expansion gate. The frozen Compression scores still determine candidate discovery, the 0.2 admission threshold, the wide-tie stopp

Topics in the record ? What changed, All 33 diagnosed targets, Family-separated replay and collateral effects, Cost, Decision

## [Iteration 58 — Immediate fallback and readable serialization](../docs/ITERATION58.md)

Immediate fallback recovered additional registered evidence, but neither ordering passed the preservation gate. With ordinary ordering it gained three registered evidence groups across development and validation, lost zero groups and displaced one reviewed background turn. With semantic plateau ordering it recovered six more groups than plateau alone while displacing three reviewed background turns. The plateau version still lost two validation session hit

Topics in the record ? Verification of the two registered losses, Packing comparison, How often the original order wasted a fitting offer, Readable serialization, Resource cost and disposition

## [Iteration 58 — Refined serializer answer verification](../docs/ITERATION58_ANSWER_VERIFICATION.md)

**The refined serializer was much faster on full histories, but it did not preserve the original format's answer quality.** It retained four of five complete answers and two of five fully grounded complete answers on the full-history probes. All 12 approved Qwen3.5-4B Q4_K_M calls across eight questions were verified. The question, original messages, order and generation settings matched within each comparison. The new answers were reviewed by opaque card

Topics in the record ? Actual Qwen tokens and latency, Individual comparisons, Decision

## [Iteration 59 — Answer-driven diagnosis](../docs/ITERATION59.md)

**36 of 258 questions had a confirmed memory-context failure.** In each, an existing answer got the requested result from a source-checked alternative context. Of the 86 flagged Iteration 45 answers, 50 did not meet that standard. This analysis preserves the original answers, grades and benchmark metrics. The **109/258** joint result is a conservative count under the available evidence, not a rate of ideal context. A correct answer can coexist with omitted

Topics in the record ? Context adequacy across all 258 questions, The 86 flagged answers, Confirmed causes and priorities, Proposed controlled verification

## [Iteration 6 retrieval breadth](../docs/ITERATION6.md)

The development sweep selected `bm25-4` for the single reserved evaluation. It uses broad BM25 with a maximum of four seeds, the existing 12-candidate cap, existing per-seed structural expansion, and the 6,000-character context budget.

Topics in the record ? Reserved configuration, Experiment, LoCoMo development, Candidate coverage and missing evidence, Marginal evidence and budget, Synthetic suites, Resource measurements, LongMemEval, Reproduction

## [Iteration 60 — Target confirmed memory-system failures](../docs/ITERATION60.md)

The four approved Qwen calls completed. The new context produced a complete, grounded answer on **two of four** probes and a partial answer on the other two. The 36 confirmed Iteration 59 failures were audited separately. Exact stock packing could be replayed for **14 of 36** cases, including **10 of the 24** confirmed selection failures. No retrieval or selection policy was implemented. The same Qwen3.5-4B Q4_K_M model, settings and question were used wit

Topics in the record ? Four approved calls, Selection failures, Explicitly changed information, Seven removal-only recoveries, Five remaining confirmed failures, Ranked corrective proposals, Unresolved questions and proposed controls

## [Iteration 61 — Conditional correction preservation and context interference](../docs/ITERATION61.md)

**Verified correction links recovered both states on 19 additional questions without a registered evidence loss.** Existing exact-request answers confirmed two recoveries. Existing automatic link signals were too unreliable to use as mandatory dependencies. The 12 separately approved context-comparison calls produced three complete-answer gains and two losses. Inference stopped after those 12 calls. All 12 new receipts passed the frozen request and model c

Topics in the record ? What the 12 approved calls established, Scope of confirmed correction failures, What the available relationships can establish, Conditional packing experiment, Cost and decision

## [Iteration 62 — Tentative corrections and confirmed context interference](../docs/ITERATION62.md)

**Kyoto is confirmed.** Unchanged Compression answered, “You are planning to visit both Tokyo and Kyoto.” The verified-reservation request answered, “You are planning to visit Kyoto instead of Tokyo.” The later original explicitly replaces the Tokyo itinerary with Kyoto, and the new answer preserves that distinction. This was the only new Qwen call. It used 2,279 input tokens, 11 output tokens and 75.29 seconds of recorded API time. The archived stock answ

Topics in the record ? Tentative automatic candidates, Exact interference findings, Cost and remaining verification

## [Iteration 63 — Answer checks and actual Qwen context capacity](../docs/ITERATION63.md)

**All 26 audited omissions fit in the actual Qwen window alongside the complete stock context and known support.** All 26 still exceeded the stock 6,000-character packing allowance. Complete discovered pools were a different result. Only one of the 12 pools that could be reconstructed fit the model window. All four responses passed frozen model, request and receipt verification. The two single-removal calls reused the exact stock controls, so four new call

Topics in the record ? The four approved requests, Verified token accounting, What capacity can explain, Smallest additional answer panel

## [Iteration 64 — Packing against Qwen’s actual context capacity](../docs/ITERATION64.md)

The larger packing budget recovered every reviewed missing original in **6 of 12 reconstructable answer failures**. Six still missed a necessary original, and 14 more could not be replayed from a verified candidate inventory. The median request grew from about **2,400 to 8,000 input tokens**. A larger budget can help, but the current packing order still misses information that easily fits alongside the stock context. The replay verified the archived stock

Topics in the record ? Comparison and coverage, Three authorized Qwen requests, Confirmed omissions, Previously successful contexts, Local cost, Pending answer verification panel, Decision

## [Iteration 65 — Context-only selection improvement](../docs/ITERATION65.md)

**The existing tentative correction offer repaired one confirmed failure at the original budget.** It restored the firsthand change from 7 AM to 6 PM for the yoga question and kept the old registration in chronological order. The other five originals still missing after Iteration 64 stayed absent. Iteration 58’s ordinary immediate fallback changed no delivered context when paired with the original serializer. No answering-model inference ran. The trace rep

Topics in the record ? What excluded the six originals, Iteration 58 under the context-based criteria, Reconsidered changes, Cost and decision

## [Iteration 7 evidence-aware assembly](../docs/ITERATION7.md)

The frozen packer visits seeds in retrieval rank order. Each attempt adds the seed and its entire expansion neighborhood, with sources deduplicated by ID. It serializes the accepted set plus the new bundle in source-log

Topics in the record ? Packing-only ceiling, Experimental assembly rule, LoCoMo paired development results, LongMemEval Small paired results, Marginal evidence and adaptive readiness, Synthetic behavior, Resources, Reproduction

## [Iteration 8 Checkpoint 1](../docs/ITERATION8.md)

The first report below describes the initial checkpoint. The [continuation](#checkpoint-1-continuation) records the expanded populations and the interim baseline status. The [closure audit](#checkpoint-1-closure)

Topics in the record ? Populations and eligibility, Fixed baselines, Current truncation boundaries, Analysis protocol for the remaining work, Reproduction and resumption, Checkpoint 1 continuation, Source acquisition and partition amendments, Synthetic generation and annotation, Frozen execution and validation sealing, Interim completion snapshot, Resumption commands, Checkpoint 1 closure

## [Iteration 9 — Candidate selectivity](../docs/ITERATION9.md)

The experiment uses the 6,090 frozen Set A cases from Iteration 8. The original 4,699 synthetic, 547 RUMBA, 344 LUFY and 500 ConvoMem cases and their internal partitions are preserved. The base control reuses the

Topics in the record ? Design, Calibration and comparison, Reproduction and resumption, Principal results, Grouped validation, Candidate volume and crowding, Matched recall and candidate volume, Cost and fresh-engine verification, Decision and closeout

## [Direct evidence-set prediction](../docs/CONTEXT_EVIDENCE_SET.md)

This experiment tests whether selecting the next required original can recover memories that the preceding whole-context scorer recognized individually but omitted. It compares delivered original messages under the existing 6,000-character allowance. No answering model was called. The work is isolated from production Compression. The archived replay reproduced all 12 earlier decisions, with the original token representations and scorer. Every case offered

Topics in the record ? Why the earlier selector dropped necessary originals, What was trained, What actually reached the context, Category coverage, Ablations, CPU resources and newly indexed memories, Verdict and artifacts

## [Question-specific evidence discrimination](../docs/CONTEXT_QUESTION_INTERACTION.md)

The audit reproduced all 46 archived selections before applying any ablation. The original adapter changed three selected contexts when disabled, while all complete-context verdicts stayed identical. Removing all pooled semantic features from the trained decision changed 21 selections and reduced complete contexts from 25 to 23. Removing the metadata and context-shape features changed 44 selections and reduced complete contexts to 14. The respective median

Topics in the record ? Previous scoring pipeline, Trained interaction, Data and evaluation scope, Learned discrimination and delivered evidence, Coverage across capabilities, Measured CPU, RAM and indexing, Acceptance verdict

## [Non-destructive evidence repair](../docs/CONTEXT_REPAIR.md)

The add-only prototype preserved every original delivered by Compression. With actual input headroom, it recovered **one of 12 known omissions** and **none of three independent omissions**. All 15 repairs fit with the reviewed supporting originals. The preservation change solves the earlier displacement problem. It leaves the harder problem of identifying which missing information is worth adding. The experiment starts with the original ordered Compression

Topics in the record ? What changed, Context-only outcomes, Why the other omissions survived, Added material and the action-only control, CPU and update measurements, Verdict and verification

## [Context selection representation learning](../docs/CONTEXT_REPRESENTATION.md)

The previous selector used frozen, mean-pooled MiniLM vectors. Its strongest complete offer scored above Compression in all 12 scored known omissions and still lost to an incomplete alternative in every case. The score audit recorded effective pooled-feature ties between complete and incomplete sets in eight of the 12 Phase 2 cases. A text-only encoder also produces the same representation for identical text attributed to different speakers or stored at di

Topics in the record ? What changed, Supervision and hard-negative construction, Representation and learning diagnostics, Frozen context delivery, Measured runtime, Acceptance verdict

## [InfiniteMem dedicated context selection feasibility](../docs/CONTEXT_SELECTION_FEASIBILITY.md)

**Decision. Do not commit to full model development yet.** The strongest candidate is a small, non-generative model with three separately measurable jobs. It finds evidence for particular information needs, verifies relationships between specific original turns, and judges whether a proposed set of turns is sufficient together. It would use the current lexical index and a single shared text encoder, with small learned heads over cached representations. No

Topics in the record ? 1. What the project has established, History and unresolved failure inventory, 2. External systems and what can be reused, 3. Requirement coverage matrix, 4. Recommended architecture, 4.1 Evidence discovery and representation, 4.2 Verify relations over specific endpoints, 4.3 Score sets directly and assemble complete originals, 4.4 Alternatives and experimental controls, 5. Computational feasibility, 6. Training-data feasibility and independent evaluation, 7. Development roadmap and gates

## [Context selection model, second feasibility phase](../docs/CONTEXT_SELECTION_PHASE2.md)

Phase 1 found a complete proposed context for only one of 12 known omissions. Phase 2 replaces its sparse set of proposals with construction from distinct parts of the question. It tests each available starting message, searches for complementary information using the shared encoder and a learned missing-information direction, and includes explicit reply ancestors before fitting each proposal to the original 6,000-character allowance. A short reply and its

Topics in the record ? What changed, Supervision and source quality, Training and validation, Known omissions and preservation, Independent context validation, Live resources at 25,000 messages, Feasibility decision

## [Shared-encoder context selection prototype](../docs/CONTEXT_SELECTION_PROTOTYPE.md)

To justify full development, the prototype must preserve necessary information and support, add sufficient contexts on unfamiliar cases, distinguish events and temporal scope, and keep the complete CPU memory subsystem within its budget. The evidence below separates a working implementation from a demonstrated deployment path. **Decision. Do not commit to full development on this evidence.** The prototype recovered no held-out context that Compression miss

Topics in the record ? Decision standard, What was implemented, Data and method, Corrective attempts before the holdout run, Frozen unfamiliar-context evaluation, Exposed Compression regressions, Requirement-by-requirement verdict, Live resources, Remaining feasibility conditions

## [Context selector development](../docs/CONTEXT_SELECTOR_DEVELOPMENT.md)

The frozen Phase 2 replay reproduced all 12 scored omissions. Its constructor offered a complete context for each one. The learned sufficiency head ranked a complete offer first in three cases, and adding the hand-weighted coverage score left those same three at the top. The learned score therefore missed nine cases before the guard. In eight cases at least one complete and incomplete offer had effectively identical pooled features. The guard's mandatory i

Topics in the record ? Phase 2 diagnosis, Training and development, Acceptance replay on the 46 verified archive cases, Frozen context-only evaluation, Results by capability, Live CPU, RAM and new writes, Gate verdict

## [SEL4 continuation: content witness guard and natural-conversation test](../transfer/SEL4.md)

This document records the 2026-12-06 continuation after the first frozen 176,077-parameter candidate. It is uncommitted experimental work. There is still no accepted production selector. The SEL4 stack keeps the frozen focused scorer and the three provenance-routed complete/stock

Topics in the record ? What changed, Exposed regression results, Natural-conversation selector, Independent result, Remaining blockers, Reproduction

## [SEL5: precomputed semantic evidence selection and the HaluMem independent result](../transfer/SEL5.md)

SEL5 is the 2026-12-06 continuation after SEL4. It is training-free at the selection layer and uses no dataset identity, provenance prefix, question label or evaluator annotation at run time.

Topics in the record ? Mechanism, Development populations, Independent HaluMem result, Remaining failures, Reproduction, HaluMem annotation audit and overlap

## [SEL6: unified PersonaMem result and HaluMem audit](../transfer/SEL6.md)

SEL6 is the next continuation after SEL5. It unifies the precomputed MiniLM semantic ranking with learned witness and complete-set heads and evaluates a new independent PersonaMem-v1 population.

Topics in the record ? PersonaMem independent result, HaluMem audit, What remains

## [SEL7: genuine Compression, corrected evidence, unified selector](../transfer/SEL7.md)

SEL7 continues after the evaluation-baseline audit. It replaces first-k stock comparisons with cached genuine Compression stock contexts, corrects evidence-group semantics, and evaluates one content-only selector across conversation populations. No independent

Topics in the record ? Evidence and evaluation integrity, Unified selector, Results against genuine Compression, Comparisons, Performance, Token-arm deployment path, Verification, Handoff limits and subsequent verification, Artifacts

## [Dedicated selector research integration](../transfer/SELECTOR_INTEGRATION.md)

The strongest exposed-board candidate uses the four preserved SEL7 heads, the existing stock and witness guards, two removal-risk heads, and a continuation head. The frozen entry point is `research.context_development.live_continuation.request_with_continuation`.

Topics in the record ? Fitted reconciliation runtime, Evaluator custody, Artifacts and configuration, Research deployment entry point, Frozen candidate profile, Reproduction
