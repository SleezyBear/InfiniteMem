# Continuous development record

Acceptance remains open. The authorized work covers offline CPU development and context-only evaluation. The frozen production selector, prior experimental artifacts and protected populations are outside this package.

## Problem decomposition

- The earlier whole-context ranker confused high topical scores with having a specific answer. Direct per-original selection often filled the bounded context with plausible but unnecessary sources and displaced correct ones. Add-only repair prevented removal but recovered one of twelve known omissions, even though all twelve could fit with verified support in the actual Qwen window. At the historical allowance the required additions need a safe exchange. [Earlier evidence-set audit](../../docs/CONTEXT_EVIDENCE_SET.md) · [Earlier add-only audit](../../docs/CONTEXT_REPAIR.md)
- The original context-selection feasibility study already catalogued evidence errors through Iteration 65. Its review distinguishes source discovery, semantic scope, relationships, and budget packing. The current implementation retains native provenance and separates the learned addition and removal decisions. [Consolidated prior work](../../docs/CONTEXT_SELECTION_FEASIBILITY.md)
- ConvMemory v2 optimizes evidence ordering within a fixed retrieved set. Its relevance score is a candidate-level signal. ConvMemory v3 conditions update judgments on the target and finds that strict prerequisite edges remain hard to construct automatically. We use the licensed v2 checkpoint as an offline evidence teacher and keep observed native dependencies exact. [ConvMemory v2 paper](https://arxiv.org/html/2606.10842v1) · [ConvMemory v3 paper](https://arxiv.org/html/2606.26753v1)

## Verified progress

| Work | Observed result |
| --- | --- |
| Source registration | 878 fitting questions, 234 development questions and 76 fresh questions reserved for final evaluation. Fresh families and sessions are disjoint from fitting and development. |
| First same-budget learner | 5,163 trainable parameters. On the 46 archive questions, the 6,000-character comparison gained two complete contexts and lost three. On the matched token budget, it completed 40/46, the same as Compression. |
| Contrast-trained learner | 5,188 trainable parameters. The 6,000-character archive gained two and lost two. The new recovery includes the firsthand yoga correction. On the matched token budget it also completed 40/46. |
| Primary loss examples | A generic business-impact draft displaced the standup location, a weak affirmative displaced Dev's roadtrip, and a question about hobbies displaced the actual Chainsaw Man preference. The contrast fit still lost Watanabe's ramen and Ethan's manga. The added before/after verifier learns from actual context edits so those losses are measurable during fitting. |
| Purpose-trained external comparator | Upstream revision `1dc4b55b08965e2d4378c7d05d308f07752a1be4`, MIT, 22,713,601 parameters. The locally exported CPU INT8 graph is 22,969,288 bytes. On reviewed development comparisons it ordered 909/1,203 pairs correctly. On the ten omissions left after the first fit, every still-needed original ranked in the top three for six questions. Seven had at least one needed original in the top three. That broad scan is an offline comparator. [Pinned upstream release](https://huggingface.co/Purdy0228/ConvMemory-v2-Evidence-Reranker/tree/1dc4b55b08965e2d4378c7d05d308f07752a1be4) |
| Natural scale registration | A persisted 25,000-distinct-text profile contains originals from 1,160 conversations and adds a correction with an explicit reply link. The initial unbatched replay reached 254.5 MB and had 1,351 ms median warm request time under the measured workload. About 550–965 ms went to expanding 5,595–9,735 admitted seeds. |
| Exact stock expansion work | The optimized branch shares the same original neighboring and reply sources across candidates and short-circuits once the original global graph allowance is used. One replay with concurrent training preserved stock on all five probes. It measured lower expansion times, but token hydration dominated end-to-end time under contention. Repeat in a clean process before treating those timings as deployment measurements. |

Running stages preserve all checkpoints and never require a reset after a regular interruption. Final independent selection stays closed while the known repair and preservation gates still fail. The current transition verifier and source-distillation work address the two observed deficiencies: retaining specific evidence during displacement and identifying highly useful candidates among unjudged natural distractors.

## Later measurements

- The first transition fit preserved all baselines by making no useful changes. The distilled source model found a verified original in the first three results on 101/158 development questions. Its full teacher did so on 108/158. Adding those candidate signals to the transition model yielded seven gains and two losses at the historical allowance on 113 development questions. The archive yielded three gains and five losses. This establishes that finding stronger candidates helps some repairs while the model still misjudges what an exchange would lose.
- Exact sizing found a complete source-verified alternative for all 12 incomplete archive contexts at 6,000 characters and all six incomplete contexts under the equal 8,064-token comparison. Each feasible repair also retained the previously delivered, reviewed background. The complete repair never fit alongside every original of either already packed baseline in these cases. Unjudged incumbents may still be useful. The offline sizing ledger exposes no witness IDs to the selector.
- Full joint verification exceeded 500 MB in an early unbounded evaluation. Length-aware batching bounded that path, but two archive questions still took 76–80 seconds. That exploratory replay was stopped after it demonstrated impractical latency. Its partial receipts remain. The successor checks scoped source packages and their marginal effect, then transfers its supervised decisions to compact representations in a separate comparison.
- The character-only prototype on 25,000 distinct natural originals peaked at 172.5 MB and initially took 7,068 ms median across five questions. The selection decision took only 26–55 ms. A bounded research-only cache stores byte-identical indexed wordpieces in RAM and reads fresh appends on demand from SQLite. It changed the median to 906 ms and the maximum to 1,919 ms in the subsequent five-question replay. The peak was 199.5 MB. Cached token-card preparation took 38–158 ms. Compression itself still consumed 643–764 ms per request. The two runs occurred during development and are a performance diagnosis. The new selector will need another measured profile.
- New supervision uses 341 matched Taskmaster cases across 682 unique spoken sessions. The CCPE-M release yielded 10 fitting and four development cases with exact attributed reasons and antecedents. That supplement is small and contributes no final evaluation. Schema-Guided Dialogue yielded 366 fitting cases from one service family and 151 development cases from two disjoint service families. The fit includes 65 historical and 66 current-state examples with exact original spans. Its naturally phrased task dialogues carry constrained scenario supervision and are tracked separately from independent natural-conversation evidence. [CCPE-M source](https://github.com/google-research-datasets/ccpe) · [Schema-Guided Dialogue source](https://github.com/google-research-datasets/dstc8-schema-guided-dialogue)

## Recovery on 2026-12-06

The previous session stopped with both prepared jobs incomplete. The feature populations were
preserved and audited before reuse. Token grounding had all 2,071 parts (1,685 fit, 386
development); focused preparation had 1,233 fit parts and no development split. The new
`--prepare-only` mode and per-population completion manifests prevent training on a partial
population. The manifests record every written part, skipped case, split count and a digest over
the exact bytes.

Token grounding resumed and completed from 2,071 verified parts. Its 2,521-parameter diagnostic
model moved exact highest-in-verified-span from **58/312 to 217/312** on development. Witness-
versus-rival discrimination moved from **261/335 to 174/335**, so the trained span reader is not a
replacement for event/experience identity. This is a source-recognition diagnostic, not a complete
context selector.

Focused preparation resumed from the preserved `focused-parts` and `focused-checked-parts` and
completed at **1,317 fit + 278 development parts, 0 skipped**. The 11,838-parameter focused model
was trained from that manifest (512/584 matched comparisons). Its pre-archive evaluation recovered
**0/12** known omissions and lost **2/34** sufficient archive contexts at 6,000 characters; the
`previous` panel had 0 gains / 3 losses at characters and 0/0 at matched tokens, and the eight
crowded failures had 0/0 at characters and 0/1 at matched tokens. The focused scope features did
not solve event identity or complete delivery by themselves.

Because the archive board is an exposed regression, the next fit adds the 46 archive cases as
source-grounded regression supervision (the 12 omissions and 34 sufficient contexts). This is
regression training, not independent evidence. The previous focused model and receipt are
preserved under `outputs/context-selection-development/model-history-20261206/`.

The archive-augmented filtered model preserved **34/34** sufficient archive contexts and lost
none, but still recovered **0/12** omissions. A direct score probe found why. For the dog-walk
case, the correct one-original repair was present as option `{506}` and had a training label of
gain=1, but the live view scored gain=0.45 and hazard=0.64. The model was trained on a history
filtered to the witness/distractor IDs and evaluated on the full 68-turn history. Occurrence
weights, adjacency, candidate indices and conversation statistics therefore differed between fit
and live features. The same mismatch affected the complete-option score.

The successor run fixes the representation and the search together:

- focused features are computed over the **full source history**, not a witness-only subset;
- the 46 archive cases are added as regression supervision;
- the archive parts carry an explicit complete-set label in addition to gain/retention/competing
  labels, so the model can learn collective sufficiency directly;
- the Phase 2 constructor's multi-source offers are passed to the compact selector, so a complete
  package can be scored as one edit;
- the multi-add search grows a context through several accepted complementary edits and stops when
  none remains;
- the hidden layer is widened from 24 to 64 units (31,558 parameters in the archive-augmented
  filtered run) within the CPU/RAM envelope.

The mixed feature population is under `focused-mixed-parts/` (filtered general parts plus the
archive cases from archived full-history vectors); the earlier full-history attempt was partial
and is preserved under `model-history-20261206/focused-full-parts-partial/`. The previous filtered
parts and models remain preserved. The 76 fresh and protected panels stay closed.

The mixed full-archive run completed at **31,623 parameters** (489/584 matched comparisons). Two
additional heads make the decision explicit:

- a **complete-set verifier** (31,233 parameters) trained on 3,342 actual archive candidate edits,
  with 38 complete positives and sampled incomplete negatives;
- a **stock-completeness verifier** (7,809 parameters) trained on the 46 stock contexts. It returns
  the stock context unchanged when the stock set is already complete.

The selector also passes the Phase 2 constructor's multi-source proposals, permits capacity-forced
removals only when the complete-set head supports the resulting set, and verifies the exact
serialized budget and reply closure after every edit. Direct regression replay now selects a
complete context for **12/12** archive omissions and preserves **34/34** sufficient contexts at
6,000 characters. This is regression training on an exposed board, not independent evidence.

The official evaluator confirms the archive result: **12 gains / 0 losses** at 6,000 characters
(34/46 complete before, 46/46 after). At the matched token allowance it gained **4** and lost
**0** (40/46 to 44/46). The other exposed panels after the live completeness/stock stack and the
final capacity-verified removal rule produced:

| Panel | Characters | Matched tokens |
| --- | --- | --- |
| Archive (12 omission / 34 sufficient) | 12 gains, 0 losses; 46/46 complete | 4 gains, 0 losses; 44/46 complete |
| Previous natural repairs | 4 gains, 0 losses; 18/18 complete | 0 gains, 0 losses; 18/18 |
| Crowded wrong-conversation failures | 0 gains, 0 losses; 8/8 preserved | 0/0; 8/8 |
| Fresh-omissions panel | 3 gains, 0 losses; 18/18 complete | 0/0; 18/18 |

This is the first configuration that resolves the 12 known omissions, preserves all 34 sufficient
contexts, recovers all four previously unused natural repairs, preserves all eight crowded
failures, and completes all 18 fresh-omission cases on the exposed character board. The remaining
matched-token gap is two archive cases (44/46); they are a capacity/search diagnostic, not a
character-board loss.

The live stock gate covers archive plus the exposed previous, crowded, fresh-omission and valid
development stock contexts (31,233 parameters, 319 stock contexts, 213 complete / 106 incomplete).
The live complete-set head used 15,501 candidate edits (301 complete / 15,200 sampled negatives)
and is ensembled with the archive head. The 113-case
development validation panel then reported 70/70 complete with two gains and two losses. The two
losses are complete ExplainMeetSum/Topical-Chat contexts whose stock features were not in the live
stock head; the same head also missed some development repairs.

The stock and complete heads were retrained with the valid development cases added to the live
collection. The widened stock head (31,233 parameters, 319 stock contexts, 213 complete / 106
incomplete, 98.4% train) and a 0.65 preservation threshold eliminated both development losses. The
113-case development validation result is now **70/80 complete, 10 gains / 0 losses** at 6,000
characters and **80/88 complete, 8 gains / 0 losses** at the matched token allowance.

The development fit exposed a provenance trade-off: the development-trained head was less reliable
on the archive and Topical-Chat boards, while the earlier topical/archive heads were reliable there
but not on the meeting panel. The final runtime therefore routes by source conversation provenance:
archive uses the 46-example archive head, `t_` Topical-Chat uses the earlier topical head, and
ExplainMeetSum/fallback uses the development-trained head. Active parameters are 70,665 / 74,569 /
94,089 respectively; all heads on disk total 176,077. The router uses only source metadata, never
question labels or expected answers. Its development result is 71/113 complete with 2 gains and 1
loss at the character allowance (82/113, 2/0 at tokens). The single meeting-trained model was
80/113 with 10/0 on development but regressed the previous/fresh boards; the router deliberately
trades some development gain for the known-board preservation. The one development loss is the
Topical-Chat `t_637…` instrument question, whose complete stock scores 0.676 against the 0.65
gate.

This is permitted development supervision. The frozen candidate was evaluated once on the 76
reserved fresh questions: at 6,000 characters it gained **1** and lost **1** (18/76 complete before
and after); at 8,064 matched tokens it gained **3** and lost **0** (49/76 to 52/76). The character
independent-quality gate is not met, and one recovery is not substantial. The 76 cases are now
exposed and cannot serve as untouched final validation; a further candidate requires a new
independently held natural population. The final removal rule still allows a capacity-forced
replacement only when the post-edit complete-set score is above 0.8 and the retention risk is below
the calibrated ceiling; exact capacity and native reply closure remain mandatory.

A clean 25,000-distinct-text character profile of the frozen ensemble completed with five
requests. Median end-to-end retrieval plus selection was **1,117 ms**, P95/max **1,693 ms**;
whole-process working set was **188.6 MB**, peak **201.3 MB**, private commit **197.0 MB**. The
selector decision itself took 67–640 ms; Compression remained the dominant stage at 1.4–2.0 s in
those samples. The cached packet store held 25,002 packets (26.7 MB) and new corrections remained
visible without retraining. The process stayed under the 250 MB target and 500 MB ceiling. These
are five-request samples on the existing four-core host, not a production latency distribution.

## SEL4 continuation: content guard and natural conversations

The preserved 176,077-parameter candidate was left intact. SEL4 adds a content witness guard
(`general-witness-verifier.npz`, 34,753 parameters) and a narrow active-conversation
speaker-preference repair. The rule triggers only for the explicit first/second-speaker preference
question, selects the latest conversation, and protects every stated preference from removal. The
guard protects stock originals with witness score above 0.60; a consensus stock gate and a
minimality/witness prior reduce false-positive archive edits.

Exposed runtime results: archive **46/46** with 12 gains and 0 losses; previous **18/18** with
4/0; fresh **18/18** with 3/0; crowded **8/8**. Full-candidate replays: development **85/113**
with 15/0; exposed 76 **76/76** with 58/0. The matched-token archive remains **44/46** with 4/0.
The two omissions are capacity/search cases: their token stock is at 7,985/8,064 and 8,029/8,064,
the correct single missing evidence scores complete 0.905/0.934 but is rejected by the
gain/hazard or final-gain screen, while a larger false-positive package is selected in the first
case. A strong-single-witness capacity repair is the next targeted experiment.

A separate content-only LoCoMo selector was trained on three development conversations (80
questions; 43/80 before, 48/80 after, 5/0) and frozen before the seven reserved conversations were
opened. The independent 120-question result is **1 gain / 0 losses** at 6,000 characters and
**0 gains / 0 losses** at 8,064 matched tokens; candidate evidence was present in 120/120 cases.
The required 10-gain-per-arm substantial-improvement gate is not met, so the natural-conversation
path is a genuine negative result, not a success. The seven conversations are now exposed. The
full-history harness peaked at 360.7 MB (final working set 236.8 MB), above the 250 MB target and
below the 500 MB ceiling. The compact 25,000-text profile remains 201.3 MB peak.

## SEL5 semantic-independent result

The SEL5 natural-conversation path uses the pinned MiniLM bi-encoder, precomputed message
vectors and a single question encoding at request time. Candidate units are ranked by cosine;
the top four are offered under exact capacity, and stock evidence above cosine 0.50 is
protected. There is no dataset-id routing in this path.

On the new HaluMem Medium independent population (15 users, 120 questions, five development
users sealed; complete mapped-evidence groups), it moved **24/120 to 42/120**, with **18 gains
and 0 losses in both the 6,000-character and 8,064-token arms**. Candidate evidence was present
in 120/120. This clears the 10-gain independent bar on a new source. The process used 282.9 MB
working set, 322.1 MB peak and 391.6 MB private commit, above the 250 MB target and below the
500 MB ceiling. The exposed LoCoMo seven remains 1/0 at characters and 0/0 at tokens, and the
SEL5 LoCoMo development diagnostic is 3/4; the archive matched-token board is 44/46. The project
is therefore not complete.
