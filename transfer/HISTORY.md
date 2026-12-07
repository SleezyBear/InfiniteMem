# InfiniteMem historical findings and gaps

Reconstructed on 2026-12-06 from the numbered reports, the consolidated feasibility review,
the dedicated-selector reports, the training receipts, and the surviving output ledgers. The
previous transfer wrote this file as 17,032 NUL bytes; the content below is a new synthesis, not
a recovered copy. Where a report or ledger is missing, the gap is stated rather than filled by
inference.

## Reading guide

- The numbered reports under [`docs/`](../docs) are the authority for each iteration's protocol,
  tables, units and adverse results.
- [`iterations.md`](iterations.md) and [`iterations.json`](iterations.json) map every iteration to
  its report, implementation and local artifact roots. Iterations 4, 15, 16, 25 and 26 have no
  standalone report in this checkout; iterations 1–3 are documented in the [project README](../README.md).
- The consolidated review in [`CONTEXT_SELECTION_FEASIBILITY.md`](../docs/CONTEXT_SELECTION_FEASIBILITY.md)
  is the shortest complete account of why the selection problem remains hard.
- [`MODELS.md`](MODELS.md) lists the dedicated model artifacts and exact stored parameter counts.
- [`CASES.md`](CASES.md) is the case-navigation guide.
- [`DATA.md`](DATA.md) records the dataset inventory, licenses and custody boundaries.
- [`INTERRUPTION.md`](INTERRUPTION.md) records the unfinished 2026-12-06 work.
- [`VERIFICATION.md`](VERIFICATION.md) records what was checked during this reconstruction and what
  remains unavailable.

## Phase 1 — scaffold and early retrieval, Iterations 1–7

The first phase established the immutable source store, SQLite FTS5 retrieval, two-seed BM25
selection, reply and adjacency expansion, whole-bundle assembly, the 6,000-character payload,
and the inference guard. It then tested anchors, associations, semantic recall, external
benchmarks, wider BM25, matched graph expansion and packing.

- **1–3:** SQLite originals, FTS5, BM25, anchors, continuation-cue associations, MiniLM semantic
  candidates and combined policies. These components remain the production baseline.
- **4:** External benchmark acquisition and the beginning of isolated evidence evaluation;
  no standalone report survives.
- **5:** BM25-protected Combined experiment, LoCoMo results and the LongMemEval chronology audit.
- **6:** Wider BM25, matched graph expansion and additive hybrid retrieval under one budget.
- **7:** Whole-bundle versus reply-aware packing on identical retrieval results.

The early work established that lexical retrieval is a strong, cheap discovery channel, but that
topical relatedness does not establish that a turn contains the requested information. Seed count
and whole-bundle cost compete with recall.

## Phase 2 — Checkpoints 1–4, Iterations 8–14

This phase converted the scaffold into a reproducible benchmark program with sealed populations,
frozen policies, resumable runners and answer-level checks.

- **8:** Checkpoint 1 and the external population program; later Checkpoints 2 and 3 isolated
  admission, final filtering and context crowding. The report is the largest surviving record.
- **9:** Independent threshold-based retrieval and grouped validation; no cross-encoder was adopted.
- **10:** Adaptive admission, weak-vote fusion and the large-history ceiling. Score blocks and
  broad same-score candidates limited discrimination.
- **11:** Residual admission and priority experiments; priority changes affected expansion and
  packing more than recovery.
- **12:** Corrected Compression with weak-vote rescue and Tiered fallback. It became the frozen
  candidate for Checkpoint 4, but the packer still restarted from an empty selection after
  whole-bundle omissions.
- **13:** Strict no-memory diagnosis and four rescued-but-unpacked groups.
- **14:** Remaining evidence losses, packing ablations and independent-validation readiness.

The durable findings were separation of retrieval from delivery, the value of explicit provenance,
and the cost of score ties. Admission volume reductions did not remove all-history semantic work,
and no-memory signals overlapped.

## Phase 3 — Feasibility and selective learning, Iterations 15–28

Iterations 15–21 tested request-type and subject rules, exact ties, and the difference between
finding a starting memory and following it to the requested fact. Iterations 22–28 introduced a
small passage cross-encoder, selective gating, QNLI/context assistance, contribution probes and
candidate coverage checks.

- **15–16:** Missing standalone reports; the surviving cross-references support the finding that
  subject and request-type rules confuse topical matches, implicit reference and event identity.
- **17–18:** Subject accuracy and Set A evidence diagnostics; controlled subject matching was not
  sufficient for episode identity.
- **19–20:** Starting-memory and relationship experiments. Following a correct start helped when
  the link was verified, but automatic scoring could not reliably choose the right episode.
- **21:** Score ties and evidence reach; raw scores and exact ties improved some distinctions but
  did not supply a rule for the correct experience.
- **22:** Passage cross-encoder. It recovered some evidence and lost other evidence; the dense
  887-candidate case was expensive and reached a high process peak.
- **23–24:** Selective replay and gating. Gating recognized only one of five full-pool recovery
  opportunities; fresh relevance and RAM were measured separately.
- **25–26:** Missing standalone reports; the adjacent work is covered by the feasibility review.
- **27–28:** MiniLM and QNLI/context assistance comparisons. Topical contamination, weak support
  scores and unstable set judgments persisted.

The central lesson was that individual ranking quality does not establish collective sufficiency.
A high-scoring source can be necessary while the selected set still lacks a fact, reason,
antecedent or attribution.

## Phase 4 — Answer-driven diagnosis and relation experiments, Iterations 29–40

The answer archive separated missed evidence from answering-model interpretation.

- **29:** Pavilion answer experiment and investment decision. The panel was small and fixed.
- **30:** Allowance and changing-information audit. Both change states were found in 111/111
  pools but delivered together in only 79.
- **31:** Relationship experiment and requester feasibility pilot; schema and empty-history
  behavior were verified before live use.
- **32:** Verified links raised both-state delivery from 79/111 to 107/111, with 30 paired group
  gains and zero losses on 157 questions. This is the strongest positive relation result.
- **33:** Automatic link delivery and link accuracy. Some gains came with false links.
- **34:** Negative-link review; prefix collisions and wrong endpoints were identifiable.
- **35:** Reference-triggered links. One delivery gain, no fresh gain and six false links.
- **36:** Assembly audit; whole-bundle omissions and fallback restarts explained many losses.
- **37:** Exchange-first fallback. It completed more exchanges but dropped current AT&T Fiber and
  Royal Canin turns, showing that packing policy can destroy necessary evidence.
- **38:** Reviewed contexts and answer-quality changes under different prompts.
- **39:** Redundancy deprioritization. One acknowledgment removed; zero sufficient contexts restored.
- **40:** Data audit for a learned packing decision.

The recurring pattern: explicit reply links and source-verified relationships are valuable;
automatic similarity, parser rules and traversal regularly confuse different events.

## Phase 5 — Dataset and learning program, Iterations 41–44

This phase built a larger supervised inventory and tested whether a learned selector could replace
hand rules.

- **41:** Dataset expansion and replacement labels. The material included 1,328 definitive targets
  out of 3,244 proposals, but only 33 genuine human–assistant questions; authored distractors
  dominated.
- **42:** Learned replacement with a learning curve. Development completion did not translate into
  reliable delivered contexts.
- **43:** Fixed comparison and failure audit. A larger tree or more unreviewed negatives repeated
  the same failure.
- **44:** 132 fits and 1,408 cells; calibration had three verified natural group recoveries
  available versus an optimistic 26, with 3,571 of 6,447 nonbaseline choices unreviewed. The direct
  learner gained five conversational groups and lost 42, including essential support.

The conclusion was that shallow features and conflicting targets could not learn source-grounded
benefit. More unreviewed negatives were not a substitute for reviewed sufficient sets.

## Phase 6 — Answer archive, joint selection and compact packing, Iterations 45–58

- **45:** 258-question answer archive with frozen conditions and human grades.
- **46:** Contextual contamination pilot; hidden context and condition identity were controlled.
- **47:** Joint coverage. It gained 70 and lost 33 groups against standalone exact ties.
- **48:** Learned packing with strict expansion qualification.
- **49:** Late interaction and graph traversal. Both regressed; ColBERT required a verified
  quantization option on this CPU.
- **50:** Graph audit. None of 114 verified reviewed pairs had a cross-conversation path; plain-text
  relation extraction remained unresolved.
- **51:** Parser experiment. Six development links found; 16/20 other reviewed predictions false.
- **52:** Evidence-unit packing. Protected units changed zero original IDs across 486 cases.
- **53:** Wire representation, compact packing and a prepared answer panel. The implementation
  had broader transient source access than its first report acknowledged; later work used scoped
  archives and registered fixtures.
- **54:** Answer results and packing diagnosis. Reclaimed room often admitted irrelevant messages.
- **55:** Direct-first packing. It recovered 13 known omissions but lost more required groups than
  it gained and lost two reviewed supporting originals.
- **56:** Score-loss diagnosis and the preserved inline-attribution result. Grounded complete
  answers improved 2/7 to 7/7 on the targeted panel.
- **57:** Plateau ordering and weak lexical screening. Diagnostic benefit, no preservation win.
- **58:** Immediate fallback and readable serialization. Compact gains depended on the format;
  the readable serializer did not become a general replacement.

## Phase 7 — Confirmed failures, capacity and context-only repair, Iterations 59–65

- **59:** 258-question answer diagnosis. Found 36 confirmed context failures and 109 sufficient
  and appropriate stock contexts; split causes into direct, update, support/constraint, unknown
  discovery, interference and multichange/provenance.
- **60:** Four approved answer calls and selection failures; seven removal-only recoveries and five
  remaining confirmed failures. Twelve follow-up requests were prepared and not run.
- **61:** Twelve approved calls, conditional correction preservation and packing. Source-reviewed
  reservations restored yoga and Kyoto and strengthened Element Financial provenance.
- **62:** Tentative automatic corrections and context interference. The OneDrive offer added a
  firsthand migration statement; a false sociology match was gated out. Broad automatic linking
  remained unsupported.
- **63:** Answer checks and actual Qwen capacity. The four approved requests established exact
  token accounting and showed that capacity explained some, not all, omissions.
- **64:** Packing against actual Qwen capacity. Three authorized requests; full capacity fixed Mia
  and recovered five more replayed contexts, but left six witnessed omissions and changed nearly
  every previously successful request. Adoption was withheld.
- **65:** Context-only replay. Every missing original was an admitted direct seed; whole-bundle
  omissions caused fallback restarts. Ordinary immediate fallback changed no delivered context.
  The existing tentative correction offer repaired yoga at 6,000 characters and had a separate
  OneDrive example. Broad use remained unsupported.

## The dedicated selector program after Iteration 65

The numbered iterations established the failure inventory. The dedicated program then tried to
learn selection directly. The reports are [`CONTEXT_SELECTION_FEASIBILITY.md`](../docs/CONTEXT_SELECTION_FEASIBILITY.md),
[`CONTEXT_SELECTION_PHASE2.md`](../docs/CONTEXT_SELECTION_PHASE2.md),
[`CONTEXT_SELECTOR_DEVELOPMENT.md`](../docs/CONTEXT_SELECTOR_DEVELOPMENT.md),
[`CONTEXT_QUESTION_INTERACTION.md`](../docs/CONTEXT_QUESTION_INTERACTION.md),
[`CONTEXT_REPRESENTATION.md`](../docs/CONTEXT_REPRESENTATION.md),
[`CONTEXT_EVIDENCE_SET.md`](../docs/CONTEXT_EVIDENCE_SET.md),
[`CONTEXT_REPAIR.md`](../docs/CONTEXT_REPAIR.md), and
[`../research/context_development/DEVELOPMENT.md`](../research/context_development/DEVELOPMENT.md).

| Phase | What was tried | Observed result |
| --- | --- | --- |
| Feasibility | Shared MiniLM encoder, relation and sufficiency heads, exact 6,000-character sets | No reviewed external system met sufficiency, preservation, updates and RAM together. |
| Phase 1 | Pointwise/contrast/relation/coverage heads over cached features | Complete proposal for 1/12 known omissions; selecting it lost 29/34 sufficient contexts. |
| Phase 2 | Question-facet construction, missing-information search, reply closure, set head | Complete proposals for 12/12; guarded selection recovered 0/12 and lost 3/34. |
| Selector | Pooled, structured and matched-pair decisions on 644 training and 194 validation questions | 0/12 recoveries; preservation passed for the primary but independent gains failed. |
| Interaction | Token-level query/source alignment and relative preservation features | 269/270 matched source comparisons but 0/12 complete recoveries; zero fresh gains. |
| Representation | Rank-32 MiniLM final-layer adapter plus collective features | 3/12 recoveries with adapter disabled equally; 12/34 archive preservation losses; 0 gains / 8 losses on crowded fresh. |
| Evidence set | Direct per-original action and stop prediction | 8/46 archive complete, 27 losses; added many plausible but unnecessary sources. |
| Repair | Add-only, token-headroom and action-only controls | One archive recovery with headroom; zero recoveries at 6,000 characters; action-only added thousands of originals. |
| Continuous development | Teacher distillation, transition verifier, compact verifier, scope features, token grounding | Compact: 0/12 archive recoveries, 3 losses. Focused and token-grounding jobs were interrupted before evaluation. |

## Cross-cutting findings

1. **Finding and delivering are separate.** Compression often admitted the needed original, then
   fallback restarted from an empty selection and spent the budget on earlier material.
2. **Collective sufficiency is not individual ranking.** The token-level model reached 269/270
   matched source comparisons but 0/12 complete archive recoveries.
3. **Verified links have real value.** Iteration 32 raised both-state delivery from 79/111 to
   107/111 with 30 paired group gains and zero losses. Automatic similarity and parser links
   regularly confuse events.
4. **Narrow repairs can work.** Iteration 65 repaired yoga at 6,000 characters and found a
   source-grounded OneDrive example. They do not establish broad automatic reliability.
5. **Capacity is real but not sufficient.** All 12 archive omissions have a complete source-verified
   alternative at 6,000 characters if an unjudged incumbent is replaced; all six remaining at
   8,064 tokens fit if an incumbent moves. The selector still chooses the wrong offer.
6. **Preservation is the hard constraint.** Many experimental arms gained a few contexts while
   losing previously sufficient ones. A replacement must preserve necessary facts, reasons,
   attribution, dependencies and essential support, not merely message count.
7. **Event identity is the dominant unresolved problem.** Same-topic donors, same names and
   separate appointments repeatedly win on similarity. The latest compact probe selected an ethics
   discussion for a ramen question and job-search advice for a coffee question.
8. **The runtime can fit the envelope.** Several selector variants peaked around 138–233 MB in
   measured 25,000-message profiles; the offline harness peaks are not deployment peaks. The
   remaining question is functional quality plus realistic unique-text latency.
9. **New information is visible without retraining.** Compression and the experimental companions
   delivered an appended correction in 28/28–42/42 probes. Standalone learned delivery sometimes
   returned empty contexts, so the companion path, not the standalone policy, established this.
10. **Evaluation custody matters.** Iteration 53–54 found that a legacy loader transiently decoded
    mixed release records before filtering. Later work used scoped archives and registered
    fixtures. The 76 reserved fresh questions and protected Set B remain outside development.

## Gaps and limits

- No accepted dedicated selector exists. The production default remains two-seed BM25 with
  whole-bundle assembly.
- The 12 known omissions and 34 sufficient archive contexts are the binary regression board. The
  eight crowded wrong-conversation failures and four previously unused natural repairs remain
  required regressions.
- The 76 reserved fresh questions and protected held-out panels have not been used for model
  selection. They cannot support a final claim until a candidate is frozen.
- Natural supervision for corrections, cancellations, endorsement, ambiguity and long-distance
  support remains sparse. Authored templates dominate some categories.
- The full 25,000-unique-text workload was not measured for every selector; several profiles reused
  384 distinct texts under separate IDs.
- Iterations 4, 15, 16, 25 and 26 lack standalone reports. No unique result is attributed to those
  missing reports in this reconstruction.
- `outputs/iteration36/results.json` and `case-ledger.json`, and
  `outputs/context-selection-repair/previous-results.json`, are named by the transfer case index but
  are not present in the checkout. See [`VERIFICATION.md`](VERIFICATION.md).

## Current status

The compact model alone recovered none of the 12 archive omissions. The 2026-12-06
completeness-guided stack changes the result on the exposed board:

- archive: **12/12 gains and 34/34 preservation** at 6,000 characters; matched tokens 4 gains /
  0 losses (44/46 complete);
- previously unused natural repairs: **4/4** recovered, no losses;
- crowded wrong-conversation failures: **8/8** preserved;
- fresh omissions: **3/3** recovered, 18/18 complete.

The runtime uses a focused selector (31,623 trainable dense parameters), three provenance-specific
complete-set heads (31,233 each), and three stock-completeness gates (7,809/11,713/31,233). All
heads on disk total **176,077** trainable dense parameters; the router activates at most 94,089
for a request. The archive complete head and the live complete head are combined by an elementwise
maximum. Exact serialized capacity and native reply closure are enforced after every edit.

This is regression performance on exposed data, not independent validation. The frozen candidate
was evaluated once on the 76 reserved questions: 1 gain / 1 loss at 6,000 characters and 3 gains /
0 losses at 8,064 matched tokens. The character independent-quality gate is not met, and one
recovery is not substantial; the 76 cases are now exposed. The 25,000-distinct-text profile stayed
within RAM (201.3 MB peak) at a 1,117 ms median. The remaining technical diagnostics are the two
archive cases still incomplete at the 8,064-token allowance and the independent character-budget
loss. See [`MODELS.md`](MODELS.md), [`FINAL_FREEZE.md`](FINAL_FREEZE.md) and
[`INTERRUPTION.md`](INTERRUPTION.md).

## SEL4 continuation

A later 2026-12-06 continuation added a content witness guard and an explicit active-conversation
speaker-preference repair while preserving the 176,077-parameter candidate. Exposed regression
results improved to archive 46/46 (12/0), previous 18/18 (4/0), fresh 18/18 (3/0), crowded 8/8,
development full-candidate replay 85/113 (15/0) and the exposed 76 replay 76/76 (58/0). These are
exposed results. A separate LoCoMo natural-conversation selector was trained on three development
conversations and frozen; on 120 questions from seven reserved conversations it gained 1 and lost 0
at 6,000 characters and gained 0 and lost 0 at 8,064 matched tokens. The required 10-gain
substantial-improvement gate is not met, with zero losses; the seven conversations are now exposed.
The two archive token-arm omissions remain capacity/search diagnostics. See [`SEL4.md`](SEL4.md).
