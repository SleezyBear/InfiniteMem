# Interruption and recovery record

Captured from the workspace after the previous session stopped. The purpose is to preserve the
unfinished continuous-development work without pretending that either job completed.

## What stopped

The last writes were:

| Local time (2026-12-06) | Path | State |
| --- | --- | --- |
| 01:17:26 | `outputs/context-selection-development/token-grounding.sqlite3` | Present; no journal. |
| 01:21:33 | `outputs/context-selection-development/compact-tokens.sqlite3` | Present. |
| 01:21:34 | `outputs/context-selection-development/compact-pooled.sqlite3` | Present. |
| 01:21:35 | `outputs/context-selection-development/compact-tokens.sqlite3-journal` | Present; SQLite hot journal. |
| 01:21:35 | `focused-checked-parts/fit-extra-edbc…d3f103.next.npz` | Staged write; no final target. |
| 01:26:02 | `TRANSFER.md` | Written before the history file. |
| 01:27:11 | `transfer/dataset-presence.json`, `transfer/model-artifacts.json` | Written by the inspection pass. |
| 01:28:40 | `transfer/HISTORY.md` | Created as 17,032 NUL bytes; content lost. |

No Python, pytest or Ruff process was running when the recovery review began. The absence of a
writer was checked before any copy or resume operation.

## Job A — focused feature preparation

The focused job prepares additional compact-scope features from the reviewed earlier/current
state variants and the spoken/CCPE/SGD supplements.

- `outputs/context-selection-development/focused-checked-parts/`: **1,233 complete fit parts**
  plus one staged `.next.npz`; no development parts.
- `outputs/context-selection-development/focused-parts/`: **518 complete fit parts** plus one
  staged `.next.npz`; this is the older partial source used for reuse.
- `focused-progress.npz`, `focused-stride2-progress.npz`, `focused-stride4-progress.npz`,
  `focused-context-verifier.npz` and `focused-receipt.json`: **absent**.
- The `.next.npz` files are valid ZIP archives but were never renamed to final targets. They are
  preserved and excluded from training.

The interrupted command is consistent with the code path:

```powershell
$env:PYTHONPATH = 'scripts;.'
$env:OPENBLAS_NUM_THREADS = '1'
& .\.venv\Scripts\python.exe -sB -m research.context_development.compact --focused --prepare-only
```

Before the 2026-12-06 recovery change, `compact --focused --reuse-prepared` would have trained on
whatever part files existed, even with no development population. That is now blocked by the
prepared-feature manifest and completeness check described below.

## Job B — token grounding

- `outputs/context-selection-development/token-grounding-parts/`: **2,071 complete parts**
  (1,685 fit and 386 development); no staged files.
- `query-role.npz`: present (890 stored numeric values).
- `token-grounding-progress.npz`, `token-grounding.npz` and `token-grounding-receipt.json`:
  absent before recovery.
- `token-grounding.sqlite3`: present; no journal.

The feature preparation was complete. The training pass had not written its first 20-epoch
checkpoint. It was resumed from the verified preparation on 2026-12-06 with:

```powershell
& .\.venv\Scripts\python.exe -sB -m research.context_development.token_grounding --reuse-prepared
```

Result: the token-grounding model and receipt were written. On the development diagnostic, exact
highest-in-verified-span rose from 58/312 to 217/312; witness-versus-rival discrimination fell from
261/335 to 174/335. This is a source-recognition diagnostic, not a complete-context selector.

The focused feature population also completed: 1,317 fit and 278 development parts, zero skipped.
The focused model trained to 11,838 parameters and 512/584 matched comparisons. Its pre-archive
context evaluation recovered **0/12** known omissions and lost **2/34** sufficient archive
contexts at 6,000 characters; the `previous` panel had 0 gains / 3 losses at characters and 0/0 at
matched tokens; the eight crowded failures had 0/0 at characters and 0/1 at matched tokens. The
previous focused artifacts are preserved under
`outputs/context-selection-development/model-history-20261206/`. The next fit adds the 46 exposed
archive cases as regression supervision; it is not independent evidence. That archive-augmented
model completed at 31,558 trainable dense parameters and 1,363 fit / 278 development parts
(517/584 matched comparisons). It preserved 34/34 sufficient contexts but recovered 0/12 omissions,
so it was replaced.

The mixed full-archive model completed at **31,623 parameters** (489/584 matched). The archive
complete-set verifier has 31,233 parameters; the live complete-set verifier also has 31,233; the
topical complete head has 31,233. The provenance router uses one complete head and one stock head
per request: archive 70,665 active parameters, Topical-Chat 74,569, ExplainMeetSum/fallback
94,089. All heads on disk total **176,077** trainable dense parameters. With the capacity-forced,
complete-verified removal path, the official exposed-panel results are now:

- archive: **12 gains / 0 losses** at 6,000 characters (46/46 complete); matched tokens 4/0
  (44/46);
- previous natural repairs: **4 gains / 0 losses** (18/18);
- crowded failures: **0/0** (8/8 preserved);
- fresh omissions: **3 gains / 0 losses** (18/18).

This is exposed-regression performance, not independent validation. The frozen candidate was
evaluated once on the 76 reserved cases: at 6,000 characters it gained **1** and lost **1** (18/76
complete before and after); at 8,064 matched tokens it gained **3** and lost **0** (49/76 to
52/76). The character independent-quality gate is not met, and one recovery is not substantial.
The 76 cases are now exposed and cannot serve as untouched final validation; a further candidate
requires a new independently held natural population. The clean 25,000-distinct-text profile is
complete: 1,117 ms median, 1,693 ms P95/max, 188.6 MB working set and 201.3 MB peak, within both
RAM gates. The remaining check is a new independent panel.

## Preserved interrupted artifacts

Copies are under
`outputs/context-selection-development/interruption-preserved-20261206T012135/`. They are outside
Git and are not read by training.

| Preserved file | Bytes | SHA-256 |
| --- | ---: | --- |
| `context-selection-development__compact-pooled.sqlite3` | 53,174,272 | `14b105b850cce4115f384dc30b34da8c504d51380607f1b118cc689a967eae59` |
| `context-selection-development__compact-tokens.sqlite3` | 30,920,704 | `c57dbcb4b98da0ca00b8343025ead037c9295f30de1d042de7bf3cd840d38336` |
| `context-selection-development__compact-tokens.sqlite3-journal` | 53,864 | `9695a67439332e9bc49f52313cf19b9a511cbfa871f76354aea13dee7fbe1949` |
| `context-selection-development__token-grounding.sqlite3` | 30,109,696 | `31c338293bf9a718dc71ade7e832618c043bfae40bbb18506b750db638c9e121` |
| `focused-checked-parts__fit-extra-edbc…d3f103.next.npz` | 19,313 | `3575daceccf9b1190d5363bb823a6d61f28f56256c837552aa2294f8765cf1c9` |
| `focused-parts__fit-extra-8445…4501.next.npz` | 8,224 | `e47eeeef69670c388cae7593e7c401eee2ea20b92e7c473d1f5e98c8b61d5a0d` |

The read-only ZIP/CRC inspection is in [`interruption-state.json`](interruption-state.json):
all completed part archives passed; the staged files were separated; no SQLite journal was
replayed during inspection.

## Safe resumption contract

The research code now writes completion manifests:

- `outputs/context-selection-development/focused-prepared.json` for focused compact features;
- `outputs/context-selection-development/compact-prepared.json` for the older compact features;
- `outputs/context-selection-development/token-grounding-prepared.json` for token features.

Each manifest records the exact written part names, skipped cases, a digest over every part, split
counts and any ignored staged files. Training refuses to start when:

- the manifest is absent (unless `--allow-unverified-prepared` is passed for a legacy artifact);
- a prepared part is missing or an unexpected part is present;
- any `.next.npz` file is in the training population;
- a part's bytes changed after materialization.

`--prepare-only` materializes or resumes features without training. It is the intended entry point
after an interruption. `--reuse-prepared` skips materialization and trains only after the manifest
check passes.

## Recovery order used

1. Verified no writer process.
2. Copied the staged files, SQLite caches and journals to the preserved directory.
3. Regenerated the transfer indexes and interruption state.
4. Added preparation-only and completeness checks.
5. Re-ran token feature preparation (all 2,071 parts verified), then trained token grounding.
6. Resumed focused feature preparation from the existing parts; the focused model is trained only
   after its manifest reports a complete fit/development population.
7. Evaluated on the permitted development and regression panels. Fresh and protected panels remain
   closed.

## What not to do

- Do not delete `focused-checked-parts`, `focused-parts`, `token-grounding-parts` or the preserved
  directory while the manifests are being completed.
- Do not run `--reuse-prepared` without checking the manifest. The old behaviour could train on a
  fit-only population.
- Do not replay the SQLite journal by hand or open it in a second writer. The compact cache is a
  derived research cache; the source messages and receipts are the authority.
- The 76 fresh questions and the seven LoCoMo independent conversations have now been opened and
  are exposed. Do not use them as untouched validation; acquire a new population for any further
  candidate. Protected Set B remains closed and may not be used to choose a model.
