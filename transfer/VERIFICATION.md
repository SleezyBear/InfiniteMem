# Verification and limits

The original December 6 inventory below is historical. The December 7 continuation
uses the later handoff at `692d5c8c032a07e92e551e7afc33d8d1cec12d8f` and has uncommitted
research changes. The prospective REALTALK test completed and failed the independent
gate. Current receipts and reproduction commands are in [the transfer](../TRANSFER.md)
and [the integration guide](SELECTOR_INTEGRATION.md).

The live-qualified continuation freeze passed every registered exposed preservation
gate. After adding restart coverage, the December 7 test suite passed 231 tests in
105.49 seconds while the replay was running. Ruff and dependency checks passed. The
final 25,000-original Boot Camp profile stayed below 250 MB in both
arms. Native Qwen independently reproduced 30 exact token counts from the final outgoing
requests. The [exposed results](../research/context_development/DEVELOPMENT.md#frozen-continuation-candidate)
and [final profile](SELECTOR_INTEGRATION.md#frozen-candidate-profile) identify the receipts.

After the live-input cleanup, the full suite passed 240 tests in 99.51 seconds.
Ruff, dependency checks, and Git diff whitespace checks also passed. The native
recheck preserved all 20 source-identified requests that could exercise the two
removed benchmark-specific features. [Live input audit](EVALUATION_AUDIT.md#live-input-audit-and-component-ablations)

Snapshot of the transfer repair and recovery review on 2026-12-06. This file records what was
checked, what was regenerated, and what remains unavailable. It does not claim that every
historical receipt was re-executed.

## Repository state

- Git branch `main`, `HEAD` `49c4017c29bdd0cd0f59e44a22885a0799e2e91a`, 23 commits reachable from
  HEAD. `origin/main` and `origin/HEAD` point at the same commit.
- No tracked file is modified or staged: `git diff --stat` and `git diff --cached --stat` are empty.
- At the first post-repair snapshot, 167 entries were untracked, approximately 2.2 MB: `research/`
  (101), `scripts/` 56–65 (32), docs 56–65 and context reports (19), tests (7), `transfer/` (7) and
  `TRANSFER.md`. At the final snapshot, 202 entries are untracked: `research/` (116),
  `scripts/` (32), `transfer/` (27), docs (19), tests (7) and `TRANSFER.md`. Nothing was staged,
  committed or pushed.
- The repository contains unreachable helper refs under `refs/codex/turn-diffs/...` that make
  `git log --all` fail with a bad-object error. The transfer history file therefore enumerates
  commits reachable from `HEAD`, not every dangling helper ref. No ref was deleted or repaired.

## Test and dependency state

```powershell
& .\.venv\Scripts\python.exe -sB -m pip check
& .\.venv\Scripts\python.exe -sB -m ruff check .
& .\.venv\Scripts\python.exe -sB -m pytest -q --basetemp .\.pytest_cache\lab-tmp
```

Results:

- `pip check`: no broken requirements.
- `ruff check .`: passed after the transfer-only string fix in `transfer/inspect_state.py`.
- `pytest`: **206 passed in 67.22 s** with the documented `--basetemp` directory. Running pytest
  with the default Windows temp directory produced 75 `PermissionError` collection errors in
  ignored `.pytest_cache` and `outputs/*/pytest-tmp` directories. Those directories were left
  untouched as instructed.
- `ruff format --check` still reports pre-existing formatting differences in older files. The
  new transfer helper and the two modified research modules were checked separately; unrelated
  files were not reformatted.

## Transfer inventory

`transfer/build_index.py` was inspected before execution. It enumerates filesystem metadata,
hashes tracked/untracked `.py`/`.md` files and selected top-level research NPZ artifacts, reads
document headings, and indexes IDs from a fixed allowlist of permitted historical ledgers. It
does not decode `datasets/`, `outputs/checkpoint4`, or protected names; the `classified()` function
marks them metadata-only. `transfer/inspect_state.py` reads NPZ headers/scalars, checks ZIP CRCs,
and records dataset sizes without opening dataset payloads.

Generated files:

- `artifacts.csv.gz` — 174,509 file and 10,261 directory entries; 12,335,517,235 logical bytes at
  the final snapshot.
- `inventory-summary.json` — totals, areas, 13 inaccessible directories, and the explicit
  `protected_payloads_opened: 0`.
- `verified-file-hashes.json` — 532 verified source/artifact hashes, 21,112,983 bytes total.
- `iterations.md`, `iterations.json` — all 1–65 iteration slots. Iterations 4, 15, 16, 25 and 26
  are marked unavailable; iterations 1–3 are represented by README cross-references.
- `case-index.jsonl.gz`, `case-index-manifest.json` — 156 files, 5,138 rows. Three named legacy files
  are unavailable (below).
- `git-history.txt`, `git-status.txt`, `git-working-tree-diff.txt`, `git-index-diff.txt` — generated
  from `HEAD`, `git status` and the two diffs.
- `interruption-state.json` — read-only ZIP/CRC and filename/status of the interrupted feature
  directories and model outputs.

The catalogue excluded `TRANSFER.md` and `transfer/` itself, as designed, to avoid self-reference.

## Inaccessible directories

Thirteen ignored directories denied access during the recursive catalog:

- `.pytest_cache/iteration29-*`, `iteration30-*`, `iteration31-*`
- `outputs/checkpoint4/pytest-tmp`
- `outputs/iteration10/verification/pytest-tmp`
- `outputs/iteration10-experiment/pytest-tmp`
- `outputs/iteration11/pytest-tmp`, `outputs/iteration12/pytest-tmp`, `outputs/iteration13/pytest-tmp`,
  `outputs/iteration14/pytest-tmp`
- `outputs/iteration27/pytest-*`, `outputs/iteration28/pytest-*`
- `outputs/setup/sandbox-pytest-cache`

These are ignored test scratch directories, not source or evaluation payloads. No ACL, ownership
or permission change was made. Their contents are not represented in the inventory or hashes.

## Missing named files

The case-index manifest names three files that are not present:

- `outputs/context-selection-repair/previous-results.json`
- `outputs/iteration36/case-ledger.json`
- `outputs/iteration36/results.json`

The surviving Iteration 36 file is `outputs/iteration36/assembly-audit.json`; the surviving repair
receipts include `archive-results.json`, `crowded-results.json`, `fresh-results.json` and
`source-review.json`. No outcome was invented for a missing file.

## Missing iteration reports

There is no standalone report for Iterations 4, 15, 16, 25 or 26. Iterations 1–3 are documented in
the project README. The consolidated feasibility review says no unique result is attributed to the
missing reports. This transfer does not fabricate them; `iterations.md` records the gap.

## Corrupted HISTORY.md

`transfer/HISTORY.md` existed as 17,032 NUL bytes, created at 01:28:40 on 2026-12-06. No alternative
copy was found by a recursive filename search. It was reconstructed from the original reports,
the feasibility review, the model receipts and the output ledgers. The new document explicitly says
it is a synthesis, not a recovered copy.

The remaining missing narrative documents were reconstructed the same way:

- `MODELS.md` — model families, exact stored/trainable counts, populations, outcomes and artifacts.
- `INTERRUPTION.md` — interrupted jobs, preserved hashes, recovery contract and commands.
- `CASES.md` — 12 known omissions, 46-case board, crowded failures, natural panels and index use.
- `DATA.md` — dataset inventory, licenses, restrictions and custody boundaries.
- `VERIFICATION.md` — this file.

All local links in `TRANSFER.md` now resolve. The transfer’s generated `iterations.md` inherits
some historical report formatting/encoding artifacts; those were left alone because they are not
transfer-package defects.

## Dataset presence

`dataset-presence.json` was regenerated. All 820 manifest files are present at the recorded sizes.
The manifest contains 13 datasets: LongMemEval, LoCoMo, LoCoMo-Conv, LoCoMo-Plus, LUFY, MemUse,
REALTALK, HaluMem, PersonaMem-v1, RUMBA, LMEB, NoLiMa and ConvoMem. No dataset payload was opened
to produce the presence or manifest records.

Licenses and restrictions are summarized in [`DATA.md`](DATA.md). Key constraints: LoCoMo and
ConvoMem are CC BY-NC 4.0; HaluMem is CC BY-NC-ND 4.0; NoLiMa has Adobe Research and per-book terms;
REALTALK and parts of LMEB have unresolved terms. Non-commercial and NoDerivatives material cannot
be treated as freely redistributable training data.

## Model artifacts

`model-artifacts.json` records **74** NPZ files from the eight dedicated research output roots,
with zero header-reading errors and 22 training receipts. `inspect_state.py` skips names matching
`held-out`, `reserved`, `set-b`, `ciphertext`, `sealed` or `private`. It records parameter-count
summaries and checkpoint scalars but does not execute a model.

The compact model is the completed baseline: 11,214 trainable dense parameters, 160 epochs, 552/584
matched development comparisons, zero complete archive recoveries and three preservation losses at
6,000 characters. Its receipt is
`outputs/context-selection-development/compact-receipt.json`.

The token-grounding model was resumed and completed during this recovery: 2,521 trainable dense
parameters, 24,833 token rows and 7,516 source comparisons. Its development diagnostic is recorded
in `outputs/context-selection-development/token-grounding-receipt.json`: exact highest-in-verified-
span rose from 58/312 to 217/312, while witness-versus-rival discrimination fell from 261/335 to
174/335. This is a diagnostic, not a complete selector.

## Evaluation boundaries

- Zero answering-model calls were made by this transfer repair or by the resumed token-grounding
  and focused jobs. Historical answer receipts were not re-executed.
- The 76 fresh questions were evaluated once after the first freeze and are now exposed; they
  remain regression evidence, not untouched validation.
- Protected Set B and the Checkpoint 4 vault were not decoded, indexed or summarized.
- The archive, crowded, natural-repair and development panels are exposed regressions. They can
  guide development but cannot serve as untouched final validation.

## 2026-12-06 completeness-guided recovery

The interrupted focused and token-grounding jobs were resumed. Token grounding completed at
2,521 parameters; its development diagnostic moved exact highest-in-verified-span from 58/312 to
217/312 while witness-versus-rival discrimination fell from 261/335 to 174/335. Focused features
completed and the archive regression was added from the archived full-history vectors and token
packets.

The final selector uses:

- a focused compact model (31,623 parameters);
- archive, Topical-Chat and meeting/fallback complete-set heads (31,233 parameters each);
- archive, Topical-Chat and meeting/fallback stock-completeness gates (7,809, 11,713 and 31,233);
- a provenance router based only on source conversation-ID style.

All heads on disk total **176,077** trainable dense parameters; active per request is at most
94,089. The freeze manifest is `outputs/context-selection-development/final-freeze.json`; the
human-readable record is [`FINAL_FREEZE.md`](FINAL_FREEZE.md).

Exposed panel results at 6,000 characters:

| Panel | Result |
| --- | --- |
| Archive (12 omissions / 34 sufficient) | **12 gains, 0 losses; 46/46 complete** |
| Previous natural repairs | **4 gains, 0 losses; 18/18** |
| Crowded failures | **0/0; 8/8 preserved** |
| Fresh omissions | **3 gains, 0 losses; 18/18** |
| Development validation, 113 cases | 2 gains, 1 loss; 71/113 complete |

At 8,064 matched tokens: archive 4 gains / 0 losses (44/46), previous 18/18, crowded 8/8, fresh
18/18, development 82/113 with 2/0. The two remaining token omissions are a capacity/search
diagnostic; the historical character board is complete.

These are exposed-regression or development results, not independent validation. The 76 reserved
fresh questions were evaluated only after the candidate freeze: at 6,000 characters the frozen
candidate gained **1** and lost **1** (18/76 complete before and after); at 8,064 matched tokens it
gained **3** and lost **0** (49/76 to 52/76). The character independent-quality gate is not met,
and one recovery is not substantial. The 76 cases are now exposed and cannot serve as untouched
final validation. The development panel's one remaining loss is the Topical-Chat `t_637…`
instrument question; the stock gate scored its complete stock 0.676 against the 0.65 threshold.

## 2026-12-06 SEL4 continuation

The preserved candidate remains unchanged. SEL4 adds a content witness guard and a narrow
active-conversation speaker-preference repair. On the exposed runtime regression panels it reaches
archive **46/46** (12 gains, 0 losses), previous **18/18** (4/0), fresh **18/18** (3/0) and crowded
**8/8**. Full-candidate replays reach development **85/113** (15/0) and the exposed 76 **76/76**
(58/0). At 8,064 tokens the archive remains **44/46** (4/0); the two omissions are the
capacity/search cases documented in [`SEL4.md`](SEL4.md).

A separate content-only LoCoMo selector was trained on three development conversations and frozen.
On 120 questions from the seven reserved conversations it gained **1** and lost **0** at 6,000
characters, and gained **0** and lost **0** at 8,064 matched tokens. The acceptance minimum of 10
gains per arm is **not met**; zero losses alone is not substantial improvement. Candidate evidence
was present in all 120 full-history cases, so the failure is selection, not retrieval. The seven
conversations are now exposed. The full-history harness peaked at **360,747,008 bytes**, above the
250 MB target but below the 500 MB ceiling; the 25,000-text compact profile remains 201.3 MB peak.
The exact SEL4 record is [`SEL4.md`](SEL4.md), `outputs/context-selection-development/sel4-freeze.json`
and `outputs/context-selection-development/locomo-independent-sel4-results.json`.



## 2026-12-06 SEL5 semantic independent result

SEL5 uses the pinned MiniLM bi-encoder with precomputed message vectors and a request-time
question vector. Candidates are ranked by cosine, the top four are offered, exact character/token
capacity is checked, and stock evidence above cosine 0.50 is protected. The selector uses no
dataset id or provenance prefix.

Five HaluMem Medium users were development. The remaining 15 users and 120 questions were sealed,
then opened once after `halumem-freeze.json`. The witness group is the complete mapped evidence
set, so the metric is collective sufficiency. The result is **24/120 to 42/120, 18 gains and 0
losses** in both the character and matched-token arms; candidate evidence is present in 120/120 and
all-evidence completion is 42/120 in both arms. This clears the 10-gain-per-arm independent bar on
a genuinely new naturalistic source. The process measured 282,943,488 bytes final working set,
322,056,192 bytes peak and 391,618,560 bytes private commit: above 250 MB but below the 500 MB
ceiling. The extra memory is the MiniLM model plus cached semantic vectors; no per-candidate neural
inference runs at selection time.

The result does not complete the project: the archive matched-token board is 46/46 via the SEL5 semantic top-12 arm, the
exposed LoCoMo seven gained 1 / lost 0 at characters and 0 / 0 at tokens, and the SEL5 LoCoMo
development diagnostic itself was 3 gains / 4 losses. The synthetic complete/stock heads still use
provenance routing. The exact record is [`SEL5.md`](SEL5.md) and
`outputs/context-selection-development/halumem-independent-sel5-results.json`.



## 2026-12-06 SEL6 unified / PersonaMem result

SEL6 combines the precomputed MiniLM ranking with learned witness and complete-set heads.
PersonaMem-v1 32k five-persona development was 5/60 to 11/60 (6/0 characters) and 5/60 to
51/60 (46/0 tokens). The fifteen-persona independent 120-question result was 4/120 to
9/120 (**5 gains / 0 losses, characters**) and 4/120 to 78/120 (**74 gains / 0 losses,
matched tokens**); strict all-evidence completion was 6/120 and 60/120. The character arm
fails the 10-gain independent bar; the token arm passes. The independent process measured
290.0 MB working set, 359.9 MB peak and 399.7 MB private commit. PersonaMem 32k/128k/1M
share personas and question texts; only 32k was used.

HaluMem Medium/Long share all 20 users and 3,189 question texts; Long was not used. The
strict HaluMem result remains 18/0 in both arms. The exposed alternative mapping is
30/58 characters (29 gains, 1 loss) and 30/59 tokens (29/0). The strict incompletes are
78 per arm; 154/156 had no missing evidence in the semantic top four and 146/156 mapped
at least one point to an assistant turn, so annotation/experience identity dominates.

## 2026-12-06 SEL7 genuine Compression correction

The SEL6 PersonaMem 74/0 matched-token and 5/0 character claims are invalid: they used
the first five history messages as stock, not Compression. HaluMem strict 18/0 and the
alternative 29/1 / 29/0 claims are invalid for the same reason. These historical
artifacts remain, but they are development diagnostics only.

SEL7 rebuilt the populations from cached genuine Compression stock and corrected two
case-construction defects. LoCoMo now requires every annotated evidence message
(collective sufficiency); prior LoCoMo totals, including the exposed seven, are invalid
for comparison. HaluMem independent 120 had only 114 unique case ids because repeated
question prefixes collided; its prior totals double-counted six cases.

Against genuine Compression, the unified content selector reaches the following
exposed development results:

- PersonaMem 120 exposed independent: 60/120 to 70/120 characters (**10 gains / 0
  losses**) and 87/120 to 100/120 matched tokens (**13 / 0**) under the
  preservation-first capacity policy.
- Archive 46: 34 to 46 characters (**12/0**) and 40 to 46 matched tokens (**6/0**)
  under strict evidence and conversation-thread/session candidate units.
- LoCoMo 120 exposed independent collective: 53 to 55 characters (**5 gains / 3
  losses**) and 64 to 67 matched tokens (**3/0**). The strict collective character
  board remains unresolved.
- HaluMem early development: 32 to 35 characters (**3/0**) and 35 to 36 tokens (1/0).
- Synthetic previous: 14 to 16 characters (2/0) and 18/18 tokens (0/0).
- Synthetic fresh: 15 to 16 characters (1/0) and 18/18 tokens (0/0).

The deployment character path was measured with 30 distinct queries on the pinned
25,000-message history (`matched=False`): Compression stock **743.5 ms median /
1,019.4 ms P95**; unified **927.4 ms / 1,147.9 ms**; paired overhead **165.3 ms
median / 195.7 ms P95** (ratio 1.227 / 1.291). Selector work was 179.0 ms median /
209.9 ms P95. Memory was **324.7 MB working / 369.8 MB peak / 431.6 MB private**.
Update append was 527.9 ms. A separate both-arm paired run measured ~5.8-6.0 s; that is
an evaluation harness assembling both arms, not the single-arm deployment request.
The selector overhead and the unmeasured token-arm deployment path remain latency
blockers.

The preservation-first policy meets zero losses on previous, fresh, HaluMem early,
PersonaMem and archive under strict evidence. LoCoMo characters still lose two and gain
six. PersonaMem, HaluMem and LoCoMo are exposed. LUFY and ConvoMem are also exposed by
prior iteration8 artifacts/code and are not independent. No untouched independent
population has been consumed. The project is not complete. The full record
is [`SEL7.md`](SEL7.md).

## Open gates

The clean 25,000-distinct-text compact profile remains 1,117 ms median and 1,693 ms P95/max.
The SEL5 semantic cache build measured 207.6 s for 25,002 texts (8.3 ms/message, 35.7 MB
cache); semantic query-only work was 8.0 ms median, 26.0 ms P95 and 29.5 ms max, smaller
than the old selector decision. The semantic build process measured 201.0 MB working set,
252.1 MB peak and 311.3 MB private commit. The known character-board gates pass, but final
independent quality is mixed: SEL5 passes the HaluMem 120-question bar at 18 gains / 0 losses in both arms; SEL6 PersonaMem passes at 8,064 tokens with 74 gains / 0 losses but fails the character arm with 5 gains / 0 losses; the exposed LoCoMo seven remains 1/0 at characters and 0/0 at tokens; the archive matched-token board is 46/46 via the semantic top-12 arm and characters 46/46. PersonaMem and HaluMem are now exposed, so a new independent population is required after the character fix. The project is not complete. The SEL4 full-history harness peaked at 360.7 MB, above
the 250 MB target and below the 500 MB ceiling. No production integration is claimed. The two
token-arm archive omissions and the natural-conversation selection failure are documented
limitations; they are not hidden or counted as successes.
