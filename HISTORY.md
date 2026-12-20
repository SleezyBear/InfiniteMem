# InfiniteMem research history and decisions

**20 December 2026 · Work stopped. No automatic continuation is authorized.** The instructions to start or resume jobs in earlier handovers describe past work. Do not run them on restore. The operating target remains CPU. A transfer, a checkpoint reload and a successful fit are three different outcomes.

[Transfer and restore instructions](MOVE.md) | [Decisions to avoid repeating](#decisions) | [Research index](#index)

## Where the project stands

The goal is to deliver the original messages necessary for the user's actual request within a real context budget. This requires knowing when no history is needed, when the evidence is incomplete, and which facts belong to which event across messages and conversations. A reply may only make sense with its parent. A later correction may supersede an earlier fact. Two plausible trips may have the same field names. Topic similarity does not answer those questions.

**The strongest result is real but limited.** On the open 364-request primary board with the character allowance, e8 at 32,812 views delivered 150 exact and 235 complete contexts. Genuine Compression delivered 0 exact and 94 complete. Certified unnecessary additions fell from 3,043 to 58. Yet eight previously complete contexts were lost. On the cross-chat token board 38 completions were gained and 36 lost. A positive average can hide large regressions. No replacement has earned a general deployment claim.

**The clearest failure is dependence on where the evidence appears.** The f1 checkpoint retained 1,797 of 3,392 required occurrences when the identifying evidence shared its window and 275 when the same evidence was separated. A sham cut retained 1,797. The analogous e8 numbers were 1,631, 1,558 and 1,627. That implicates placement in f1. It does not prove the model family incapable of the task.

**The most important distinction is between recognizing the event and admitting its fact.** The old value-swap data provided whole selections, while the current typed arm really did train some explicit links. At matched pass 28, reversing the chat order left the identifier in and its fact out in 51 and 33 of 116 linked occurrences. Both the right fact and its rival were missing in 31 and 26 of those errors. In each run 18 of the double omissions already ranked the correct fact higher on the final decision margin. Improving relative preference can still leave both below threshold. The relation score directly changes a support logit. It does not directly enter the fact logit at fixed representations.

**What survived the strongest fitting check.** Across 60 families, each with two requested values and two presentation orders, the best run at the matched stopping point sustained exact selection on six families. Only one family was sustained in both typed seeds. No treatment sustained more than two in both seeds. Twenty families never achieved even one joint success across the 16 streams through pass 28. These are fitting results on correlated examples. There is no clean generalization result for the latest controls.

<a id="decisions"></a>

## What to keep and what to avoid repeating

| Attempt | What it established | Decision for future work |
|---|---|---|
| Lexical seeds, anchors, semantic breadth and graph expansion | Candidate availability improves. Weak or spurious neighbours also enter. | Keep a route ceiling and an intact baseline. Do not widen the pool again without identifying a route miss and tracking displacement. |
| Score fusion, thresholds, rescue, fallback and compression | Coverage, evidence order and budget interact. The same useful evidence can be split after ranking. | Keep genuine Compression as the paired control. Do not treat synthetic replays, available candidates or raw margins as delivery. |
| Reference rules, parser links and adjacency | Supplied true edges can help a lot. Automatically inferred edges were noisy. | Require an audited precision estimate and abstention. Do not equate shared wording with a dependency. |
| Learned packet edits, larger inventories, trees and small students | Better proposals raise the oracle ceiling. A learned exchange still destroys correct stock. | Do not repeat broad replacement sweeps without labels for the displaced evidence and paired regression accounting. |
| Teacher labels, synthetic edits and larger corpora | Label errors, ambiguous alternatives and repeated families can dominate. | Preserve quarantine and provenance. Do not trust acceptance counts as verified negatives or add examples blindly after a failed fit. |
| Whole-set, token, span, attention and adaptation objectives | Useful partial distinctions were learnable. The winning packet or actual threshold can be wrong despite a better loss. | Retain the useful representations as controls. Do not run another width, depth or window sweep without a specific failure it distinguishes. |
| Paired counterfactuals, reply targets and request scope | Wording and alignment matter. Scores can move correctly without changing selection. | Inspect real label loading, same-history rivals, signed admissions, unchanged controls and the final set. Avoid treating different prompts or duplicated views as independent conversations. |
| Recall, surplus, hardest errors and exactness losses | Adding more evidence raises coverage and excess. Suppression can turn off its own penalty by losing a necessary message. | Do not optimize a single aggregate. Keep both omission and surplus counts, eligibility masks, alternatives and displaced completions. |
| Deep training, rehearsal, checkpoint averaging and optimizer changes | Results change with stage, seed, optimizer history and board. The best one-pass result is unstable. | Do not pick by a peak, add cumulative counters, or call reset moments a fresh optimizer if the step count survives. |
| e1–e8, f1 and controlled studies | e8 is the strongest documented reference for the stated live primary comparison. f1 is highly sensitive to boundaries. Typed signals reach the parameters. | Preserve these controls. No further large run is justified by current evidence. Do not resume a suspended queue by default. |
| Proposed fixed-identifier wrong-fact contrast | Early pair classifiers used wrong partners. No recovered same-slot binding trainer adds the exact second comparison. | A generic foreign-negative retry duplicates old work. The narrow comparison remains an untested hypothesis. A better link rank without robust fact admission would fail its practical purpose. |

<a id="index"></a>

## How to read the record

* [Development timeline](#timeline)
* [What each selector could see and do](#architecture)
* [Optimization and the terms that actually ran](#optimization)
* [From evidence to a gradient](#labels)
* [Association is several separable tasks](#association)
* [Evidence preservation, exactness and excess](#precision)
* [Position, chronology and windows](#position)
* [Independent review of the proposed correction](#proposed)
* [Remaining questions and the evidence needed](#unknowns)
* [Final research assessment](#assessment)
* [Evidence by implementation](#protocols)
* [Coverage and limits of the record](#coverage)

The chapter numbers retain the IDs of the underlying research notes. Chapters 11 through 14 are the results, method, source and experiment exhibits in the restored outputs/history-evidence-20261220 directory. The interrupted audit in that directory contains working files, including a partial artifact inventory. Its proposed ZIP and validation procedure were never completed. Use this history and MOVE.md for the current handoff.

The sections below follow the chronology, then explain how the architectures, objectives, data and actual delivery interacted. The final tables retain the protocol register, iteration gaps and comparable numbers. Compact method IDs distinguish mechanisms. They are not run IDs. An unavailable source, proposed branch or aborted run is marked separately from an observed negative result.

The reconstructed record covers 30 local commits, 906 distinct normalized source texts and 92 historical implementation families under the classification below. Of these 88 have source support and four have documentation only. There are 61 distinct training protocols. The inventory counted 1,156 overlapping evidence entries including 805 saved points. It cannot establish an exact count of independent experiments.

Primary reading paths are [the earlier transfer history](transfer/HISTORY.md), [the research chronology](outputs/requirement-binding/natural-v1/execution.md), [the working handback](outputs/requirement-binding/natural-v1/HANDBACK.md), [the feasibility report](FEASIBILITY_REPORT.md) and [the later clarification](FEASIBILITY_CLARIFICATION.md). The detailed evidence tables and historical source index for this synthesis travel with the data. Where this file names a numbered chapter or CSV, it refers to the supporting research record, not a command to run.

---

<a id="timeline"></a>

## 03 · Development timeline

Dates follow local Git author timestamps, then experiment records. A transfer commit can contain several days of work. commits.csv indexes all 30 commits. Numbered entries E0001–E0065 in 14 retain the gaps in the numbering. reported_tables.csv and reported_values.csv index revisions of the contemporary reports. Their rows overlap.

### 28–30 November 2026 · From memory search to evidence assembly

The earliest accessible tree d5bc63e has persistent SQLite, BM25 retrieval, evaluation and a model adapter. 0fb30de adds anchors, f9f0923 associations and semantic retrieval. External benchmark acquisition and source alignment follow. I5 protects lexical ranking in a hybrid. I6 broadens seeds and graph expansion. I7 tests provenance and reply-aware packing. I8 spans multiple checkpoints, expanded populations, independent threshold replay and filtering. The failure shifted from absent candidates to crowding when recall grew. I9 introduced contextual representations, calibration and unified scoring. I10 separated admission failures from ranking ceilings. I11 tested adaptive compression, residual and weak-vote rescues. I12 changed the fallback assembly so that rescues could survive delivery. File-level versions track successive changes to memory, experimental, assembly and replay in the same filenames.

### 1–3 December · Candidate reach, subjects and links

I13 isolated strict no-memory and rescued-but-unpacked cases. I14 investigated priority, packing and freeze readiness. Checkpoint 4 isolated evaluation and capacity accounting. The protected population was not reopened. I15–16 lack standalone records. I17–18 tested question type and subject discrimination. I19–21 varied correct starting memories, links and ties. I22–24 measured passage relevance, selective gating and direct competition. I25–26 have no standalone records. I27–28 examined MiniLM, QNLI and candidate contribution. Correct seed reach sometimes helped without learning when context was needed. I29 added answer-level evidence. I30 diagnosed changing information. I31–32 compared relationship triggering with supplied correct links. Both states reached the route on 111, reached delivery on 79 and rose to 107 with verified links. The recorded 30 gains and no losses were over a broader 157-case comparison. An oracle opportunity was established.

### 3–7 December · Automatic connectivity, learned replacements and capacity

I33–35 attempted automatic links, explicit negative review and reference triggers. Prefix matches could attach the wrong endpoint. I36–37 traced bundle separation and tested exchange-first fallback, sometimes losing real corrections. I38 evaluated prompt and answer changes. I39 removed redundancy without recovering sufficient contexts. I40–41 audited labels and expanded the training inventory. I42's learned tree lost four evidence groups. I43 gave it better proposals, recovering two groups while still losing four. I44 searched 132 fits and 1,408 cells across model, objective, inventory, feature and policy choices. No robust replacement emerged.

I45 preserved a 258-question answer archive. I46 examined contextual contamination. I47 joint coverage gained 70 and lost 33 groups versus standalone exact ties. I48 tested extractive answer support. I49 tried recursive graph traversal and late interaction. I50 found an important missing cross-conversation path. I51 parser links were unreliable with 16/20 false in a reviewed subset. I52 tested provenance-aware units. I53–55 changed wire cost, packing and formatting and rechecked answer regressions. I56–58 revisited semantic discrimination, priority, immediate fallback and serializer readability. I59–62 audited context interference, omission and changed-state corrections. I63–65 measured actual token capacity, packing and immediate fallback. A larger budget recovered six of twelve reconstructable witnesses while disturbing many previously successful contexts. The existence of a packed solution did not establish a usable selector.

### Dedicated selector program and December 7–8 transfers

The shared-encoder prototype moved through baseline, contrast, typed relation and coverage heads. Phase 2 trained facet completion, foreign replacements and residual search. Further branches compared pooled and structured offers, contribution supervision, token interaction, projection adaptation, direct evidence-set actions and non-destructive repair. Their order in the transfer snapshot is not a timestamp for each fit. The initial coverage ceiling of 111/113 proposals with only 32 chosen witnesses and the later 5/19 complete fresh evidence-set result motivate keeping proposal generation separate from ranking.

Continuous development introduced edit verification, distillation, transition, token grounding, contextual and compact selectors, focused and mixed archives, witness/completeness heads, gates, marginal and collective scoring, remove/retain choices and higher-order repairs. SEL4 through SEL7, exact token caching, semantic discovery, exchange, preservation checks and fitted reconciliation appear in separate handovers. Four remaining PersonaMem character failures included three destructive exchanges and one shortlist absence. Prospective REALTALK results were 37/120 and 43/120 complete by allowance with 4/1 and 3/0 gains/losses. QAConv was 94/120 and 112/120 with 6/8 and 1/0. Later exposed 103 and 114 are not new independent results.

Packet proposals and replacement contrasts, temporal inputs, direct selection, teacher verification and source-built choices followed. Old teacher execution is partially missing. DeBERTa, entailment, Kniv and grounding probes tested usefulness or span relevance. The 104-input packet scorer's off-policy preference gains failed to restore live completeness. The necessity program replaced these summaries with frozen contextual records, set scores, ordered and winner objectives, live replay choices, token-level pooling, selected and all-token dependencies, projection, attention and final-layer changes, wider windows and span labels. Span fits recovered evidence but admitted many extras. The held edge ablation was adverse.

### Scale and corrected supervision through 11 December

Direct counterfactual learning compared matched ordinary and paired students, including 1,000 and 2,000 schedules, materially corrected 2,000 and 4,000, support supplements, worst-member losses, verified rehearsal and recency. The 8,000 effort ran into label defects, quarantine and source re-verification. The repaired runs and absolute change objective were followed by question rewording, verbatim request-first, 8,639, current-conversation scope, reply and 9,137-task extensions. Verbatim training produced 82 exact and 90 complete out of 115 workflow requests, vs 0/0 tightly phrased and 108 complete Compression. All six needing an earlier original failed. The scope comparison reached 157/180 vs 4/180 after 564 matched steps when historical markers were available. Current-chat bias persisted.

Deep adaptation compared zero, two and four layers, plus deeper feasibility work. The two-layer arm reached 65/162 exact and 162 complete at 1,378 steps but lost 13 natural contexts. Four layers at cumulative 2,750 reached 13 exact and 33 complete on natural 51 with 18 losses. Conditioned precision, projected gradients, projected exact and restricted reply rehearsal changed the tradeoff. A reported −.938 cosine is a local observation over 16 fit views. The missing probe scripts limit reconstruction.

The two-slot binder saved 5,207 exposures and 622 updates with zero history exact on the newer natural board. Matched direct versus binding used 3,380 views and 403 steps and switched to decision-aligned loss after 2,338 views. The first 11,494-view pass ran 1,379 updates, 3,891 paired groups and 1,101 decision-corrected updates. Restored source typing, transition exclusions, extra examples, scoped controls and rehearsal followed. The matched scope trial used 1,038 more views and 124 updates on each arm. The expanded pass had 12,695 views and 1,523 new steps. Conditional absolute surplus after 1,039 matched views increased exact 52→68 of 162, reduced extras 203→136 and reduced completeness 144→119. Relative surplus compared to a required vote instead. The combined 2,902 earlier steps explain the later counter offset.

### Joint program, December 11–19

| Branch | Actual parent | Distinguishing choice | Last views / new steps | Recorded training seconds |
|---|---|---|---:|---:|
| e1 | relative surplus | joint windows and rebalanced roster | 8,202 / 1,014 | 1,887 |
| e2 | relative surplus | more continuations and certified exclusions | 8,208 / 1,011 | 1,974 |
| e3 | e2 6,157 | expanded natural supervision, 3× natural questions | 23,758 / 2,939 | 4,192 |
| e4 | e3 final | two-sided exactness .5 | 23,758 / 2,939 | 7,991 |
| e5 | e3 final | known-only positive term and conversation rendering | 4,099 / 506 | 2,011 |
| e5b | e3 final | negative-only | 4,099 / 506 | 2,623 |
| e5c | e3 final | corrected cross-chat cases and 3× elsewhere | 10,254 / 1,266 | 8,796 |
| e6 | e5c 10,254 | route scale-fit 2× | 16,410 / 2,031 | 17,382 |
| e7 | e6 14,362 | combined routes 2× | 6,156 / 759 | 22,304 |
| e8 | e7 average 2,051–6,156 | v2 routes and identifying-value cases 2× | 35,287 / 4,381 | 137,662 |
| f1 | e8 32,812 | paired value swaps with 3× exposure | 14,356 / 1,771 | 23,095 |

The table uses last saved points rather than best points. e8 32,812 is a separate branch point at 4,071 new steps. Three averaging artifacts include e7 and early and late e8. Weights are averaged in float and the latest constituent's optimizer state is retained. That state is not a trajectory through the mean weights. Reviews and transfers included interruptions, mid-pass restores, CPU export checks, v1 and v2 route wave revisions, ambiguity audits, rival pressure and held-phrase margin sweeps. joint_runs.csv, optimizer_storage.csv, receipts.csv and 11 preserve these distinctions.

### Why the joint branches changed

The counts below come from the contemporary joint-e1 through joint-e8 sections of [execution.md](outputs/requirement-binding/natural-v1/execution.md). The reference sets and route versions change between paragraphs. Follow the paired comparisons within each paragraph.

* **e1 exposed a missing negative signal.** Retained completeness reached 160/162 at 6,151 views with zero exact and 1,216 surplus originals. Earlier new-natural completeness had fallen as low as 1/21. Many within-scope originals were masked. A model could learn the right conversation and return much of it without being charged for those additions. Do not rerun that roster unchanged to test necessity.
* **e2 corrected the data, with uneven gains.** The rebalance loaded 50,053 certified exclusions and emphasized 1,045 continuation requests. At 6,157 views it reached 140/162 retained complete and 30 exact, yet zero exact on both natural and harder. Recovering complete sets without controlling surplus remained a problem. Because the sampling caps and examples changed too, this comparison cannot isolate the exclusions.
* **e3 taught some natural wording.** The first data export stripped message fields. That attempt was superseded and the full rows were rechecked through the reader. With the corrected export, natural exact rose from 0 to 8/44 and surplus fell from 287 to 66 against e2 at 6,157. Completeness slipped from 29 to 28. Harder remained at 0/38 exact with 49 misleading additions. An apparent language gain did not solve evidence identity.
* **e4 changed the dominant error.** The two-sided penalty increased continuation-dev2 exact by 183 but cost 45 exact on retained. On the early full-scale character route, e3 and e4 delivered respectively 21 and 28 exact out of 364, while complete fell from 101 to 95. A tuned cut on one label regime was unreliable on the next.
* **e5 and e5b tested the two sides of the cut.** At 2,049 and 4,099 views the known-positive version moved from 200 missing and 111 surplus to 35 missing and 325 surplus on retained. Many extras resembled legitimate slot prompts. The negative-only e5b branch started at 51 exact, 75 missing and 128 surplus at 2,049. These are different error balances. The earlier empty parallel-ablation directory had an out-of-memory label, but the record says neither job reached a snapshot. Do not count it as a measured memory failure.
* **e5c improved the full-scale tradeoff but left a route ceiling.** On the same 364 character cases it delivered 36 exact and 104 complete with 33 completeness gains and 24 losses against Compression. Only 200 were routable. Cross-chat token completion was 76/227 against 94 for Compression. Cross-chat labels and rendering alone did not remove unrelated context.
* **e6 and e7 separated candidate reach from ranking.** On the old route e6 reached 66/364 frozen exact at 8,207 views. Even a perfect selector could reach only 200. Later routes broadened input and had to keep the incumbent frame intact. The three-checkpoint e7 mean gave 95/359 exact and 214 complete on board v2. Store surplus fell from 3,080 at e7's last point to 2,190 for the mean. That supported its use as a starting state. The average was evaluated on exposed boards.
* **e8 and f1 left different failure signatures.** e8 finished a full pass at 35,287 views. The 32,812-view point was used for the main live comparison and was the parent of f1. f1's paired value changes encouraged different membership on a fixed history. Its historical swaps had no typed dependencies, and its evidence retention fell sharply across windows. More swap views could reinforce the same placement shortcut. The later controls tested labels and optimization while keeping the model family fixed.

### December 18–20 · Recovery and controlled investigation

The new installation's DirectML trial had a native normalization backward failure, then a successful isolated alternative. Local short fitting was 2.361 vs CPU 3.490 views/s. Long CPU medians with six, twelve and three threads were 25.168, 27.775 and 20.532 seconds vs 23.893 on GPU. These are previous on-machine measurements including transfers. CPU remained the export target. No hardware benchmark was rerun here.

The f1 continuation ended at 14,356 views. Feasibility examined interface collisions, parity, route, raw margins, CPU delivery, gradients, a short penalty probe and matched control, boundary and no-pair streams for seeds 8629 and 16391. A six-pass observation did not establish convergence. The controlled investigation then verified window interventions, audited exclusion coverage, amended the reviewed panel, checked four-step cache equivalence and ran the tiny fit. Eight arms ran on two orders through 28 matched passes. The masked 26019 worker finished its already running block to 32. The coordinator was paused. No complete third seed, roles isolation, collective extension, balanced experiment or selected transfer comparison was observed. Their code, conditions and planning documents are not performance results.

---

<a id="architecture"></a>

## 04 · What each selector could see and do

The specification below groups implementations with the same information flow. The method rows in 12 distinguish changes within each group. For exact historical definitions use the source ID there, locate the symbol in structures.csv, then read its full block in 13. The text excerpts include feature order, activation functions, trainer conditionals, defaults and CPU decoders. Parameter sizes from older transfers are reported counts. A stored numeric array count can include normalization, scalar metadata or a frozen projection.

### Candidate retrieval, priority and delivery

* **M01–07.** Immutable messages and associations reside in SQLite. memory.search_terms and broad_expression make an FTS5 disjunction, generate_candidates limits matches, select_candidates chooses seeds. Surface anchors offer a separate path through _anchor_candidates and _merge_seeds. Dialogue expansion follows structural neighbours, role and reply information. Semantic retrieval compares query and stored passage embeddings. Combined, additive and BM25-protected variants vary eligibility and seed budgets. The graph can bring in an otherwise unreachable turn. A missing lexical seed cannot be rescued by a link that never comes under consideration. Paths can cross a session when the graph supplies an edge. Bundle serialization and provenance-aware assembly decide what survives. Truncated candidate lists and whole-bundle costs precede any trained notion of necessity.
* **M08–12.** Independent path thresholds, evidence filters and contextual indexes trade breadth against crowding. iteration9_scoring.fusion_scores transforms each observed channel to rank or fitted monotone bucket score, then takes maximum or Σwᵢsᵢ/Σwᵢ over present votes. The denominator changes with available paths. Weak votes can dilute a strong match. Corrected scores, plateau sizes, adaptive prefixes and weak-vote rescue change admission. iteration11_rules computes control prefix, rescue set below cutoff, and appends by original or semantic priority or promotes in revised order. Compression is a prefix policy in this lineage. Tiered fallback and later rescue packing change displacement after admission. A higher rank for one source can evict another. No association loss enforces a correct joint set.
* **M13–24.** Question and subject rules, explicit references, start prediction, fixed cross-encoders, entailment, graph and parser links, ColBERT late interaction, context-aware embeddings, redundancy penalties, provenance and exchange grouping all operate on limited pools. Paired passage scoring can compare query and local text directly. Cross-conversation association depends on the indexed context, followed edges or subsequent selector. Reference rules expose identities at the cost of ambiguous triggers. Compact and readable formats change budget and answering behavior even for identical source IDs. See iteration17_priority, iteration22_cross, iteration33_links, iteration47_selection, iteration49_graph, iteration51_parser, iteration53_wire and iteration64_packing. A packed answer check is separate from a retrieval gain.
* **M25–26.** Hand-engineered features score replacing an incumbent context with a generated alternative. Pointwise or paired learners cannot recover a missing proposal. Label availability and conservative keep policies restrict the set of operations. Candidate alternatives may contain multiple originals. The atomic prediction is still an edit. More inventory can raise the oracle ceiling while increasing incorrect replacements.

### Set and packet models

**M27–33.** The first shared-encoder selector uses frozen CPU MiniLM, original-level and pair features, regularized linear heads and whole-context offers within a 6,000-character meter. Reported 615 stored values per fit. Edges combine explicit replies, updates, reviewed dependencies and authored distinct pairs. The next model splits questions into facets, scores originals for each, projects toward missing evidence, tests pair compatibility, proposes subsets and scores sufficiency. Int8 projection search combines with word and anchor indexes. Reported 7,478 stored values. Facets and witness combinations allow a candidate to alter the value of another. Alternatives and unobservable history remain bounded by construction. A guard can preserve an incumbent despite an attractive proposed set.

The selector/refine variants compare pooled, structured, pairwise and contribution roles (439–539 values). Representation learning compares pooled summaries to windows and an adapted rank projection (12,320 stored, including a 12,288-element adapter). Interaction fits pooled or token alignment against supported edits (2,647–2,777 stored). These heads can condition on a proposed packet and visible chronological attributes. Pooling discards word-to-message identity unless separate features restore it. The evidence-set alternative (11,790–12,336 stored) predicts original roles, five directed relations and next add or stop. At each partial selection, pair predictions to selected members are reduced by componentwise maximum and mean. Claimed role maxima, log set size and price normalized by capacity condition the action. No identity is attached to the maximum. A locally correct action can be followed by an incorrect one. Repair keeps the incumbent and looks for affordable additions. A bad incumbent becomes difficult to correct.

**M34–44 and later probes.** Synthetic and archive training moved through proposed edit, witness, complete-set, stock gate, removal, marginal, transition and collective heads. Recorded dense sizes include 5,163 initial, 5,188 contrast, 5,138 distilled, 1,610 transition or 2,042 with student, 9,315 contextual, 11,214 compact, 890 query role, 11,838 focused, 31,558/31,623 archive mixtures, 31,233 complete-set and 7,809 stock verifier. archived_models.csv gives the surviving historical shape ledger. Discovery, semantic completion, attribution, activity/time checks, vetoes and fitted reconciliation can preserve, supplement or replace. The actual selected context depends on invoke order. Scores from a standalone archived head cannot reconstruct an unlogged exchange. Inspect live_continuation.request_with_continuation, packet_proposals and the takeover source copies.

The replacement learner conditions on retained IDs, incoming unit and cut. Standardized 64 summary or 104 local passage features feed tanh hidden 24 and a scalar, giving 64×24+24+24+1=1,585 or 2,545. Query and evidence interact through engineered representations including passage alignment. Temporal variants alter features and grades. A same-size exchange can teach complementarity without modeling which fact a specific identifier licenses.

### Necessity family

**M45–52.** ContextEncoder uses mxbai-edge-colbert-17m tokenizer and frozen encoder, 512 tokens by default. Prompt contains [Q], time and text. A historical record embeds index, first-seen session, timestamp, role, model, parent position and text. Long prompts also get separate chunks above half window. Each history piece repeats up to half a window of prompt. Token owners indicate prompt, source or boundary. This is different from the later record-local and joint binders.

For a mask m, tanh-project prompt and message averages to 48. Let H be the projected history, u=mH, c=Σm. Concatenate projected prompt, u/max(1,c), (u²−m(H²))/[2 max(1,c(c−1)/2)], complementary mean and log(1+c). Products are elementwise. A 193×32 tanh layer gives a scalar. With width 48 the count is 48×48+48+193×32+32+32+1=8,593. The pooled symmetric pair term represents interaction without retaining the pair index. Reordering already encoded rows and the mask together preserves these features. Re-encoding a new order need not. This scorer evaluates candidate sets. Evidence outside the menu has no chance.

Token variants move from averages to query-conditioned token summaries and dependencies among selected originals. Four heads split 48 into 12 each, subdivided into six-dimensional query and key parts. Directed gates use tanh(QKᵀ/√6) with zero diagonal. Selected masks gate the pooled partner contribution. All-token, native attention, projection, final-block, option-conditioned and wider-window variants change the representation or which layers receive gradients. Best-head span supervision chooses where to look. A high mass on both true spans can coexist with an even stronger incorrect combination. The entire encoder was not jointly retrained in every variant.

### Direct membership and pre-joint binding

**M54 onward.** DirectNecessity starts with an optional rank-eight native residual, learned token projection, request-conditioned within-owner attention, shared message self-attention and own, other and request interaction projections. The prompt is treated as an additional owner. With pooled messages X and mean query q, Z=tanh(XWown+softmax(XWq(XWk)ᵀ/√48)XWvWother+(X⊙q)Wbind). Separate scalar projections read empty from Z₀ and membership from each Zᵢ. Empty gates the positive members. Decisions share representations, so a distant input can affect membership without an explicit edge. The threshold has no veto for contradictory combinations. Marked scope adds explicit current-chat and current-reply signals. Native adaptations range from frozen to changes in attention, FFN, normalization and suffix depth. Low-rank merged and compact CPU exports have different memory and runtime properties. Fixed-record direct controls use the same per-record inputs as binding.

**Independent binding.** BindingTokens.record emits [Q] or [D], timestamp, role, newline and text. Split each record at window−2 and batch independently. This preserves reusable per-message encodings, including all request pieces here, but removes within-transformer cross-message conditioning. The downstream slots, pooling, positional metadata and decision union supply interaction. Earliest pilot used two slots. Later rosters pin nine. The switched loss changes probability geometry while leaving the hard test unchanged.

### Current joint selector in executable order

1. **Candidate route.** A full-scale wave extends a base of 25,013 originals. The legacy route runs with stock Compression and staged fallback. route_additions can add up to 24 current-chat prior originals and two neighbours per side of legacy seeds. direct_routed_selector uses frame.history, expanded packet selection uses direct_visible_originals. Genuine Compression is separately measured on the same store. None of the following can recover a missing fact outside this input except subsequent structural closure when present in the frame.
2. **Tokens.** requirement_binding_joint.py L25–125. A 512-token window holds start, the first min(192, prompt length) tokenizer IDs including [Q] header, end, up to 509−prefix length history tokens, end. Whole records start afresh if they fit a clean window. Longer records split with owner retained. No cross-window transformer state. The prefix conditions each window but only first-window prompt states survive. Bucketed batches use attention masks and stable owner sorting. Historical [D] records include time, role, text and optionally this conversation or first-seen conversation number, plus request reply target. No persistent model name or original ID embedding. Slot inputs are tanh projections of contextual tokens to 48.
3. **Metadata.** request_metadata L202 onward supplies user, assistant and system flags, same conversation, direct reply target, has parent, parent present, absolute ordinal, first-seen session index, displacement from first in chat and signed parent offset. Last four divide by max(n−1,1). An in-frame reply parent also supplies its index separately.
4. **Slots.** For read(U,X)=softmax((UWq)(XWk)ᵀ/√48)XWv, start with nine learned rows. Apply U←tanh(U+read(U,X)) successively with X=retained prompt, U, all retained tokens, U. Slot state logits are UWstatus+b. Thus every token can influence even a remote slot status and token query. This is soft global access. It does not store a matrix of chosen witness identities.
5. **Local evidence.** Normalize each slot's token scores separately inside each owner i. Let Eₖᵢ be the weighted sum of token values. Lₖᵢ=tanh(EₖᵢWown+Eₖᵢ⊙Uₖ+metadataᵢWmeta). Each candidate still has an individual vector in each slot. This corrects the stronger claim that all original identity has already been lost.
6. **Pool and roles.** Per slot α=softmax over originals of Lw_fact. P=ΣαᵢLᵢ. Let Aᵢ=L_parent(i) if present else zero. Jᵢ=tanh(Lᵢ+(Lᵢ⊙P+Aᵢ)Wother). Role logits are [0, Jᵢw_fact+b_f, Jᵢw_support+b_s+(Lᵢ⊙P)w_relation]. The parent enters before the other projection. It is a historical reply, distinct from a query reply marker. The explicit relation term is on SUPPORT only.
7. **Decision.** Let aₖ=max(available,partial)−max(inactive,unavailable), bₖᵢ=max(fact,support)−exclude. mᵢ=maxₖ min(aₖ,bₖᵢ). Away from ties select mᵢ>0. Exact ties use actual state and role argmax in index order, with exclusion first. One active vote suffices. The live active_slots counter counts noninactive states including unavailable and is unsafe as a vote count. Per-message positive bit masks avoid that ambiguity.
8. **Delivery.** Form the ordered union of original IDs. Apply frame.closure, count the actual rendered payload and raise BindingCapacityFailure if over allowance. The saved diagnostic delivery records a refusal separately from an empty choice. Legacy staged assembly and budget conditions can differ from isolated raw decisions. No trained cost term backpropagates through these operations. CPU inference uses exported ONNX encoder plus NumPy head and rendering sidecar. The current trainable slice contains 13 head tensors (25,110 scalars) and 25 tensors in the last four native layers and final norm (2,230,528), total 2,255,638. The frozen foundation is additional. A model family name or a quantized file byte length is not an exact full parameter count.

### Reach and limits

With route and meaningful chronology fixed, S across a boundary can change F through global slot content, status, query-conditioned owner pooling, the provisional all-history fact mixture, a present explicit parent, and the union across slots. If S is in window one it can also change the surviving prompt representation. Repacking can change positions, conditioning neighbours and metadata. Later closure or cost changes affect delivery after selection. No explicit inference step scores all ordered S,F pairs then selects the best relationship. No direct transformer attention crosses the boundary. No explicit dependency is necessary to emit F.

For fixed slot and equal provisional logits, replacing two remote local vectors u±d by u±e perpendicular to the provisional scoring direction preserves their contribution and normalization but can reverse which partner matches a particular source. With all other paths held fixed, any readout seeing only this mixture cannot distinguish the two decompositions. This is a collision of one statistic. Other slots, parent indices, token attention and local vectors might distinguish the inputs. Multiple simultaneous associations are representable as distinct per-slot patterns, with no guarantee the network separates them. Only the request suffix and omitted stored assistant identity examples in 09 establish end-to-end indistinguishability for the specified routes. Visible-input sufficiency remains open.

---

<a id="optimization"></a>

## 05 · Optimization and the terms that actually ran

This chapter uses the implementation index in 12 and exact definitions in 13 as parts of the specification. Source references are repository paths or unique basenames. A head is a small learned scoring layer. A view is one presentation, a pair can contribute two views, a step is one optimizer update. Archived step numbers can already include ancestors. NA in accompanying records means unrecovered or inapplicable. Never add cumulative checkpoint clocks.

### Early fits

* **Replacement, iterations 42–44.** The labels concern benefit, safety or harm relative to the incumbent offer. The tree family partitions by features and uses label mass at leaves. iteration44_models.py contains the normalized linear, depth/leaf-constrained, sensitive and paired branches. The paired update is a logistic difference on eligible within-group comparisons, with group weight apportioned across pairs, cost sensitivity and regularization per setting. The inventory, keep decision and feature ablations are part of the reported 1,408 configurations. There is no per-message inclusion gradient.
* **Linear selector family.** context_selection/train.learn standardizes columns using a .025 scale floor and clips inputs to ±30. For each output, valid y≥0, row weight w, positive and negative weighted sums P,N. Effective weight v=w·valid times √((P+N)/max(1,2P)) on positives only. Minimize Σv BCE/ max(1,Σv) independently per output plus penalty/2 times squared coefficients. Optional first-output contrast adds .35 mean softplus(−Δx·θ) on feature differences divided by scale. Coefficients and biases start at zero, update at .18/(1+epoch/24), default penalty .006 and 32 epochs, overridden by callers. The facet model separately fits the pair classifier, unary targets, residual regression and set ranking. The selector family uses 170 epochs for the compared offer fit. Roles, coverage, typed edge construction, insufficient alternatives and no-change options depend on the caller.
* **Representation fit.** context_representation/rank.fit_grad uses mean softplus of negative ordering, returning zero adapter derivative in frozen mode. Adam rates .004 and .0015 for scorer and adapter in train.train. Inspect diagnostics/auxiliary for hard mining. Updating a projection can only recover distinctions retained by the source states.
* **Network family.** context_interaction/model.Network.fit masks y<0, clips y to [0,1], broadcasts example weights across valid outputs. Optional preservation normalizes positive and negative masses separately for the second output using a floor of 1. Divide each output's summed BCE by max(1,valid weight mass). For matches (l,r), add .6 mean softplus(zᵣ₀−zₗ₀). The first and final matrices have .003 gradient decay, biases have none. Full matrix descent rate .22/(1+epoch/45). Exact y construction and pairs matter more than the shared method name. Evidence-set seeds 219,221,223 run 225,155,230 epochs respectively for three node outputs, five edges, then the action. Their separate fits prevent the eventual stop or packing error from directly training the first two heads.
* **Continuous fits.** train, distill, transition, contextual, compact, token_grounding and train_unified in context_development vary the proposed sample, teacher axes, retained membership, harm, ambiguity and paired rows. Common short calls use 20 epochs. The role fit uses 120. Unified heads default to 180, stock gate 240. completeness uses 240, retention 180, collective 260 plus an extra 120, continuation_evidence 150. Those are call settings, not evidence all reruns completed. See archived_training.csv for separately attested comparisons. Stock protection, semantic veto, marginal usefulness and proposed exchanges are later decisions. They can reverse a scorer improvement.
* **Packet learner.** The local and summary fits use seed 12070 and 140 epochs, weighted positive witness coverage and up to 12×12 within-group contrasts. These are comparisons between packet options. The verified continuation code replays reviewed positives, creates exact and completeness preferences, refits the network, and tests candidate interpolation against lower supervised point loss and zero held completeness regressions. Verification of an offer differs from verification of every member. Teacher qualification counts and executed mixing coefficients are incomplete.

### Whole-set necessity

Write sᵢ for a proposed set's score and grade 2 exact, 1 complete with excess, 0 incomplete. Let L(A)=log Σᵢ∈A exp sᵢ. The basic gradient corresponds to 2L(all)−L(exact)−L(grade≥1). For ordered_gradient choose the top of each present grade. Charge softplus(extra−exact) if extra exists and twice softplus(missing−best lower-priority acceptable representative) if missing exists, using the best grade 1 when present and otherwise grade 2. The winner objective compares best exact to best nonexact by hinge [1+bad−good]₊ and best complete-or-exact to best missing with twice that hinge. Absent negative groups contribute zero. An exact option is required. Matched-count adds the mean over eligible exact sizes of L(exact∪missing)−L(exact), restricted to that size, ignoring grade 1 and sizes without both groups.

The direct scoring module here is still a packet scorer. Pool, shared token, candidate-conditioned encoding, dependency features, adaptation of projection, final native block, query/key or wider context change inputs and gradient recipients. witness_span_loss adds mean negative log of the maximum head mass on each supplied span. joint_witness_loss unions spans by owner and adds the minimum across heads of mean negative log mass across owners when at least two exist. No spans yields zero. Head choice is discrete. A verified substitute is never a negative argument to those span terms. Exact gradient implementations are in necessity_student, necessity_tokens, necessity_dependencies, necessity_projection, necessity_final_block, necessity_attention and corresponding run-necessity scripts. Per-fit results, update counts where recorded and checksums are keyed by file and node in numeric_records.csv.

### Direct counterfactual family

Use sp(t)=log(1+exp t), p=σ(z), BCE(z,y)=sp((1−2y)z). For option o, index 0 is empty. Charge .75 BCE₀. For each original assign mass proportional to required membership in the positive group and (1−membership)(1+misleading) in the negative group. Normalize each group by max(1,sum of its masses), scale to 1.5 positive and 1 negative. Focused groups put half the group budget onto the worst signed error among members and halve the original allocation. For each option sum weighted BCE. Combine options by A(L)=log K−log Σ exp(−Lₒ). Gradients mix by softmax of negative costs.

* Boundary setting adds .2 log(1+Σp_optional/max(1,#required)) and, when both sides exist, .15 sp(1+max z_optional−min z_required). No optional group means zero.
* Completeness selects the minimum required-only cost C=Σ sp(−zᵢ) across options. Outside A add .5 C(1−exp(−C))/√k with k required in the winning reference. Skip when no required membership. This pays for preservation irrespective of surplus.
* Exact mode replaces weighted BCE by −log probability of the union of distinct acceptable Bernoulli assignments divided by √number of logits. For empty, sum the gate-closed probability and gate-open times every membership off. Add the preceding completeness penalty. The logits model conditional independence and auxiliary empty status. This probability does not model packing.
* For aligned comparisons Δ=z_after−z_before and direction d=±1 or 0, mean sp(1−dΔ) on changes and .125Δ² on stable entries within the **same** mean. No alignment gives zero. changed_membership additionally averages [sp(.35+d z_before)+sp(.35−d z_after)]/2 over changed entries. If expected count change exists, add ((Σp_after−Σp_before−expected)/max(1,n_before,n_after))² over original scores. The default expected change is number gained minus number lost. Multiply pair term by .4. Conventional control receives both endpoint losses. Directed comparisons depend on audited alignment. See counterfactual_training.paired_gradients, aligned_comparisons and train_epoch for alternative source loss hooks.
* Accumulate whole examples until at least eight or end. Divide by count and clip global mean gradient norm to 5. NumPy Adam uses .9/.999 bias corrections, epsilon 1e−8, .001 for native_ and .002 otherwise. The deep implementation instead uses Torch Adam .0002 head and .00002 native with norm 5. Batch/terminal, line-search, phrasing, source order, attention and depth probes are separate treatments. Missing projected precision wrappers prevent reconstructing their entire objective from gradients alone.

### Requirement binding

The following specifies requirement_binding_training.annotated_loss and counterfactual_loss, then joint_training.exactness_loss. See source_versions for earlier copies. Exclusion denotes certified in-history negatives X. U is the union of alternatives only for complete annotation. For option O use N=X∪(U−O). Unknowns have no direct selection label.

1. Direct control uses p=σ(−empty)σ(admission), later σ(min(−empty,admission)). A binding head first used 1−Πₖ[1−(P_available+P_partial)·(1−P_exclude)]. Matched training uses σ(m) with the exact union margin in 04. For each option charge B=mean positive −log(max(p,1e−6)) plus mean negative −log(1−min(p,1−1e−6)). Omit each empty group. The direct control adds sp(−empty) for no history else sp(empty) outside A(B). Weak binding uses A(B) alone.
2. For typed requirement h at slot k, cost Cₕₖ is negative log status plus separate mean negative log role for nonempty fact, support and option-negative groups. Let bₖ be negative log inactive status. Compute an injective minimum assignment π on detached C−b. No derivative through index selection. Charge Σb+Σ(Cₕπ−bπ). An empty typed tuple trains every slot inactive. An empty list of binding alternatives takes the weak branch. A verified partial role is different from an absent slot.
3. At each matched requirement with d links, for each (S,F) add sp(−Rₖ(S,F))/max(1,d) and, if X exists, mean over j∈X of sp(Rₖ(j,F)−Rₖ(S,F)). Only the positive term divides by d. The negative comparison uses X, omitting other-option-only negatives. Divide the **entire** assignment plus link sum by slot count. Add B for that option. Combine variants with A. Use the cheapest detached variant mapping for the pair branch. This can differ from where most mixture gradients go.
4. Aligned intersection plus explicit alignments generate membership changes using logit of p clamped to [1e−5,1−1e−5]. Gained only contributes sp(.5−Δ), lost only sp(.5+Δ). For shared matched names with changed statuses use sp(.5−Δ) on change in new-minus-old status logit gap. Analogously for aligned changed roles with known endpoints. Unknown roles are skipped, verified same-ID gains and losses allow exclusion on the opposite endpoint. Mean all eligible contributions together, or zero. This replaces the old stable and count terms. Add .4 times this mean per paired group.
5. Surplus variants act only for complete typed rows with roles and nonempty fully delivered option. Detached votes identify slots contributing to that option and extras they admit. Zero if a qualifying option has none. Penalize mean sp(strongest responsible role margin) or sp(strongest−weakest required vote in its responsible slot). Use the best eligible alternative, zero if none. Coefficient 1 in scoped_loss. There is no status gradient from that adjustment.
6. Joint exactness computes m and for each option adds sp(1−min m_positive) when present and enabled plus sp(1+max m_negative) when present. Combine with A separately from B. Scale by .5 in e4 onward. e5 restricts the positive term to fully labeled histories. e5b onward removes it. The feasibility boundary arm instead uses sp(1+max(−min m_positive,max m_negative)) for a single nonempty selection with valid exclusions, otherwise negative-only. The no-pair control zeroes .4. The earlier short swap penalty probe changed the negative penalty weight. None directly compares R(S,G).
7. An endpoint contributes its own base and regularizer. Add the paired term once before division by actual batch size. The joint scheduler hashes pair order, greedily assigns nonoverlapping mates, hashes remaining case IDs and preserves adjacent blocks. At least eight per step except tail. On resume skip already seen groups. The current 216-row panel instead shuffles whole families deterministically by seed and traversal, backfills size conflicts to make exactly 27 batches of eight. Updates use normal history only. Diagnostics record forward values and component gradients without adding the diagnostic decomposition to the loss.

### How the current controls differ

All start at the e8 32,812-view state with matched order within seed. Full reveals within-chat negatives. Masked hides only the new exclusions. Typed adds matched roles, statuses, links and conditional pair changes. Fresh zeroes moments and counters, zero clears only moments, half and double multiply both rates, unclipped changes the bound to infinity. Standard norm limit 5 and Adam .0002/.00002. Two training orders 26019 and 47017. All weights and optimizer states were already saved before this analysis. The roles-only, collective log-sum-exp and balanced presentation alternatives are not completed treatments. The planned third seed was not observed.

Measured across 56 full passes, clipping occurred on 1,476/1,512 steps. Typed clipped 1,480/1,512. Positive dot products of preclip loss gradient with actual step occurred 7, 9 and 50 times in full, typed and unclipped respectively. These are local first-order indicators, not measured increases after recomputing the loss. Layer adaptation and Adam state matter. Loss is averaged after summing per-family gradients. The effective per-link coefficient can be much smaller than the nominal term suggests. The controlled trajectories consumed 12,204 recorded optimizer steps over 97,632 view presentations, 26,458.17 seconds of summed per-pass training and 18,930.08 seconds of evaluation. The cumulative ledger includes earlier work and preparation. No audit optimizer steps were taken.

### Which gradients reached the optimizer

I recovered 224 archived diagnostic batches from the first 28 matched passes. In each of 16 streams these are two positions on each of passes 1, 5, 9, 13, 17, 21 and 25. The 1,182 rows of component_gradients.csv retain every recorded component including the pairwise alignments. Missing component rows are absent from the recorded decomposition. They cannot be treated as an observed zero derivative.

For component vector gᵢ and total preclip gradient g, the recorded projection is gᵢ·g / (g·g), with denominator floored at 10⁻³⁰. This signed quantity can be negative and can exceed one. The saved total is the **sum of component norms**, distinct from ‖g‖. Cancellation is one minus their resultant norm divided by that sum. The maximum recorded norm of the reconstruction residual was 0.0000875 rounded. Finite precision produced occasional self-cosines slightly above one. These are diagnostics of the saved gradients, without a new forward or backward pass.

| Stream and component | Nonzero batches / 28 | Median norm when nonzero | Median signed projection | Negative inner product with fact gradient | Positive inner product with actual move |
|---|---:|---:|---:|---:|---:|
| Full, facts | 28 | 13.792 | .3497 | 0 | 8 |
| Full, exclusion | 28 | 1.737 | .0409 | 24 | 5 |
| Full, strongest | 28 | 14.150 | .3928 | 25 | 3 |
| Typed, facts | 28 | 11.300 | .1849 | 0 | 5 |
| Typed, strongest | 28 | 13.997 | .4862 | 23 | 7 |
| Typed, links | 27 | .269 | .0036 | 7 | 5 |
| Typed, role and status residual | 27 | 3.064 | .0308 | 7 | 6 |

The link component had measurable gradients on 27 sampled typed batches. Its typical projection was small. In five of those batches the actual Adam displacement had positive dot product with the link gradient, the locally uphill direction for that component. The role and status entry is the remainder after explicit components are subtracted from the base loss. The strongest term opposed the fact gradient in 25 of 28 full and 23 of 28 typed samples. These batches are deterministic, correlated samples. A positive dot product does not establish a finite loss increase or identify which edge moved. The projections do not measure fractions of final behavior caused by a term. Shared parameters, historical moment estimates and clipping confound that interpretation.

---

<a id="labels"></a>

## 06 · From evidence to a gradient

### Provenance and attrition

The archive has several distinct label regimes. A lexical hit, an accepted answer, a sufficient witness group, a reviewed exact packet, a typed supporting message and a verified exclusion mean different things. Early answer checks and evidence ledgers measured use of delivered context. They did not automatically confer negatives on every unmentioned original.

* Iteration 41 built a replacement dataset with reviewed and unknown decisions. The wider inventory still had 3,571/6,447 unreviewed nonbaseline choices in the documented audit. Targeted supervision was richer than query-only matching but sparse exactly where policy changes occurred. The prototype joined 315 training and 185 calibration questions from 71 and 17 source components. Do not reuse calibration wins as test evidence.
* Taskmaster and Topical-Chat supplied facet and source supervision. Deriving 941 complete, 1,515 missing-fact, 208 missing-grounding, 1,515 foreign-substitution and 924 continuation examples from 355 conversations increased comparisons per source. The direct evidence-set fit had 668 questions from 262 families and 170 development from 65, 3,608 membership examples, 7,071 direct-vs-competing comparisons and 33,916 action rows including 908 states from previous constructor choices. Its report supports 201 positive support and 76 positive supersession links. The 60 small authored controls already fit in Compression. High delivered completeness on them was a weak test.
* Sequential SEL models joined natural and synthetic evidence, archived witness and repair labels, task-specific slot and preference records, retained offered choices, routing traces and separate on-policy repairs. Repeated exposure turned some initially independent failures into development cases. The 44,151 packet rows contain 38,115 positives and 6,036 negatives in 190 groups. The 155 held groups supplied 38,235 rows, 33,867 positive and 4,368 negative. These are packet coverage labels, not 82,386 independent information needs. A distinct historical 5,163-weight edit receipt reports 63,607 rows, 33,531 comparisons and 160 updates.
* **Teacher evidence.** Historical Qwen answering evaluations, tokenizer-only cost measurements, teacher qualification and generated packet supervision must be kept separate. The qualification/reassessment directory and raw per-case authorization-era receipts survive by transfer listing only. The wrapper and exact acceptance counts cannot be reconstructed reliably. collect-qwen-packet-supervision.py checks supplied identifiers and status against independently verified closed choices. A self-contained row requires a correctly indicated empty selection. With no verified complete reference, unverifiable is distinct from wrong. Exact alternatives, sufficient supersets, known distractors and wrong evidence status take different branches. resume-qwen-packet-fit.py requires supported contrasts. It can replay old records and interpolate subject to held preservation. No teacher was called. Source-built takeover supervision summaries record 22 sufficient, 8 insufficient and 12 no-history, then 34, 8 and 12 paired. These figures do not count Qwen correctness. A claim that every generated label trained the model is unsupported.
* In direct training the early larger 2,000-row schedule represented only 1,581 material tasks. The correction added 419 distinct tasks while retaining the parent. SGD, spoken requests, meeting data, Topical-Chat, source support changes, natural reasons and other supplements have different annotation guarantees. Some slot states omitted admissible witnesses, some template questions were broader than a single annotated fact. An initial purge removed 627 affected questions and derivatives. A subsequent quarantine left 4,993 prior tasks and 22 reviewed additions. The later repaired 8,000 used renewed verification. Treat performance before and after quarantine as separate studies.
* Request-first added verified verbatim questions. Expanded training rehearsed 8,000 plus 639. Later 9,137 distinct requests plus 2,218 interventions gave 11,355 views. Deep fitting added 117 to make 11,472 (reported 2,281 families). Chronological, current-conversation, reply and same-wording controls matter because equivalent strings can require different original IDs. The natural and workflow tests are distinct from slot-template boards.

### Binding row interpreter

Read builders in requirement_supervision, requirement_verified_slots, requirement_certified_exclusions, requirement_cross_conversation, requirement_scale_supervision, requirement_value_swap, requirement_scope_exclusion_training and joint_training.roster in exhibit 13. The decoder receives rendered question and ordered history, with metadata. Annotation objects never become token inputs.

1. Materialize verified source rows. Recover the legacy pass and source hash. Restore typed fields, add reviewed supplements and natural contrasts. Cap inherited categories by stable family hash, taking the whole family that crosses a cap. The latest caps are 1,500 template phrase, 3,500 SGD slot and 900 authored self-contained. Appended files are digest checked. Each additional emphasis copy gets a new case ID. Pair edges still name the underlying endpoints. Repetition alone does not replicate a paired gradient.
2. Convert accepted selections to sets. Empty-history needs create a single empty tuple. Otherwise try explicit bindings, source proofs restricted to exactly covered alternatives, published request bindings or a verified single requirement according to branch. Incomplete proof rows can use a unique same-question sufficient mate. Failure to cover alternatives can drop the typed interpretation. A support list alone is insufficient. Unavailable slot status is distinct from insufficient visible evidence.
3. Mask unverified originals. Start with in-history verified distractors and verified unnecessary originals, or every original for no history. Reject contradictions. Add audited transition exclusions, verified within/outside scope and eligible certified exclusions. Other valid alternatives' differing members are conditional negatives only for complete selections. Unknowns can still affect softmax denominators, shared states and gradients through labeled decisions.
4. Score the two group endpoints separately. The detached best assignment chooses correspondences. Only changed, aligned and eligible entries enter the pair mean. Backpropagate the group sum, normalize by actual batch size, clip, update head and adapted suffix with Adam. Export encoder and head plus rendering metadata. The deployed runtime sees neither the option sets nor matched slots.

### Recount of joint inputs

rosters.py reconstructed annotations in memory through the repository's data readers and compared accounting, without creating a selector. annotation_counts.csv distinguishes PLAN from saved prefixes. annotation_sources.csv splits further by provenance. Positive means union of options. Counted edge occurrences include all variants. Unique source IDs are not independent conversations when namespaces collide.

| Saved branch | Views | Base case IDs | Family keys | Conversation IDs | Nonempty typed rows | Rows with edges | Edge occurrences | With rivals, rows | Edge × excluded |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| e8 32,812 | 32,812 | 27,605 | 18,047 | 22,488 | 11,494 | 893 | 1,127 | 829 | 26,666 |
| f1 14,356 | 14,356 | 12,965 | 8,419 | 13,235 | 4,553 | 473 | 614 | 439 | 14,389 |

The two prefixes respectively contain 36,485 and 18,731 positive occurrences, 6,006,650 and 2,236,304 explicit exclusions, 1,413,370 and 594,642 unknowns, 30 and 11 multi-option views, 4,672 and 1,802 insufficient, 5,399 and 2,056 no-history, 7,705 and 4,720 needing multiple originals, 4,521 and 1,664 needing multiple conversations in every option. Large negative counts are normalized inside losses. They are not comparable to independent training events. The 614 f1 edge occurrences represent 613 base-case link triples and 462 distinct message-ID pairs. Across the reconstructed full e2, e3, e4, e5c, e6, e7, e8 and f1 plans there were 1,167 edges in each. Scale-up changed the distribution without increasing this count. Older configuration pins and missing e5 data limit historical attribution.

### Identifying values and the latest panel

* value-swap-fit contains 653 pairs, 1,306 unique endpoints, across 336 dialogues and 168 reported families. Pair counts by service are 333 flights, 200 restaurants, 119 movies, one event. Receipt totals are zero verified unnecessary and 2,712 verified distractors. The complete f1 roster has 39,205 views with 3,918 swap presentations. All 3,918 reconstruct with zero requirements and zero dependencies, including the original 1,306. The actual prefix saw 1,578 swaps, 716 endpoint views in linked groups, 3,264 explicit rival exclusions and zero own exclusions. The paired loss could still change inclusion. A zero typed count does not mean no gradient.
* I independently joined each of the 653 left and right pairs back to all 1,306 source rows exactly once. Each has two distinct required fact IDs and at least one supporting original. Of 1,361 listed support memberships, 546 overlap fact membership. Subtracting the facts leaves no separate support on 530 endpoints, one on 739, two on 35 and three on two. All endpoints lack explicit requirement_bindings, source_proof, source_check and literal_witnesses. In requirement_supervision.py lines 104–162 the published-field reader requires a source_check dictionary and the reviewed fallback requires one fact and a recognized basis. The value-swap cases fail both routes. The full roster reconstruction confirms the resulting zero typed count. The source file contains evidence of necessary membership, but a blanket assumption of distinct support and fact roles would already be wrong for 530 endpoints. original_swaps.csv provides one anonymous row per endpoint. These are the old source roles, separate from later human-readable field assignments in the controlled panel.
* Controlled review used separate source checks, exclusions, alternative verification and an amendment for ambiguous bare-value and supplied-role cases. This was internal review with shared provenance. Independent human consensus has not been established. The final panel supersedes drafts. It has 216 fit endpoints in 156 families from 255 chats and an unused 86-endpoint comparison set in 63 families from 102 chats. None of the latter was scored here. Historical exposure records show prior message overlap in all 86 and exact question overlap in 63 for e8. A clean fit split does not erase inherited exposure.
* Fit includes 200 sufficient, 11 insufficient and five self-contained. Three have two options. The 6,411 message occurrences hold 440 option-union members (434 mandatory), 5,971 full exclusions vs 2,749 masked. First-option totals differ from mandatory counts. The typed annotation gate is nonempty support. 100 endpoints receive matched assignments per pass, 59 swap and 41 other. Of the 120 swap endpoints 61 receive no bindings, 58 provide two identifying links each and one supplies a different support edge. Of 96 others, 28 have one link, three have two and ten have roles without links. Explicit assignments match that gate on all 452 recorded passes. Each typed run therefore made 4,228 edge presentations over 28 passes. The other 14 streams have zero such assignments.
* Even among linked endpoints, other positive field witnesses are not automatically competitors. The reconstruction joins the paired endpoint by identical field name, checks that the competing witness is excluded and reports the identifier-as-fact overlap. These are structurally matched published fields, not a new semantic judgment. See relation_candidates.csv and link_decisions.csv.

---

<a id="association"></a>

## 07 · Association is several separable tasks

A means select both originals, B label their link, C discriminate a plausible competing combination, D make the decision depend on the relationship, E preserve it across irrelevant rearrangement, F demonstrate transfer to unfamiliar sources. C on a packet and C on a particular edge are different tests. D can be attempted with changed eligibility without proving that the network used the relationship.

| Mechanism | A | B | C | D | E | F |
|---|---|---|---|---|---|---|
| BM25, similarity, admission and fusion | co-retrieval | no | topical only | no | no | retrieval panels only |
| Anchor, graph, adjacency, fallback | grouped | rules | trigger checks | structural addition | fragile order | oracle and parser gap |
| Oracle links and corrections | yes | supplied | diagnostic | forced traversal | no | no learned proof |
| Replacement menus and edit verification | packet | usually latent | offered edits | edit score | incidental | regressions |
| Prototype | yes | reviewed edges | authored fixed-end negatives | ranking path | no | calibration only |
| Phase 2 | witnesses | pair labels | foreign substitution | residual and set search | donors | partial facet tests |
| Token, pooled and adapted selectors | witnesses | features | paired sets | ranking | partial controls | transfer loss |
| Evidence-set actions | yes | five heads | judged complements | conditioned next action | partial states | fresh 5/19 complete |
| SEL, retention and repair | preservation | explicit plus heuristic | exchanges | veto or repair | variable routes | prospective failures |
| Temporal and teacher packets | verified set | implicit in packet | graded alternatives | packet winner | chronology controls | no robust result |
| Averaged, token, winner and matched size | yes | implicit | missing vs complete sets | winner only | size control | weak |
| Dependency and witness fits | yes | shared spans, gates | edge test after fit | gated features | wider window | 4/18 edge result |
| Counterfactual membership | yes | implicit | switched endpoints | signed change, sometimes absolute | stable term on aligned unchanged items | partial, domain dependent |
| Request-first, recency, scope and reply | yes | provenance, markers | paired reply and scope changes | signed change | limited distractors | local gains |
| Deeper encoder | yes | inherited | inherited | direct prediction | no general constraint | losses |
| Independent binding | yes | typed subset | fixed fact | parent, pooled score, vote | position features | weak |
| e1–e4 | yes | inherited | same one-way link | global and local | no joint control | exposed boards |
| e5–e8 | yes | subset plus rendering | chat rivals, routes | role and margin | variation only | mixed |
| f1 on swaps | yes | none | rival exclusions and swaps | request-conditioned direction | reverse test only | weak |
| Feasibility fits | yes | per roster | signed extrema | no explicit necessity gate | tested separately | exposed |
| Controlled full and optimizer arms | yes | weak on panel | exclusion and paired endpoint | relative signed | tested only | deferred |
| Controlled typed | yes | 151 links/pass | source substitutions, role changes | gradient to pooled support | tested only | deferred |

### What is known about each kind of relationship

* **Event and fact.** Taskmaster substitutions, evidence-set complements, competing services, slot matching and value swaps all provide some supervision. The new recount in 10 distinguishes a foreign donor from the same requested field on the other episode.
* **Reply and question.** Explicit reply closure, attributed exchanges, reviewed paired replies, current reply markers, query metadata and parent vectors are distinct mechanisms. Guaranteed closure for a stored parent cannot teach implicit antecedents. The focused deep run attained 139/150 fit exact and 4/16 held, 10/16 complete. Source verification and label scope matter.
* **Person and speaker.** Subject matching, attribution, identity and spelling probes, semantic reconciliation, speaker fields and name tokens provide clues. Recurring names or similar spellings are weak identity keys. A role flag does not recover omitted stored assistant identity. Old ContextEncoder did render model names.
* **Conversation.** First-seen sessions, marked links and same-chat indicators gave strong controlled results. A system can solve current-chat discrimination and still incorrectly suppress an explicitly requested earlier conversation. Cross-chat joint rows are harder than single-scope rows. On fixed xdev margins e8@32812 was exact on 34/65 current-scoped but 3/32 joint. This is not a capability score independent of the test mix.
* **Change of value.** Historical state links, supersession labels, temporal packets, recency controls and last-user-value checks supply ordering information. A newer unrelated statement must not replace the valid state. Reversing chronological events would change the truth. Only irrelevant chat order is reversed in the main present comparison.
* **Supporting evidence.** A role label, a dependency, a shared head and a packet containing both are distinguishable. The witness study's fitting audit counted 65 cross-message links, 48 requests with substitutes out of 52 anchored. Shared head coverage on held fitting-source cases was only 2/14 for the witness fit. The 18-edge substitution result tests a different quantity.
* **Distant evidence.** Wider input, joining tokens, global slots, history pooling, directed parent vectors and exposed cross-conversation cases all provide paths or examples. No recovered training receipt imposed the full cross-product of placement invariance and changed-identity decisions. The split-window test is a measurement of already trained models.

### New check of admissions on the same verified links

paths.py joins paired field names and reindexes saved masks in each order. Count an exchange as correct when the current request admits F and rejects G, and the paired request rejects F and admits G. It does not require the rest of the context to be exact. Each of 58 linked endpoints contributes two observations. The same rival can be referenced more than once. Of 116 occurrences, 100 have four distinct source/fact identities. The smaller subset avoids T=G. These are descriptive fitting outcomes, not independent samples.

| Pass 28 | Order | S admitted /116 | F admitted | G admitted | S without F | Correct exchange | Exchange on distinct four /100 |
|---|---|---:|---:|---:|---:|---:|---:|
| Full 26019 | normal |116|92|13|24|66|55|
| Full 26019 | reverse |110|51|19|61|17|10|
| Full 47017 | normal |108|97|6|13|87|72|
| Full 47017 | reverse |102|49|22|57|14|7|
| Typed 26019 | normal |110|98|12|15|72|59|
| Typed 26019 | reverse |106|60|37|51|14|8|
| Typed 47017 | normal |116|116|0|0|115|99|
| Typed 47017 | reverse |110|77|10|33|52|42|

The typed arm made the identifier's winning role SUPPORT in 104/116 ordinary occurrences in each seed. Full had zero. On reverse it remained SUPPORT 102 and 90 times. The role head learned a distinction. End-to-end association still failed. In typed 26019 reverse, 31 of 51 S-without-F errors omitted both F and G. In typed 47017 reverse this happened in 26 of 33. Simply avoiding wrong G is insufficient. Neither result identifies the causal effect of the link term alone. See link_totals.csv and link_decisions.csv.

### Did the model already rank the right fact higher?

The answer was often yes for the final membership score. For every row where S survived but F and G did not, admission.py compares the two saved decision margins. A positive difference means F is closer to admission. It says nothing by itself about which relationship score is larger. The margins take the maximum over slots of the lesser of the active-status and non-absent role margins. The winning slot can differ across the two originals.

| Pass 28 reversed | Both omitted | Families affected /37 | F higher | Tie | G higher | Median F margin | Median F minus G |
|---|---:|---:|---:|---:|---:|---:|---:|
| Full 26019 | 51 | 26 | 34 | 0 | 17 | −2.407 | +.408 |
| Full 47017 | 43 | 25 | 32 | 0 | 11 | −2.171 | +.545 |
| Typed 26019 | 31 | 19 | 18 | 0 | 13 | −1.639 | +.281 |
| Typed 47017 | 26 | 17 | 18 | 0 | 8 | −1.428 | +2.122 |

Even removing the 16 occurrences where the competing fact also served as its identifier, F was ahead in 18/27 and 17/24 typed double omissions. The issue survives exclusion of those ambiguous roles. The samples are selected on failure and share families. These figures cannot estimate the impact of a training intervention. They show why separating the decision threshold from relative ordering is empirically consequential. omission_margins.csv includes other arms and orders.

---

<a id="precision"></a>

## 08 · Evidence preservation, exactness and excess

Exact means equality with at least one sufficient accepted set. Complete means retaining at least one accepted set, allowing additions. A self-contained empty reference is vacuously covered on some boards. For this reason use the history-only rows. Surplus is measured against the recorded option. A surplus original is not necessarily harmful or even certified unnecessary. Misleading, stale, unknown and explicit distractor labels have distinct scopes.

### Matched results

| Delivery comparison | Exact | Complete | History exact / n | History complete | Surplus originals | Verified unnecessary | Completeness gains / losses |
|---|---:|---:|---:|---:|---:|---:|---:|
| Primary chars Compression | 0/364 | 94 | 0/325 | 55 | 7,301 | 3,043 | baseline |
| Primary chars e8 32,812 | 150/364 | 235 | 129/325 | 196 | 918 | 58 | 149 / 8 |
| Primary tokens Compression | 0/364 | 114 | 0/325 | 75 | 22,406 | 9,218 | baseline |
| Primary tokens e8 | 150/364 | 272 | 129/325 | 233 | 3,052 | 73 | 168 / 10 |
| Cross-chat chars Compression | 0/227 | 68 | 0/227 | 68 | 4,407 | 0 | baseline |
| Cross-chat chars e8 | 39/227 | 95 | 39/227 | 95 | 829 | 57 | 47 / 20 |
| Cross-chat tokens Compression | 0/227 | 94 | 0/227 | 94 | 13,447 | 0 | baseline |
| Cross-chat tokens e8 | 34/227 | 96 | 34/227 | 96 | 1,161 | 55 | 38 / 36 |

These are preserved delivery totals, feasibility/records/delivery.json, with the same counts in 11. **Yes**, simultaneous aggregate gains on all three primary criteria have been demonstrated on the open primary development mixture. **No** candidate here establishes loss-free preservation, generality across populations or a uniform reduction in certified unnecessary material. Cross-chat Compression has many unclassified extras. The apparent zero certified comparisons should not be read as zero real excess. The token cross-chat gain of two hides 74 changed completions.

Of 364 primary requests 359 were route-eligible, 227 cross-chat had 194 eligible. Primary character e8 raw was 150 exact and 268 complete. Capacity and final assembly reduced completeness to 235. Recorded failures were 45, with 90 refusal-loss originals. The corresponding delivered omissions were 165 other and 39 support. On matched tokens omissions were 96 other and 20 support. Route failure cannot account for most errors. In the character primary live receipt binder median latency was about 10.05 s vs 1.24 s Compression, with a recorded peak of 531,509,248 bytes for the route comparison. These are historical environment measurements. No new benchmark was run.

Within the common frozen v2 **raw** 364 records, f1 at 2,053 has highest exact count 154 with 214 complete and 526 surplus. e8 at 28,711 has highest completeness 284 with 134 exact and 5,337 surplus. e8 at 32,812 gives 150/268/3,355. e8 final gives 152/222/1,355. Late e8 averaging gives 146/269/3,583. f1 ends at 136/253/2,786. None of those replay leaders is automatically the strongest delivered model. The open boards were used for repeated selection.

### When a local improvement reverses

* A weak early gate caught only one in five full-pool recoveries. Directed verification of links was more promising than automatic discovery. Candidate supply mattered but a proposal ceiling was repeatedly mistaken for a policy opportunity.
* On the 162 board at 1,206 cumulative steps both 2,000-task students completed 147, with 62 ordinary and 57 paired exact. At 2,413 steps paired reached 82 exact versus 66 ordinary. The retained later 69 exact/162 complete student was selected under preservation constraints. Harder historical 38 had zero exact and 33 complete. These are different criteria and populations.
* The repaired 8,000 comparison's changed-admission objective fixed 13/106 verified flips vs seven for conventional paired supervision. Earlier 162 moved 64/160 to 71/153 exact/complete. On the 27 natural historical board it moved 1/10 to 0/11. Additional endpoint pressure did not resolve the tradeoff.
* e3 to e4 continuation-dev2 exact rose 324→507 of 626 and surplus fell 417→79 but missing increased 58→78. On retained 162, exact fell 60→15 and surplus rose 132→401 while missing fell 36→10. The same new penalty produced opposite errors under different label coverage.
* In feasibility's six-pass comparison, controlled primary e8 was 213/280 exact/complete, matched control 206/268, boundary 205/267. With routed input, character control was 116/193 with 759 extras and boundary 115/216 with 1,336. Matched-token routed control was 114/202 with 2,606 extras and boundary 112/232 with 2,366. Cross-chat character exact fell 30→22, complete rose 84→97. Neither fitting movement nor same-size accuracy is a deployment result.
* Pass 28 on the new 120 swap requests is especially clear. Masked preserved 118 and 120 but emitted 393 and 449 extras, 14 exact in each. Full preserved 99 and 97 with 23 and eight extras, 87 and 97 exact. Typed preserved 96 and 118, 86 and 116 exact. Revealing own negatives strongly changed the precision operating point. This is within-sample evidence.

### Objective audit

| Family | Way to improve while still wrong | Error dilution, compensation and association |
|---|---|---|
| Weighted pointwise | Raise many weak positives, lower many easy negatives | Group normalization reduces any one example. Fewer extras can hide lost facts. No joint check. |
| Pair/rank or contrast | Raise the better of two bad options | Offers determine the ceiling. Shared offsets preserve rank. Even exact alternatives can fall below an untested competitor. |
| Whole-set probability | Put more total mass on acceptable choices | A good alternative can absorb most gradient. Distributed exact mass can beat the aggregate loss while an invalid mode still wins. |
| Winner hinge | Satisfy the two current hardest tiers | Ties, unseen offers, later closure and actor substitution survive. Incorrect labels can dominate. |
| Completeness and spans | Admit all, or localize evidence without excluding | No general surplus cost in these terms. Shared token head can ignore which event is requested. |
| Negative and conditional surplus | Move excess down or exit a triggering region | Negative-only admits an empty optimum in isolation. A conditional penalty can switch off after recall loss. Relative rank does not imply absolute acceptance. |
| Focused weakest/strongest | Move a boundary case while others remain on the wrong side | Extremum recipients switch. Weakest positives can inflate correlated unlabeled neighbours. |
| Whole-assignment exact NLL | Raise probability of the correct Bernoulli event | Proper scoring under correct labels, but gradients are smooth and projection to decisions remains discontinuous. One member can still fail. |
| Counterfactual | Increase a necessary score from −5 to −2 | Direction correct, decision unchanged. Signed endpoint terms charge errors more directly, yet gains elsewhere can offset. |
| Typed assignment | Reduce slot status and average role costs | Only matched edges receive explicit links. Idle slots, pooled partners or an alternative mapping can change which decision wins. |
| Link ranking | Separate S from an implausible source j | Negative mean can hide one plausible rival. No direct threshold, no packet, no compulsory fact gate. |

### Mathematical checks, separate from measurements

Two equal negative errors contribute a mean. Replacing negative logits [0,0] by [0.5,−5] reduces average softplus from .693 to approximately .490 while creating a positive false admission relative to strict thresholding. Rewards for common cases can compensate across a batch. With a single alternative and positive margin −4, shifting to −1 improves both positive BCE and the signed-extreme loss while preserving the omission. With 100 negative link comparisons, a near-tied plausible rival contributes only about .00693 to the negative mean if the other 99 differences are very negative. The slot divisor and batch mean further reduce its weight. In contrast, the strongest-negative term focuses on one winning **membership**, regardless of whether the right link explains it.

No differentiable objective here scores the exact delivered set after the full route, every structural addition, refusal and actual price accounting on arbitrary live stores. Discrete training labels based on prior delivered decisions partially address that mismatch. The most direct remaining risk is that a pooled, independently thresholded model learns many useful correlations but fails to distinguish similar candidates under changes in presentation.

---

<a id="position"></a>

## 09 · Position, chronology and windows

### A controlled difference on fixed history

I re-read each of the 539 saved pair envelopes, verified the digest, indexed the correct endpoint, original ID and segmentation, and compared the raw set to its vote mask and the archived joined record. This recovers 3,392 target occurrences from 151 family IDs. Multiple targets, orders and requests share sources. The 3,392 are not independent trials. Counts by condition are in window_cells.csv. In each comparison the evidence and output IDs are fixed, and the archived cut changes which tokens share an encoder call.

| Checkpoint | Shared | Separate | Sham | Lost / gained on separation | Equal family change |
|---|---:|---:|---:|---:|---:|
| e8 32,812 | 1,631 (48.1%) | 1,558 (45.9%) | 1,627 | 343 / 270 | −2.02 pp |
| f1 14,356 | 1,797 (53.0%) | 275 (8.1%) | 1,797 | 1,560 / 38 | −43.57 pp |

The published family bootstrap for the difference in changes was −41.5 points, interval −46.5 to −36.8. recount.py independently computes the point estimates. On 3,138 occurrences with the later cut and stable first prompt, f1 shared→separate was 1,665→256. Under the cleaner sham subset of 2,311 it was 1,219→168 vs sham 1,213. This is stronger evidence than comparing different long and short conversations. A cut also changes token positions, neighbours, effective attention inputs and repeated prompt conditioning. It does not isolate an individual attention head or parameter.

The original observational comparison includes 312 required distant occurrences. e8 kept 183, f1 34. These are nonliteral required evidence, zero explicitly marked supporting originals. Historical reversal changes window placement too. Of 420 placement flips, 407 shared only in the target-first order. That prevents a clean attribution to first-conversation preference based on reversal alone. f1 and e8 respectively preserved identical output sets across order on only 271 and 390 of 1,306 endpoints. Training specificity and placement sensitivity can rise together.

### Latest controlled fitting comparison

Every pass used normal order for fitting. Reverse groups the same chats in opposite order with chronology inside each preserved. Family success requires both identifying values, both orders and both allowances exact. Exact counts agree across allowances. The lists differed on 21 masked-arm endpoint observations across passes. The table gives character counts. Family results also match the saved both-allowance flags. Durable success requires the last pass exact and at least three of the block's last four exact, per family. One-time success, repeated success and convergence are different.

| Arm | Normal exact /120 | Reverse exact /120 | Joint /60 | Durable /60 |
|---|---:|---:|---:|---:|
| Full at 20 | 62, 75 | 21, 18 | 4, 4 | 3, 3 |
| Full at 28 | 87, 97 | 23, 25 | 5, 5 | 3, 4 |
| Masked at 28 | 14, 14 | 16, 18 | 0, 0 | 0, 0 |
| Typed at 28 | 86, 116 | 29, 49 | 6, 9 | 2, 6 |
| Half at 28 | 112, 115 | 42, 34 | 8, 6 | 3, 5 |
| Double at 28 | 98, 102 | 30, 34 | 5, 1 | 3, 0 |
| Fresh at 28 | 108, 91 | 34, 23 | 8, 4 | 4, 3 |
| Zero moments at 28 | 94, 117 | 29, 54 | 5, 12 | 4, 3 |
| Unclipped at 28 | 106, 67 | 50, 24 | 10, 3 | 4, 1 |

Each pair lists order seeds 26019 and 47017. The last masked 26019 block reached pass 32, 12/120 exact in each order, zero joint. No matched block at 32 exists. Zero-moments seed 47017 leads single-pass joint performance but only three durable families. The largest durable count at 28 was six for one typed stream. This does not certify an optimizer winner. The registered terminal rule had not been reached. No transfer or validation result can be inferred.

### How often did both seeds solve the same family?

The counts above permit different families to succeed. I joined all 60 families by their panel keys and compared the two seeds within each arm. A joint success is exact on both requests in both orders. The character recount matches the saved joint totals that require both allowances. “Ever in both” allows different passes in the two seeds.

| Arm | Joint in both seeds at 28 | Durable in both at 28 | Ever in both through 28 | Never in either through 28 |
|---|---:|---:|---:|---:|
| Full |4|2|8|52|
| Masked |0|0|0|55|
| Typed |2|1|7|37|
| Half |4|2|10|42|
| Double |0|0|8|44|
| Fresh |3|1|5|48|
| Zero moments |1|1|6|37|
| Unclipped |1|1|3|35|

The typed treatment produced more individual successes in one seed but only one jointly durable family across both. Over all 16 streams and 28 matched passes, 40/60 families ever had a joint success and 22 were durable at least once. At pass 28 the union across streams was 29 joint and 18 durable. These unions select a different model or time for each family. They are descriptive upper bounds over the recorded choices, unavailable to a single fixed checkpoint. Twenty families were never solved jointly at any matched point. That does not establish impossibility. family_stability.csv contains every joint pass number, including explicit zero histories.

### Shortcuts by mechanism

| Feature | Where available | Test or evidence | Residual ambiguity |
|---|---|---|---|
| Lexical repetition, name spelling, topic, service | BM25, anchors, semantic similarity, direct encoders | Negative-link review, ambiguous references, same-service rivals, literal vs nonliteral slices | Shared strings are predictive on template tasks, strength varies by board |
| Position, chronological order, recency | Ordered search, timestamps, context encoder, metadata and token positions | Temporal packet and recency probes, request-scope reorder, swap reversal | An explicit latest-value request legitimately needs chronology |
| First chat and numbering | Local session numbering, sequential rendering, displacement metadata | Large controlled reversal difference | Number, absolute position and window neighbours change together |
| Record length, candidate count, price | Packet features, set size, owners, truncation and cost | Same-count matched training, capacity and serializer studies | Same count leaves lengths and ordering available |
| Window sharing and proximity | Contextual encoders and current joint model | Same-target split and sham above | Joint encoder locality is implicated, its exact mediator is open |
| Template wording and provenance | Simulated tasks, published slot labels and question headers | Verbatim-vs-template, rewording, natural requests and social follow-ups | Scope, source and vocabulary can shift simultaneously |
| Candidate order | Reranker offers, tie handling, greedy construction, route and first-seen sessions | Exact ties and policy replay, old combination probes | Search error can precede representation failure |
| Dataset artifacts | Topic groups, recurring values, synthetic sufficiency, missing labels | Quarantine, held family checks, exposure counts | Source independence is stronger than distinct IDs |

Hash shuffling changes presentation sequence *between examples*. It is not chat reordering inside an input. Donor insertion and alternative histories change the distribution. The earlier stable-logit term does exert a consistency pressure on aligned unchanged entries, alongside change examples. Evidence for a systematic loss over unchanged chronology with both values × both orders × multiple cuts is absent. The newer order supplement was registered but no completed stream exists. Swapping speakers, parents, timestamps or the actual order of corrections can change the required set. Such transformations are not valid invariance controls.

### Exact information loss versus measured failure

Two prompts can share all 192 retained tokens and ask for disjoint facts only in the discarded suffix. Two questions about stored assistant identity can have the same rendered input when only the stored model attributes are exchanged. Archived paired witnesses have equal routes, parent-free histories and enough budget for every subset. A deterministic selector must agree on identical inputs, so it fails at least one member of each disjoint pair for every weight setting. This is an impossibility result for those inputs. The earlier audit measured maximum 121 tokens on 39,205 scheduled views and 76 on 591 open prompts. It did not identify an assistant-model attribution requirement in the observed failures. Neither collision explains the controlled reversal effect.

---

<a id="proposed"></a>

## 10 · Independent review of the proposed correction

**The broad idea has precedents. I found no equivalent of the exact additional comparison in a recovered requirement-binding trainer.** There are two issues easily confused here. One is the direction of a training comparison. The other is which inference logit actually consumes the trained score.

### The closest earlier work

1. In research/context_selection/train.py, typed_edges adds reviewed dependencies, explicit replies, typed states and a distinct label. For synthetic/authored rows with judged authored distractors it can add (a,c) with every target zero, retaining a from an existing pair (a,b). Endpoint indices are subsequently sorted. This is a fixed-partner negative on a relation classifier. Relational supervision was tried. The recovered fit summaries do not establish how many negatives were plausible wrong answers to the same field.
2. research/context_selection_phase2/train.py is a stronger precedent. For each two-facet product from the first two alternatives per facet it labels relation(a,b)=1 and, when available, relation(a,min(foreign))=0. The pair head is fitted for 65 epochs. The constructor also regresses from an observed facet toward a missing one and checks whole-set substitutions. The 355-conversation fit reports 1,515 foreign-experience substitution **sets**, not that many edge pairs. On validation, 171/176 foreign substitutions scored worse with contrasts vs 108/176 without the foreign sufficiency contrasts. Both delivered 41/45 complete, with two regressions. The pair builder and packet ablation are different parts of that experiment.
3. research/context_evidence_set/train.py relation_targets enumerates both orders within a sufficient witness where untyped. For each necessary a it can oppose judged negatives b. The five labels are support, complement, equivalent, separate, supersedes. Ordinary co-members receive [reply positive or unknown,1,0,unknown,unknown]. A judged competitor receives [0,0,0,unknown,unknown]. Typed pairs supersede defaults. This teaches both ends of complement compatibility across ordered pairs. Evidence.relationships feeds maxima and means over previously selected members into the next action. Positive link counts were sparse. Joint actions completed 8/46 archive and 5/19 fresh vs 34 and 18 for Compression. Removing pair and remaining-coverage inputs together gave 9 and 6. No isolated conclusion about a specific link follows.
4. Held witness edge substitution changed edge features with membership frozen. The true edge beat every substitute on 10/18 control, 5/18 span, 4/18 joint span. This tested edge discrimination. The span gradients rewarded location, including one head locating multiple spans. They did not backpropagate the held substitutions.
5. Counterfactual, same-size substitution, conditional relative surplus and hard-negative losses can rank or change actual membership. They can make the right choice with no ordered pair score at all.

### Eighteen checks

1. **Formula.** In requirement_binding.py L115–151, with slot k and local vectors L, Rₖ(i,j)=Σd w_d Lₖᵢd Lₖⱼd. This holds for the recovered binding implementation. Earlier relation heads, selected-token gates and graph edges use different scores. Direct controls bypass it.
2. **Active computation.** The shared vector w is read at inference. The explicit two-index relation_score function is called in supervised loss. Inference uses the exact weighted sum of those scores, by distributivity.
3. **Lineage.** Independent binding and its joint descendants share the head. Rendering and window changes alter L. Parameter presence is weaker evidence than a specific loaded dependency. See code_pins.csv for configurations whose precise historical source is absent.
4. **Activation.** A typed option is matched to slots by detached assignment. Each surviving dependency of each matched requirement gets a positive term. Only explicit in-history exclusions yield competitors. Self-contained, weak, typed-without-edges and unmatched inputs must be separated.
5. **Bypass.** Every original f1 swap endpoint bypassed explicit links. The controlled full, masked and optimizer variants also bypassed them. The typed arm did use them. Its row assignments persist in every step payload.
6. **Scale.** f1 at 14,356 views had 614 dependency occurrences over 473 rows across its entire mixture, 439 such rows with exclusions. The 1,578 swap views contributed zero. The typed diagnostic had 151 links per pass, 117 on swap endpoints, 116 with the identifying original itself as source. These totals count occurrences across alternatives where applicable. See chapter 06.
7. **Direction.** The active term for edge (S,F) averages softplus(R(j,F)−R(S,F)) over excluded j. Thus both T and G may appear as j. The G term is R(G,F), not R(S,G). There is no loop holding the support fixed and substituting facts in that same matched slot.
8. **Indirect training.** Excluded G receives pressure on union membership, role and possibly the strongest-negative and counterfactual terms. The right alternative fact can move on a question swap. This is direct supervision of decisions and indirect supervision of relation features.
9. **Equivalence.** Pointwise positives and negatives constrain absolute scores. A difference loss is invariant to adding a common constant. They share a preference but have different gradients and optima under finite capacity. None of the recovered auxiliary combinations enforces both inequalities at fixed k, input and identity.
10. **Symmetry.** R(S,G)=R(G,S). Training on the reverse *positive edge* (F,S) with G excluded in the same context and slot would supply the desired comparison. In these labels source and fact sets are disjoint and none of the 116 has its reverse. Swapping the request changes contextual representations and can change slot matching. Symmetry alone supplies no missing constraint.
11. **Counterexample, mathematical.** In one dimension let w=1, S=.9, F=.5, T=−.5 and G=.8. R(S,F)=.45 exceeds R(T,F)=−.25 and even R(G,F)=.40. Yet R(S,G)=.72. Conversely choose G=.1. Both desired comparisons now hold. An inactive slot or a negative fact bias can still reject F. A second active slot can still admit G. This concerns feasible intermediate values, not a fitted checkpoint.
12. **Actual gate.** Provisional fact weights αⱼ depend on Lⱼ and the fact column, before w is read. The final FACT logit of F has zero partial derivative with respect to w at fixed L and other weights. Its SUPPORT logit receives ΣⱼαⱼR(F,j), including self. A high R can help F win as support, can help S win as support, and training gradients into shared layers can change the fact path. It is not a required gate on the fact.
13. **Dilution.** At fixed α the explicit contribution of S to the support score of F is α_S R(F,S). For diffuse weights the coefficient can be tiny. Concentration on the wrong provisional fact is also possible. Training R(S,F) does not directly prescribe α or the final slot status.
14. **Union.** One positive role on any available or partial slot suffices. Matched roles can all be correct while a different slot admits the wrong message. Incompatible facts can enter together.
15. **Plausible influence.** Differentiating a link gives w⊙F into S, w⊙S into F, and S⊙F into w in local coordinates. The typed arm clearly changed the role used to admit S. These observations do not isolate the contribution of link gradients from role, status or counterfactual changes.
16. **Duplication.** A generic contrast against foreign messages would repeat old work. The narrowly specified same-request, same-requirement difference against a verified rival fact appears new in this head. Exact missing snapshots limit the historical negative claim.
17. **Conflicts.** A rival can itself be required by another slot or an equally valid option. In 16 of 116 occurrences the rival field witness was also the competing identifier. The same vector participates in several roles. An unconditional negative would be unsafe. Matching, clipping and averaging can dilute or redirect a new derivative.
18. **Measured support and challenge.** At pass 28, typed seed 47017 recovered S and F on all 116 linked occurrences in normal order, then retained S but missed F 33 times after reversal. In 26 of those 33 it also omitted the competing field witness. A correction that only separates the competitor can improve rank while leaving both below threshold. This is a reason to test admission separately from edge rank.

### What would count as a useful result

First require agreement on which original identifies the event and on mutually exclusive same-field witnesses. Preserve chronology and explicit parent links. The most informative future comparison would separate current typing, the additional relation contrast alone, and direct admission sensitivity to an identity change, with fixed inputs, paired seeds and matching update budgets. Score true-vs-wrong edge margins, winning support and fact slots, actual signed admission of both witnesses, full families across order and cut, losses on prior capabilities and real delivered contexts. A rise in edge accuracy alone would establish only a better auxiliary score. No proposed change was executed.

---

<a id="unknowns"></a>

## 15 · Remaining questions and the evidence needed

| Question | Why existing evidence cannot settle it | What would resolve it |
|---|---|---|
| Did all archived jobs run the source now in Git? | Nine plan-to-source digest references have no exact counterpart. Changes may predate the commit. | Exact trainer snapshots or independently verifiable byte-equivalent archives. |
| How many historical fits actually ran? | A study may contain hundreds of search cells, a receipt can be a parent, and many files were pruned before migration. | Original per-invocation records with start, completion, optimizer and evaluation manifests. The inventory counts records explicitly. |
| Could the teacher have produced better negatives? | Qualification, reassessment and raw label lineage are incomplete. Answering scores cannot answer a supervision question. | Original grade ledger with source verification, policy version, accepted case IDs and optimizer use. |
| Did every typed dependency contribute? | A reconstructed active branch can saturate. Most archived steps lack per-edge gradients, matched weights and clipping attribution. | Per-edge loss, rank, matching, preclip and postclip contribution records from an authorized future test. |
| Was a given competitor genuinely exchangeable? | Verified unnecessary is broader than same-field plausible rival. Slot records can reflect corrections or bare values. | Blinded semantic review of matched rival evidence, answer equivalence, source role and chronological validity. |
| Does extra relation supervision improve fact admission? | Existing typed arm simultaneously changes roles, status, dependency gradients and matched changes. The inference relation vector directly adjusts support. | A matched decomposition isolating these terms, scored on membership, threshold crossings, role and exact sets. |
| Does association survive an irrelevant permutation? | Within-chat chronology was preserved but positions, first-seen numbering and encoder partitions move together. | Factorial fixed-evidence controls separating numbering, distance, winner identity and cuts with meaningful chronology held constant. |
| Is the pooled representation sufficient? | One pooled statistic has collisions. Other paths can distinguish them. Failure to fit robustly cannot establish a capacity bound. | Construct a full indistinguishable pair for visible tasks or demonstrate systematic stable fitting and source-separated transfer. |
| Is optimization limiting? | Seed variation, clipping and old Adam state matter. No common terminal pass was reached. | Matched exposure and initialization comparisons, repeated seeds and durable trajectories under a prespecified criterion. Earlier weights for most controlled points were rotated out. |
| Can suppression and coverage both improve? | e8 improved primary totals but still displaced useful contexts. Different boards select different winners. | Paired family-level deployment gains, signed losses, verified excess, ambiguity review and capacity accounting on the same isolated inputs. |
| Do results transfer to new natural conversations? | Exposed boards, repeated selection and predecessor overlap. The 86 held requests have historical overlap. | A future authorized prospective, disjoint source evaluation after freezing, without reopening any protected board for development. |
| Are raw and delivered rankings stable? | Candidate scope, cost, rendering, refusal and legacy routing interact. Many checkpoints have only margins or replay. | An independently preserved full-route evaluation receipt per checkpoint, paired with the identical baseline and allowance. |
| What is a defensible CPU or GPU forecast? | Historical environments, input lengths, bucketing and device transfer differ. | A separately authorized, per-workload timing and correctness comparison. This audit performed no hardware trials. |
| What was lost before transfer? | Missing filenames and sizes do not reconstruct content. The historical artifact list has partial time coverage. | Prior-machine backups, exact missing files or signed run manifests. Private material and closed populations are excluded. |

The most useful unresolved distinction is between assigning the right identity to a representation and using it to decide which fact crosses the threshold. A correct edge score is intermediate evidence. Paired output reversals with stable placement controls are a stronger criterion.

---

<a id="assessment"></a>

## 17 · Final research assessment

The entries distinguish observed or structural evidence from interpretation and the remaining uncertainty. The counts below refer to the specific boards in 06–10. No percentage of causal responsibility is estimable.

1. **What has been taught?** Evidence shows learned suppression of extras, sensitivity to request wording, some scope and reply distinctions, variable selection of empty sets, use of role labels and local value-dependent membership. In one typed fit 115/116 linked occurrences switched both admissions correctly in normal order. That is learning on reviewed inputs. A placement-independent rule has not been demonstrated.
2. **What remains unlearned?** Stable joint choice across nearby and distant evidence, rival conversations, changing values, unrelated rearrangements and unfamiliar language is unreliable. Failure to demonstrate those capabilities leaves their attainable level open.
3. **Strongest demonstrated cause.** The same f1 weights with the same history and target lose 1,560 and gain 38 admissions on separation. The sham preserves the shared total. This establishes dependence on encoder placement in that model. It does not isolate a unique learned shortcut or explain all older failures.
4. **Supervision.** All 1,306 underlying f1 swap endpoints lacked typed requirements and explicit links. Actual swap exposure had no own-chat exclusions. Revealing fit negatives transformed selection. This is a material contributor. The continued typed failures rule out a complete explanation based solely on absence of links.
5. **Optimization.** Frequent clipping, seed dependence, gradient disagreement in historical probes and divergent moment-reset outcomes show sensitivity. Identical counts and verified checkpoint linkage argue against a blanket failed-loop diagnosis. The relative influence of clipping, inherited moments and loss conflict remains unresolved.
6. **Architecture.** Two known collisions prove limits in the general interface. Neither accounts for ordinary short questions in the study. The remote bottleneck and asymmetric direct readout are plausible contributors. No necessary upper bound on visible-input performance has been proved.
7. **Selection mechanism.** A single slot suffices, an inactive slot can veto its own evidence, and surplus from another slot can defeat a correct match. Smooth losses can fall without an output change. Those facts establish failure paths, not their causal shares.
8. **Routing and assembly.** e8 had 359/364 complete candidate opportunities on primary, 194/227 on cross-chat. Character primary raw completeness 268 fell to 235 delivered. Missing candidates and refusal explain real losses, but fixed-route and full-history deficits remain.
9. **Correct fact against competing facts?** Yes in broader earlier methods. Prototype and Phase 2 held one endpoint fixed when training negative partners. Direct evidence sets trained complement negatives as well. No recovered same-slot binding objective explicitly contrasts R(S,F) with R(S,G) in addition to its fixed-fact term. The specificity of historic substitutes is incompletely recorded.
10. **Must the dependent fact change?** Paired membership and explicit changed-admission objectives targeted that behavior, including same-history value swaps. Some reversal of membership was learned. A loss requiring movement does not prove the relationship caused the movement.
11. **Must placement leave evidence stable?** There are stable-logit pressures on some unchanged alignments and varied placement examples. Reversal, distractor and cut tests exist. No completed receipt establishes a systematic placement-only paired loss across both values, orders and cuts in the current head.
12. **Both capabilities simultaneously?** Some families are exact across both orders and values. At matched pass 28 the best durable count was 6/60. Only one family was durable in both typed seeds. No arm had more than two jointly durable families across seeds. No reliable joint demonstration across the target distribution or all cuts.
13. **Reliable fitting?** The tiny diagnostic reached 8/8 after 58 updates. A broad typed stream reached 210/216 ordinary fit exact, including 116/120 swaps. Reverse swaps fell to 49/120. This supports high narrow fitting capacity and leaves the intended robustness criterion unsatisfied.
14. **Genuinely different conversations?** Partial evidence exists on prospectively separated and source-separated boards, including workflow transfer. Neither prospective REALTALK nor QAConv established reliable exact association with preservation. The limited source histories and repeated board use preclude a broad generalization claim.
15. **Material mistakes.** Case-count inflation, incomplete alternatives, overbroad wording, missing scope, decision probability mismatch, stage-specific route additions changing incumbent context, calibration serialization type mismatch, wrong assumptions about snapshot counters, and ambiguity introduced by co-resident stores affected interpretation. Some were corrected before comparison. Chapter 02 lists which evidence remains useful.
16. **What should not be repeated?** Uncontrolled increases in templated views, generic ranking against easy unrelated negatives, pure suppression, blanket recall boosts, unqualified automatic links, and evaluating by candidate reach or fitting alone have failed as decision criteria. Repeating them without a discriminating control would add little.
17. **What deserves reconsideration?** Edge supervision with verified same-field partners, current-vs-earlier balance, exact set and reply supervision with complete alternatives, and typed links isolated from role changes. Historical versions changed several variables or lacked representative competitors.
18. **Is the proposed loss different?** The specific fixed-support, variable-fact same-slot difference is distinct from the recovered binding implementation. The broader negative-partner idea is old. Neither novelty nor predicted benefit follows from a new function name.
19. **Evidence for and against.** All 116 identifying edges have an excluded competing same-field witness. Their current explicit comparison holds F fixed. Conversely the trained term enters SUPPORT directly, aggregation can weaken it and many failures omit both alternatives. Strong identification without successful fact delivery is a documented counterweight.
20. **Sufficiency?** Unresolved for visible-input tasks. Proven insufficient for some discarded-suffix and omitted-identity tasks. Strong on some local tasks, structurally able to communicate across windows, empirically fragile.
21. **Best explanation of the tradeoff.** A general admission bias is easier to learn than a robust conditional distinction when examples contain weak exclusions, competitors share attributes and several slots can authorize the same record. The negative-coverage comparison and e3/e4 opposing board movements support this interpretation. Alternative optimization and capacity explanations remain live.
22. **Smallest new intervention worth considering.** If separately authorized, compare the current typed control with one additional within-slot, same-field verified wrong-fact contrast. Use only cases where S and F roles are justified, G is an excluded competitor and alternatives are unambiguous. Retain the same roster, order, checkpoint, optimizer budget and deployment path. The narrow comparison is justified as a diagnostic, not an assumed fix. Roles-only attribution and admission measurements are essential controls.
23. **What would falsify it?** A confirmed change in fixed-source edge gaps with no consistent paired admission improvement across seeds and presentations falsifies useful mediation in that setup. Improvements limited to normal fit, a collapse in recall or unchanged both-missing errors also defeat the practical claim. No edge movement would primarily challenge optimization or eligibility.
24. **Overlooked question.** When the identifier is already retained, is the failure mainly choosing its rival or failing to admit any corresponding fact? At pass 28 the typed runs omitted both alternatives on 31/51 and 26/33 reverse S-without-F occurrences. On 18 of 31 and 18 of 26 double omissions the correct fact already led on admission margin. The relation ranking itself was not recorded for this comparison. Future study should separate rank, absolute threshold, winning role and cross-slot override, and include a negative control changing only irrelevant placement.
25. **Further investment?** A narrowly bounded mechanistic test is justified if the outcome can change the decision. The evidence does not justify a large new training run or a deployment claim. If relation discrimination improves without robust admission, reconsider the inference path for candidate-specific partner information. That is a future research direction. No correction, training, new inference or architecture change was performed as part of this audit.

---

<a id="protocols"></a>

## Supplement · Evidence by implementation

This is a reading guide to the archival exhibits. Rows are grouped by mechanism and include diagnostic and dormant branches. An implementation reference does not establish that every callable ran.

### Protocol comparison

T is training with recovered code. H is a training treatment reconstructed from documentation. R covers retrieval, evaluation or runtime. D denotes documentary evidence of a non-training procedure. P denotes a proposal or uncompleted extension. See chapter 07 for the letters A through F.

| ID | Type | Study | What changed | Relationship supervision or route |
| --- | --- | --- | --- | --- |
| M01 | R | SQLite and FTS5 BM25 | Literal OR query candidate cap then ordered whole bundles | A indirect |
| M02 | R | Anchor rescue | Surface phrase path and merge seed | C proxy |
| M03 | R | Dialogue and reply expansion | Predecessor adjacency and explicit dependency closure | B rule D rule |
| M04 | R | Association graph | Persist and follow links from retrieved source | B rule |
| M05 | R | Semantic recall | MiniLM vector ranking | A indirect |
| M06 | R | Hybrid breadth | Protect BM25 vary lexical semantic graph seed counts | A indirect |
| M07 | R | Provenance packing | Evidence aware bundles and marginal cost | B rule |
| M08 | R | Threshold admission and filter | Independent cutoffs then evidence filter | A proxy |
| M09 | R | Contextual indexing and fusion | Rank or monotone bucket channel combination | A proxy |
| M10 | R | Adaptive admission and weak votes | Residual corrections plateau and cutoff | A proxy |
| M11 | R | Compression and rescue | Prefix boundary plus original semantic or promoted rescue | A proxy |
| M12 | R | Tiered fallback | Grounded priority and fallback assembly | B rule |
| M13 | R | Question and subject rules | Question type scores identity matching | C proxy |
| M14 | R | Link traversal and starts | Follow seed links compare oracle or ranked starts | B rule |
| M15 | R | Cross relevance and gate | Specialized relevance QNLI gating selective competition | C proxy |
| M16 | R | Contribution and changing states | Contrast inclusion deletion and two time states | A B diagnostic |
| M17 | R | Memory connection search | Seed then connect with explicit references | B C rule |
| M18 | R | Local fallback and redundancy | Group local exchanges or penalize duplicate content | A proxy |
| M19 | R | Contextual embeddings and joint selection | History context vectors jointly score collections | B proxy |
| M20 | R | Extractive answer support | Passage evidence candidate scoring | A proxy |
| M21 | R | Graph recursion and late interaction | ColBERT recovery and parser traversal | B proxy |
| M22 | R | Provenance and wire format | Attribute evidence direct-first compact serialization | B rule |
| M23 | R | Tie handling and immediate fallback | Restore semantic discrimination and readable wire | A proxy |
| M24 | R | Corrections and context capacity | Conditional preservation then exact tokenizer packing | B rule |
| M25 | T | Replacement trees | Pointwise replacement advantage in constrained menu | A C packet |
| M26 | T | Grouped replacement family search | Regularized linear tree sensitive costs and pairwise ranking | A C packet |
| M27 | T | Shared encoder prototype | Masked linear role relation and set heads plus positive deltas | A B C |
| M28 | T | Facet construction and sufficiency | Facet negatives link BCE residual regression deletion foreign substitution | A B C |
| M29 | T | Selector role and refinement | Score offers with role and pairwise controls | A C packet |
| M30 | T | Adapted ranking representation | Mined contrasts train rank and projection adapter | A C packet |
| M31 | T | Token interaction and preservation | Question-token alignment matched offers and preservation targets | A C packet |
| M32 | T | Evidence roles links and action | Masked node and edge classification then alternative-aware next action or stop | A B C D action |
| M33 | R | Non-destructive repair | Retain incumbent and test affordable supplements | B rule |
| M34 | T | Witness and complete heads | Separate witness complete and gate decisions | A C packet |
| M35 | T | Distilled and contextual student | Teacher targets vs contextual proposal scoring | A C packet |
| M36 | T | Token roles and grounding | Role features in compact window ranking and grounding | A B weak |
| M37 | T | Transition verification | Before/after harm or loss supervision on offered exchanges | A C packet |
| M38 | T | Collective completion | Whole evidence set contrasts and extra continuation fit | A C packet |
| M39 | T | Marginal gain and retention | Competitor conditioned usefulness and preservation scoring | A C packet |
| M40 | T | Fitted continuation and removal | Learn evidence for supplement and danger of removal | A C packet |
| M41 | R | Discovery and reconciliation | Stock semantic discovery fitted exchange or supplement with veto | B D rule |
| M42 | T | Replacement packet local vs summary | 64 or 104 inputs weighted pointwise plus within-group pairs | A C packet |
| M43 | T | Teacher verified packet continuation | Review-gated packet BCE exact vs sufficient and recall comparisons | A C packet |
| M44 | T | Temporal packet inputs | Date earliest latest and no-history distinctions | A C proxy |
| M45 | T | Whole selection probability | Frozen averaged records probability mass on exact and complete | A C packet |
| M46 | T | Ordered and live choices | Best graded tiers pairwise softplus on offered packets | A C packet |
| M47 | T | Token winner objective | Best exact vs wrong and complete vs missing double hinge | A C packet |
| M48 | T | Projection and final block adaptation | Backpropagate set loss through selected native transforms | A C packet |
| M49 | T | Selected and all token dependencies | Four directed dependency features pooled on selected records | A B indirect C packet |
| M50 | T | Native attention and wider context | Change native attention parameters or visible width under same set supervision | A C packet |
| M51 | T | Matched count supervision | Add same-size exact vs omission log mass | A C packet |
| M52 | T | Individual and joint witness spans | Span probability and best shared head log mass | A B co-location |
| M53 | R | Edge substitution ablation | Replace edge features with fixed members and compare scores | C diagnostic |
| M54 | T | Direct inclusion | Empty and independent membership balanced logistic alternative mixture | A |
| M55 | T | Aligned change and count | Add flip softplus stable score consistency and count mass | A C D score E partial |
| M56 | T | Focused groups | Half required or optional mass on worst member | A C indirect |
| M57 | T | Decision boundary | Expected surplus log plus worst rank gap | A C marginal |
| M58 | T | Admission change endpoints | Add separate signed threshold terms for both aligned endpoints | A C D score |
| M59 | T | Reviewed source and repaired rehearsal | Remove ambiguous target families certify alternatives and resume | A C D score |
| M60 | T | Verbatim request and chronology | Replace template source or expose recency under matched schedules | A C D score |
| M61 | T | Reply and current conversation contrasts | Mark prompt or both sides train source-switched pairs | A B C D score |
| M62 | T | Completeness regularizer | Add best-reference failure weighted missing cost | A |
| M63 | T | Whole selection likelihood | Alternative event probability plus completeness | A C marginal |
| M64 | T | Full batch precision and terminal probes | Fit-only line search or restrict final weights | A C marginal |
| M65 | T | Deep adaptation | Adapt native layers and norm with direct readout | A C D score |
| M66 | H | Projected preservation | Reported gradient projection against recall and precision-conditioned treatment | A C marginal |
| M67 | H | Projected exact continuation | Projected exact variant of deep adaptation | A C marginal |
| M68 | H | Focused reply rehearsal | Emphasize reviewed followups and reply bindings in deep adaptation | A B D score |
| M69 | T | Independent binding and direct control | Union probability versus direct empty gate use typed role status and dependency losses | A B C source D score |
| M70 | T | Decision matched binding | Replace product by sigmoid of max-min decision margin | A B C source D score |
| M71 | T | Restored typed and certified rehearsal | Restore slot bindings transition negatives and scope exclusions | A B C source D score |
| M72 | T | Conditional surplus | Only after complete coverage push down excess or compare to needed vote | A B C source D score |
| M73 | T | Joint packing and rebalanced continuation | Repeat request with routed messages rebalance and emphasize natural positives | A B C source D score |
| M74 | T | Two-sided exactness | Add positive minimum and negative maximum softplus | A B C source D score |
| M75 | T | Known positives and conversation rendering | Mask incomplete positive extrema and render relative conversations | A B C source D score |
| M76 | T | Negative only exactness | Suppress worst verified negative without positive minimum | A B C source D score |
| M77 | T | Expanded competing histories | Cross-chat augmentation then routed and same-service rivals | A B C source D score |
| M78 | R | Uniform checkpoint mean | Average parameters keep latest constituent Adam state | inherited |
| M79 | T | Value swaps | Fixed history changed value endpoints with weak sets and copies | A C D score on swaps |
| M80 | T | Swap penalty probe | Diagnostic alternate contrast on fixed swap data | A C D score |
| M81 | T | Feasibility matched intervention | Control vs one worst signed error vs omit pair | A C D score |
| M82 | T | Full vs masked exclusions | Same fit endpoints vary within-chat negative coverage | A C D score |
| M83 | T | Typed controlled links | Add status role dependency and matched role changes where enabled | A B C source D score |
| M84 | T | Optimization controls | Hold full objective vary moments step counter rates or clipping separately | A C D score |
| M85 | P | Role contrast isolation | Drop matched role changes only | partial code no run |
| M86 | P | Collective option penalty | Replace extremum by logsumexp of signed errors | code no run |
| M87 | P | Balanced order exposure | Proposed alternating exposure after reversal checks | E pending |
| M88 | P | Fixed source competing fact | Proposed explicit same-slot contrast absent in recovered binding losses | C target pending |
| M89 | D | Teacher wrapper reassessment | Historical teacher qualification and regrade original script unavailable | diagnostic |
| M90 | T | Capacity neutral novel exchange | Fit exchange scores while retaining delivered stock protected originals | A C packet |
| M91 | T | Option encoding comparison | Re-encode a reviewed choice versus shared pool during pair comparison | A C packet |
| M92 | T | Adapted direct native attention | Backpropagate through native attention in direct fit diagnostic | A C D score |
| M93 | T | Mixture and question wording controls | Compare verified wording or share of replay against on-policy choices | A C |
| M94 | T | Original edit and contrast verifier | Label proposed edits then include matched contrasts | A C packet |
| M95 | R | Hardware parity and update diagnostics | Isolated GPU comparison CPU reload and thread studies | no new supervision |
| M96 | R | Supervision and gradient diagnostics | Measure existing loss and masking without a new training objective | diagnostic |

### Where earlier architectures were evaluated

Original denominators and narrower ablations are indexed under the numbered report in reported_tables.csv and reported_values.csv. Entries described as gaps have no attributable measured result.

| Record | Numbered stage | Evidence status |
| --- | --- | --- |
| E0001 | I1 SQLite and BM25 | documented |
| E0002 | I2 Anchor retrieval | documented |
| E0003 | I3 Associations and semantic scoring | documented |
| E0004 | I4 External acquisition interval | gap in numbering or standalone record |
| E0005 | I5 Iteration 5 candidate selection | documented |
| E0006 | I6 Iteration 6 retrieval breadth | documented |
| E0007 | I7 Iteration 7 evidence-aware assembly | documented |
| E0008 | I8 Iteration 8 Checkpoint 1 | documented |
| E0009 | I9 Iteration 9 — Candidate selectivity | documented |
| E0010 | I10 Iteration 10 — Unified retrieval selectivity diagnosis | documented |
| E0011 | I11 Iteration 11 — Admission and prioritization decoupling | documented |
| E0012 | I12 Iteration 12 — Evidence rescue and assembly integrity | documented |
| E0013 | I13 Iteration 13 — Unnecessary memory retrieval | documented |
| E0014 | I14 Iteration 14 — Evidence delivery and prioritization | documented |
| E0015 | I15 Feasibility interval | gap in numbering or standalone record |
| E0016 | I16 Feasibility interval | gap in numbering or standalone record |
| E0017 | I17 Iteration 17 — Question-specific priority | documented |
| E0018 | I18 Iteration 18 — Subject matching diagnosis | documented |
| E0019 | I19 Iteration 19 — Do accurate relationships help deliver useful memories? | documented |
| E0020 | I20 Iteration 20 — Finding a starting memory and following its relationships | documented |
| E0021 | I21 Iteration 21 — Ranking the starting memory | documented |
| E0022 | I22 Iteration 22 — A specialized CPU relevance model | documented |
| E0023 | I23 Iteration 23 — Selective relevance assessment | documented |
| E0024 | I24 Iteration 24 — Live assessment of directly competing memories | documented |
| E0025 | I25 Feasibility interval | gap in numbering or standalone record |
| E0026 | I26 Feasibility interval | gap in numbering or standalone record |
| E0027 | I27 Iteration 27 — Answer scoring with retrieved context | documented |
| E0028 | I28 Iteration 28 — Candidate contribution | documented |
| E0029 | I29 Iteration 29 — Architecture and evidence understanding | documented |
| E0030 | I30 Iteration 30 — Context allowance and changing information | documented |
| E0031 | I31 Iteration 31 — Cross-conversation relationships and memory requests | documented |
| E0032 | I32 Iteration 32 — What accurate memory connections buy | documented |
| E0033 | I33 Iteration 33 — Can existing search establish reliable memory connections? | documented |
| E0034 | I34 Iteration 34 — Explicit references between memories | documented |
| E0035 | I35 Iteration 35 — Explicit reference matching | documented |
| E0036 | I36 Iteration 36 — Why nearby memories separate during assembly | documented |
| E0037 | I37 Iteration 37 — Local exchanges in fallback assembly | documented |
| E0038 | I38 Iteration 38 — Memory selection and answer quality | documented |
| E0039 | I39 Iteration 39 — Redundancy-aware memory selection | documented |
| E0040 | I40 Iteration 40 — Learned memory selection data audit | stopped before fitting |
| E0041 | I41 Iteration 41 — Training data for memory selection | documented |
| E0042 | I42 Iteration 42 — Lightweight learned memory selection | documented |
| E0043 | I43 Iteration 43 — Separate replacement generation from ranking | documented |
| E0044 | I44 Iteration 44 — Decision on learned memory selection | documented |
| E0045 | I45 Iteration 45 — Overnight evaluation of unchanged Compression | documented |
| E0046 | I46 Iteration 46 — Context-aware memory representations | documented |
| E0047 | I47 Iteration 47 — Representation comparison and joint memory selection | documented |
| E0048 | I48 Iteration 48 — Extractive answer-support selection | documented |
| E0049 | I49 Iteration 49 — Selective recursive graph traversal and late interaction | documented |
| E0050 | I50 Iteration 50 — Memory graph construction and relationship quality | documented |
| E0051 | I51 Iteration 51 — Parser-assisted memory graph and selective traversal | documented |
| E0052 | I52 Iteration 52 — Provenance-aware evidence selection | documented |
| E0053 | I53 Iteration 53 — Lossless context serialization and capacity optimization | documented |
| E0054 | I54 Iteration 54 — Answer quality and residual crowding | documented |
| E0055 | I55 Iteration 55 — Direct-first packing and serialization regression diagnosis | documented |
| E0056 | I56 Iteration 56 — Where retrieval scores lose necessary memories | documented |
| E0057 | I57 Iteration 57 — Preserve semantic discrimination during score fusion | documented |
| E0058 | I58 Iteration 58 — Immediate fallback and readable serialization | documented |
| E0059 | I59 Iteration 59 — Answer-driven diagnosis | documented |
| E0060 | I60 Iteration 60 — Target confirmed memory-system failures | documented |
| E0061 | I61 Iteration 61 — Conditional correction preservation and context interference | documented |
| E0062 | I62 Iteration 62 — Tentative corrections and confirmed context interference | documented |
| E0063 | I63 Iteration 63 — Answer checks and actual Qwen context capacity | documented |
| E0064 | I64 Iteration 64 — Packing against Qwen’s actual context capacity | documented |
| E0065 | I65 Iteration 65 — Context-only selection improvement | documented |

### Early necessity fits

Post-fit packet results. Different roster sizes and option menus prevent pooling. A score on the best offered packet does not establish the same result after assembly.

| Study | File | Arm | N | Exact | Complete | False empty |
| --- | --- | --- | --- | --- | --- | --- |
| necessity-dependency-study | fit-all-tokens.json | /results/all-tokens/after | 72 | 26 | 71 | 0 |
| necessity-dependency-study | fit.json | /results/averaged/after | 72 | 26 | 72 | 0 |
| necessity-dependency-study | fit.json | /results/dependencies/after | 72 | 14 | 72 | 0 |
| necessity-final-block-native-replay | fit.json | /notes/frozen/train_after | 144 | 22 | 142 | 0 |
| necessity-final-block-native-replay | fit.json | /notes/adapted/train_after | 144 | 21 | 142 | 0 |
| necessity-native-attention-study | fit-matched-counts.json | /results/continuation-control/after | 72 | 23 | 72 | 0 |
| necessity-native-attention-study | fit-matched-counts.json | /results/matched-counts/after | 72 | 26 | 71 | 0 |
| necessity-native-attention-study | fit-query-key.json | /results/query-key/after | 72 | 20 | 72 | 0 |
| necessity-native-attention-study | fit-wider.json | /results/wider/after | 72 | 13 | 72 | 0 |
| necessity-native-attention-study | fit.json | /results/frozen/after | 72 | 13 | 72 | 0 |
| necessity-native-attention-study | fit.json | /results/adapted/after | 72 | 13 | 72 | 0 |
| necessity-projection-anchored | fit.json | /notes/frozen/train_after | 144 | 22 | 142 | 0 |
| necessity-projection-anchored | fit.json | /notes/adapted/train_after | 144 | 21 | 141 | 0 |
| necessity-projection-study-v1 | fit.json | /notes/frozen/train_after | 144 | 22 | 142 | 0 |
| necessity-projection-study-v1 | fit.json | /notes/adapted/train_after | 144 | 5 | 141 | 0 |
| necessity-token-live-choice-study | fit.json | /checkpoints/authored/train_after | 34 | 12 | 34 | 0 |
| necessity-token-live-choice-study | fit.json | /checkpoints/live_fit/train_after | 34 | 21 | 33 | 0 |
| necessity-token-study-v1 | fit.json | /checkpoints/averaged/training_after | 144 | 20 | 138 | 0 |
| necessity-token-study-v1 | fit.json | /checkpoints/token/training_after | 144 | 16 | 142 | 0 |
| necessity-token-winner-study | fit.json | /checkpoints/ordered/train_after | 144 | 22 | 142 | 0 |
| necessity-token-winner-study | fit.json | /checkpoints/winner_aware/train_after | 144 | 16 | 144 | 0 |
| necessity-witness-study | fit-joint-witnesses.json | /results/joint-witnesses/after | 124 | 18 | 124 | 0 |
| necessity-witness-study | fit.json | /results/control/after | 124 | 19 | 124 | 0 |
| necessity-witness-study | fit.json | /results/witnesses/after | 124 | 18 | 124 | 0 |

### Frozen-route v2 on 364 primary requests

Before final budget enforcement. These counts come from the recorded aggregate row for each checkpoint. Route and evidence annotations are version-specific.

| Point | Routable | Exact | Complete | Surplus |
| --- | --- | --- | --- | --- |
| joint-e6/e01-014362 | 359 | 70 | 184 | 2539 |
| joint-e7/avg-002051-006156 | 359 | 95 | 214 | 2365 |
| joint-e7/e01-002051 | 359 | 87 | 157 | 1078 |
| joint-e7/e01-004105 | 359 | 78 | 191 | 2288 |
| joint-e7/e01-006156 | 359 | 89 | 217 | 3281 |
| joint-e8/e01-002049 | 359 | 103 | 200 | 1023 |
| joint-e8/e01-004098 | 359 | 116 | 179 | 1114 |
| joint-e8/e01-006148 | 359 | 103 | 202 | 2418 |
| joint-e8/e01-008198 | 359 | 134 | 206 | 1080 |
| joint-e8/e01-010248 | 359 | 121 | 229 | 2192 |
| joint-e8/e01-012298 | 359 | 131 | 217 | 1692 |
| joint-e8/e01-014352 | 359 | 136 | 243 | 2360 |
| joint-e8/e01-016407 | 359 | 135 | 207 | 1508 |
| joint-e8/e01-018458 | 359 | 123 | 267 | 3626 |
| joint-e8/e01-020510 | 359 | 139 | 257 | 2644 |
| joint-e8/e01-022558 | 359 | 141 | 235 | 2280 |
| joint-e8/e01-024610 | 359 | 144 | 253 | 2569 |
| joint-e8/e01-026658 | 359 | 135 | 234 | 2656 |
| joint-e8/e01-028711 | 359 | 134 | 284 | 5337 |
| joint-e8/e01-030759 | 359 | 143 | 243 | 2324 |
| joint-e8/e01-032812 | 359 | 150 | 268 | 3355 |
| joint-e8/e01-034862 | 359 | 151 | 260 | 2947 |
| joint-e8/avg-002049-008198 | 359 | 122 | 215 | 1578 |
| joint-e8/avg-028711-034862 | 359 | 146 | 269 | 3583 |
| joint-e8/e01 | 359 | 152 | 222 | 1355 |
| joint-f1/e01-002053 | 359 | 154 | 214 | 526 |
| joint-f1/e01-004101 | 359 | 147 | 218 | 781 |
| joint-f1/e01-006150 | 359 | 140 | 215 | 1291 |
| joint-f1/e01-008198 | 359 | 143 | 217 | 699 |
| joint-f1/e01-010248 | 359 | 139 | 228 | 1523 |
| joint-f1/e01-012301 | 359 | 139 | 235 | 1360 |
| joint-f1/e01-014356 | 359 | 136 | 253 | 2786 |

### Full delivery by board

Complete includes self-contained cases on mixed boards. Gains and losses compare to genuine Compression for the same allowance. Unclassified extras should not be relabeled as misleading. NA indicates unavailable or inapplicable.

| Population | Allowance | Selector | N | Exact | Complete | Other missing | Support missing | Surplus | Verified excess | Gained | Lost |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| primary All | characters | Compression | 364 | 0 | 94 | 282 | 80 | 7301 | 3043 | NA | NA |
| primary All | characters | e8@32812 | 364 | 150 | 235 | 165 | 39 | 918 | 58 | 149 | 8 |
| primary Eligible | characters | Compression | 359 | 0 | 94 | 276 | 80 | 7200 | 3043 | NA | NA |
| primary Eligible | characters | e8@32812 | 359 | 150 | 235 | 159 | 39 | 898 | 58 | 149 | 8 |
| primary History | characters | Compression | 325 | 0 | 55 | 282 | 80 | 6528 | 2270 | NA | NA |
| primary History | characters | e8@32812 | 325 | 129 | 196 | 165 | 39 | 890 | 30 | 149 | 8 |
| primary continuation-dev | characters | Compression | 60 | 0 | 7 | 36 | 23 | 1190 | 1190 | NA | NA |
| primary continuation-dev | characters | e8@32812 | 60 | 44 | 52 | 5 | 3 | 17 | 17 | 45 | 0 |
| primary continuation-dev2 | characters | Compression | 60 | 0 | 8 | 37 | 18 | 1192 | 1192 | NA | NA |
| primary continuation-dev2 | characters | e8@32812 | 60 | 45 | 52 | 6 | 2 | 12 | 12 | 44 | 0 |
| primary convomem-dev | characters | Compression | 60 | 0 | 31 | 34 | 0 | 1161 | 240 | NA | NA |
| primary convomem-dev | characters | e8@32812 | 60 | 18 | 38 | 25 | 0 | 176 | 5 | 12 | 5 |
| primary harder | characters | Compression | 42 | 0 | 8 | 51 | 0 | 910 | 81 | NA | NA |
| primary harder | characters | e8@32812 | 42 | 4 | 12 | 49 | 0 | 214 | 11 | 5 | 1 |
| primary insufficient | characters | Compression | 64 | 0 | 6 | 12 | 51 | 1318 | 802 | NA | NA |
| primary insufficient | characters | e8@32812 | 64 | 41 | 48 | 11 | 6 | 90 | 11 | 44 | 2 |
| primary natural | characters | Compression | 51 | 0 | 28 | 29 | 0 | 1014 | 143 | NA | NA |
| primary natural | characters | e8@32812 | 51 | 29 | 37 | 16 | 0 | 64 | 0 | 11 | 2 |
| primary new-natural | characters | Compression | 31 | 0 | 12 | 13 | 14 | 606 | 197 | NA | NA |
| primary new-natural | characters | e8@32812 | 31 | 10 | 22 | 9 | 5 | 61 | 12 | 10 | 0 |
| primary no_history_needed | characters | Compression | 39 | 0 | 39 | 0 | 0 | 773 | 773 | NA | NA |
| primary no_history_needed | characters | e8@32812 | 39 | 21 | 39 | 0 | 0 | 28 | 28 | 0 | 0 |
| primary retained | characters | Compression | 60 | 0 | 0 | 82 | 25 | 1228 | 0 | NA | NA |
| primary retained | characters | e8@32812 | 60 | 0 | 22 | 55 | 29 | 374 | 1 | 22 | 0 |
| primary sufficient | characters | Compression | 261 | 0 | 49 | 270 | 29 | 5210 | 1468 | NA | NA |
| primary sufficient | characters | e8@32812 | 261 | 88 | 148 | 154 | 33 | 800 | 19 | 105 | 6 |
| primary All | matched-tokens | Compression | 364 | 0 | 114 | 245 | 59 | 22406 | 9218 | NA | NA |
| primary All | matched-tokens | e8@32812 | 364 | 150 | 272 | 96 | 20 | 3052 | 73 | 168 | 10 |
| primary Eligible | matched-tokens | Compression | 359 | 0 | 114 | 239 | 59 | 22089 | 9217 | NA | NA |
| primary Eligible | matched-tokens | e8@32812 | 359 | 150 | 272 | 91 | 20 | 3025 | 73 | 168 | 10 |
| primary History | matched-tokens | Compression | 325 | 0 | 75 | 245 | 59 | 19972 | 6784 | NA | NA |
| primary History | matched-tokens | e8@32812 | 325 | 129 | 233 | 96 | 20 | 3023 | 44 | 168 | 10 |
| primary continuation-dev | matched-tokens | Compression | 60 | 0 | 9 | 34 | 23 | 3597 | 3597 | NA | NA |
| primary continuation-dev | matched-tokens | e8@32812 | 60 | 44 | 53 | 4 | 3 | 19 | 19 | 44 | 0 |
| primary continuation-dev2 | matched-tokens | Compression | 60 | 0 | 10 | 35 | 17 | 3597 | 3597 | NA | NA |
| primary continuation-dev2 | matched-tokens | e8@32812 | 60 | 46 | 52 | 5 | 3 | 8 | 8 | 42 | 0 |
| primary convomem-dev | matched-tokens | Compression | 60 | 0 | 33 | 31 | 0 | 3756 | 719 | NA | NA |
| primary convomem-dev | matched-tokens | e8@32812 | 60 | 21 | 40 | 23 | 0 | 229 | 4 | 11 | 4 |
| primary harder | matched-tokens | Compression | 42 | 0 | 11 | 39 | 0 | 2754 | 270 | NA | NA |
| primary harder | matched-tokens | e8@32812 | 42 | 4 | 25 | 23 | 0 | 955 | 28 | 14 | 0 |
| primary insufficient | matched-tokens | Compression | 64 | 0 | 9 | 10 | 49 | 3908 | 2367 | NA | NA |
| primary insufficient | matched-tokens | e8@32812 | 64 | 42 | 52 | 5 | 7 | 245 | 10 | 43 | 0 |
| primary natural | matched-tokens | Compression | 51 | 0 | 34 | 21 | 0 | 3074 | 437 | NA | NA |
| primary natural | matched-tokens | e8@32812 | 51 | 25 | 37 | 15 | 0 | 103 | 0 | 8 | 5 |
| primary new-natural | matched-tokens | Compression | 31 | 0 | 15 | 10 | 11 | 1838 | 597 | NA | NA |
| primary new-natural | matched-tokens | e8@32812 | 31 | 10 | 22 | 10 | 6 | 101 | 11 | 8 | 1 |
| primary no_history_needed | matched-tokens | Compression | 39 | 0 | 39 | 0 | 0 | 2434 | 2434 | NA | NA |
| primary no_history_needed | matched-tokens | e8@32812 | 39 | 21 | 39 | 0 | 0 | 29 | 29 | 0 | 0 |
| primary retained | matched-tokens | Compression | 60 | 0 | 2 | 75 | 8 | 3790 | 1 | NA | NA |
| primary retained | matched-tokens | e8@32812 | 60 | 0 | 43 | 16 | 8 | 1637 | 3 | 41 | 0 |
| primary sufficient | matched-tokens | Compression | 261 | 0 | 66 | 235 | 10 | 16064 | 4417 | NA | NA |
| primary sufficient | matched-tokens | e8@32812 | 261 | 87 | 181 | 91 | 13 | 2778 | 34 | 125 | 10 |
| xdev All | characters | Compression | 227 | 0 | 68 | 244 | 0 | 4407 | 0 | NA | NA |
| xdev All | characters | e8@32812 | 227 | 39 | 95 | 205 | 0 | 829 | 57 | 47 | 20 |
| xdev Eligible | characters | Compression | 194 | 0 | 68 | 189 | 0 | 3742 | 0 | NA | NA |
| xdev Eligible | characters | e8@32812 | 194 | 39 | 95 | 153 | 0 | 769 | 42 | 47 | 20 |
| xdev History | characters | Compression | 227 | 0 | 68 | 244 | 0 | 4407 | 0 | NA | NA |
| xdev History | characters | e8@32812 | 227 | 39 | 95 | 205 | 0 | 829 | 57 | 47 | 20 |
| xdev xdev_current_scoped | characters | Compression | 65 | 0 | 21 | 58 | 0 | 1289 | 0 | NA | NA |
| xdev xdev_current_scoped | characters | e8@32812 | 65 | 30 | 41 | 31 | 0 | 112 | 0 | 23 | 3 |
| xdev xdev_earlier_implicit | characters | Compression | 65 | 0 | 23 | 56 | 0 | 1272 | 0 | NA | NA |
| xdev xdev_earlier_implicit | characters | e8@32812 | 65 | 6 | 29 | 50 | 0 | 295 | 0 | 12 | 6 |
| xdev xdev_earlier_scoped | characters | Compression | 65 | 0 | 24 | 55 | 0 | 1253 | 0 | NA | NA |
| xdev xdev_earlier_scoped | characters | e8@32812 | 65 | 3 | 21 | 59 | 0 | 302 | 40 | 8 | 11 |
| xdev xdev_joint | characters | Compression | 32 | 0 | 0 | 75 | 0 | 593 | 0 | NA | NA |
| xdev xdev_joint | characters | e8@32812 | 32 | 0 | 4 | 65 | 0 | 120 | 17 | 4 | 0 |
| xdev All | matched-tokens | Compression | 227 | 0 | 94 | 190 | 0 | 13447 | 0 | NA | NA |
| xdev All | matched-tokens | e8@32812 | 227 | 34 | 96 | 199 | 0 | 1161 | 55 | 38 | 36 |
| xdev Eligible | matched-tokens | Compression | 194 | 0 | 94 | 138 | 0 | 11475 | 0 | NA | NA |
| xdev Eligible | matched-tokens | e8@32812 | 194 | 34 | 96 | 148 | 0 | 1021 | 34 | 38 | 36 |
| xdev History | matched-tokens | Compression | 227 | 0 | 94 | 190 | 0 | 13447 | 0 | NA | NA |
| xdev History | matched-tokens | e8@32812 | 227 | 34 | 96 | 199 | 0 | 1161 | 55 | 38 | 36 |
| xdev xdev_current_scoped | matched-tokens | Compression | 65 | 0 | 29 | 45 | 0 | 3892 | 0 | NA | NA |
| xdev xdev_current_scoped | matched-tokens | e8@32812 | 65 | 29 | 41 | 31 | 0 | 161 | 0 | 19 | 7 |
| xdev xdev_earlier_implicit | matched-tokens | Compression | 65 | 0 | 31 | 43 | 0 | 3849 | 0 | NA | NA |
| xdev xdev_earlier_implicit | matched-tokens | e8@32812 | 65 | 3 | 27 | 50 | 0 | 399 | 0 | 9 | 13 |
| xdev xdev_earlier_scoped | matched-tokens | Compression | 65 | 0 | 30 | 44 | 0 | 3844 | 0 | NA | NA |
| xdev xdev_earlier_scoped | matched-tokens | e8@32812 | 65 | 2 | 24 | 56 | 0 | 419 | 36 | 6 | 12 |
| xdev xdev_joint | matched-tokens | Compression | 32 | 0 | 4 | 58 | 0 | 1862 | 0 | NA | NA |
| xdev xdev_joint | matched-tokens | e8@32812 | 32 | 0 | 4 | 62 | 0 | 182 | 19 | 4 | 4 |

### All current matched controls

One row per trajectory at pass 28. Fit completeness excludes the five self-contained requests. Joint and durable are out of 60 swap families. Columns referring to counts in different populations cannot be subtracted.

| Arm | Seed | Exact /216 | Complete /211 | Surplus | Support missed | Swap /120 | Reverse /120 | Both orders /120 | Joint | Durable |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| double | 26019 | 193 | 191 | 6 | 2 | 98 | 30 | 29 | 5 | 3 |
| double | 47017 | 196 | 198 | 12 | 1 | 102 | 34 | 24 | 1 | 0 |
| fresh | 26019 | 202 | 202 | 9 | 1 | 108 | 34 | 32 | 8 | 4 |
| fresh | 47017 | 185 | 185 | 10 | 4 | 91 | 23 | 21 | 4 | 3 |
| full | 26019 | 179 | 188 | 25 | 2 | 87 | 23 | 21 | 5 | 3 |
| full | 47017 | 191 | 187 | 9 | 4 | 97 | 25 | 23 | 5 | 4 |
| half | 26019 | 204 | 205 | 19 | 3 | 112 | 42 | 41 | 8 | 3 |
| half | 47017 | 208 | 205 | 18 | 2 | 115 | 34 | 33 | 6 | 5 |
| masked | 26019 | 58 | 209 | 632 | 1 | 14 | 16 | 1 | 0 | 0 |
| masked | 47017 | 59 | 211 | 711 | 0 | 14 | 18 | 1 | 0 | 0 |
| typed | 26019 | 181 | 187 | 26 | 3 | 86 | 29 | 25 | 6 | 2 |
| typed | 47017 | 210 | 209 | 15 | 1 | 116 | 49 | 47 | 9 | 6 |
| unclipped | 26019 | 202 | 198 | 9 | 2 | 106 | 50 | 44 | 10 | 4 |
| unclipped | 47017 | 158 | 161 | 26 | 9 | 67 | 24 | 19 | 3 | 1 |
| zero | 26019 | 187 | 188 | 8 | 5 | 94 | 29 | 29 | 5 | 4 |
| zero | 47017 | 212 | 208 | 2 | 1 | 117 | 54 | 53 | 12 | 3 |

### Reconstructed annotation coverage by saved prefix

E1 uses the current reader with one absent historical accounting field. E5 and e5b could not be reconstructed exactly. PLAN rows in annotation_counts.csv are separate from these measured prefixes. Joint dependencies count all interpreted edges, including those on nonswap tasks.

| Branch | Point | Views | Pairs used | Typed rows | Edges | Edges × competitors | Swaps | Swap edges |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| joint-f1 | e01-002053 | 2053 | 213 | 659 | 79 | 1899 | 234 | 0 |
| joint-f1 | e01-004101 | 4101 | 448 | 1309 | 187 | 4548 | 441 | 0 |
| joint-f1 | e01-006150 | 6150 | 690 | 1985 | 294 | 7119 | 684 | 0 |
| joint-f1 | e01-008198 | 8198 | 900 | 2635 | 390 | 9554 | 922 | 0 |
| joint-f1 | e01-010248 | 10248 | 1095 | 3273 | 468 | 11625 | 1150 | 0 |
| joint-f1 | e01-012301 | 12301 | 1266 | 3885 | 526 | 12520 | 1374 | 0 |
| joint-f1 | e01-014356 | 14356 | 1446 | 4553 | 614 | 14389 | 1578 | 0 |
| joint-e8 | e01-002049 | 2049 | 182 | 743 | 95 | 2293 | 0 | 0 |
| joint-e8 | e01-004098 | 4098 | 393 | 1485 | 213 | 5204 | 0 | 0 |
| joint-e8 | e01-006148 | 6148 | 584 | 2235 | 332 | 8036 | 0 | 0 |
| joint-e8 | e01-008198 | 8198 | 755 | 2974 | 434 | 10633 | 0 | 0 |
| joint-e8 | e01-010248 | 10248 | 906 | 3664 | 511 | 12337 | 0 | 0 |
| joint-e8 | e01-012298 | 12298 | 1052 | 4363 | 586 | 13767 | 0 | 0 |
| joint-e8 | e01-014352 | 14352 | 1199 | 5082 | 660 | 15441 | 0 | 0 |
| joint-e8 | e01-016407 | 16407 | 1326 | 5832 | 720 | 16906 | 0 | 0 |
| joint-e8 | e01-018458 | 18458 | 1436 | 6558 | 783 | 18403 | 0 | 0 |
| joint-e8 | e01-020510 | 20510 | 1536 | 7290 | 850 | 19859 | 0 | 0 |
| joint-e8 | e01-022558 | 22558 | 1625 | 7988 | 906 | 21096 | 0 | 0 |
| joint-e8 | e01-024610 | 24610 | 1697 | 8691 | 956 | 22429 | 0 | 0 |
| joint-e8 | e01-026658 | 26658 | 1766 | 9391 | 1014 | 23807 | 0 | 0 |
| joint-e8 | e01-028711 | 28711 | 1826 | 10094 | 1060 | 24857 | 0 | 0 |
| joint-e8 | e01-030759 | 30759 | 1882 | 10779 | 1090 | 25667 | 0 | 0 |
| joint-e8 | e01-032812 | 32812 | 1912 | 11494 | 1127 | 26666 | 0 | 0 |
| joint-e8 | e01-034862 | 34862 | 1926 | 12191 | 1157 | 27480 | 0 | 0 |
| joint-e8 | e01 | 35287 | 1926 | 12329 | 1167 | 27723 | 0 | 0 |
| joint-e7 | e01-002051 | 2051 | 183 | 750 | 96 | 2321 | 0 | 0 |
| joint-e7 | e01-004105 | 4105 | 399 | 1506 | 215 | 5252 | 0 | 0 |
| joint-e7 | e01-006156 | 6156 | 588 | 2255 | 335 | 8139 | 0 | 0 |
| joint-e6 | e01-002048 | 2048 | 205 | 807 | 101 | 2433 | 0 | 0 |
| joint-e6 | e01-004098 | 4098 | 434 | 1636 | 237 | 5783 | 0 | 0 |
| joint-e6 | e01-006153 | 6153 | 636 | 2465 | 367 | 8908 | 0 | 0 |
| joint-e6 | e01-008207 | 8207 | 818 | 3263 | 464 | 11506 | 0 | 0 |
| joint-e6 | e01-010257 | 10257 | 985 | 4047 | 542 | 12949 | 0 | 0 |
| joint-e6 | e01-012311 | 12311 | 1141 | 4828 | 638 | 14948 | 0 | 0 |
| joint-e6 | e01-014362 | 14362 | 1308 | 5657 | 707 | 16593 | 0 | 0 |
| joint-e6 | e01-016410 | 16410 | 1426 | 6478 | 775 | 18167 | 0 | 0 |
| joint-e5c | e01-002048 | 2048 | 233 | 901 | 114 | 2814 | 0 | 0 |
| joint-e5c | e01-004101 | 4101 | 484 | 1795 | 264 | 6468 | 0 | 0 |
| joint-e5c | e01-006152 | 6152 | 707 | 2713 | 401 | 9875 | 0 | 0 |
| joint-e5c | e01-008203 | 8203 | 892 | 3601 | 502 | 12149 | 0 | 0 |
| joint-e5c | e01-010254 | 10254 | 1071 | 4458 | 600 | 14040 | 0 | 0 |
| joint-e4 | e01-002052 | 2052 | 269 | 1057 | 132 | 3227 | 0 | 0 |
| joint-e4 | e01-004106 | 4106 | 545 | 2140 | 314 | 7626 | 0 | 0 |
| joint-e4 | e01-006161 | 6161 | 779 | 3208 | 456 | 11220 | 0 | 0 |
| joint-e4 | e01-008210 | 8210 | 993 | 4238 | 571 | 13514 | 0 | 0 |
| joint-e4 | e01-010264 | 10264 | 1195 | 5286 | 676 | 15952 | 0 | 0 |
| joint-e4 | e01-012314 | 12314 | 1375 | 6391 | 766 | 17917 | 0 | 0 |
| joint-e4 | e01-014366 | 14366 | 1514 | 7484 | 858 | 19951 | 0 | 0 |
| joint-e4 | e01-016420 | 16420 | 1627 | 8535 | 944 | 22140 | 0 | 0 |
| joint-e4 | e01-018475 | 18475 | 1729 | 9607 | 1032 | 24284 | 0 | 0 |
| joint-e4 | e01-020523 | 20523 | 1813 | 10665 | 1086 | 25584 | 0 | 0 |
| joint-e4 | e01-022576 | 22576 | 1862 | 11709 | 1139 | 27033 | 0 | 0 |
| joint-e4 | e01 | 23758 | 1869 | 12329 | 1167 | 27723 | 0 | 0 |
| joint-e3 | e01-002052 | 2052 | 269 | 1057 | 132 | 3227 | 0 | 0 |
| joint-e3 | e01-004106 | 4106 | 545 | 2140 | 314 | 7626 | 0 | 0 |
| joint-e3 | e01-006161 | 6161 | 779 | 3208 | 456 | 11220 | 0 | 0 |
| joint-e3 | e01-008210 | 8210 | 993 | 4238 | 571 | 13514 | 0 | 0 |
| joint-e3 | e01-010264 | 10264 | 1195 | 5286 | 676 | 15952 | 0 | 0 |
| joint-e3 | e01-012314 | 12314 | 1375 | 6391 | 766 | 17917 | 0 | 0 |
| joint-e3 | e01-014366 | 14366 | 1514 | 7484 | 858 | 19951 | 0 | 0 |
| joint-e3 | e01-016420 | 16420 | 1627 | 8535 | 944 | 22140 | 0 | 0 |
| joint-e3 | e01-018475 | 18475 | 1729 | 9607 | 1032 | 24284 | 0 | 0 |
| joint-e3 | e01-020523 | 20523 | 1813 | 10665 | 1086 | 25584 | 0 | 0 |
| joint-e3 | e01-022576 | 22576 | 1862 | 11709 | 1139 | 27033 | 0 | 0 |
| joint-e3 | e01 | 23758 | 1869 | 12329 | 1167 | 27723 | 0 | 0 |
| joint-e2 | e01-002053 | 2053 | 294 | 1163 | 149 | 3533 | 0 | 0 |
| joint-e2 | e01-004107 | 4107 | 595 | 2355 | 350 | 8522 | 0 | 0 |
| joint-e2 | e01-006157 | 6157 | 847 | 3523 | 489 | 11901 | 0 | 0 |
| joint-e2 | e01-008208 | 8208 | 1079 | 4668 | 629 | 14826 | 0 | 0 |
| joint-e1 | e01-002048 | 2048 | 252 | 1275 | 160 | 2725 | 0 | 0 |
| joint-e1 | e01-004097 | 4097 | 493 | 2548 | 339 | 5736 | 0 | 0 |
| joint-e1 | e01-006151 | 6151 | 684 | 3800 | 458 | 7304 | 0 | 0 |
| joint-e1 | e01-008202 | 8202 | 872 | 5083 | 566 | 9020 | 0 | 0 |

<a id="coverage"></a>

## Coverage and limits of the record

In this section, the original evidence directory is outputs/history-evidence-20261220. The interrupted independent audit was superseded by this history. Its records support this document, with no claim that the planned independent audit package was completed. The original local ledger records the stop. The worker already running on entry finished pass 32 at 14:35:57 IST on 20 December 2026. It exited normally. The coordinator and its waiting wrapper were suspended. Do not resume them on restore.

| Unit | Count | How to use it |
|---|---:|---|
| Local Git commits including reflog reachability | 30 | Dates, IDs and subjects in commits.csv |
| Historical source path/blob versions | 648 | git_tree.csv retains every commit containing each path and blob |
| Current first-party script paths | 871 | 302 under outputs, 268 research, 157 scripts, 70 src, 61 tests, 11 temporary, two transfer |
| Unique source texts after CRLF normalization | 906 | 847 in current files, 59 additional historical versions. 902 Python syntax trees and four textual launch scripts |
| Symbol spans | 5,990 | Function and class line ranges and AST fingerprints in structures.csv |
| Report versions | 193 | 309 path/revision entries including alias copies |
| Broad training candidates | 321 | 96 with update, fit or derivative markers. Tests and diagnostics included. Candidate counts are not training counts |
| Material historical implementation families | 92 | 88 source-supported families and four documented-only under the taxonomy in 12. A source-supported family may lack one exact training snapshot |
| Distinct training protocols | 61 | 58 source-supported T and three documentation-only H. Thirty R retrieval, inference or diagnostic families, one D documentation-only teacher procedure. Four P proposals or incomplete extensions excluded |
| Inventory entries | 1,156 | 351 study, plan, stream, replay and artifact records plus 805 saved-point receipts. Counts overlap and do not imply 1,156 independent experiments |
| Result and archival evidence entries | 24,731 | Derived outcomes and native reports. Do not sum these rows as trials |

The historical family count is an explicit engineering classification. It groups identical computations across seeds and captures changes in inputs, training signal, coverage or decision procedure. It does not count every depth, hidden width, step, search cell or checkpoint as a separate algorithm. Protocols can share objectives. The four documentation-only groups are the teacher wrapper evaluation, projected preservation, projected exact and focused deep reply extension. The base deep model survives. Missing subvariants can exist inside source-supported families. The exact historical invocation count is unknowable from this checkout.

The numbered reconciliation has 65 slots including gaps. The rest comprises 72 method or proposal records beyond the first 24 retrieval families, 56 configuration plans, 16 controlled streams, six feasibility streams, 43 route logs, 30 necessity artifacts, 49 development artifacts, 14 investigations and 805 saved points. In 14 related source IDs identify the implementation family, not proof that each listed revision executed. Multiple IDs can refer to predecessors, matching archive copies or related code. Use code_pins.csv when a byte identity is known. Native report rows in 11 and the separate report indexes preserve finer ablations and negative results inside these studies.

### Inventory before interpretation

1. Enumerated local branches, tracking references, tags, stash references, reflog tips and worktrees. One worktree. main, origin/main and origin/HEAD point at the same tip. Two distinct reflog tips, no additional tag, stash or branch. Full read-only Git object check reported no unreachable objects. No remote fetch. Walked the trees of all 30 commits with path, blob and size, reading unique source and report versions by blob. This preserves a renamed file and catches a replacement without relying on diff rename heuristics. One vanished script path, scripts/checkpoint4_local/custodian.py, survives in Git. Historic variants of memory, experimental, assembly, selection, context models, binding live/fullscale and scale supervision survive even when the path persists.
2. Indexed 63,160 local nonprivate file entries, including ignored and untracked research. Matched two migration inventories against current paths and Git. Directory classes include source, tests, configurations, migration utilities, generated studies, setup, caches and outputs. The artifact index deliberately masks closed, private-adjacent and dependency/cache paths. Metadata-only means no content claim. The private key archive, environment values, credentials, protected binary, protected confirmation, 100 unseen, 76 reserved and sealed independent material are outside the audit. Open 51-question natural development data are a different population.
3. Verified all 11 nonprivate migration archive digests and streamed their member inventories without restoring anything. All compared source and report members matched indexed material. The old removal manifest lists files never transferred. An absent file in an old manifest is not necessarily a deletion from the current machine. See migration_leads.csv for filename-only leads. A same-named survivor does not establish content identity.
4. Parsed Python syntax trees, compared code structure, scanned named behaviors including gradient updates, masks, relation and role functions, retrieval and delivery. Full non-test source blocks with provenance are in 13. Some custody scripts, test modules and protected-specific tools are indexed without redistribution. No test suite was run because some tests train or invoke inference. Static inspection and saved outputs have different evidentiary force. Not every automatically scanned line was individually interpreted.
5. Extracted 37,327 numeric nodes from 1,916 files. Inspected configuration, state, training and execution evidence separately. The reported_tables and reported_values indexes retain historical wording, partial lines and duplicates with revision and line number. These are leads and contemporaneous records. They can disagree with later amendments. Native tables in 11 preserve their own definitions when a common denominator cannot be established.
6. Reconstructed the available joint training rosters and masks using the actual deterministic data functions without constructing models. Recomputed 452 pass outcomes, matched batch order by seed, checked payload hashes, parent chains and all 32 surviving rolling files. Cross-checked arm-specific assignments. Recomputed windows, paired field admissions and aggregate production-style delivery from open historical records. Independent verification code is bundled. No new forward passes or gradients were measured.

### Missing source leads after the migration

The old manifests and local Git inventory together identify 1,473 absent script paths. One vanished custodian script survives through Git. After excluding 1,306 Python runtime or representation-tool paths there are 166 remaining absent migration script paths. This number is unrelated to the 1,306 value-swap endpoints. The original path and byte-count manifests do not include source digests. migration_leads.csv separates these leads from confirmed blob matches.

* The setup archive list names 57 paths in a snapshot labeled e53d398. All 57 map to a source path at that commit. Fifty-six have a byte-size match. The assembly.py snapshot was listed at 4,534 bytes against 4,413 in Git. The Git version has exactly 121 LF endings, so CRLF conversion explains the size difference mathematically without proving identity.
* There are 48 takeover scripts and 11 frozen snapshots missing under development outputs. Eight takeover files and three frozen files have a basename and size candidate. None of these name and size matches alone certifies the executed code.
* The other 50 include 13 deep-encoder scripts, eight grounding-teacher utilities, six teacher qualification scripts, nine setup scripts, four requirement-binding shell drivers, and ten retrospective or runner scripts from iterations 32, 45, 46 and 53. This includes iteration 32 replay_audit.py. Reports survive for those numbered studies. Iterations 34 and 36 describe retrospective analyses, and iteration 40 explicitly stopped before fitting. No independent stage-specific script for those three was located. None of these missing paths is counted as a distinct trained model from its filename.

### Second coverage pass and discrepancies

* All current source paths and historical blobs were independently reconciled to the source ledger. Every detected update/derivative candidate has a family mapping or is the requirement regression test. Exact equality of source bytes was supported for 87 of 96 plan references. e1–e4 each lack the exact joint renderer and trainer, e5 the trainer. The shared binding score and other modules survive. Current implementation plus archival plans are the best reconstruction for these differences.
* e1 lacks the later certified_exclusions_added accounting field. It was absent from the plan, with no certificate supplied. e5 and e5b point to xconv-fit.json, which is missing. The original receipt specifies 2,497 rows, 57 pairs and SHA256 84ee008888fe0c39e7ce34a9da174d59d2dca6e89cf814db62c89c45a719bf2b. The different fit2 file cannot stand in for it. All reconstructed prefixes matched saved views, pair counts and update increments. Original swapped cases are separately accounted for in 06.
* Of 1,371 referenced state, graph, head or optimizer digests in the extracted checkpoint records, 439 match a sibling file. 922 have only receipts in the scanned state inventory. Ten further references concern five directories with head.npz but no matching state and graph. These are relative surplus final, e2 6,157, e3 final, e4 final and e5c 10,254. Missing files are not evidence of corrupted weights. Historical model-array inventories do not restore weights.
* The 38 repeated scalar optimizer counters exceed reported updates by 2,902 on 266 surviving states with this offset. The two earlier full stages account for 1,379+1,523. e8 at 32,812 is 16,003 versus 13,101 and f1 at 14,356 is 17,774 versus 14,872. A fresh-moment comparison must specify whether the step was reset. This is an ancestry accounting distinction. No evidence here establishes skipped updates.
* Of 434 original controlled pins, 432 rehashed and two were withheld by the conservative path filter. Two original lock references changed. Their saved originals match, the additive lock has all 52 pins intact, and the diff concerns tuple/list comparison and recovery bookkeeping. Grouping and losses remained unchanged. Across all matched passes the same seed had the same recorded order digest. The masked arm has 21 allowance-list differences but identical exact counts by condition. The pass-20 3/60 statement is durable success, while instantaneous success was 4/60.
* The historical routing ledger records a KeyError when route additions reached an incompatible legacy frame and a later loss of an old candidate when the legacy closure changed. The corrected design isolates the old frame. Other defects included case ID reuse in scaled route examples, line-ending hash changes, a broad term called exactness despite masked positives, incomplete source labels, and store-level ambiguity. The latter affected 42/60 retained and 12/34 parsed harder requests under the reported slot-value uniqueness check. A rival in a shared wave may be a legitimate answer. These observations restrict interpretation of raw label counts. Old one-way links and new typed examples were audited separately.
* The early external data, third-party libraries, private archives and unavailable machines were not re-created. Original Qwen qualification files, projected-gradient probe sources, many removed study outputs and several numbered reports are absent. Results for some historic feasibility controls are documentary only. These limits prevent a complete count of every past run or causal attribution to any one implementation defect.
