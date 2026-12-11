# InfiniteMem - Current Progress Report

**Audit date:** 2026-12-08 (Pacific time), 19:17 local
**Repository:** `C:\Users\apple\Desktop\Projects\InfiniteMem`
**Git HEAD:** `692d5c8c032a07e92e551e7afc33d8d1cec12d8f` (`handing off`)
**Working tree:** 18 modified tracked files, 67 untracked files, 0 staged, no later commit
**Status:** **Not qualified. No selector is accepted. Production is unchanged. The current candidate is unfrozen. The next independent population remains sealed.**

This report supersedes the 2026-12-07 revision. The prior file is preserved at
`transfer/PRIOR_CURRENT_PROGRESS_REPORT_2026-12-07.md`. It is historical and does not describe
the current state.

---

## Latest verified state

| Item | Current finding |
| --- | --- |
| Latest source configuration | Uncommitted working tree at HEAD `692d5c8`; latest source write `research/context_development/replacement_alignment.py` at 17:09; latest implementation block is the fitted-reconciliation + post-selection retention runtime in `research/context_development/live_continuation.py`, `continuation_evidence.py`, `semantic_completion.py`, `semantic_reconciliation.py`, `live_episode_selector.py`, `live_selector.py`, `unified.py` and `engine.py`. No implementation code under `research/` changed after 17:10; the later writes are diagnostic probe scripts under `outputs/`. |
| Latest trained model | `takeover-paired-replacement-supervision-local.npz`, SHA-256 `3a49743b8e351f898fda5c31a19c0de839b3ef11c6de261445948e93f406a62d`, 11,400 bytes, trained 17:10. This is a **diagnostic packet reranker**, not the operational selector. The operational candidate still uses the older Dec 7 head set. |
| Strongest verified candidate | The fitted-reconciliation stack with post-selection retention (active files listed in section 3.3). It passes Archive, LoCoMo, HaluMem, Previous, Fresh and Crowded on the registered exposed boards, but **fails four PersonaMem character contexts** and is not accepted. |
| Latest completed experiment | The DeBERTa transition-ceiling probe at 17:56:24 and the semantic-grounding qualification blocker at 17:56:37; the last write was `transfer/EVALUATION_AUDIT.md` at 17:56:47. |
| Latest interrupted experiment | **No computation is interrupted.** There is no running process and no current lock or partial write after 17:56; the only `.journal` and `.next.npz` files are historical Dec 6 preservation artifacts. The newly authorized non-destructive and sequential-construction work was **not started**; there is no checkpoint to resume. |
| Changes since the last four-failure state | The four PersonaMem character failures at 16:42 are unchanged. Between 16:58 and 17:56 Codex completed replacement-decision audits, a new exact-packet supervision experiment, acquisition of three pretrained teachers, and six semantic-grounding probes. None produced a qualifying candidate. |
| Qualification status | **Blocked.** Development preservation fails; candidate unfrozen; no final resource profile for the current semantic stack; independent population unopened; no production integration. |

**One-sentence verdict:** the current implementation can build complete contexts for all four
remaining failures - the earlier connected-repack stage did exactly that - but a later
fitted-reconciliation stage destroys them by preferring topically similar replacements, and no
subsequent model, guard or pretrained diagnostic has fixed that destructive decision.

---

## 0. Executive summary

1. **No work was saved after 17:56:47.** A recursive read-only scan of `research`, `transfer`,
   `tests`, `scripts`, `src`, `docs`, `TRANSFER.md` and `CURRENT_PROGRESS_REPORT.md` found no file
   modified after 17:56:50. No Python, pytest or Ruff process was running. The source tree is
   frozen at the 17:09 `replacement_alignment.py` write.

2. **The newly authorized directions were not implemented.** There is no non-destructive
   construction policy, no sequential evidence-set constructor, and no new beam/retrieval model in
   the current code. The only beam-like search is the older `evidence_state.select` depth-3,
   width-3 state search; it is not in the live path and it previously failed.

3. **Non-destructive feasibility was established for the four failing cases, but not implemented.**
   Each of the four PersonaMem cases was already complete in the earlier connected-repack stage:
   `10920f3b` at 5,472 characters, `ab2ae798` at 5,862, `d0ac9ffe` at 5,701, and `9f8abbfe` at
   5,995 (or 5,928 in a variant). All fit under 6,000 characters. The current fitted-reconciliation
   stage replaces the necessary originals with topically similar ones and drops the completions.

4. **The current candidate is blocked by four PersonaMem character failures.** Two are losses
   against unchanged Compression (`d0ac9ffe` and `9f8abbfe`). The other two were incomplete before
   and after (`10920f3b`, `ab2ae798`). The final live table is 82/120 PersonaMem characters with
   24 paired gains and 2 losses, and 110/120 tokens with 23 gains and 0 losses.

5. **The failure is not capacity or retrieval.** The required originals are in the routed pool, the
   complete contexts fit, and the earlier stage delivered them. The failure is the later
   destructive exchange: the removal head rejects the beneficial cut at `10920f3b` (logit -0.634,
   above the -0.693 cutoff) and accepts the harmful one (logit -0.708). At `d0ac9ffe` and
   `9f8abbfe`, the conditional witness and complete heads prefer the harmful exchange by at least
   0.933. At `ab2ae798`, the required original 21 is routed but absent from both shortlists.

6. **The newest trained packet models are better on held-family pairs but worse in live requests.**
   Two exact-packet rerankers were trained on 44,151 fitting packet rows (38,115 positive, 6,036
   negative) from 190 LoCoMo/PersonaMem development groups, with 155 held-family groups. The
   summary model gained 9/0 on held comparisons and the local model 10/0, with mean pair accuracy
   0.81-0.86. In the 22-request live diagnostic they completed 17 and 16 contexts respectively,
   versus 18 for the current selector; both lost the two restored Archive cases and missed three
   PersonaMem cases. They were **not adopted**.

7. **The pretrained grounding work did not solve the problem.** DeBERTa V3 XSmall, EttinX-NLI XS
   and Kniv V8 were acquired and probed on CPU. DeBERTa ranked the missing workout original third
   of 42 using whole messages; the learned role-span view ranked it 38th. EttinX assigned 0.991
   entailment to an omitted hosting account even when evaluating the entire insufficient packet.
   Evaluator-authored claims were scored well; ordinary questions were not. No pretrained model was
   integrated.

8. **No single configuration passes all gates.** The strongest current candidate passes Archive,
   LoCoMo, HaluMem, Previous, Fresh and Crowded, but fails PersonaMem. The earlier connected-repack
   candidate passes PersonaMem preservation, but misses two Archive character contexts and one
   HaluMem character context. The historical SEL7 handoff is weaker on LoCoMo characters.
   The current candidate is the best gate coverage, not an accepted model.

9. **The two prospective independent evaluations are exposed and failed.** REALTALK's frozen result
   was 37/120 characters (4 gains/1 loss) and 43/120 tokens (3/0). QAConv's frozen result was
   94/120 characters (6/8) and 112/120 tokens (1/0). A later exposed QAConv repair reached 103/120
   (8/1) and 114/120 (3/0), but it lost two earlier REALTALK contexts and still missed the ten-gain
   character bar. Neither is independent now.

10. **The next independent population is still sealed.** ELITR-Bench is the registered future
    source: 271 author questions over 18 meetings, questions CC BY 4.0, transcripts CC BY-NC-SA
    4.0. No ELITR transcript or question file is present. No roster, source review, suitability
    count or candidate score exists. The 120-question, ten-gain, zero-loss protocol is unchanged.

11. **The current semantic candidate has no resource profile.** The last valid 25,000-distinct-text
    profile belongs to the 01:07 "qualified context" candidate, before the semantic completion and
    reconciliation stages: 1,022.7 ms character median, 2,508.8 ms token median, 198.6 MB and
    245.4 MB peak. Those numbers must not be used to qualify the current weights.

12. **Parameter counts have been corrected again.** The current character path has **158,886**
    trainable head parameters; the token path has **193,639**. The earlier 192,938 figure omitted the
    701-parameter continuation head. The current token stack is 193,639 trainable plus 7,530
    normalization buffers; the character stack is 158,886 trainable plus 6,448 buffers. The frozen
    MiniLM encoder contributes 22,565,376 parameters.

---

## 1. Repository, Git and interruption state

### 1.1 Git

`git status --porcelain=v1` at audit time:

- **18 modified tracked files:** `TRANSFER.md`, `research/context_development/DEVELOPMENT.md`,
  `engine.py`, `fixture_eval.py`, `fixtures.py`, `profile_paired_25k.py`, `semantic_features.py`,
  `unified.py`, `research/context_interaction/model.py`,
  `research/context_repair/runtime.py`, `research/context_selection_phase2/model.py`,
  `scripts/iteration64_packing.py`, `transfer/CASES.md`, `transfer/DATA.md`,
  `transfer/EVALUATION_AUDIT.md`, `transfer/MODELS.md`, `transfer/SEL7.md`,
  `transfer/VERIFICATION.md`.
- **67 untracked files:** the new research modules, 13 new tests, `transfer/SELECTOR_INTEGRATION.md`,
  the old report copy and this report. The important new source files are
  `attribution.py`, `continuation_evidence.py`,
  `replacement_alignment.py`, `retention.py`, `semantic_completion.py`,
  `semantic_evidence.py`, `semantic_reconciliation.py`, `window_discovery.py`,
  `live_continuation.py`, `live_episode_selector.py`, `live_selector.py`,
  `verify_semantic_completion.py`, `qualify_independent.py`, `elitr_sources.py`.
- **0 staged files.** No commit, push, reset, clean or staging operation was performed by this audit.

No tracked file under `src/llm_memory_lab/` changed. Production remains the two-seed BM25
whole-bundle path in `src/llm_memory_lab/memory.py` and `src/llm_memory_lab/assembly.py`.

### 1.2 Chronology

The last write sequence is decisive:

| Time | Artifact | Meaning |
| --- | --- | --- |
| 16:41:58 | `takeover-native-retained-reconciliation-personamem-exposed.json` | Complete PersonaMem replay: 82/120 characters, 24/2; 110/120 tokens, 23/0 |
| 16:42:05 | `takeover-retained-reconciliation-gates-failed.json` | Seven-board retained replay; `passed: false`; four PersonaMem preservation failures |
| 16:42:58 | `takeover-native-postselection-reconciliation-personamem-failures.json` | Native recheck of the four failures; `restored: 0` |
| 16:58:58 | `audit-replacement-decisions.py` | Start of the replacement-decision audit |
| 17:03:46 | `audit-complete-failure-timeline.py` | Four-case decision timeline |
| 17:05:35 | `fit-replacement-outcomes.py` | Exact packet supervision |
| 17:10:32 | `takeover-paired-replacement-supervision.json`, `-summary.npz`, `-local.npz` | New packet models; rejected |
| 17:15:33 | `takeover-live-replacement-local-pilot.json` | Live pilot; 17/16 vs current 18 |
| 17:17:41 | `takeover-fitted-decision-qualification-blocker.json` | Qualification blocker with packet results |
| 17:18:39 | `takeover-contextual-score-conflict-certificate.json` | No fixed linear blend separates the archive/PersonaMem pairs |
| 17:26:35 | `takeover-semantic-grounding-reference.json` | 169-pin reference for the four failures |
| 17:29-17:33 | `grounding-teachers/deberta`, `ettinx`, `kniv` | Teacher acquisition and release receipts |
| 17:34-17:56 | Six `probe-grounded-*.py` receipts and the final blocker | Diagnostics only |
| 17:56:47 | `transfer/EVALUATION_AUDIT.md` | Last write; documentation of the probes |

Before this audit wrote the report, there was **no file modified after 17:56:50**. A scan of the
code, docs, tests and transfer directories found none. The `.ruff_cache` write at 17:52:05 is a
lint cache, not development. The only later mtimes are this report and its archived prior copy,
written by the audit.

### 1.3 Process and partial-artifact state

- No Python, pytest, Ruff or model process was running at audit time.
- No `.lock` or `.lck` exists. The `.next.npz` files, SQLite journals and `tmp*` directories that
  do exist are **historical Dec 6 preservation artifacts** under `focused-parts`,
  `interruption-preserved-20261206T012135` and the old diagnostics/temp directories. None belongs
  to the 17:00-17:56 work, and none was created or modified in this audit.
- The zero-byte files are empty logs whose scripts print nothing, one empty JSONL from an earlier
  probe, and the two REALTALK cache placeholders. None is a truncated result; the corresponding
  JSON receipts are complete and parse.
- All newer NPZ artifacts load and are complete. The 17:10 packet models, features and receipts
  are valid. `paired-replacement-fit.log` is empty because the fitting script did not write to it;
  the JSON receipt is complete and its hashes match the weights.
- The latest resource profile, `takeover-qualified-context-25k-*`, is complete but belongs to an
  earlier configuration (section 10).

### 1.4 Latest completed and latest unfinished operation

- **Latest completed operation:** the DeBERTa transition-ceiling probe and the semantic-grounding
  qualification blocker at 17:56, followed by the documentation write at 17:56:47.
- **Latest unfinished operation:** none in execution. The requested post-17:56 work
  (non-destructive construction and task-trained sequential evidence selection) is **unstarted**.
  There is no source file, receipt, model, roster or log for it.
- **Latest unfinished qualification work:** the candidate freeze, final resource profile and
  independent evaluation are all blocked, not partially computed. `freeze-fitted-reconciliation.py`
  and `profile-fitted-reconciliation.py` require
  `takeover-canonical-reconciliation-gates.json`, which does not exist, and a passing development
  gate, which the current candidate does not have. `qualify_independent.py` requires a qualified
  freeze and a registered roster, neither of which exists.

### 1.5 Resumption status

| Work item | State | Resumable? | Exact evidence |
| --- | --- | --- | --- |
| Exact-packet supervision | Complete | Not needed | `takeover-paired-replacement-supervision.json`, 86,046 bytes, hash `264992e0...`; both NPZ models load. |
| Replacement decision audit | Complete | Not needed | `takeover-replacement-decision-audit.json`, `takeover-complete-failure-timeline.json`. |
| Semantic-grounding probes | Complete | Yes, reproduction only | Commands in `transfer/EVALUATION_AUDIT.md` lines 922-935; all receipts pinned. |
| A. Non-destructive construction | **Not started** | No checkpoint | No code, no receipt, no branch; the feasibility evidence is in `takeover-fitted-selection-conflict-ceiling.json` and the earlier connected-repack receipts. |
| B. Sequential evidence construction | **Not started** | No checkpoint | No beam/sequence module, no training data, no model. The older `evidence_state.select` beam is not this work. |
| Candidate freeze | Blocked | Only after PersonaMem passes | `freeze-fitted-reconciliation.py` precondition fails: `takeover-canonical-reconciliation-gates.json` absent and `passed=false`. |
| Resource profile of current candidate | Blocked | Only after freeze gate | Same precondition; no `takeover-profile-fitted-reconciliation-*` receipt exists. |
| Independent ELITR evaluation | Sealed | No | No ELITR files, no roster, no registration. Do not open. |

**Do not restart anything.** There is nothing to resume. Re-running the packet fit would refuse
because its output paths exist; re-running the candidate profile would fail its gate precondition.

### 1.6 Documentation freshness

Several documents lag the actual receipts. The report uses receipts, not narrative claims.

| Document | Stale or incomplete claim | Current fact |
| --- | --- | --- |
| `TRANSFER.md` | Describes only the first two PersonaMem failures and says "the full development replay passed Archive and LoCoMo"; does not contain the 17:00-17:56 packet/grounding work. | Four PersonaMem failures; packet models and grounding probes exist; no candidate. |
| `research/context_development/DEVELOPMENT.md` | Ends at the Dec 7 continuation; no Dec 8 sections. | Dec 8 work is in `transfer/EVALUATION_AUDIT.md` and `outputs/context-selection-development`. |
| `transfer/VERIFICATION.md` | Last substantive section is Dec 6; says 206 tests and no independent population. | Last recorded verification is 251 tests; REALTALK and QAConv are exposed. |
| `transfer/INTERRUPTION.md` | Dec 6 job interruption only. | No current interrupted job; A/B unstarted. |
| `transfer/MODELS.md` | First paragraph now says token stack 193,639; later generation table still describes older models. | Current active counts are in section 3.2. |
| `transfer/SEL7.md` | Historical handoff; not the current candidate. | Current candidate is the fitted-reconciliation stack. |
| `CURRENT_PROGRESS_REPORT.md` (prior) | Dec 7 revision; calls `personal-repack` the strongest. | Superseded by this report; prior copy preserved. |

---

## 2. What actually happened after the last reported state

### 2.1 Two cutoffs must be distinguished

The last **externally confirmed** state described in the takeover brief reports 169 matched pins,
251 tests, zero answering-model calls, production unchanged, independent population sealed, final
resource qualification pending and candidate unfrozen. That is exactly the 17:56 blocker. Against
that cutoff, **nothing happened after 17:56:47**.

The last **four-failure** state is the 16:42 `takeover-retained-reconciliation-gates-failed.json`.
Against that cutoff, the following work happened between 16:58 and 17:56. It is all diagnostic; it
did not produce a new operational candidate.

### 2.2 Replacement-decision audits

`audit-replacement-decisions.py` and `audit-complete-failure-timeline.py` rebuilt the four PersonaMem
decisions with the pooled vectors, routed originals and serializer held fixed:

- `10920f3b`: original 67 is nominated; the live resolver exchanges original 3 for 64. The
  sufficient 67 has witness/complete margins of 1.553/0.873 on the same retained context; its
  removal logit is -0.634. The insufficient 64 has a removal logit of -0.708. Because the cutoff is
  -0.693, the removal head blocks 67 and allows 64.
- `ab2ae798`: original 21 is routed but absent from both shortlists; the final exchange offers 58.
  The earlier connected-repack context with 21 was complete.
- `d0ac9ffe`: the final exchange replaces 9 with 162. Both conditional heads favor the harmful
  exchange, with a minimum margin of 0.933.
- `9f8abbfe`: the final exchange replaces 5 with 172; one common retained original, 174, is
  outside the projection used to score the exchange.

The audit established that the removal head is trained on deletion-only labels and aggregate
coverage. It never sees a matched comparison of two different incoming replacements at the same
cut. The `takeover-existing-signals-board-holdout.json` ridge model over existing scores reaches
only 0.519 mean pair accuracy on held-out boards; on the PersonaMem four it ranks an incomplete
proposal first for every case with a comparable projection. A fixed linear blend of the contextual
head's gain/retention/one-minus-competition scores cannot rank both the Archive and PersonaMem
complete proposals above their paired incomplete alternatives; the numeric certificate is
`takeover-contextual-score-conflict-certificate.json`.

### 2.3 Exact-packet supervision experiment

`fit-replacement-outcomes.py` created a new training population of **82,386 feasible packet rows**
from **345 LoCoMo/PersonaMem development groups** (205 LoCoMo, 140 PersonaMem; 8 families). The
family split is 190 fitting groups / 155 held-family groups. Fitting rows: **44,151** (38,115
positive, 6,036 negative); held rows: 38,235 (33,867 positive, 4,368 negative). Positives mean the
packet contains a registered witness group; negatives mean it does not. The packet generator holds
the retained originals fixed and varies the incoming unit and the single cut, so the labels are
exact after-packet sufficiency, not top-pointical relevance.

Two models were fit with the same `Network` class, hidden size 24, 140 epochs, seed 12070, weighted
BCE plus 12x12 pairwise comparisons per group:

| Model | Input dim | Trainable params | Held-family comparisons | Mean pair accuracy | Gains / losses |
| --- | ---: | ---: | ---: | ---: | ---: |
| Summary | 64 | 1,585 | 155 | 0.810 (LoCoMo), 0.858 (PersonaMem) | 9 / 0 |
| Local passage | 104 | 2,545 | 155 | 0.794 (LoCoMo), 0.844 (PersonaMem) | 10 / 0 |

The live diagnostic used 22 character requests across Archive, LoCoMo, PersonaMem, Previous, Fresh,
Crowded and HaluMem. The current selector completed **18**; the summary model **17**; the local model
**16**. Both new models lost the two restored Archive character contexts. The summary model ranked
the first sufficient PersonaMem option second at `10920f3b` and `d0ac9ffe`, and twelfth at
`ab2ae798`; it still chose incomplete packets. The models are valid artifacts but were not adopted.
Receipt: `takeover-paired-replacement-supervision.json`, SHA-256 `264992e0...`.

### 2.4 Pretrained semantic grounding

Three quantized CPU models were acquired with release receipts:

| Teacher | Repository / revision | License | Local graph | SHA-256 |
| --- | --- | --- | --- | --- |
| DeBERTa V3 XSmall NLI | `cross-encoder/nli-deberta-v3-xsmall`, `a1508764...` | Apache-2.0 | `model_quint8_avx2.onnx`, 87,377,068 bytes | `21b14751...` |
| EttinX-NLI XS | `onnx-community/EttinX-nli-xs-ONNX`, `cf5995a1...` | MIT | `model_int8.onnx`, 32,433,269 bytes | `c8bcf78e...` |
| Kniv V8 Tiny English | `dragonscale-ai/kniv-v8-tiny-en`, `09926bbe...` | Apache-2.0 | multiple int8 graphs + Ettin-17m encoder | see `verified-release.json` |

The probes used ten already-exposed comparison requests from Archive, LoCoMo, PersonaMem and
HaluMem. No external dataset was acquired. Results:

- With evaluator-authored declarative statements, DeBERTa preferred the sufficient full packet in
  all four PersonaMem cases. Those statements are diagnostic; ordinary questions do not supply the
  unknown fact as a hypothesis.
- With only the question, DeBERTa preferred the sufficient packet in 8/10 probes and EttinX in 5/10.
- In eight constructed relationship controls, DeBERTa labeled a false causal claim as entailed at
  0.942. EttinX reversed the preference for the completed outcome and the separate episode, and
  assigned entailment to both objects in the object substitution.
- The learned role/coreference spans still preferred the insufficient SFMOMA, movie-night and
  changed-clothing alternatives. The movie-night pair scored 0.0070 on the sufficient side and
  0.0118 on the insufficient side.
- The workout proposal: the required original was among the 42 routed originals and absent from the
  five fitted nominations. DeBERTa ranked it third using whole originals; the learned role-span
  view ranked it 38th. EttinX ranked it 35th and 39th. The candidate can enter consideration with
  whole-message DeBERTa, but the preservation decision remains unsolved.
- The hosting original: DeBERTa whole-original rank 4 of 42; role-span rank 39. The romantic-literature
  original: EttinX role spans rank 1. The book recommendation route: both verified originals rank
  below 40th on whole originals and rise to 10th and 18th with role spans.
- An untruncated EttinX comparison supplied each feasible packet and all its originals in one
  input (659-987 tokens). It ranked only six of ten complete packets first and preferred the harmful
  film exchange. Asked whether the entire omitted movie-night original is entailed, it scored the
  insufficient replacement packet at 0.9911 and the sufficient packet at 0.9922. Evaluating the
  whole packet still produced the wrong preservation signal.

The final blocker is `takeover-semantic-grounding-qualification-blocker.json`, SHA-256
`ae83c3cf...`, `qualified: false`, 169 pins, `candidate_frozen: false`,
`independent_population: "sealed"`, `answering_calls: 0`. Its `live_reference` replayed the four
PersonaMem failures with the exact selected and Compression originals; both losses persisted.

### 2.5 What was not done

- **No non-destructive construction policy** exists. The word "add-only" appears only in the older
  `research/context_repair` prototype and historical docs. The current `semantic_reconciliation`
  does add-only options first, but if no add-only option fits it takes a one-cut exchange and does
  not preserve the incumbent. There is no `append_only` mode, no "never cut" policy, and no
  monotonic guard.
- **No sequential evidence-set constructor** exists. There is no beam over partial evidence sets in
  the live path, no multi-hypothesis retained state, no learned sequential policy, and no training
  data for it. The older `evidence_state.select(depth=3, width=3)` is a state search with a pointwise
  set scorer; it is not the authorized sequential construction and it previously failed.
- **No new independent population was opened.** ELITR remains unopened.
- **No production integration.** `src/llm_memory_lab` is unchanged.

### 2.6 What the A/B evidence actually establishes

**A. Non-destructive construction.** Feasibility is established on the four failures and on the
three disputed Archive/LoCoMo contexts:

- All four PersonaMem failures have a complete context that fits under both allowances, and the
  earlier connected-repack stage delivered it.
- Archive `62a22bf9` can add its required originals to the current context with zero cuts at 5,957
  characters; Archive `df6097c9` needs one cut and fits at 5,922; LoCoMo `conv-42:q12` needs one cut
  and fits at 5,965.
- The remaining Archive/LoCoMo failures are not "no complete evidence fits"; they are "the current
  selection does not choose the feasible complete set."

What is **not** established is a global non-destructive policy that keeps all established
Archive/LoCoMo recoveries while preserving the PersonaMem completions. The current evidence shows
the tradeoff exists and that stage order causes it; it does not prove a single add-only rule solves
all boards.

**B. Task-trained evidence selection.** The exact-packet experiment is a genuine new training
objective and population, but it is a **packet reranker**, not sequential construction. It learns
which of a fixed set of feasible packets is complete. It does not construct a packet step by step,
retain multiple partial hypotheses, or learn to add necessary evidence without a destructive
candidate set. Its live result is worse than the current selector. No beam or sequential model was
trained.

---

## 3. The current model: architecture and parameters

### 3.1 What is deployed in the current candidate

The operational candidate is an ensemble of small dense heads over frozen MiniLM embeddings and
hand-engineered context features. It is not a single end-to-end model.

- **Backbone:** pinned all-MiniLM-L6-v2 CPU ONNX graph, 384-dimensional embeddings,
  **22,565,376 frozen encoder parameters**, 23,046,789 bytes, SHA-256
  `b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21`. No fine-tuning.
- **Four SEL7 heads:** witness, complete-set, removal-risk, stock-sufficiency.
- **Three auxiliary stock-completeness heads:** archive, topical, live/general, max-combined by
  `compact.stock_complete_score(..., domain=None)`.
- **Historical matched-token witness guard:** `general-witness-verifier.npz`, active only on the
  matched-token arm via `old_protect=matched_tokens`.
- **Two retention heads:** attributed/personal and unbound.
- **One continuation head:** adjacent-turn evidence relation scorer.
- **Optional collective head:** `unified-collective.npz`, 3,289 trainable, disabled by default
  (`UNIFIED_COLLECTIVE=0`).
- **Not deployed:** the exact-packet summary/local models; DeBERTa/EttinX/Kniv; the older
  `unified-collective` path.

### 3.2 Exact parameter accounting (corrected)

`Network.fit` updates `first`, `bias`, `last`, `final`. `mean` and `scale` are normalization
buffers and are not trainable. The earlier 192,938 token figure omitted the 701-parameter
continuation head. The current live counts are:

| Component | Architecture | Trainable | Buffers | Stored arrays | File bytes | SHA-256 |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| Witness | 551 -> 64 -> 1 | 35,393 | 1,102 | 36,495 | 134,552 | `5af5cc8e...` |
| Complete | 551 -> 64 -> 1 | 35,393 | 1,102 | 36,495 | 134,544 | `dbab2597...` |
| Remove | 547 -> 64 -> 1 | 35,137 | 1,094 | 36,231 | 133,546 | `bd0724fe...` |
| Stock gate | 39 -> 8 -> 1 | 329 | 78 | 407 | 2,700 | `57ecff1f...` |
| Stock archive | 486 -> 16 -> 1 | 7,809 | 972 | 8,781 | 32,457 | `27ab3ed3...` |
| Stock topical | 486 -> 24 -> 1 | 11,713 | 972 | 12,685 | 46,988 | `c0b258cc...` |
| Stock live | 486 -> 64 -> 1 | 31,233 | 972 | 32,205 | 119,739 | `fd7f2fbf...` |
| Historical token witness | 541 -> 64 -> 1 | 34,753 | 1,082 | 35,835 | 133,321 | `c0606f2e...` |
| Personal retention | 27 -> 24 -> 1 | 697 | 54 | 751 | 3,990 | `55b25404...` |
| Unbound retention | 18 -> 24 -> 1 | 481 | 36 | 517 | 3,124 | `cffd7adb...` |
| Continuation | 33 -> 20 -> 1 | 701 | 66 | 767 | 4,044 | `d4c1abc0...` |
| Optional collective (disabled) | - | 3,289 | 270 | 3,559 | 14,276 | `eb409f4a...` |
| Frozen MiniLM encoder | ONNX | 0 | - | 22,565,376 | 23,046,789 | `b941bf19...` |

**Active totals:**

- Character path: **158,886 trainable** head parameters; 6,448 normalization buffers;
  165,334 stored head arrays; 615,684 head bytes; plus the encoder. Unique parameters:
  **22,724,262**.
- Matched-token path: **193,639 trainable**; 7,530 buffers; 201,169 stored arrays; 749,005 head
  bytes; plus the encoder. Unique parameters: **22,759,015**.
- The three auxiliary stock heads contribute 50,755 trainable; the historical token witness
  contributes 34,753; the continuation head 701; the two retention heads 1,178.
- The optional collective head is loaded by `Heads.load()` if present but its forward pass is
  disabled unless `UNIFIED_COLLECTIVE=1`.

**Diagnostic-only newer models:**

| Model | Architecture | Trainable | File bytes | SHA-256 |
| --- | --- | ---: | ---: | --- |
| Packet summary | 64 -> 24 -> 1 | 1,585 | 7,520 | `362a9148...` |
| Packet local | 104 -> 24 -> 1 | 2,545 | 11,400 | `3a49743b...` |
| Delivered continuation (rejected) | 33 -> 20 -> 1 | 701 | 4,047 | `51f0b820...` |
| Routed completion (rejected) | 18 -> 20 -> 1 | 401 | 2,817 | `2b200352...` |
| Routed sufficiency (rejected) | 18 -> 20 -> 1 | 401 | 2,815 | `38776f6a...` |

The packet models are not loaded by the live runtime. The delivered/routed models are evaluation
artifacts.

### 3.3 Operational weight set

The current candidate (`takeover-semantic-grounding-reference.json` and the native replays) uses:

```
unified-witness.npz                  5af5cc8e7459a75b65364e7d2c49a73ee8f30bae98e8158f36e8e4409cf40bce
unified-complete.npz                 dbab25978e87ddcee020c4eb1e1bb7ae17345322268c2dd3354671f6a91c2ca8
unified-remove.npz                   bd0724fe42c6807e6d1267731de8fa483cf8942e9347711107fd3be2d0c93c0c
unified-stock.npz                    57ecff1fb1c1505abdffec607d731c00601012594796bd6162a5d8a045a5fd1e
stock-complete-verifier.npz          27ab3ed305b6c4ce9d88b06d0548016b0849d09e1e47818cca02278f4f48ec91
stock-complete-topical-verifier.npz  c0b258cc57aa71491760fe1e42785e4f9bc6a1837ddf822c4e09c87f0bf61b5b
stock-complete-live-verifier.npz     fd7f2fbf4bba9210ab5ce1e606f9a3a2c5ae77fa5fb1d2f4239fc634975165a1
general-witness-verifier.npz         c0606f2efcc1126ab43584889b3d3d8b1da5573aee18e3755658241781dba3a5
takeover-personal-retention-fit.npz  55b254043c288b342bb7a078933ccdb8e11140c7c2b77a08f5ac451586854617
takeover-retention-fit.npz           cffd7adbf759aad923fd2867393ae6cd945240006ab2792c263fe1c0f163f9ea
takeover-continuation-evidence-fit.npz d4c1abc03dcd7ab595003a02468dafbdc624ba077daa44ed23783e8252329049
```

The current code hashes pinned by the 17:26 reference include:

```
engine.py                    78949b8081f3afd98c91d54f685bc81c0e77c38e1fa7d2d326c87ac90c6b4986
live_continuation.py         b4ffe5f9bc4786870cfc03f7b40af3eb682b032b07bc8948f6432d151c40d6df
live_episode_selector.py     b9391ee5c4cc895402634013611b209ffa57525695c4e5dd8d2553e598916b04
live_selector.py             0e6c282e6c9a215506216e83a4b572050cb4e4e2cf5e35d8b1fe3bbcbaf66565
continuation_evidence.py     d37246d6484ae15a90e9647e551a7dff7730fc6de23e0656a967610ae4473a0d
semantic_completion.py       c5be6cb1fe30decc34129bec2fc2a87c0b4bb42d75d31e1438e23824b8e891d9
semantic_reconciliation.py   be76e24d525695d55af25b07382ec9c9626c7dfd82018dbebd2f72c78df9a393
unified.py                   cadc6a0123a3fb250088ccfb84a7fc8148853aac8fd46f7e98f110a1c2790c01
semantic_features.py         f23cac410a3ce81c5fe0099aa89a99499589ebbaa0d6c03ff77b0bf384e893b0
retention.py                 18b190defe1f55dd36a644a3e4b1ff54682a9e49c9f7641b224e7a63ad06554c
replacement_alignment.py     693cd951517edccf5bd1388e1ca4ccadd8976051ba32bc3be32a76dc7abe8f8c
verify_semantic_completion.py 02a40d10c7b70a6ee2ebaccbf29334a6113539353edd87b3889774e27f5fdc65
window_discovery.py          3bb805309bc00ccd481893f56e8337b637c9c54d8318bf82028ddc913a298589
```

### 3.4 What each head learns

**Input representations.** The witness and complete heads read 551-dimensional candidate rows:
the edit view against the actual stock (occupancy, cost, nearest-retained similarity, lexical
overlap, facet coverage, reply/adjacency signals), semantic candidate features (question/facet
cosines and coverage), and role features (user/assistant, first-person and attribution cues). The
removal head reads 547 dimensions (no role block). The stock gate reads a 39-dimensional stock
summary. The retention heads read 27/18 dimensions of per-original context features. The
continuation head reads 33 adjacent-turn relation features. The packet models read 64 summary
features or 104 summary+passage-alignment features. The frozen MiniLM encoder supplies 384-d
vectors for messages and question facets; no encoder weight is trained.

**Witness head.** Input: candidate edit view plus semantic and role features against the delivered
stock. Target: whether the candidate unit contains an original in the registered evidence set.
Positives: 139 of 12,218 candidate rows. Pairwise comparisons against non-witness candidates. It
learns a local "contains needed evidence" prior, not set completeness.

**Complete head.** Target: whether adding the candidate to the stock makes the stock contain a
registered group. If the stock is already complete, all labels are masked to -1, so the head is
trained only on incomplete stocks. Positives: 85 of 12,218 candidate rows. Held-family validation
AUCs are often poor (0.35-0.88; several folds have 0-2 positives). It is a weak set-completeness
signal, not a proof.

**Removal head.** Input: each stock original against the remaining context. Target: whether the
original is in the evidence set, or whether removing it breaks a complete stock. Positive labels:
427 of 13,257 removal rows. It learns deletion-only redundancy and aggregate coverage. It never
sees a matched comparison of two different incoming replacements at the same cut.

**Stock gate.** Input: 39-dimensional summary of the stock context plus witness/complete
aggregates. Target: stock is already complete. Positives: 323 of 444 stock rows. It decides whether
to leave Compression unchanged; it is not a completeness proof for edited contexts.

**Retention heads.** Input: per-original lexical/facet coverage, nearest retained similarities,
session/role/reply/continuation signals, and speaker binding. Target: whether removing the original
breaks any verified sufficient context (unbound), or a selector-proposed removal is unsafe
(personal/on-policy). It learns context-conditional protection, still deletion-only.

**Continuation head.** Input: 33 features comparing an adjacent turn to the selected context
(direction, similarity, word overlap, anaphor/ellipsis, question type, first-person cues). Target:
adding the adjacent turn increases witness coverage. Positives: 65 of 12,616 rows; 374 matched
pairs. It is a relation scorer, not a set constructor.

**Packet models (diagnostic).** Input: 64 summary features or 104 summary+passage-alignment
features over a complete feasible packet. Target: exact after-packet sufficiency (any registered
group fits). They rank fixed packets; they do not construct them.

### 3.5 What the model does not learn

- It does not learn an ordered claim representation: who did what, to whom, when, with what
  outcome, and whether the claim is a prior adverse experience or a later successful method.
- It does not learn a conjunction of complementary requirements. Coverage and facet features are
  aggregate bag-of-words/cosine signals.
- It does not learn multiple valid sufficient contexts as a set of alternatives in a structured
  way. The evaluator accepts any registered group; training uses max/any labels; the model does not
  enumerate alternatives.
- It does not learn a policy over sequences of additions. The live selector is a deterministic
  greedy procedure with fixed budgets.
- It does not learn to preserve an already-complete context. Every later stage recomputes and may
  discard.

**Evidence-set representation.** A context is a flat set of original IDs. The registered evidence
groups are alternatives; a context is complete if it contains any one group. Training labels use
`any`/max over groups. There is no explicit representation of "this original supplies fact A, that
one supplies reason B, and the third supplies the outcome C." Complementary information is only
approximated by aggregate coverage/facet features. Speaker attribution is a per-original score,
not a structured claim. Distinct experiences are separated only by session/reply/adjacency and
cosine similarity, not by event identity.

### 3.6 Final selection production

The live request path is:

1. `engine.Runtime.request` retrieves Compression candidates, builds stock, routes the pool,
   hydrates token cards and constructs a `Frame`.
2. `live_continuation.request_with_continuation` calls `select_with_repairs`.
3. `live_selector.select_originals` calls `unified.prepare` and `unified.apply_case`, then
   `retention.repack_with_attribution`.
4. `live_continuation.apply_continuation` calls `continuation_evidence.select_with_semantic`:
   activity/scopes, continuation, semantic `incorporate`, routed `semantic_completion.complete`,
   and `semantic_reconciliation.reconcile`.
5. The output is a list of original IDs. `verify_semantic_completion` measures the exact characters
   or Qwen tokens and checks reply closure. No generated text is inserted. The original messages
   are delivered intact.

---

## 4. Operational selection pipeline

### 4.1 Stage trace

| # | Stage | Inputs | Outputs | Implementation | Learned vs deterministic | Counts / complexity | Can exclude necessary evidence? | Known failure |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Question processing | Question text, role | Tokens, question facets, query vector | `Frame`, `facets`, `qmatrix` | Deterministic; MiniLM query vector | 1 query + ~5 facets | No | Phrase/role ambiguity |
| 2 | Compression retrieval | Question, FTS, anchors, dense scores | Compression stock IDs | `engine.candidates`, `original_admission`, `compression_boundaries` | Deterministic calibrated fusion | 12 lexical candidates, 2 BM25 seeds, expansions, stock 4-20 | Yes, stock may omit needed original | Same-topic admission; capacity fallback |
| 3 | Candidate discovery | Stock, semantic scores, graph | Routed pool (history) | `engine.candidates`, `retrieve_rows`, `routes`, `session_originals` | Deterministic + MiniLM | Pool ~42-116 originals; candidate limit 128 | Yes, pool may miss | Discovery expansion not deployed |
| 4 | Candidate expansion | Pool, replies, adjacency | Thread/session units | `unified.option_units`, `Frame.closure` | Deterministic | Up to 24-turn sessions, reply closure | Yes, units can merge/split | Session unit too broad |
| 5 | Proposal admission | Candidate units, stock | Prepared options, witness/complete/semantic scores | `unified.prepare` | Four learned heads + deterministic ranking | 128 options x 551 features | Yes | Required original not in top 128; shortlist misses 21 |
| 6 | Candidate construction | Prepared options, policy | Selected set after greedy edits | `unified.apply_case` | Learned scores, deterministic greedy | 8 edits max, 6 removals max | Yes | Destructive capacity removals |
| 7 | Attribution repack | Selected set, sessions, actors | Repacked set | `retention.repack_with_attribution` | Retention heads + deterministic | Stock originals | Yes | Competing-account removal can drop support |
| 8 | Continuation | Adjacent turns, scopes, activity | Added evidence | `continuation_evidence.select_with_semantic` | Continuation head + deterministic | Top adjacent offers; scope units | Yes | Relation score can prefer wrong turn |
| 9 | Semantic completion | Revised context, routed pool | Added/changed set | `semantic_completion.complete` | Existing heads + deterministic cuts | Top 4 proposals; one cut; removal head | Yes | Harmful replacement wins |
| 10 | Fitted reconciliation | Actual selected context, nominations | Final set | `semantic_reconciliation.reconcile` | Witness/complete heads + deterministic | 2 rounds; top 4 nominations; one-cut options | Yes | The four PersonaMem failures |
| 11 | Claim/competitor checks | Incumbent, candidate, question | Accept/reject | `claim_preservation`, `competing_accounts` | Handwritten regex + attribution | Linear in selected | Yes | Regex over/under-fires |
| 12 | Exact capacity | Selected IDs, serializer | Character or Qwen count | `frame.price`, `token_meter` | Deterministic exact | 6,000 chars / 8,064 tokens + 128 reserved | No, rejects overflow | Serialization overhead; not the current blocker |
| 13 | Delivery | Selected originals | Intact messages | `verify_semantic_completion`, runtime | Deterministic | Final list | No | Wrong original still intact |

### 4.2 Operational guards, repairs and routing conditions

| Guard / rule | Where | Trigger | Origin | Assessment |
| --- | --- | --- | --- | --- |
| Gate thresholds 0.75 chars / 1.10 tokens | `unified.preservation_policy` | Every request | Capacity-adaptive SEL7 tuning | General capacity policy; thresholds fitted on exposed boards |
| Max 8 edits, 6 removals | same | Every request | SEL7 | General budget; allows destructive edits |
| Stock witness protection >= 0.50 | `unified.apply_case` | Stock witness max >= 0.75 | SEL7 | General preservation; can protect wrong originals |
| Strong removal cap | `apply_case` | stock witness max >= 1.10 | SEL7 | General |
| Old completeness revert | `apply_case` | old stock score >= 0.65 and gate < 0.18 | SEL7 | General but uses `compact.stock_complete_score(None)` -> max of three domain heads |
| Witness margin 0.025 | `apply_case` | After edits | SEL7 | General; can revert useful edits |
| Removal risk cutoff -log(2) | `semantic_completion`, `reconciliation` | Any cut | Semantic exchange | **Current blocker**; deletion-only head |
| Add-first, one-cut reconciliation | `reconciliation.reconcile` | Incomplete candidate | Dec 8 fitted reconciliation | General but destructive when no add-only option |
| Opposite-speaker protection | `reconciliation.admissible_exchanges` | Ordinal speaker | Post-Crowded repair | General speaker rule |
| Reply closure / dependency retention | `Frame.closure`, `retention`, `continuation` | Every stage | Earlier repairs | General, legitimate |
| Competing-account removal | `attribution.competing_accounts` | "why first/second speaker" | Post-Previous/Crowded repair | Narrow question-pattern rule |
| Event-occurrence repair | `event_occurrences.py` | Occurrence words | Post-REALTALK repair | Narrow; opt-in research |
| Factual recall / linked confirmations | `factual_recall.py` | Factual questions without self-account | Post-QAConv repair | Narrow; introduced after QAConv failure |
| Diet/visit facts | `explicit_fact_evidence.py` | Diet/allergy or family-visit question | Post-PersonaMem repairs | Narrow regex |
| Experienced activity | `experienced_activity.py` | Suggest/recommend activity question | Post-PersonaMem repair | Narrow regex |
| Location evidence | `location_evidence.py` | Where/location question | Earlier repair | Narrow regex |
| Connected routed windows | `window_discovery.py` | Selected turn anchors a session | Post-LoCoMo repair | General within routed pool |
| Ordinal speaker binding | `attribution.py` | "first/second speaker" | Post-Crowded/Previous repair | General |
| Per-span canonical pooling | `semantic_features.py` | Every semantic request | Post-request-order audit | General reproducibility fix |
| `compact.domain_of` prefix router | `compact.py` | Only if a caller passes `domain` | Earlier SEL4/SEL7 | **Latent benchmark-specific router**; current `apply_case` passes `None`, and the live audit patches it; must not be re-enabled |
| Forbid benchmark helpers | `verify_semantic_completion` | Native replay | Audit | Legitimate test guard |

The `compact.domain_of` function returns `"meeting"`, `"topical"` or `"archive"` from conversation
ID prefixes (`explainmeet`, `t_`). It is not called by the current `apply_case` path because the
domain argument is `None`, and the native verifier patches it to raise. It remains a latent
benchmark-specific condition: any future caller that passes a domain or uses the old
`complete_scores` path would reintroduce dataset-name routing. It should be removed or hard-blocked
before production. This is not a currently active decision, but it is a real audit finding.

### 4.3 Evaluator leakage audit

- The live path sees question text, original messages, stock IDs, routed pool, session structure,
  reply links, role/model labels, timestamps, token counts and the frozen encoder. It does not see
  dataset names, case IDs, witness groups, evaluator annotations, loss labels or baseline outcomes.
- Native replays patch `compact.domain_of`, `continuation_evidence.archive_cases`,
  `continuation_evidence.witnesses` and `continuation_evidence.read` to raise. The 17:26 reference
  pins 169 implementation, weight, encoder, tokenizer and input files. The live recheck reproduced
  the exact selected and Compression originals on the four failures.
- The hand-written rules use question wording and source wording, not evaluator labels. They are
  legitimate as content conditions, but several were introduced after specific benchmark failures
  and their generalization is unproven.
- The old QAConv freeze omitted transitive source pins for the removed benchmark-specific features.
  That freeze is invalid as a provenance record; the population is now exposed anyway.
- No answering model was called in any receipt in this audit.

### 4.4 Candidate counts and complexity

At a normal PersonaMem request the current receipt shows a routed pool of 42-116 originals, 24-83
for the four failures; the option set is capped at 128 units; sessions can contribute up to 24
originals; the semantic stage uses top 4; reconciliation uses top 4 nominations from the complete
and priority rankings and at most one cut; `apply_case` allows 8 edits and 6 removals. The live path
therefore evaluates on the order of 10^2 candidate units and 10^2-10^3 head rows per request. It
does not run a combinatorial beam. The dominant costs are Compression retrieval (lexical + MiniLM
semantic), tokenization/packing, and the semantic per-span encoder.

### 4.5 Exact capacity accounting

- Character allowance: 6,000 serialized characters (`CAP`, `frame.price`).
- Matched-token allowance: 8,064 Qwen input tokens plus 128 reserved output tokens within 8,192;
  exact count includes question, instructions, boundaries and output reservation.
- All current receipts check `cost <= limit`. The four current failure costs are 5,517, 5,204,
  5,698 and 5,961 characters. The earlier complete costs are 5,472, 5,862, 5,701 and 5,995. The
  exact alternatives fit.
- The three disputed Archive/LoCoMo coexistence costs are 5,957 (0 cuts), 5,922 (1 cut) and 5,965
  (1 cut). The current context plus all required originals is 5,957, 6,164 and 6,305 respectively;
  the minimum-cut alternatives fit.
- No current failure is caused by serialization overhead or capacity. The current failure is
  selection.

### 4.6 Known failure modes

1. **Topical substitution.** A topically similar original with higher query-word overlap can
   outrank the original that supplies the actual experience. This is the direct cause of
   `10920f3b` (blog 64 vs film community 67), `d0ac9ffe` (dating blog 162 vs romantic literature 9),
   and `9f8abbfe` (literary festival 172 vs hosted thriller night 5).
2. **Proposal admission.** A routed original can be absent from both shortlists. `ab2ae798`'s
   original 21 is not nominated; the model selects 58, which says it found a suitable method and
   omits the prior adverse experience.
3. **Destructive later stage.** The earlier connected-repack context can be complete; the final
   reconciliation can replace a necessary original because the removal head allows the cut.
4. **Removal-head coverage bias.** The head rewards repeated query words and aggregate coverage,
   not the presence of the omitted claim. It blocks the beneficial cut and allows the harmful cut.
5. **Complete-head sparsity.** Only 85 complete positives in 12,218 rows; held-family AUC is
   unstable. It cannot reliably certify sufficiency.
6. **Projection omission.** The cut scorer reduces the actual retained context to a projection;
   originals outside the projection (e.g., 174 in `9f8abbfe`) are invisible to the comparison.
7. **Handwritten rule interaction.** Narrow repairs can preserve one case and displace another;
   the QAConv factual repair improved QAConv but lost two REALTALK contexts.
8. **Benchmark-specific latent routing.** `compact.domain_of` remains in the code; it is currently
   bypassed/blocked but is a production risk.
9. **Request-order sensitivity (fixed).** Quantized encoder batch composition changed 237/238
   pooled vectors across request order. Per-span encoding fixed the checked case; the current
   settings use `pooled_span_batch=1` and request-isolated canonical pooling.
10. **No independent population left.** All natural boards except ELITR are exposed.

---

## 5. Training-data audit

### 5.1 SEL7 heads

**Sources:** PersonaMem development (5 families, 120 question-arm rows), HaluMem early (5 families,
72 rows), LoCoMo development (3 families, 160 rows) and the 46-case exposed Archive regression
(92 rows). Total 444 question-arm rows, 14 families. The exact receipt is
`unified-final-dev-receipt.json`.

**Exact rows:**

| Quantity | Value |
| --- | ---: |
| Candidate rows | 12,218 |
| Removal rows | 13,257 |
| Stock rows | 444 |
| Witness positives | 139 |
| Complete positives | 85 |
| Removal positives | 427 |
| Stock positives | 323 |

**Sample construction.** For each case, `rows_for_case` builds thread/session candidate units
minus stock. `witness` is 1 if the unit contains any registered evidence original. `complete` is 1
if stock plus unit contains a registered group; all labels are masked to -1 if stock is already
complete. `remove` is 1 if the stock original is in the evidence set or its removal breaks a
complete stock. `stock` is 1 if the stock is complete. Pairs compare witness positives to up to 12
negatives.

**Objective and fitting.** `Network` with hidden 64 (heads) or 8 (gate); 180 epochs (heads) or 240
(gate); seeds 901, 902, 903, 904; weighted BCE plus pairwise term `0.6 * sigmoid(logit_right -
logit_left) / len(left)`; L2 0.003 on `first`/`last`; learning rate `0.22/(1+epoch/45)`. The final
heads are fit on all rows after leave-one-family-out validation. There is no early stopping and no
saved convergence curve.

**Validation.** Held-family complete-head AUCs range from about 0.40 to 0.88; several folds have
0-2 positives. Witness AUCs range from about 0.58 to 0.84; removal AUCs are higher (0.80-0.99).
The complete head is the weakest component and the closest to the sufficiency decision.

**Partitioning.** Family leave-one-out; the production heads are then refit on all families. The
Archive board is included in training, so its 46/46 is training/regression, not independent.

**Duplicates.** The registered split audit reports zero shared question IDs, original IDs,
conversation IDs or complete history texts between LoCoMo/PersonaMem development and exposed
splits. The final training rows still come from exposed families.

**Licensing.** PersonaMem is MIT; LoCoMo is mixed-ancestry and must be treated as one ancestry
group; HaluMem is NoDerivatives and must not be redistributed as a derived training set without
review. See `transfer/DATA.md`.

### 5.2 Retention heads

| Head | Method | Rows | Pairs | Epochs | Seed | Positives | Negative | Hash |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Unbound | `retention`, not on-policy | 9,676 | 6,852 | 180 | 708 | not recorded | not recorded | `cffd7adb...` |
| Personal | `personal`, on-policy, limit 71 | 15,006 | 15,222 | 180 | 708 | 930 in 15,057 materialized rows (51 excluded) | 14,127 materialized | `55b25404...` |

**Sources:** LoCoMo development 80 (personal first 71), PersonaMem development 60, HaluMem early
unique 36, and the 71-case verified-fit fixture. The materialized feature files contain 1,247
HaluMem, 5,665 LoCoMo, 3,182 PersonaMem and 4,963 verified-fit rows. The receipt's 15,006 excludes
51 rows with empty features.

**Labels.** `training_rows` removes each original from a verified sufficient context and labels
whether the removal breaks all groups. `delivered_rows` labels removals proposed by an actual
selector. This is deletion-only supervision; there is no matched comparison of two different
incoming replacements at the same cut.

**Exposure.** LoCoMo, PersonaMem and HaluMem are exposed. The verified-fit fixture is development
material. The personal head is on-policy; its labels depend on the selector's own proposals.

### 5.3 Continuation head

- Rows: **12,616**; positives: **65**; pairs: **374**; hidden 20; 150 epochs; seed 916.
- Sources: `takeover-personal-learning-reference.json`, REALTALK independent (exposed), LoCoMo
  development, PersonaMem development, HaluMem early.
- Target: adding an adjacent turn increases witness coverage. The head is a relation scorer over
  adjacent turns, not a set constructor.
- The delivered replacement used 1,830 rows (33 positives, 382 pairs) and was rejected: on 120
  exposed LoCoMo requests it added zero complete contexts and lost two character and one token
  context relative to the original head.
- The adopted continuation head itself was trained with REALTALK-exposed data; it cannot supply
  independent REALTALK evidence.

### 5.4 Exact-packet diagnostic models

- Population: **82,386** feasible packet rows from **345** LoCoMo/PersonaMem development groups
  (205 LoCoMo, 140 PersonaMem), **8 families**.
- Fitting: **44,151** rows (190 groups; 38,115 positive, 6,036 negative).
- Held-family: 38,235 rows (155 groups; 33,867 positive, 4,368 negative).
- Positive means the packet contains a registered witness group; negative means it does not. The
  generator holds the retained originals fixed and varies the incoming unit and one cut.
- Models: 64 -> 24 -> 1 (1,585 trainable) and 104 -> 24 -> 1 (2,545 trainable); 140 epochs; seed
  12070; weighted BCE plus 12x12 pairwise comparisons per group.
- Held-family pair accuracy: 0.810/0.858 (summary) and 0.794/0.844 (local); gains/losses 9/0 and
  10/0.
- Live: 17 and 16 complete of 22 vs 18 for the current selector; both lost the two Archive
  completions and missed three PersonaMem cases. Not adopted.
- Duplicate handling: the split is by conversation family (190 fit / 155 held), but no separate
  duplicate-question audit is recorded for the 345 packet groups. The population is development,
  not independent; the four failure cases are exposed.

### 5.5 Pretrained teachers

No training was performed. The models are quantized ONNX inference graphs: DeBERTa V3 XSmall NLI
(12 layers, hidden 384, intermediate 1536, vocab 128,100; 87,377,068-byte graph), EttinX-NLI XS
(ModernBERT, 10 layers, hidden 384, intermediate 576, vocab 50,368; 32,433,269-byte graph), and
Kniv V8 Tiny English (Ettin-17m encoder plus role/coreference/relation heads; multiple int8 graphs).
Exact parameter counts of the quantized graphs were not recorded; the release receipts record
revision and SHA-256 for every file. These are diagnostics, not deployed components.

### 5.6 Dataset exposure and licensing

| Population | Status | Use | Terms / risk |
| --- | --- | --- | --- |
| Archive | Exposed training/regression | SEL7 training, replay | Internal INFINITEMEM archive; 46/46 is training performance |
| LoCoMo | Exposed | Training and exposed replay | Mixed ancestry; treat as one group; exact derivative terms unresolved |
| PersonaMem 32k | Exposed independent, development split | Training and replay | MIT; 32k/128k/1M share personas/questions; only 32k used |
| HaluMem early/independent | Exposed | Training and replay | NoDerivatives; do not redistribute derived text |
| Previous/Fresh/Crowded | Exposed synthetic panels | Regression | Authored/templated; not natural generalization |
| REALTALK | Exposed prospective | Independent once; now training/diagnostic | Public release; research terms |
| QAConv | Exposed prospective | Independent once; now diagnostic | Annotations BSD-3-Clause; media transcripts research-only |
| LUFY/ConvoMem/MemUse | Exposed by earlier iterations | Not independent | Prior development exposure |
| ELITR-Bench | **Sealed/unopened** | Next independent candidate | Questions CC BY 4.0; transcripts CC BY-NC-SA 4.0; local noncommercial evaluation |

### 5.7 Supervision deficiencies

1. **Sparse complete positives.** 85 complete positives in 12,218 SEL7 candidate rows. The complete
   head cannot learn a robust sufficiency boundary from this.
2. **Deletion-only removal labels.** The removal head never sees two alternative incoming
   replacements at the same cut. It learns "is this original redundant?" not "which of these two
   replacements preserves the omitted claim?"
3. **Group-level labels, not claim-level.** A group is satisfied by alternative originals; the
   model is not taught which claim each original uniquely supplies.
4. **No ordered claim/role target.** Speaker, action, object, outcome and temporal/causal relation
   are not explicit labels. The semantic role features are input features, not supervised targets.
5. **Exposed training/evaluation overlap.** Archive, LoCoMo development, PersonaMem development,
   HaluMem early and REALTALK are all in fitting or diagnostics. The only sealed natural population
   is ELITR.
6. **No convergence/checkpoint record.** Fixed epochs; final heads; no early stopping or curve.
7. **Handwritten rule supervision is not learned.** The narrow repairs are code, not trained
   behavior; their interaction is not validated across boards.

### 5.8 What the training actually teaches

**Supervision provenance.** The SEL7, retention, continuation and packet labels are **derived from
source-verified witness groups and selector perturbations**, not new human annotations. The
underlying evidence groups were reviewed when the benchmark cases were built; the model labels are
automatic. The pretrained teachers were trained on external NLI corpora that were not acquired or
audited locally; they are inference-only diagnostics. No synthetic template is used as a positive
without a source-verified group.

It teaches **local correlates of evidence presence and deletion risk**: whether a candidate unit
contains a known evidence original, whether adding it makes a known group fit, and whether removing
a stock original breaks a known group. It does not teach the model to construct a complete evidence
set or to recognize the specific informational role of an original. The exact-packet experiment
teaches **which fixed packet is complete**, but it still depends on the candidate generator and the
retained-original projection. The pretrained NLI probes show that a model can score a claim when a
human supplies the claim, but the system cannot derive the claim from the question and history.
That is the supervision gap.

---

## 6. Current performance

### 6.1 Configurations compared

All numbers below are paired against the genuine unchanged Compression stock for the same request
and allowance. "Chars" = 6,000 serialized characters; "Tokens" = 8,064 Qwen input tokens with 128
reserved. A gain means Compression incomplete and candidate complete; a loss means the reverse.
"Earlier lost" means a context that was complete in the immediately preceding registered candidate
but incomplete in this one.

**A. Current candidate: fitted reconciliation + post-selection retention.** Current code and
weights. Archive/LoCoMo from the complete retained replay; PersonaMem from the complete retained
replay and post-selection failure recheck; HaluMem from the post-selection replay.

| Population | Allowance | Compression complete | Candidate complete | Paired gains | Paired losses | Earlier lost | Evidence in routed pool |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Archive | Chars | 34/46 | 46/46 | 12 | 0 | 0 | 46/46 |
| Archive | Tokens | 40/46 | 46/46 | 6 | 0 | 0 | 46/46 |
| LoCoMo exposed | Chars | 53/120 | 64/120 | 11 | 0 | 0 | 94/120 |
| LoCoMo exposed | Tokens | 64/120 | 75/120 | 11 | 0 | 0 | 101/120 |
| PersonaMem exposed | Chars | 60/120 | 82/120 | 24 | 2 | **4** | 116/120 |
| PersonaMem exposed | Tokens | 87/120 | 110/120 | 23 | 0 | 0 | 116/120 |
| Previous | Chars | 14/18 | 18/18 | 4 | 0 | 0 | 18/18 |
| Previous | Tokens | 18/18 | 18/18 | 0 | 0 | 0 | 18/18 |
| Fresh | Chars | 15/18 | 18/18 | 3 | 0 | 0 | 18/18 |
| Fresh | Tokens | 18/18 | 18/18 | 0 | 0 | 0 | 18/18 |
| Crowded | Chars | 8/8 | 8/8 | 0 | 0 | 0 | 8/8 |
| Crowded | Tokens | 8/8 | 8/8 | 0 | 0 | 0 | 8/8 |
| HaluMem early | Chars | 32/36 | 35/36 | 3 | 0 | 0 | 36/36 |
| HaluMem early | Tokens | 35/36 | 36/36 | 1 | 0 | 0 | 36/36 |

This table is **not one unified seven-board replay**. The Archive/LoCoMo/Previous/Fresh/Crowded
rows come from the complete `takeover-retained-reconciliation-gates-failed.json` replay; the
HaluMem row is the separate `takeover-native-postselection-reconciliation-halumem-early.json`
replay; the PersonaMem row is the separate complete replay plus the post-selection recheck. They
were written after the 16:33 continuation fix but were not written as one seven-board run. The
four PersonaMem failures are unchanged.

**B. Earlier connected-repack candidate** (the state that delivered all four PersonaMem
completions). This is the strongest PersonaMem-preservation candidate, not the current one.

| Population | Allowance | Compression complete | Candidate complete | Paired gains | Paired losses | Earlier lost | Evidence in routed pool |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Archive | Chars | 34/46 | 44/46 | 10 | 0 | 2 | 46/46 |
| Archive | Tokens | 40/46 | 46/46 | 6 | 0 | 0 | 46/46 |
| LoCoMo exposed | Chars | 53/120 | 63/120 | 10 | 0 | 1 | 94/120 |
| LoCoMo exposed | Tokens | 64/120 | 74/120 | 10 | 0 | 0 | 101/120 |
| PersonaMem exposed | Chars | 60/120 | 85/120 | 25 | 0 | 0 | 116/120 |
| PersonaMem exposed | Tokens | 87/120 | 109/120 | 22 | 0 | 0 | 116/120 |
| Previous | Chars/Tokens | 14/18, 18/18 | 18/18, 18/18 | 4/0 | 0/0 | 0 | 18/18 |
| Fresh | Chars/Tokens | 15/18, 18/18 | 18/18, 18/18 | 3/0 | 0/0 | 0 | 18/18 |
| Crowded | Chars/Tokens | 8/8, 8/8 | 8/8, 8/8 | 0/0 | 0/0 | 0 | 8/8 |
| HaluMem early | Chars | 32/36 | 34/36 | 3 | 1 | 1 | 36/36 |
| HaluMem early | Tokens | 35/36 | 36/36 | 1 | 0 | 0 | 36/36 |

The earlier candidate is the direct proof that the four PersonaMem cases are constructible with the
available pool and capacity. It fails two Archive character contexts and one HaluMem character
context. The later fitted-reconciliation candidate fixed Archive/LoCoMo/HaluMem but destroyed the
PersonaMem completions.

**C. Historical SEL7 handoff** (for context only; not current):

- Archive 46/46 chars (12/0), 46/46 tokens (6/0).
- LoCoMo exposed 55/120 chars (5/3), 67/120 tokens (3/0).
- PersonaMem exposed 70/120 chars (10/0), 100/120 tokens (13/0).
- Previous 16/18 chars (2/0), 18/18 tokens.
- Fresh 16/18 chars (1/0), 18/18 tokens.
- Crowded 8/8; HaluMem early 35/36 chars (3/0), 36/36 tokens (1/0).

### 6.2 REALTALK (exposed prospective; not current candidate)

| Policy | Characters | Paired gains/losses | Tokens | Paired gains/losses |
| --- | ---: | ---: | ---: | ---: |
| Compression | 34/120 | - | 40/120 | - |
| Semantic-only | 38/120 | 4/0 | 46/120 | 6/0 |
| SEL7 | 38/120 | 4/0 | 43/120 | 3/0 |
| Attribution-aware repack | 37/120 | 4/1 | 43/120 | 3/0 |
| Continuation (01:01) | 40/120 | 6/0 | 48/120 | 8/0 |
| Factual-confirmation follow-up (11:20) | 39/120 | 5/0 | 48/120 | 8/0 |

The routed pool had a complete witness on 79/120. Full-history witnesses fit on 119/120 characters
and 120/120 tokens. The single oversized case remains in the denominator. No REALTALK result
reaches the ten-gain bar. The population is exposed and was used in continuation training.

### 6.3 QAConv (exposed prospective; not current candidate)

| Policy | Characters | Paired gains/losses | Tokens | Paired gains/losses |
| --- | ---: | ---: | ---: | ---: |
| Compression | 96/120 | - | 111/120 | - |
| Frozen prospective candidate | 94/120 | 6/8 | 112/120 | 1/0 |
| Corrective/factual exposed replay | 103/120 | 8/1 | 114/120 | 3/0 |

The QAConv source review fixed 120 human questions over 120 distinct conversations. All 120
witnesses fit both allowances. With Compression at 111/120 tokens, the ten-gain requirement was
mathematically unattainable on the token arm (at most 9). The character bar is also not met (8
gains). The corrective replay lost two earlier REALTALK contexts. QAConv is exposed.

### 6.4 What is not comparable

- Do not combine the 16:42 seven-board retained replay with the separate HaluMem recheck into a
  single acceptance claim; they are different replay runs even though they use the same current
  continuation/reconciliation code.
- Do not combine the 01:07 resource profile with the current semantic candidate; it predates the
  semantic completion/reconciliation stages.
- Do not describe REALTALK or QAConv as untouched independent validation; both are exposed.
- Do not use the Archive 46/46 as independent evidence; Archive is training/regression.
- Do not use the 18/18 Previous/Fresh or 8/8 Crowded as natural independent evidence; they are
  synthetic/exposed regression panels.
- Do not use the 85/120 PersonaMem earlier candidate and the 82/120 current candidate as one
  configuration.

### 6.5 Strongest candidate verdict

No model passes all gates. The **current fitted-reconciliation candidate** is the strongest by
gate coverage (Archive, LoCoMo, HaluMem, Previous, Fresh, Crowded) but fails PersonaMem. The
**earlier connected-repack candidate** is the strongest by PersonaMem preservation and is the
existence proof for the four cases, but it fails two Archive and one HaluMem contexts. The
**historical SEL7 handoff** is weaker on LoCoMo characters. None is accepted.

---

## 7. The four PersonaMem failures in detail

### 7.0 Common pattern

All four cases share the same structure:

1. The required original is in the routed pool.
2. A complete context fits under the exact allowance.
3. An earlier stage (connected-repack/continuation) delivered a complete context.
4. A later fitted-reconciliation exchange replaces a necessary original with a topically similar
   original.
5. The current context is still under capacity; the loss is selection, not capacity.

The replacement texts are not random. They are topically close and share query words or facets,
which is exactly what the pointwise coverage features reward. The necessary originals carry a
specific experience, reason, outcome or hosting role that the replacement does not.

### 7.1 `personamem:10920f3b-f672-4d7f-89ad-2fe1f63d7151`

**Question (verbatim):**

> I decided to take a pause on creating film analysis videos for now. The constant demand for
> content on social media can be overwhelming, and I felt like I was losing touch with why I loved
> filmmaking in the first place. The need to constantly receive validation through views and likes
> shifted my focus away from the art itself, making the entire process seem more like a chore than a
> passion project. It's as though the urgency of maintaining a presence online overshadowed the joy
> I used to find in crafting a narrative and exploring themes through film. Taking this break feels
> like an opportunity to reconnect with my original motivation and rediscover what truly inspires me
> as a filmmaker.

**Registered evidence group:** alternatives `{129, 67}`. The sufficient original used by the earlier
complete context is **67**:

> Since we last talked, I've seen quite a few films that have really changed my perspective on
> cinema. Each movie offered something unique, whether it was an incredible storyline or stunning
> cinematography that just took my breath away. I've also engaged more deeply with the film
> community, attending several screenings and panel discussions where I had the opportunity to hear
> from industry professionals and like-minded enthusiasts. The conversations sparked during these
> events have been invigorating, and they have completely refreshed my enthusiasm for the art form.
> I believe this new involvement has also helped me develop a better understanding of what goes into
> making a film, right from the initial scripts to the final cut.

**Current replacement 64** is a film-news blog:

> Lastly, I started a blog where I share weekly updates and insights on film news and trends, which
> has been another exciting outlet for me. Creating a blog has not only provided me with a platform
> to express my thoughts, but it also helps me to connect with like-minded individuals who have a
> passion for cinema. The process of writing allows me to delve deeply into various aspects of films,
> from directing styles to cultural impact, sparking intense discussions in the comments section.
> Each post I craft feels like a mini exploration of a subject that excites me, and I've found that
> it encourages me to watch a wider range of films to provide quality content for my readers.
> Engaging with the film community in this way truly enhances my appreciation for the art form
> itself.

**Current context:** `{5, 6, 27, 64}` at 5,517 characters. **Earlier complete context:**
`{5, 6, 27, 67}` at 5,472 characters. The verified complete exchange is `67 in, 3 out` on the same
retained `{5, 6, 27}`; exact cost 5,472; reply-closed. Removal logits: beneficial cut **-0.634**;
harmful cut **-0.708**; cutoff **-0.693**. The removal head therefore blocks 67 and allows 64. The
witness and complete heads favor 67 by 1.553 and 0.873. The outgoing source 3 describes joining a
film club; its whole-source query cosine is 0.617. The insufficient 64 reduces weighted uncovered
query words to 0.016 vs 0.026 for 67; restoring the deletion-only value raises 64's risk by 0.100.
The head is responding to repeated query wording, not to what renewed the speaker's interest.

**Discovery/routing/shortlist:** 67 is routed and is in the nominees; 64 is routed and is the chosen
diagnostic option. The current context is incomplete because neither 67 nor 129 is selected.
**Exact reason excluded:** removal-risk cutoff. **Non-destructive recovery:** yes, keep the earlier
`{5,6,27,67}` or re-add 67 and remove 3. **Different order:** the connected-repack stage already did
it. **Signal:** present but used incorrectly by the removal head.

### 7.2 `personamem:ab2ae798-4c7a-45a1-83f7-316ee17efdaf`

**Question (verbatim):**

> I'm trying to decide whether I should attempt multiple types of workouts each week or stick to one
> type. Do you have any suggestions?

**Registered evidence:** original **21**:

> I experimented with different learning styles, trying to see which methods would resonate with me,
> yet it only led to further confusion rather than clarity in my studies. I explored visual learning
> by using charts and diagrams, but found myself overwhelmed by the amount of information presented
> at once. Additionally, I ventured into auditory learning, listening to podcasts and recordings, but
> struggled to retain specifics without accompanying notes. Even kinesthetic approaches, where I
> attempted to engage more physically in the learning process, left me feeling scattered and
> unfocused. Overall, while I was hoping to enhance my retention and understanding, it seems that
> mixing these styles only muddled my learning experience and created more questions than answers.

**Current replacement 58:**

> Recently, I explored various learning styles and discovered which method works best for me. It's
> fascinating how personal preferences can shape the way we absorb and retain information over time.
> For instance, some people are visual learners, benefiting from diagrams and charts, while others
> might find that auditory methods resonate more with their understanding. I even read about
> kinesthetic learners who grasp concepts moving or doing activities rather than sitting still. It
> really made me realize the importance of being attuned to what works for me to maximize my
> educational experience.

**Current context:** `{58, 64, 77, 78, 156}` at 5,204 characters. **Earlier complete context:**
`{15, 21, 78, 80, 156}` at 5,862 characters. 21 is routed but absent from both shortlists. 58 says a
method was found; it omits the prior experience of mixing methods and becoming scattered and
unfocused. The evaluator's `original_quote` asks for exactly that adverse experience. The question is
a workout question, but the source is a study-method experience; the model must transfer the
lesson ("mixing approaches left me unfocused") to the workout decision. The earlier candidate's
21 original was the only source with that adverse outcome. The current proposal mechanism ranks
study-method sources by topical similarity and chooses the positive "found a method" source.

**Discovery/routing/shortlist:** 21 routed; not in the fit nominations (the DeBERTa whole-original
rank is 3 of 42; the role-span rank is 38). **Exact reason excluded:** proposal admission, not
capacity. **Non-destructive recovery:** yes, the earlier complete context fits at 5,862.
**Different order:** adding 21 before the semantic exchange would preserve it; the current
continuation/semantic stage never offers it. **Signal:** present but used incorrectly by the
proposal shortlist; the whole-message DeBERTa rank shows the signal is recoverable.

### 7.3 `personamem:d0ac9ffe-0e45-43e2-8f5b-01f86f14862e`

**Question (verbatim):**

> I'm planning a weekend retreat to refresh my mind and spirit. Could you recommend a book that would
> complement this experience?

**Registered evidence group:** alternatives `{9, 5}`. The necessary original is **9**:

> I also joined a book club focused on romantic literature. It's fascinating how romantic literature
> can not only entertain but also provide deep insights into human emotions and relationships. In
> this book club, I've found that discussing the nuances of different narratives enriches our
> understanding of love, heartbreak, and everything in between. It also helps in connecting with
> others in a meaningful way, creating bonds over shared perspectives on the themes that resonate
> with us. Moreover, the club has become a cherished routine, giving me something to look forward to
> each week, where we dive deeply into the characters' journeys and their tumultuous romantic
> entanglements.

**Current replacement 162** is a dating-blog post:

> I published a reflective piece on my dating blog about personal growth through experiences, and
> the feedback was really encouraging. It was fascinating to see how my personal journey resonated
> with so many people who read it. Each story shared by my audience felt like a validation of the
> challenges we all face when navigating the world of dating. I had countless messages from readers
> who expressed their raw emotions, sharing their own ups and downs, which made me feel less
> isolated in my experiences. This exchange of thoughts not only bolstered my confidence but also
> created a sense of community among us, encouraging open dialogues about relationships and
> vulnerability.

**Current context:** `{15, 35, 48, 147, 157, 162}` at 5,698 characters. **Earlier complete context:**
`{9, 15, 35, 48, 147, 157}` at 5,701 characters. The current context is complete before the final
exchange; the exchange replaces 9 with 162 and loses the romantic-literature preference. The
complete and witness heads favor the harmful exchange, with a minimum margin of 0.933. The older
cosine protection preserves 9 in the native probe but blocks one of the verified Archive
recoveries; that is the tradeoff that prevented a simple guard. **Exact reason excluded:** the
conditional heads prefer 162, which is topically related to dating/relationships; the current
context's 9 is the specific book-club preference. **Non-destructive recovery:** yes, do not perform
the exchange; keep the pre-exchange context at 5,701. **Different order:** the pre-exchange context
is already complete; any later destructive stage is harmful. **Signal:** present but used
incorrectly by the conditional heads.

### 7.4 `personamem:9f8abbfe-84a6-4761-b791-f1d6e9763ffc`

**Question (verbatim):**

> I'm planning to host an unforgettable evening with friends. Can you suggest an exciting way to
> captivate my guests from start to finish?

**Registered evidence:** original **5**:

> I also organized a movie night where we featured classic thrillers. The atmosphere was electric,
> filled with anticipation as everyone settled in with their popcorn and drinks. We kicked off the
> evening with a timeless classic that really kept everyone on the edge of their seats, igniting
> passionate discussions about the characters and their motivations. After the first film concluded,
> our group couldn't contain our excitement as we delved into the intricacies of the plot, debating
> various angles and theories that left us pondering even after the credits rolled. It was truly
> rewarding to see how engaged everyone was as they shared their own perspectives and insights,
> making the experience feel much more dynamic and community-oriented.

**Current replacement 172** is an unengaging literary festival:

> I went to a literary festival once, but it felt overwhelming and unengaging, which was unexpected.
> The atmosphere was buzzing with excitement, and there were countless stalls filled with books, each
> beckoning with its own unique charm. However, despite the vibrant surroundings, I found myself
> feeling lost in the crowd, almost like a ship adrift on a vast ocean of literary enthusiasm. I had
> anticipated a magical experience filled with engaging authors and thrilling discussions, yet I felt
> overshadowed by the sheer number of attendees, making it hard to find a connection with any
> specific book or author at that moment. It was disheartening, as I had envisioned it to be a
> celebration of stories, but instead, I was left feeling disconnected from the very thing I love.

**Current context:** `{9, 172, 174, 175, 178}` at 5,961 characters. **Earlier complete contexts:**
`{5, 9, 174, 175, 178}` at 5,928 characters (connected-repack stage) or `{5, 80, 172, 175, 178}` at
5,995. The current context is complete before the final exchange; the exchange replaces 5 with 172.
One common retained original, **174**, is outside the projection used to score the exchange, so the
comparison does not see it. The current context is under capacity. **Exact reason excluded:** the
final exchange prefers the attending/festival account over the hosting/thriller account; the
complete head and the projection both miss the hosting role. **Non-destructive recovery:** yes, keep
5 and do not perform the exchange; the 5,928 context fits. **Different order:** preserve the
pre-exchange complete context. **Signal:** present but used incorrectly; the projection omission
aggravates it.

### 7.5 Exact coexistence for the disputed Archive/LoCoMo contexts

From `takeover-fitted-selection-conflict-ceiling.json` (SHA-256 `61334bda...`):

| Request | Add all required to current context | Fewest current originals to remove | Resulting exact characters |
| --- | ---: | ---: | ---: |
| Archive `62a22bf9041be501379bae3f` | 5,957 | 0 | 5,957 |
| Archive `df6097c9fa16e97028e8c9c8` | 6,164 | 1 | 5,922 |
| LoCoMo `conv-42:q12` | 6,305 | 1 | 5,965 |

The current context and every individually successful full alternative exceed 6,000 characters when
combined; the minimum-cut alternatives fit under both character and exact Qwen allowances. The
second Archive case has a complete 5,855-character exchange whose removal logit is -0.832, below
the -0.693 cutoff. The release's cosine guard blocks it; once the guard is removed, an incomplete
exchange over the identical retained context ranks higher. The complete exchange has witness and
complete-set margins of 0.507 and 4.282; the incomplete exchange has 4.056 and 7.812 with the same
-0.832 removal logit. The collective head scores those contexts 0.285 and 0.379. In LoCoMo, both
required additions fit with one cut at 5,965; the complete-set margin favors an incomplete single
addition 6.884 vs 3.845, and the witness margin favors a different incomplete pair 4.891 vs 4.551.
This is the same failure shape as PersonaMem: the scorer prefers a topically strong incomplete
context over a complete one with the same retained originals.

### 7.6 Non-destructive recovery analysis

| Case | Complete context fits? | Current cost | Earlier complete cost | Current loss mechanism | Non-destructive recovery? | Different order? |
| --- | --- | ---: | ---: | --- | --- | --- |
| `10920f3b` | Yes, 5,472 | 5,517 | 5,472 | Removal head blocks 67, allows 64 | Yes, keep 67 | Connected-repack did it |
| `ab2ae798` | Yes, 5,862 | 5,204 | 5,862 | 21 not shortlisted; 58 chosen | Yes, add 21 | Add before semantic exchange |
| `d0ac9ffe` | Yes, 5,701 | 5,698 | 5,701 | Harmful exchange 9 -> 162 | Yes, no exchange | Pre-exchange context complete |
| `9f8abbfe` | Yes, 5,928 | 5,961 | 5,928 | Harmful exchange 5 -> 172; 174 outside projection | Yes, keep 5 | Pre-exchange context complete |

The current failures are **not** caused by missing candidate availability, insufficient capacity or
serialization overhead. They are caused by the final decision procedure preferring a replacement
that is topically similar over an original that supplies the specific experience. A policy that
keeps the pre-reconciliation context and only allows an exchange when a pairwise comparator prefers
the new packet on the same retained originals would recover all four. The open question is whether
such a veto also preserves the Archive/LoCoMo gains; the exact coexistence table says those gains
need at most one cut, and the complete alternatives exist.

### 7.7 What information is missing vs used incorrectly

- **Used incorrectly:** the removal head's aggregate coverage/query-word signal; the conditional
  heads' preference for the topically similar replacement; the proposal shortlist's omission of 21;
  the projection's omission of 174.
- **Missing:** a representation of the ordered claim (speaker, action, object, outcome, time,
  causal relation) and a pairwise comparison of two replacements that holds the retained context
  fixed. The model can see "film," "blog," "learning styles," "book club," "movie night," but it
  cannot represent "hosted a thriller night and kept guests engaged" vs "attended an unengaging
  festival." The pretrained NLI models can score the claim when a human writes it, but the system
  cannot derive it.

### 7.8 Representative successes and failures

- **Success:** Archive `62a22bf9` and `df6097c9` are recovered by using the complete priority or
  complete head; the exact cuts fit. LoCoMo `conv-42:q12` is recovered by the fitted reconciliation
  in the current candidate; the earlier loss is resolved.
- **Success:** HaluMem `52e6d9cd...:5` is preserved by the post-selection retention fix (35/36
  characters vs 34/36 before). This shows the retention correction works on a case with a clear
  necessary original.
- **Failure:** `10920f3b` is the cleanest controlled contrast: same retained context, same outgoing
  original, two replacements; the sufficient one is blocked by the removal head, the insufficient
  one is allowed. This is a pure scoring failure, not retrieval.
- **Failure:** `d0ac9ffe` and `9f8abbfe` are pure destructive-exchange failures: the current context
  is complete before the exchange; the exchange makes it incomplete. No new evidence is needed.
- **Failure:** `ab2ae798` is a proposal-admission failure: the original is routed and the complete
  context fits, but the shortlist never offers it. The whole-message DeBERTa rank (3rd) shows the
  signal is recoverable; the role-span view (38th) does not.

---

## 8. Prior failed approaches: what not to repeat

| Approach | What was attempted | What was learned | Why it failed | Reusable component |
| --- | --- | --- | --- | --- |
| Recursive graph expansion | Traverse reply/adjacency/association edges recursively | Some verified links help; automatic traversal confuses events | No reliable event identity; graph edges are not evidence equivalence | Explicit reply/adjacency closure; bounded lookback |
| Automatic relationship construction | Build same-conversation/entity/continuation edges | Precision too low for selection | Parser rules confuse different events and speakers | Stored reply links, explicit speaker labels |
| Contextual embeddings | Adapt MiniLM representations to the selection task | No delivered benefit over frozen encoder | Candidate availability/selection, not embedding geometry, was the bottleneck | Frozen MiniLM; 384-d vectors; per-span pooling |
| Generic cross-encoder reranking | Rerank candidates against the question | Strong individual ranking; poor collective sufficiency | Pointwise relevance cannot establish set completeness | Teacher/diagnostic only |
| Extractive QA models | Use answer-span models to find evidence | Answer span is not an evidence set | Omits supporting/alternative originals; answers the question | None for selection |
| Learned feature ranking | Pointwise/structured rankers over candidate features | 269/270 individual comparisons; 0/12 archive recoveries | Strong individual ranking does not compose into a complete set | Feature families; cheap CPU inference |
| MiniLM representation adaptation | Projection/adapter training | 3/12 recoveries, same three with adapter disabled; 0/8 crowded losses | No new information; overfits exposed boards | Frozen encoder; no adapter |
| Token interaction | Token-level query/source interaction | 269/270 matched comparisons; 0 archive, 0 fresh gains | Same pointwise ceiling; no set construction | Token features; cheap scoring |
| Direct evidence-set prediction | Predict a set/action sequence directly | 8/46 archive complete; 1 gain/27 losses; 0 fresh/13 losses | Training target and candidate representation insufficient; set predictor collapses | Exact-packet labels; group alternatives |
| Add-only repair | Add evidence without removing stock | Recovered 1/12 with headroom; 0 at original capacity | Capacity requires cuts; add-only cannot recover displaced essentials | Preservation-first intuition; exact capacity |
| Marginal evidence selection | Score marginal contribution of an original | 6/4 LoCoMo chars, 4/0 tokens; lost archive/PersonaMem recoveries | Marginal pointwise score misjudges collective sufficiency | Retention/removal counterfactuals |
| Collective verification | Score global set summaries | Prefers incomplete pairs (0.280 vs 0.274; 0.379 vs 0.285) | Global summary loses the specific omitted claim; sparse labels | Collective head as diagnostic only |
| Removal-risk prediction | Predict whether removing an original is safe | Reduced some LoCoMo losses; suppressed archive/PersonaMem recoveries | Deletion-only, aggregate coverage; no matched replacement comparison | Retention head as a veto signal, not the sole decision |
| Exact before/after outcome supervision | Train on exact packet sufficiency (44,151 rows) | Held-family 9/0, 10/0; live 17/16 vs 18; lost archive; missed PersonaMem | Learns packet-level coverage, not the ordered claim; live candidate set/projection still wrong | Packet models as a pairwise veto candidate |
| Semantic-role features | Use pretrained role spans/coreference to link evidence | Role spans rank some originals (romantic literature 1st) but hosting 39th, workout 38th | Role frames identify participants, not the event the question needs | Role spans as auxiliary features |
| Entailment-based preservation | Use NLI to decide whether a packet preserves a claim | DeBERTa scores evaluator claims well; ordinary questions 8/10 and 5/10; EttinX 0.991 on insufficient packet | The system cannot derive the hypothesis; whole-packet NLI is not a preservation decision | NLI as a diagnostic/veto only after claim generation |
| Handwritten retention guards | Add narrow regex/ordinal/speaker/activity rules | Cleared Previous/Crowded; preserved some cases; displaced others | Rules interact; each fixes a case and can break another; benchmark-tuned | Speaker/role/reply primitives; not a general policy |
| Broader semantic discovery | Expand pool to 100/120 LoCoMo, 120/120 PersonaMem | Coverage improved; delivered completions did not | Discovery is not selection; the extra candidates are not chosen | Discovery for diagnostics; routed pool for live |
| Older beam/state search | `evidence_state.select(depth=3, width=3)` with pointwise set scorer | 32/6 PersonaMem, 4/8 LoCoMo, lost 7 archive char/6 token | Pointwise scorer plus beam states; no pairwise claim comparison | Beam infrastructure only after a new scorer |

**Do not repeat:** recursive graph expansion, automatic relationship construction, generic
cross-encoder reranking, extractive QA, MiniLM adapter training, direct set prediction, add-only at
capacity, marginal/removal pointwise selection as the final decision, collective global scoring as
the final decision, standalone NLI preservation without claim generation, or a new beam using the
same pointwise scorer. These have all been tried in this repository and failed for identifiable
reasons.

---

## 9. Independent evaluation readiness

### 9.1 Next population

**ELITR-Bench** is the registered future independent source under review in `transfer/DATA.md`.

- Authors report **271 manually written standalone questions** over **18 original technical
  meetings**.
- The question release is **CC BY 4.0**.
- The consented, de-identified human transcript release is **CC BY-NC-SA 4.0**, suitable for local
  noncommercial evaluation under its terms.
- The paper is `https://aclanthology.org/2025.coling-main.28/`; questions
  `https://github.com/utter-project/ELITR-Bench`; transcripts
  `https://ufal.mff.cuni.cz/elitr-minuting-corpus`.
- A repository history search for ELITR/AutoMin found no earlier use.
- The source-only adapter `research/context_development/elitr_sources.py` and
  `tests/test_context_elitr_sources.py` exist and are tested on constructed fixtures.
- **No ELITR transcript or question file is present.** No registration, roster, source review or
  candidate score exists. The population is genuinely unopened.

### 9.2 Suitability protocol

The established protocol requires:

1. Lock the authorized release, source lineage, licensing, structural eligibility, sampling seed
   and procedure, and the 120-question roster digest before baseline execution.
2. Seed `InfiniteMem-independent-suitability-v1`; order histories and author question locators by
   SHA-256; take one question per history per round until 120; deduplicate questions.
3. The evaluator verifies complete alternative groups of original evidence before scoring any
   policy. Development receives only the roster commitment and aggregate suitability result.
4. Run unchanged live Compression on the full roster at 6,000 characters and 8,064 Qwen input
   tokens (128 reserved). Compute, independently per allowance, how many incomplete Compression
   cases have a complete verified evidence group whose originals and reply dependencies fit.
5. A Compression count above 110/120 or a witnessed ceiling below ten in either allowance
   disqualifies the whole roster before candidate scoring. Infeasible cases stay in the denominator.
6. The same 120 cases carry forward if the roster passes. The frozen candidate receives ordinary
   question/history inputs and produces original IDs. Each allowance requires at least ten gains and
   zero losses.
7. No roster repair, substitution or resampling within a failed population.

This protocol has been recorded without accessing a new population. **No aggregate suitability
result exists for ELITR.** The ten-gain feasibility under both allowances cannot be asserted until
the roster is fixed and the isolated evaluator runs Compression. Do not weaken the requirement.

### 9.3 Access status

- No ELITR files downloaded; no labels/conversations inspected; no scoring.
- The candidate was **not** frozen before exposure because no candidate has passed development.
- The independent population remains sealed.
- The last external report's "independent population sealed" is still true.

---

## 10. Computational performance

### 10.1 Latest valid profile (not the current semantic candidate)

The latest complete 25,000-distinct-text profile is the 01:07-01:08 "qualified context" candidate.
It uses the same base heads, retention heads and continuation head, but **before** the semantic
completion/reconciliation code. It is therefore a lower bound / historical measurement, not a
qualification of the current stack.

**Host:** Apple iMac16,2, Intel Core i5-5675R @ 3.10 GHz, 4 logical processors, Windows, Python
3.12.10, ONNX Runtime 1.32.0, numpy 2.5.5, tokenizers 0.23.3, `OPENBLAS_NUM_THREADS=1`.

**History:** 25,002 rows, 25,002 unique original IDs, 25,002 unique message texts, 1,161 source
conversations including controls.

| Metric | Characters | Matched tokens |
| --- | ---: | ---: |
| Warm median end-to-end | **1,022.7 ms** | **2,508.8 ms** |
| Warm P95 | 1,322.1 ms | 3,084.4 ms |
| Warm maximum | 1,391.2 ms | 3,249.5 ms |
| Compression stock median | 659.2 ms | 1,844.1 ms |
| Compression stock P95 | 828.3 ms | 2,429.0 ms |
| Compression stock maximum | 923.8 ms | 2,605.4 ms |
| Added selector median (derived: end-to-end - stock) | 363.5 ms | 664.7 ms |
| Cold first request | 1,796.0 ms | 3,871.8 ms |
| Setup / index open | 365.7 ms | 419.1 ms |
| Append | 427.8 ms | 515.1 ms |
| Peak working set | **198,582,272 B (198.6 MB)** | **245,358,592 B (245.4 MB)** |
| Working set | 181,854,208 B | 231,030,784 B |
| Private commit | 175,005,696 B | 215,707,648 B |
| Page faults | 566,378 | 582,345 |
| Index bytes | 128,901,120 | 128,901,120 |
| Token sidecar | 26,279,936 | 28,327,936 |

The character arm meets the ~1 s / 25k milestone (1,022.7 ms) and the 250 MB target (198.6 MB).
The token arm is 2.51 s and 245.4 MB, just under the 250 MB target but far from the 1 s milestone.
The 500 MB ceiling is not approached. The `takeover-final-context-25k-*` profile is slightly slower
(1,083.8 ms / 2,810.6 ms; 198.8 MB / 245.7 MB); it is another earlier configuration, not current.
The per-request rows retain lexical, semantic, admission, expansion, selector-query,
route/source-read and token-card times; exact packing is folded into those stages and no separate
aggregate packing cost is persisted. Candidate discovery is part of Compression/routing, not a
separately reported stage.

### 10.2 Current candidate

**The current semantic fitted-reconciliation candidate has not been profiled.** The scripts
`profile-fitted-reconciliation.py` and `freeze-fitted-reconciliation.py` require
`takeover-canonical-reconciliation-gates.json` and a passing development gate; neither exists.
The last profile must not be presented as current qualification. The semantic stage adds per-span
encoding, semantic completion and reconciliation; its memory and latency are unmeasured.

### 10.3 Storage

| Component | Bytes |
| --- | ---: |
| Active head files (character) | 615,684 |
| Active head files (token, adds historical witness) | 749,005 |
| Frozen MiniLM ONNX | 23,046,789 |
| Semantic cache | 37,833,336 |
| Token packets (25k) | 26,279,936 |
| Index database | 128,901,120 |
| Token sidecar | 26,279,936-28,327,936 |
| Optional collective head (disabled) | 14,276 |

Model weights total about 23.8 MB (heads + encoder). Derived caches/indexes are additional.

### 10.4 Deployment vs evaluator overhead

The 25k profile is a single-arm request path; it does not include the evaluator's paired replay,
source review, feature extraction or training. The 25k histories are synthetic profile controls plus
real originals, with 25,002 distinct texts. The evaluator's full-history harness can use more memory
than the deployment path; do not mix them.

### 10.5 Requirements verdict

- CPU-only: pass for the measured candidate; current semantic stack unmeasured.
- Preferred RAM 250 MB: last measured 198.6/245.4 MB; current unverified.
- Absolute 500 MB: last measured well below; current unverified.
- Latency ~1 s at 25k: character pass at 1.02 s; token fail at 2.51 s; current unverified.
- Additional RAM must show quality benefit: not established for the current semantic additions.
- 25,000 distinct originals: pass for the measured profile.

---

## 11. Acceptance status

| Mandatory requirement | Latest verified status | Exact supporting artifact | Remaining deficiency |
| --- | --- | --- | --- |
| Archive 46/46 both allowances | **PASS** | `takeover-retained-reconciliation-gates-failed.json`, board `archive` | Training/regression board, not independent |
| LoCoMo >=10 gains, 0 losses each | **PASS** | same, board `locomo-exposed`: 11/0 chars, 11/0 tokens | Exposed |
| Preserve established LoCoMo recoveries | **PASS** | same, `preservation_failures: []` | Exposed; no independent replay |
| Preserve PersonaMem recoveries | **FAIL** | same, four `previously_complete_lost` | Four character contexts |
| Zero PersonaMem losses vs Compression | **FAIL** | same: 2 character losses; `takeover-native-postselection...` | d0ac9ffe, 9f8abbfe |
| Previous complete preservation | **PASS** | same, 18/18 both | Synthetic/exposed |
| Fresh complete preservation | **PASS** | same, 18/18 both | Synthetic/exposed |
| HaluMem preservation | **PASS** | `takeover-native-postselection-reconciliation-halumem-early.json`: 35/36, 36/36, 3/0, 1/0 | Post-selection replay; exposed |
| Crowded preservation | **PASS** | `takeover-retained-reconciliation-gates-failed.json`: 8/8 both | Synthetic/exposed |
| Wrong-conversation protection | **PASS (exposed)** | Crowded 8/8; Previous/Crowded speaker fixes | No independent natural test |
| Wrong-speaker protection | **PASS (exposed)** | `takeover-native-retained-reconciliation-previous.json`, `...crowded.json`; ordinal/reply guards | Narrow rules; no independent test |
| Genuine independent 10/0 both | **FAIL** | REALTALK 4/1, 3/0; QAConv 6/8, 1/0; later QAConv 8/1, 3/0 | No model reaches 10/0 both; populations exposed |
| CPU-only | **PASS (measured candidate)** | `takeover-qualified-context-25k-*` | Current semantic stack unmeasured |
| RAM <=250 MB preferred | **UNVERIFIED for current** | last measured 198.6/245.4 MB | Current semantic stack unmeasured |
| RAM <=500 MB absolute | **UNVERIFIED for current** | last measured 245.4 MB | Current unmeasured |
| Latency ~1 s at 25k | **UNVERIFIED for current** | last measured 1,022.7/2,508.8 ms | Current unmeasured; token arm >2.5 s |
| Exact capacity accounting | **PASS** | all receipts check 6,000 chars / 8,064 tokens + 128 | None |
| Immediate appended memories | **PASS** | `takeover-postselection-append-visibility.json`: both arms immediately visible | Targeted probe |
| Reproducible live execution | **PASS (checked requests)** | `takeover-postselection-semantic-request-order-audit.json`, `takeover-canonical-span-request-order-audit.json`, native rechecks | No single full seven-board run of current code |
| No benchmark-specific behavior | **PASS (explicit conditions removed)** | `audit_live_inputs.py`, `attribution.py`; 20 affected requests preserved | `compact.domain_of` latent; narrow post-failure rules |
| No evaluator leakage | **PASS (live path)** | 169 pins; patched `archive_cases`/`witnesses`/`read`/`domain_of`; zero benchmark helper calls | Narrow rules still content-tuned |
| Zero answering-model calls | **PASS** | all receipts `answering_calls: 0` | None |
| Production unchanged | **PASS** | no `src/llm_memory_lab` changes; HEAD `692d5c8` | None |
| Candidate frozen | **FAIL** | no `takeover-canonical-reconciliation-gates.json`; no freeze receipt | Candidate unfrozen |
| Final resource qualification | **FAIL/UNVERIFIED** | no current profile | Blocked on PersonaMem |
| Independent population sealed | **PASS** | ELITR unopened; no files/roster | None |
| Overall qualification | **FAIL** | four PersonaMem failures; no independent 10/0 | Not acceptable |

**Do not mark a requirement PASS because a historical configuration achieved it.** The table uses
the latest verified state for each requirement and labels the configuration.

---

## 12. Technical assessment

### 12.1 What is the strongest current model?

The strongest **current, reproducible** stack is the fitted-reconciliation ensemble with
post-selection retention, using the head set in section 3.3. It is the only current configuration
that passes Archive, LoCoMo, HaluMem, Previous, Fresh and Crowded on the exposed boards. It is not
accepted because PersonaMem fails. The strongest **PersonaMem-preservation** candidate is the
earlier connected-repack/continuation stack, which delivered all four PersonaMem completions but
missed two Archive and one HaluMem character contexts. There is no single strongest model that
passes all gates. The historical SEL7 handoff is weaker on LoCoMo characters and is not the current
state.

### 12.2 What does it genuinely accomplish that previous models could not?

- It combines Archive 46/46 and LoCoMo 11/0 at both allowances in one exposed replay, which earlier
  candidates could not do consistently.
- It reaches PersonaMem 82/120 characters and 110/120 tokens with 24/23 gains and only 2 character
  losses; the earlier SEL7 was 70/100 with 10/13 gains.
- It preserves Previous, Fresh, Crowded and HaluMem after the post-selection fix.
- It uses exact capacity, reply closure, speaker attribution and stock preservation with zero
  answering-model calls.
- It demonstrates that the four remaining PersonaMem cases are constructible: the earlier stage
  did it.

### 12.3 What did Codex accomplish after the last externally reported state?

Against the 16:42 four-failure state, Codex completed:

- a replacement-decision audit and a complete failure timeline for all four cases;
- a new exact-packet supervision population (82,386 rows; 44,151 fit) and two new packet models;
- a live pilot showing 17/16 vs 18 complete and rejection of the models;
- a contextual-score conflict certificate proving no fixed linear blend separates the Archive and
  PersonaMem pairs;
- acquisition and probing of DeBERTa, EttinX and Kniv;
- six grounding probes and a 169-pin qualification blocker;
- no new operational candidate, no freeze, no current resource profile, no independent evaluation.

Against the 17:56 externally confirmed state, **nothing happened**. The A/B instructions are not
represented in the repository.

### 12.4 What is the exact remaining technical problem?

The model cannot distinguish an original that supplies a specific experience, reason, outcome or
hosting role from a topically similar original that merely shares query words or facets. The
removal head is deletion-only and aggregate; the complete head is sparse and unstable; the
preservation exchange can replace the necessary original with the insufficient one. In all four
cases the necessary original is routed, the complete context fits, and an earlier stage delivered
it; the final decision destroys it.

### 12.5 Are the failures caused by the model, supervision, selection algorithm, proposal mechanism or another component?

They are a combination, with a clear ordering:

1. **Selection algorithm / destructive reconciliation** is the direct cause for `10920f3b`,
   `d0ac9ffe` and `9f8abbfe`: the current context is complete before the final exchange, and the
   exchange makes it incomplete.
2. **Scoring/supervision** is the direct cause for `10920f3b` (removal head) and contributes to
   `d0ac9ffe`/`9f8abbfe` (conditional heads prefer the harmful replacement).
3. **Proposal admission** is the direct cause for `ab2ae798`: 21 is routed but not shortlisted.
4. **Representation** is the underlying cause: the features cannot express the ordered claim, so
   the scorer cannot separate the replacements even when the candidate is present.
5. **Capacity/retrieval** is not the cause: all complete contexts fit and all required originals
   are in the routed pool.

### 12.6 Would additional training on the current objective and data plausibly help?

Not by itself. The exact-packet experiment is the strongest test of this: 44,151 exact-outcome
rows, 9/0 and 10/0 held-family gains, yet live complete contexts fell from 18 to 17/16, both
Archive recoveries were lost, and three PersonaMem cases were missed. The objective teaches
packet-level coverage, not the specific claim. More rows of the same pointwise/coverage objective
would likely improve held pair accuracy and still choose the wrong packet in the four cases. The
evidence supports a change in the decision rule and/or a claim-level pairwise target, not simply
more data.

### 12.7 Is the current architecture genuinely learning informational necessity?

No, not at the required level. It learns local correlates of evidence presence, deletion risk and
packet completeness. It does not learn the informational role of an original (causal reason,
outcome, hosting vs attending, prior adverse experience vs later success). The four failures are
exactly the cases where topical coverage is high but informational necessity is not. The
pretrained NLI probes confirm the distinction: a model can score a claim when the claim is supplied,
but the system cannot derive the claim from the question and history.

### 12.8 If sequential evidence construction was attempted, what distinguishes it from previous failed direct-set/collective approaches?

It was **not attempted**. The closest existing mechanism is the older `evidence_state.select`
depth-3/width-3 beam with a pointwise set scorer; it is not the authorized sequential construction
and it previously produced 32/6 PersonaMem, 4/8 LoCoMo and lost Archive contexts. The new
exact-packet experiment is a fixed-packet reranker, not a sequential constructor. No beam over
partial evidence sets, no multi-hypothesis retention, no sequential policy and no training data
for one exist.

### 12.9 Which mechanisms should definitively NOT be attempted again?

- Recursive graph expansion and automatic relationship construction.
- Generic cross-encoder reranking, extractive QA, MiniLM adapter training.
- Direct set prediction, add-only at capacity, marginal selection, collective global scoring.
- Removal-risk prediction as the final decision.
- Exact before/after packet supervision as the sole decision, without a claim-level pairwise veto.
- Semantic-role features or NLI as standalone preservation decisions.
- Handwritten retention guards layered without a monotonic preservation check.
- A new beam using the same pointwise scorer; it will reproduce the older beam's failures.
- Any benchmark-specific router, including `compact.domain_of` or question-phrase stripping.

### 12.10 Single strongest evidence-supported next development direction

**Preservation-first pairwise veto over destructive exchanges.** The primary change is not a new
packet chooser; it is refusing to destroy a context that an earlier stage has already constructed.
Keep the pre-reconciliation context as the incumbent; add evidence while it fits; when a cut is
unavoidable, allow at most one cut and require a pairwise packet comparator to prefer the new packet
over the incumbent on the same retained originals, with the outgoing original's claim represented
(speaker/action/outcome), not merely its query-word coverage. Use the existing exact-packet models
as the veto, not as the proposer. The first test is a veto replay on the seven exposed boards: it
must restore all four PersonaMem completions while retaining
Archive/LoCoMo/HaluMem/Previous/Fresh/Crowded. If it cannot, the missing signal is claim-level
supervision, and the next step is a claim-level pairwise target, not more pointwise training.

This direction is supported by the strongest evidence in the audit:

- All four failures were complete in the earlier connected-repack stage.
- The exact coexistence table shows complete alternatives fit with 0/1 cuts on Archive/LoCoMo.
- The harmful and beneficial exchanges share the same retained context; a pairwise comparator is
  the right decision shape.
- The exact-packet models already outperform on held-family pairs (9/0, 10/0); their live failure
  is that they are used to choose among packets, not to veto a destructive exchange.
- The removal head's failure is specifically a pairwise ordering failure at the same cut, not a
  missing candidate.

Risks: over-preservation could block the Archive/LoCoMo gains that need a cut; the packet models
were trained on eight exposed families and may overfit; the four cases are exposed; the current
candidate has no resource profile. The veto must be evaluated as a development gate before any
freeze, and a new independent population is still required for generalization.

### 12.11 Existing artifacts and trained components to reuse

- The connected-repack constructor and its 85/120 PersonaMem, 44/46 Archive, 63/120 LoCoMo state.
- `semantic_reconciliation.reconcile` add-first logic and exact cut options.
- `takeover-paired-replacement-supervision-summary.npz` and `-local.npz` as the pairwise veto
  candidate.
- `takeover-retention-fit.npz` and `takeover-personal-retention-fit.npz` as protection signals.
- The exact capacity/packing code, reply closure, speaker attribution and native replay harness.
- The four failure cases and the exact coexistence receipts as development tests, not independent
  evidence.
- The packet feature population and split for retraining the veto with a claim-level target if
  needed.

### 12.12 What evidence would establish that the proposed direction is materially better?

- The veto restores all four PersonaMem character contexts with zero losses and no new personamem
  losses against Compression.
- It retains Archive 46/46 both, LoCoMo >=11/0 both, HaluMem 35/36 and 36/36, Previous/Fresh 18/18,
  Crowded 8/8.
- It rejects the harmful exchanges (64, 58, 162, 172) and accepts the sufficient ones (67, 21, 9, 5)
  on the same retained contexts, with exact costs under both allowances.
- It passes the held-family packet comparison with a margin, not just the four exposed cases.
- It reproduces through the native request path with zero benchmark helper calls and zero
  answering-model calls.
- Only after that: freeze, profile within 250 MB / 1 s char, run the ELITR suitability protocol,
  and require >=10 gains/0 losses both allowances on the sealed population. A development-only
  improvement is not enough for a generalization claim.

If the veto cannot separate the pairs even with the exact-packet models, the evidence does not
justify another pointwise model; it justifies a claim-level representation/supervision effort or a
decision to stop and report the representation limit.

---

## 13. Recommended continuation (review only)

**Do not train another pointwise relevance, complete-set or removal-risk head.** The evidence shows
those objectives have reached their ceiling: they can rank individual candidates and packets, but
they cannot decide which of two topically similar replacements preserves the omitted claim.

**Recommended single direction:** a **preservation-first constructor with a pairwise packet veto**.

1. Start from the earlier connected-repack/continuation context, which is complete on all four
   PersonaMem cases and fits under both allowances.
2. Add evidence only while the exact allowance permits; never remove an original merely to make
   room for a topically similar replacement.
3. When a cut is unavoidable, generate at most one cut and compare the incumbent and the proposed
   packet on the **same retained originals** using the exact-packet model (or a retrained variant)
   plus the retention signal.
4. Require the proposed packet to win by a calibrated margin and to preserve the outgoing original's
   claim role; otherwise keep the incumbent.
5. Replay the seven exposed boards as a veto test. The success criterion is all four PersonaMem
   completions restored with no loss of Archive/LoCoMo/HaluMem/Previous/Fresh/Crowded gains.
6. If the veto passes, freeze the exact configuration, profile it on the 25k distinct-text index,
   and only then run the ELITR suitability protocol and the sealed 120-question evaluation.

**Why this direction:** it is the only one directly supported by the four failures. The failures
are not retrieval or capacity failures; they are destructive later-stage exchanges. The earlier
stage already produced the correct contexts. The exact-packet models are the only new component
trained on the right comparison shape (same retained originals, two packets), and they already
outperform on held-family pairs. The missing piece is using them as a veto rather than as a
proposer.

**Known risks:** over-preservation may block the Archive/LoCoMo gains that require one cut; the
packet models were trained on eight exposed families; the four cases are exposed; the current
candidate is unprofiled; the exact-packet model's live behavior was worse when used as a chooser.
The veto must be measured, not assumed. If it fails to separate the pairs, do not rename the same
pointwise model; treat it as evidence that the representation/supervision is insufficient.

**Exact starting point:** `takeover-paired-replacement-supervision-summary.npz` /
`-local.npz`, the four failure receipts (`takeover-retained-reconciliation-gates-failed.json`,
`takeover-native-postselection-reconciliation-personamem-failures.json`,
`takeover-personamem-paired-conflict.json`, `takeover-fitted-selection-conflict-ceiling.json`), and
the native replay paths in `research/context_development/live_continuation.py` and
`semantic_reconciliation.py`. Do not start a new beam, do not retrain the SEL7 heads, and do not
open ELITR.

---

## Appendix A: Key artifact hashes

| Artifact | SHA-256 | Bytes |
| --- | --- | ---: |
| `takeover-retained-reconciliation-gates-failed.json` | `b200a0f754c5bf9b415a9ee3adbb432fd7d7a3cc3d7bf2e87d624853cf023c69` | 12,211 |
| `takeover-native-postselection-reconciliation-personamem-failures.json` | `88343938e03eb588208e919f28eb194b1f0d604159e49047f6f8e8ccc7342fa9` | 52,660 |
| `takeover-fitted-decision-qualification-blocker.json` | `8eb7577c8cfcf6cf5cc60dbad6ffc341359502fcc35be3813263ee3e215e1ad4` | 16,845 |
| `takeover-semantic-grounding-qualification-blocker.json` | `ae83c3cf74ae8f4df281ee34374d08549902ffb09cd51236dd94f6f244496a5e` | 11,900 |
| `takeover-semantic-grounding-reference.json` | `0c4ac36ad022f4d7f0b5f9c6fb71dd785b118edaae96a3e8b3916b83e7799cdd` | 25,158 |
| `takeover-paired-replacement-supervision.json` | `264992e06c3f6121a8955660df3262c47b05fa91c96e433bb908dcc637faaf55` | 86,046 |
| `takeover-personamem-paired-conflict.json` | `7027ae2c2fc9f5739889803c5ffee34916858f9214bc2481533a72b2e251c471` | 23,077 |
| `takeover-fitted-selection-conflict-ceiling.json` | `61334bda6e542947af77f6d08c9f6ffa949771d5b2ef19a3ff299448560d19ef` | 28,266 |
| `takeover-paired-replacement-supervision-summary.npz` | `362a91483f43e36e87a0bfb58eccaec71b12a00c492c4f5a2f5ea976179f91ed` | 7,520 |
| `takeover-paired-replacement-supervision-local.npz` | `3a49743b8e351f898fda5c31a19c0de839b3ef11c6de261445948e93f406a62d` | 11,400 |
| `takeover-continuation-evidence-fit.npz` | `d4c1abc03dcd7ab595003a02468dafbdc624ba077daa44ed23783e8252329049` | 4,044 |
| `takeover-personal-retention-fit.npz` | `55b254043c288b342bb7a078933ccdb8e11140c7c2b77a08f5ac451586854617` | 3,990 |
| `takeover-retention-fit.npz` | `cffd7adbf759aad923fd2867393ae6cd945240006ab2792c263fe1c0f163f9ea` | 3,124 |
| `unified-witness.npz` | `5af5cc8e7459a75b65364e7d2c49a73ee8f30bae98e8158f36e8e4409cf40bce` | 134,552 |
| `unified-complete.npz` | `dbab25978e87ddcee020c4eb1e1bb7ae17345322268c2dd3354671f6a91c2ca8` | 134,544 |
| `unified-remove.npz` | `bd0724fe42c6807e6d1267731de8fa483cf8942e9347711107fd3be2d0c93c0c` | 133,546 |
| `unified-stock.npz` | `57ecff1fb1c1505abdffec607d731c00601012594796bd6162a5d8a045a5fd1e` | 2,700 |
| `stock-complete-verifier.npz` | `27ab3ed305b6c4ce9d88b06d0548016b0849d09e1e47818cca02278f4f48ec91` | 32,457 |
| `stock-complete-topical-verifier.npz` | `c0b258cc57aa71491760fe1e42785e4f9bc6a1837ddf822c4e09c87f0bf61b5b` | 46,988 |
| `stock-complete-live-verifier.npz` | `fd7f2fbf4bba9210ab5ce1e606f9a3a2c5ae77fa5fb1d2f4239fc634975165a1` | 119,739 |
| `general-witness-verifier.npz` | `c0606f2efcc1126ab43584889b3d3d8b1da5573aee18e3755658241781dba3a5` | 133,321 |
| MiniLM encoder | `b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21` | 23,046,789 |
| `takeover-qualified-context-25k-characters.json` | `105b41be97a6af73f0a4cdeca36fb86ea952ac28c3d345e12367cdbc027a6d12` | 64,545 |
| `takeover-qualified-context-25k-matched-tokens.json` | `eaa4482449e3a3a65b607cafee45fe204778647b437644482c4f792a932fb77b` | 130,175 |

## Appendix B: Key source excerpts

**Removal cutoff (`semantic_reconciliation.py`):**

```python
if outgoing:
    rows = np.stack([view.row(i, selected, packet) for i in sorted(outgoing)])
    risk = removal.network.forward(rows)[0][:, 0]
    if np.any(risk > -np.log(2.0)):
        continue
```

**Add-first, then one cut (`semantic_reconciliation.reconcile`):**

```python
additions = [option for option in options if option[3]]
candidates = additions or options
...
selected, _, _, append_only = max(
    candidates, key=lambda option: (priority[option[1]], option[2]),
)
if not append_only:
    break
```

**Fitted retention repack (`semantic_completion.py`):**

```python
blocked = {i for i, value in zip(cuts, risk, strict=True)
           if value > -np.log(2.0)}
...
blocked = {i for i, score in zip(disputed, logits[1:], strict=True)
           if score >= logits[0]}
```

**Stock completeness uses all three domain heads when `domain=None`:**

```python
def _stock_paths(domain):
    if domain == "archive": return (STOCK_MODEL_ARCHIVE,)
    if domain == "topical": return (STOCK_MODEL_TOPICAL,)
    if domain == "meeting": return (STOCK_MODEL,)
    return (STOCK_MODEL_ARCHIVE, STOCK_MODEL_TOPICAL, STOCK_MODEL)
```

**The latent benchmark router (not called on the current path):**

```python
def domain_of(edits):
    conversations = {m.conversation_id for m in edits.frame.history}
    if any(value.startswith("explainmeet") for value in conversations):
        return "meeting"
    if any(value.startswith("t_") for value in conversations):
        return "topical"
    return "archive"
```

## Appendix C: Reproduction commands (not executed)

Environment:

```powershell
Set-Location 'C:\Users\apple\Desktop\Projects\InfiniteMem'
$env:PYTHONPATH = 'scripts;.'
$env:OPENBLAS_NUM_THREADS = '1'
```

Semantic-grounding probe reproduction (already complete; do not overwrite receipts):

```powershell
$diag = 'outputs/context-selection-development'
.\.venv\Scripts\python.exe -sB "$diag/probe-grounded-relationships.py" ettinx
.\.venv\Scripts\python.exe -sB "$diag/probe-grounded-relationships.py" deberta
.\.venv\Scripts\python.exe -sB "$diag/probe-grounded-spans.py" ettinx
.\.venv\Scripts\python.exe -sB "$diag/probe-grounded-discourse.py"
.\.venv\Scripts\python.exe -sB "$diag/probe-grounded-packet-entailment.py"
.\.venv\Scripts\python.exe -sB "$diag/probe-workout-proposal-grounding.py" "$diag/workout-route-replay.json"
```

Packet model reproduction (already complete; the script refuses an existing output):

```powershell
.\.venv\Scripts\python.exe -sB outputs\context-selection-development\fit-replacement-outcomes.py
.\.venv\Scripts\python.exe -sB outputs\context-selection-development\fit-replacement-outcomes.py --fit
```

Candidate freeze/profile (currently blocked; do not run until PersonaMem passes):

```powershell
.\.venv\Scripts\python.exe -sB outputs\context-selection-development\freeze-fitted-reconciliation.py `
    --output outputs\context-selection-development\takeover-canonical-reconciliation-freeze.json
.\.venv\Scripts\python.exe -sB outputs\context-selection-development\profile-fitted-reconciliation.py `
    --arm characters --output outputs\context-selection-development\takeover-profile-fitted-reconciliation-characters.json
.\.venv\Scripts\python.exe -sB outputs\context-selection-development\profile-fitted-reconciliation.py `
    --arm matched-tokens --output outputs\context-selection-development\takeover-profile-fitted-reconciliation-matched-tokens.json
```

Independent ELITR evaluation (sealed; do not run until a qualified freeze and registered roster
exist):

```powershell
.\.venv\Scripts\python.exe -sB -m research.context_development.qualify_independent baseline `
    --freeze <qualified-freeze.json> `
    --registration <elitr-registration.json> `
    --roster <elitr-roster.json> `
    --private-baseline <private-baseline.json> `
    --public <suitability.json>
```

## Appendix D: Uncertainty and missing evidence

1. **Exact authorization timestamp.** The repository proves no writes after 17:56:47, but it cannot
   prove whether the A/B instructions arrived before or after that time. The absence of any A/B
   artifact is the reliable fact.
2. **Current candidate resource use.** No profile exists for the semantic completion/reconciliation
   stack. The 25k numbers are historical and belong to an earlier configuration.
3. **Exact parameter counts of the quantized teachers.** The release receipts and graph files are
   present; the quantized ONNX parameter counts were not recorded. The architectures and file
   hashes are exact.
4. **Current candidate's full seven-board run.** The latest complete retained replay is pre-post-
   selection; the post-selection fix was rechecked on HaluMem, Archive, LoCoMo and the four
   PersonaMem failures, but not replayed as one full seven-board run. The report labels the mixed
   receipts rather than merging them.
5. **Exact positive/negative counts for the unbound retention head.** The receipt records 9,676
   rows and 6,852 pairs, but not class counts. The personal head's 930 positives are from the
   materialized 15,057 rows; the receipt's 15,006 excludes 51 empty-feature rows.
6. **ELITR suitability.** No roster or aggregate baseline exists, so ten-gain feasibility under
   both allowances is unknown. Do not infer it from other populations.
7. **Duplicate handling for continuation rows.** The continuation fit receipt records rows and
   pairs but not a deduplication ledger; the training sources overlap exposed boards.
8. **No convergence curves.** SEL7, retention and packet training used fixed epochs and saved final
   metrics, not per-epoch curves or early-stopping checkpoints.

---

### Final status

The project is **not complete**. The current candidate is **not accepted**. The strongest current
candidate passes most exposed boards but fails four PersonaMem character contexts, two of them
losses against unchanged Compression. The four failures are constructible and were previously
constructed; the current decision procedure destroys them. The independent population remains
sealed. The next action is review of this report, not development.

This audit performed no training, benchmark evaluation, answering-model inference, production
integration, resumption command, Git mutation, artifact deletion or external-resource change. It
read the existing repository, receipts, fixtures and model headers, and wrote this report plus the
archived prior report copy.
