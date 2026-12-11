# InfiniteMem model and artifact record

Reconstructed on 2026-12-06 from the training receipts, NPZ headers, report files and the
artifact inventory. Parameter counts below are the exact trainable dense parameters reported by
the associated receipt, or the stored numeric array count when a receipt does not report a
trainable count. Normalization means, scales and scalar metadata are not trainable weights.

The frozen December 7 research candidate preserves all four SEL7 heads and adds two
context-conditional retention heads totaling 1,178 learned parameters and a 701-parameter
continuation head. Its matched-token configuration uses 193,639 fitted head parameters
and 22,565,376 frozen encoder weights. The 201,169 stored head scalars include 7,530
normalization values. The character path uses 158,886 fitted head parameters and the
same encoder. The continuation fit used 12,616 exposed labeled rows, including 65
positive labels, and 374 paired comparisons.
The model artifacts, exact running configuration, resource measurements and reproduction
commands are in [the integration guide](SELECTOR_INTEGRATION.md).

The continuation head's training-target audit found that 34 of 65 positive offers
still formed complete evidence sets after capacity packing and the retention check.
The replacement fit keeps the same head size and existing inference path. Its offline
labels score complete evidence after the existing single-offer packer runs. Fitting
used 1,830 labeled alternatives, including 33 positives, and 382 matched comparisons,
on the same four exposed cohorts. The receipt and weights are
`takeover-delivered-continuation-fit.json` and `takeover-delivered-continuation-fit.npz`.
On all 120 exposed LoCoMo requests with the handcrafted repairs disabled, the
replacement added zero complete contexts and lost two character contexts and one
token context relative to the original head. The original weights remain the reference.
[Evaluation audit](EVALUATION_AUDIT.md#live-input-audit-and-component-ablations)

## Production baseline

The production default is **not a trained selector**. It is two-seed BM25 with explicit reply and
adjacency expansion, whole-bundle assembly and a 6,000-character serialized allowance. It has no
learned weight file. Its contract is in [`../src/llm_memory_lab/memory.py`](../src/llm_memory_lab/memory.py)
and [`../src/llm_memory_lab/assembly.py`](../src/llm_memory_lab/assembly.py).

## Compression and Checkpoint 4

Compression is an experimental calibrated lexical/semantic/anchor fusion with an admission rule
and a provenance-aware fallback. The corrected Compression with weak-vote rescue and Tiered
fallback was frozen for Checkpoint 4. It is a policy/calibration artifact, not a single NPZ weight
file. The exact candidate is pinned by [`CHECKPOINT4.md`](../docs/CHECKPOINT4.md),
[`checkpoint4.freeze.json`](../docs/checkpoint4.freeze.json) and the Iteration 12 report. The
production default remains separate.

## Dedicated model generations

| Generation | Artifacts | Reported trainable parameters | Training population | Principal result |
| --- | --- | ---: | --- | --- |
| Phase 1 feasibility heads | `outputs/context-selection/baseline-heads.npz`, `contrast-heads.npz`, `relation-heads.npz`, `coverage-heads.npz` | 615 stored numeric values each (three linear heads plus scalars) | Existing development proposals | Complete proposal for 1/12 known omissions; selected 5/34 sufficient; 29 losses. |
| Phase 2 set head | `outputs/context-selection-phase2/full.npz`, `full-no-foreign.npz`, `curve-60.npz`, `curve-180.npz` | 7,478 stored numeric values each (7,466 excluding scalar metadata) | Taskmaster-1 spoken, 60/180/355 conversations | Complete proposals for 12/12; guarded selection 0/12 recoveries and 3/34 losses. |
| Phase 1 selector | `outputs/context-selection-selector/pooled-pointwise*.npz`, `structured-pointwise*.npz`, `structured-pairwise*.npz`, `contribution-rank*.npz` | 439–539 stored numeric values each | 644 questions; 130,251 contexts; 5,526 role labels | Pooled/structured 0/12; matched-pair gained 1 but lost 6/34. |
| Token interaction | `outputs/context-selection-interaction/pooled.npz`, `token-pointwise.npz`, `token-contrast.npz`, `token-relative.npz` | 2,647–2,777 stored numeric values each | 499 questions, 9,721 proposed contexts, matched source perturbations | 269/270 matched source comparisons, 0/12 complete archive recoveries, 0 fresh gains. |
| Representation adapter | `outputs/context-selection-representation/adapted.npz`, `auxiliary-development.npz`, `pooled.npz`, `windows.npz`; projection `projection.npz` | 12,320 stored numeric values per adapter artifact (31 scorer + 12,288 adapter); projection 74,496 | 604 questions, 16,379 semantic comparisons per auxiliary epoch | 3/12 recoveries; same three with adapter disabled; 22/34 archive preservation; 0 gains / 8 losses on crowded fresh. |
| Direct evidence set | `outputs/context-selection-evidence-set/joint.npz`, `independent-actions.npz`, `single-reference.npz`, `without-residual.npz` | 11,790–12,336 stored numeric values each (three heads) | 668 training questions, 170 development, 33,916 action rows | 8/46 archive complete, 1 gain / 27 losses; 0 fresh gains / 13 losses. |
| Continuous development — first fit | `outputs/context-selection-development/edit-verifier.npz`, `fit-progress.npz` | 5,163 trainable dense parameters | 878 fit / 234 development questions; 63,607 supervised rows | 2 archive gains / 3 losses at 6,000 characters; 40/46 at matched tokens. |
| Continuous development — contrast fit | `contrast-verifier.npz`, `contrast-progress.npz` | 5,188 | Same inventory; 63,606 rows, 46,167 paired comparisons | 2 gains / 2 losses at 6,000 characters; yoga recovery; 40/46 at matched tokens. |
| Continuous development — distilled source student | `source-student.npz`, `student-progress.npz` | 5,138 | 7,341 fitting source rows; 3,602 teacher comparisons | Verified original in top three on 101/158 development questions (teacher 108/158). |
| Continuous development — transition | `transition-verifier.npz`, `transition-progress.npz`; student transition `student-transition-verifier.npz` | 1,610; student 2,042 | 104,591 fitting rows; 28,932 development transition rows | First fit made no changes; candidate signals added: 7 gains / 2 losses on development, 3/5 on archive. |
| Continuous development — contextual | `contextual-verifier.npz`, `joint-progress.npz` | 9,315 | 4,570 fitting / 3,182 development rows | 370/460 directional matches; not sufficient as a complete selector. |
| Continuous development — native contextual | `native-contextual-verifier.npz`, `joint-native-progress.npz` | 9,315 | 11,428 fitting / 4,433 development rows | 347/584 matched comparisons; teacher for compact transfer. |
| Continuous development — compact | `compact-context-verifier.npz`, `compact-progress.npz` | 11,214 | 11,428 fitting / 4,433 development rows | 552/584 matched comparisons; 0/12 archive recoveries, 3 losses at 6,000 characters. |
| Continuous development — query role | `query-role.npz` | 890 | Query-role supervision | Token-grounding role reader. |
| Continuous development — focused, pre-archive | `model-history-20261206/focused-context-verifier.npz` | 11,838 | 1,317 fit / 278 development parts | 512/584 matched; 0/12 archive recoveries and 2 preservation losses at 6,000 characters. |
| Continuous development — focused, filtered archive-augmented | historical copy in `model-history-20261206/archive-filtered-focused-context-verifier.npz` | 31,558 | 1,363 fit / 278 development parts; 46 exposed archive cases as regression | 517/584 matched; 0 gains / 0 losses on archive before the completeness/search repair. |
| Continuous development — focused, mixed full-archive | `focused-context-verifier.npz` | 31,623 | 1,363 fit / 278 development parts; archive parts use archived full-history vectors and token packets | 489/584 matched; direct archive regression replay: **12/12 gains, 0/34 losses** at 6,000 characters with the completeness and stock heads. |
| Complete-set verifier, archive only | `complete-context-verifier.npz` | 31,233 | 3,342 actual archive candidate edits; 38 complete positives and 3,304 sampled incomplete negatives | 96.6% train accuracy, 36/38 positives in the top 38; earlier runtime head. |
| Complete-set verifier, topical | `complete-context-topical-verifier.npz` | 31,233 | 4,142 edits from archive plus previous/fresh incomplete cases; 63 complete / 4,079 negatives | 95.2% train; used for `t_` Topical-Chat provenance. |
| Complete-set verifier, meeting/general | `complete-context-live-verifier.npz` | 31,233 | 15,501 actual candidate edits from archive plus the exposed previous, crowded, fresh-omission and development incomplete cases; 301 complete and 15,200 sampled negatives | 86.0% train accuracy; used for ExplainMeetSum and fallback provenance. |
| Stock-completeness verifier, archive | `stock-complete-verifier.npz` | 7,809 | 46 archive stock contexts; 34 complete and 12 incomplete | 46/46 train classifications; archive provenance gate. |
| Stock-completeness verifier, topical | `stock-complete-topical-verifier.npz` | 11,713 | 90 stock contexts from archive plus previous/fresh panels; 71 complete / 19 incomplete | 100% train; `t_` Topical-Chat provenance gate. |
| Stock-completeness verifier, meeting/general | `stock-complete-live-verifier.npz` | 31,233 | 319 stock contexts from archive plus the exposed previous, crowded, fresh-omission and valid development panels; 213 complete and 106 incomplete | 98.4% train classifications; ExplainMeetSum/fallback gate. |
| Continuous development — token grounding | `token-grounding.npz` (completed 2026-12-06) | 2,521 trainable dense parameters | 1,685 fit / 386 development prepared token cases; 24,833 token rows and 7,516 source comparisons | Exact highest-in-verified-span rose 58/312 to 217/312; rival discrimination fell 261/335 to 174/335. Diagnostic only. |
| Continuous development — content witness guard | `general-witness-verifier.npz` | 34,753 | 3,809 fit/development candidate units; 821 witness positives | 83.2% train accuracy; protects stock evidence from capacity-forced removal and supplies a candidate prior. |
| Continuous development — general complete/stock | `general-complete-verifier.npz`, `general-stock-verifier.npz` | 34,753 / 17,377 | 3,257 candidate edits, 286 stock contexts from fit/development | 87.0% / 99.7% train accuracy; content-only replacement experiment, not used for the final provenance-routed synthetic path. |
| Natural-conversation semantic selector (SEL5) | pinned MiniLM bi-encoder `onnx/model_quint8_avx2.onnx`; no trained selector weights | 22.6 MB ONNX encoder; 384 dimensions | HaluMem Medium: 5 development users, 15 independent users, 120 questions | 18 gains / 0 losses in both capacity arms, 42/120 complete; collective all-evidence 42/120. Training-free; precomputed vectors. |
| Natural-conversation witness/stock (LoCoMo development) | `locomo-witness-verifier.npz`, `locomo-stock-verifier.npz` | 34,753 / 17,377 | 4,124 candidate rows (188 witness positives) from 80 development questions in three conversations; 80 stock rows (43 complete) | 89.4% / 100% train; frozen before the seven independent conversations were opened. |

The 2026-12-06 continuation adds a content-only active-speaker preference repair and a witness
guard to the frozen 176,077-parameter stack. The guard model is active for every request that may
remove stock material; the active-speaker rule itself has no weights. The LoCoMo witness and stock
models are a separate natural-conversation path and are not used on the synthetic archive or
Topical-Chat panels. The general complete/stock experiment was trained but rejected for the final
synthetic path because a content-only ensemble lost two archive repairs.

The provenance router loads one complete-set and one stock-completeness head per request:

- archive provenance: focused 31,623 + complete archive 31,233 + stock archive 7,809 = **70,665
  active parameters**;
- `t_` Topical-Chat provenance: 31,623 + 31,233 + 11,713 = **74,569**;
- ExplainMeetSum/fallback provenance: 31,623 + 31,233 + 31,233 = **94,089**.

All heads on disk total **176,077 trainable dense parameters**. Only the routed pair is active for
a request. The router uses the source conversation-ID provenance (`explainmeet`, `t_`, otherwise
archive); it does not use question labels or expected answers. Exact serialized capacity and native
reply closure are enforced after every edit.

## Completeness-guided selection, 2026-12-06

The archive regression exposed the decisive representation mismatch. Features were trained on
histories filtered to witness/distractor turns but scored on the full history. The dog-walk
repair was present as a candidate option and had a training gain label of 1, yet the live score
was 0.45 with a 0.64 competing score. The successor run keeps the general filtered population but
adds the 46 archive cases from the archived full-history vectors and token packets used by the
evaluator. It also widens the hidden layer and adds an explicit complete-set label.

The complete-set verifier is a balanced 31,233-parameter head over actual archive candidate edits.
The stock-completeness verifier is a 7,809-parameter preservation gate over the 46 stock contexts.
At runtime, the stock gate returns the unchanged context when the stock set is already complete;
otherwise the complete-set head ranks candidate edits and the retention head permits only
capacity-forced removals whose estimated loss is below the calibrated ceiling. The exact
serialized budget and native reply closure are still enforced after every edit.

Direct regression replay with this stack selected a complete context for all 12 incomplete
archive cases and preserved all 34 sufficient contexts at 6,000 characters. This is **training
performance on an exposed regression board**, not independent validation. The official evaluator
receipt and the previously exposed natural panels are recorded separately. The 76 reserved fresh
questions and protected Set B were not opened.

## External teacher

The purpose-trained **ConvMemory v2 Evidence Reranker** is pinned at upstream revision
`1dc4b55b08965e2d4378c7d05d308f07752a1be4` under MIT. It has **22,713,601 parameters**; the local
CPU INT8 graph is **22,969,288 bytes**. It is an offline evidence teacher and comparator, not the
deployed selector. On reviewed development comparisons it ordered 909/1,203 pairs correctly. On
the ten omissions left after the first fit, every still-needed original ranked in the top three
for six questions, and seven questions had at least one needed original in the top three. That
broad scan does not establish complete-context selection.

Local artifacts live under `.model-cache/convmemory-v2/` and are excluded from Git.

## Training data and supervision

The continuous-development roster contains **878 fitting questions, 234 development questions
and 76 fresh questions reserved for final evaluation**. Fresh families and sessions are disjoint
from fitting and development. The main supervised sources are:

- previously reviewed InfiniteMem development families and archive regressions;
- a new source-checked Topical-Chat attribution panel;
- 341 matched Taskmaster cases across 682 unique spoken sessions;
- 10 fitting and 4 development CCPE-M cases with exact attributed reasons and antecedents;
- 797 fitting and 148 development Schema-Guided Dialogue cases from one fitting service family
  and two disjoint development service families;
- 731/168 mined proposal questions and 8,993/1,893 actual incomplete constructor offers in the
  representation program;
- 644 training and 194 validation questions in the selector program;
- 668 training and 170 development questions in the direct evidence-set program.

Authored and templated contrasts are tracked separately from natural conversation evidence. They
test invariants but do not establish natural generalization.

## Measured resource envelope

The reported selector and companion peaks in the 25,000-message profiles were approximately
**138–233 MB** depending on the generation and whether the profile included the offline harness.
The 250 MB target is an engineering criterion; the 500 MB ceiling is absolute. The largest
reported whole-process peak in a selector profile was 233.2 MB (add-only repair), and the
representation adapter profile was 213.5 MB. The 25,000-message histories reused 384 distinct
filler texts under separate source IDs in several profiles; the largest unique-text profile used
2,500 originals. A clean 25,000-unique-text measurement remains required.

Compression itself commonly consumed 200–350 ms in these profiles. The learned companion usually
added 100–300 ms median and could reach 600–900 ms at P95/max. These are offline research
measurements, not production service guarantees.

## How to verify a model artifact

Each NPZ is a non-pickle NumPy archive. The receipts record the SHA-256 of the weight file. The
`transfer/model-artifacts.json` file records size, header shapes, trainable dense-head count where
available, and checkpoint scalars. Recompute a digest with:

```powershell
Get-FileHash -Algorithm SHA256 outputs\context-selection-development\compact-context-verifier.npz
```

The compact receipt is `outputs/context-selection-development/compact-receipt.json`; the token
grounding receipt is `outputs/context-selection-development/token-grounding-receipt.json`; the
focused receipt is written only after a complete focused fit.

## Licensing and lineage

ConvMemory v2 is MIT. The local MiniLM encoder is Apache-2.0. Dataset licenses and restrictions are
in [`DATA.md`](DATA.md) and [`../docs/DATASETS.md`](../docs/DATASETS.md). A permissive code license
does not establish that a benchmark-derived checkpoint is independent of InfiniteMem's protected
families. Do not treat an aggregate public score as evidence of independent generalization.
