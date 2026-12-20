# Reproduction and lineage

Run from the repository root in Windows PowerShell. The paths refer to the restored project on this Mac. These are the commands and conditions of the investigation. The research is complete. There is no continuation job. The frozen audit decision, its two design documents and its panel remain intact. No command involving a protected population is needed. Original records include histories and labels. Keep them local.

## Verify this workspace without changing any model

```powershell
$D = 'outputs/requirement-binding/natural-v1'
$F = "$D/feasibility"
$O = "$F/records"
$V = '.\.venv\Scripts\python.exe'
$T = '.\outputs\setup\torch-cpu\Scripts\python.exe'
$env:OPENBLAS_NUM_THREADS = '1'
$env:TOKENIZERS_PARALLELISM = 'false'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$env:FROZEN_THREADS = '1'
$E = "$D/joint-e8/e01-032812"
$L = "$D/joint-f1/e01-014356"
$C = "$O/trial-control-8629/e006-b018"
$B = "$O/trial-boundary-8629/e006-b018"
& $V -B -X utf8 -u "$F/confirm.py"
.\.venv\Scripts\ruff.exe check --no-cache $F
git diff --check
```

The check compares pre-update hashes and hashes all six arms' exported checkpoints for file integrity. It reconstructs the four possible subsets of each live collision pair, verifies costs, input equality and incompatible accepted outputs, then checks saved comparisons and clocks. The full intermediate training state hashes were checked separately by assess_trials.py --hash --quiet. INDEX.sha256 covers the final documents, diagnostic source and immediate JSON receipts plus nested checkpoint receipts and summaries. Each checkpoint receipt carries the binary hashes. The root Git revision and source pins are recorded in AUDIT.md and records/inventory.json. Local changes predated this investigation.

The verified starting state SHA-256 is 9d05a701229415cac862a94bf9e3aa55b53e26a8a4ed0f1d4ed7d7c1e4d921ef. The prior f1 lineage ends at 1a749f9ea20f5b4b6ecd4571e27d4ae48b2ac76832a94174074675fe14e8ccff. The next unconsumed batch is recorded in inventory.json. The exact order is in schedule.json. There is no scheduler and no historical RNG receipt. New diagnostic recovery states include Adam and Python, NumPy and PyTorch RNG. Do not mix trial states into f1. The actual previous f1 supervisor was stopped once its 14,356-view boundary was verified. That job was never restarted.

## Analysis on existing evidence

These regenerate derived reports. They leave weights alone. Use the original input tree and keep independent copies of records if comparing timing histories. Run one job at a time.

```powershell
& $V -B -X utf8 -u "$F/assess_trials.py" --hash --quiet
& $V -B -X utf8 -u "$F/generalization.py"
& $V -B -X utf8 -u "$F/loss_register.py"
& $V -B -X utf8 -u "$F/evidence_tables.py"
```

trials.json is the final matched analysis. Its paths include per-category counts, loss, clipping, changed-sign tests, margins, bootstrap ranges and gains/losses by arm. History tracks persistent and transient successes. trajectory.json is a second view of the same endpoints. initial-trajectory.json preserves the first two arms. The old summary helper parsed no-pair as no. The corrected helper reads the complete method name before the final seed and was verified against the primary matched analysis. No scoring, label or update changed. Original-level IDs in primary.json, xdev.json, loss-register.json, controlled-results.json and routed-results.json are authoritative for individual regressions.

## Original sequence for a separate diagnostic reproduction

Use a separate copy with the pinned local sources and inputs. Some scripts write new measurements or use existing validated work. Avoid replacing the archived evidence. The commands below document historical invocations, including the pre-optimization gate. They do not authorize new training.

1. Read-only investigation used the evaluation interpreter for dispatch_readonly.py with inventory, trace_live, trace_path, gradient_check, boards, probe_identity, bench_workers and swap_controls, each by name. The driver chooses the Torch interpreter for inventory, trace_path and gradient_check. Other evaluation programs used the evaluation interpreter, including conditional_path.py, nonliteral.py, analysis_tools.py and delivery_tables.py. freeze_panel.py used the Torch interpreter before fitting. measure_panel.py evaluated E and L serially. The original live v2 receipts and historical replays were reused. boards.py checked raw IDs, native Frame closure, costs and delivery with both genuine Compression and the learned selector. The official live evaluation was never replaced by cached timing.
2. The 12:57 decision.json pins SHA-256 of AUDIT.md, DESIGN.md, the corrected panel and E. Only its visible-input experiments proceeded. The two counterexamples do not appear in training. Original verification called method_trial.py with control 314159 --check --mode MODE --epoch N in a fresh Torch process each time, for modes off, prepare and prefix and N equal to 1 then 2 within each. verify_reuse.py compared all four updates per mode. parallel_panel.py on E was checked against all serial results before using it for measured endpoints.
3. Each main optimization call used the form below. For 8629, the unchanged control and boundary intervention were matched after each traversal. The controlled and full-route comparisons were made at their sixth measurement. The no-pair arm followed the same schedule as control. For replication, all three methods ran one at a time at each endpoint with seed 16391. Passes 1 through 6 are matched observations from the original design. The scientific stopping reasons are in the ledger. Full-batch lower-level checkpoints are published at multiples of three. Training mode was prefix except for passes 4 through 6 on 16391 where all methods reverted to off. The cache never changes an optimizer input or stores mutable model layers.

```powershell
# Invocation template with method, seed, mode and epoch as recorded above.
$env:OMP_NUM_THREADS = '3'
$env:MKL_NUM_THREADS = '3'
& $T -B -X utf8 -u "$F/method_trial.py" $method $seed --mode $mode --epoch $epoch
$endpoint = "$O/trial-{0}-{1}/e{2:D3}-b018" -f $method,$seed,$epoch
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
& $V -B -X utf8 -u "$F/parallel_panel.py" $endpoint
```

4. The two transfer commands below used the same open histories across checkpoints. The routed reference comes from the existing matched live record. After an allocation failure on the last arm, the first 96 records were retained, resume_serial.py completed 28 more without reuse, then transfer.py routed on B verified and completed the other 467 under restored memory headroom. The exact original serial helper is stored in records/serial-recovery-source.txt. Workers used one writer per case and disposable local state. Existing result hashes are checked before reuse.
5. Paired and inside-chat controls test hypotheses using supplied diagnostic histories. They do not add a deployed route. early_response.py inspected the first three updates without updating weights. source_strata.py reconstructed the fitting inventory for comparison without training. For extra_diagnosis.py the Torch process used PYTHONPATH set to src and .venv/Lib/site-packages to expose evaluation dependencies. Existing estimators were not promoted to supervision.

```powershell
& $V -B -X utf8 -u "$F/transfer.py" controlled $E $C $B
& $V -B -X utf8 -u "$F/transfer.py" routed $C $B
& $V -B -X utf8 -u "$F/paired_followup.py" --dev $E $C $B $L
& $V -B -X utf8 -u "$F/paired_followup.py" "$O/trial-no-pair-8629/e006-b018" "$O/trial-control-16391/e006-b018" "$O/trial-boundary-16391/e006-b018" "$O/trial-no-pair-16391/e006-b018"
& $V -B -X utf8 -u "$F/inside_chat.py" $E $C $B
& $T -B -X utf8 -u "$F/early_response.py"
& $T -B -X utf8 -u "$F/source_strata.py"
```

Clock files are the training workload authority across processes. No other process may run an optimizer concurrently. Each watch interval is 10,800 cumulative training seconds, with earlier scientific reviews at significant results. The last total is 4,146.289 seconds. Evaluation time is recorded separately. No clock threshold can authorize scaling.

