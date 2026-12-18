# HANDBACK — change log while another agent holds control

Purpose: whoever takes control back reads ONLY this file to learn what changed since the
handoff. Keep the "Current state" block true at all times; append to the log, never rewrite it.

Handoff baseline: 2026-12-16 ~02:00 AST (end of `execution.md` section "Second crash").
At baseline: e8 training finished; no Python process running; git status = owner's
uncommitted changes only (7 modified research files, untracked value-swap/scale-slot/average
modules and tests, outputs tarball parts). Nothing committed or pushed.

## Current state (overwrite this block on every update)
- Additional copies outside Git in Downloads\InfiniteMem-OneDrive-20261218 (11 data archives only) and Downloads\InfiniteMem-Private-20261218 (InfiniteMem-key.txt and InfiniteMem-key.tar.gz). Keep the private folder separate. Use the .tar.gz for restore_move.py --key.
- MOVE.md section 4 requires a new-machine GPU training feasibility assessment before joint-f1. Keep the CPU baseline intact. Report findings to the owner.
- Latest standalone guide copied to Downloads\MOVE.md, separate from the 11 archives. Includes repo-root restore and GPU assessment.
- Updated: 2026-12-18T17:09:52+04:00 by Codex. All times Dubai UTC+04. D = outputs/requirement-binding/natural-v1.
- Running jobs: none
- Step in progress: Push the updated guide through owner-managed Git. New machine follows MOVE.md.
- Selected checkpoint: pending. e8 all 19 original receipts including early mean plus late mean finished. All five missing replays and the late mean replay and binding probes are complete. Stage 1 unmet. No live-v2 or joint-f1 yet.
- New machine: the repo is already cloned, with the OneDrive files in the repo root. Read MOVE.md and execute its repository-root restore, verification and continuation steps. D=outputs/requirement-binding/natural-v1. The 11 archives are independent. A text key or key archive may be present. Never expose the key or decrypt Set B. Downloads paths refer only to the original laptop.
- Verify from root with .\.venv\Scripts\python.exe -X utf8 -B scripts/verify_move.py evaluation and .\outputs\setup\torch-cpu\Scripts\python.exe -X utf8 -B scripts/verify_move.py training. Expect 12,695 inherited views and 8,181 comparisons. Then .\.venv\Scripts\python.exe -X utf8 -B D/compare_e8_dev.py, replacing D with the path above. Exact test commands are also in MOVE.md. A staged restore passed all checks with the existing interpreters. New machine installation still needs its own checks.
- Next research decision: e8@34862 151 exact/260 complete/2947 extras, xdev 85/100. e8@32812 150/268/3355, xdev 85/98. Late mean avg-028711-034862 146/269/3583, xdev 89/106. Final 152/222/1355, xdev 84/91. All 364 open dev, 359 routable, xdev 227. These are raw, not delivered. No candidate exceeds 2/60 pair exact. Evaluate recall, surplus, earlier and joint xdev and binding together. Surplus includes unverified contents. Record choice and rationale in both ledgers before proceeding.
- After selection, run .\.venv\Scripts\python.exe -X utf8 -B -m research.context_development.requirement_binding_fullscale run --routing both --waves rival --checkpoint CKPT --tag live-v2 --threads 1. Test D/usefulness_live.py CKPT live-v2 --partial on first records. Use module score --checkpoint CKPT --tag live-v2 and D/usefulness_live.py CKPT live-v2 after 728 records. Compare raw parity. Separately run --boards xconv-dev with a distinct tag and --xdev in usefulness. Report genuine Compression and binder separately at 6,000 characters and 8,064 tokens. Only delivered contexts qualify.
- Next experiment is joint-f1, exact command in 2026-12-16 02:08:43 entry, three threads from selected CKPT plus verified value-swap endpoints x3. Probe every snapshot. Stop at a snapshot around 8k views if the probe remains flat. Keep all checkpoints. Do not add bulk negatives or change model, routing, production, storage, systems or dependencies. Never use protected data, evaluator metadata for selection or development families for training. No answering calls. Owner handles Git. Full rules are in HANDOVER.md.
- Machine issue: repeated unexpected reboots including one 0x1E bugcheck, last on Dec 16 at 18:23 after the probe completed 18:21. Cause unresolved. One CPU-heavy job only, replay threads 1, training at most 3. After any unclean shutdown run D/e8_recover.py and check for partial outputs. No stale partial job files at transfer.
- Files since takeover relative to D: modified HANDBACK.md, execution.md, fullscale_frozen.py and usefulness_live.py. Created e8_recover.py, e8_serial.py, ledger_updates.py, serial_probe.py, compare_e8_dev.py and usefulness_smoke.py. Added joint-e8/avg-028711-034862/{train.pt,model.onnx,head.npz,receipt.json,rendering.json}, binding-probe-dev.log under that mean and e01-020510, e01-022558, e01-024610, e01-028711, e01-030759, e01-032812, e01-034862 and e01. Temporary .part/.resume files retired. No runner active.
- Queue files present at update: curve-joint-e8-030759.log, curve-joint-e8-032812.log, curve-joint-e8-034862.log, curve-joint-e8-avg-028711-034862.log, curve-joint-e8-final.log, frozenv2-joint-e8-028711.log, frozenv2-joint-e8-030759.log, frozenv2-joint-e8-032812.log, frozenv2-joint-e8-034862.log, frozenv2-joint-e8-avg-028711-034862.log, frozenv2-joint-e8-final.log, joint-e8/avg-028711-034862/frozen-routes-both-v2.json, joint-e8/avg-028711-034862/margins-continuation-dev.json, joint-e8/avg-028711-034862/margins-convomem-dev.json, joint-e8/avg-028711-034862/margins-natural.json, joint-e8/avg-028711-034862/margins-new-natural.json, joint-e8/avg-028711-034862/margins-retained.json, joint-e8/avg-028711-034862/xdev-selection.json, joint-e8/e01-028711/frozen-routes-both-v2.json, joint-e8/e01-030759/frozen-routes-both-v2.json, joint-e8/e01-030759/margins-continuation-dev.json, joint-e8/e01-030759/margins-convomem-dev.json, joint-e8/e01-030759/margins-natural.json, joint-e8/e01-030759/margins-new-natural.json, joint-e8/e01-030759/margins-retained.json, joint-e8/e01-030759/xdev-selection.json, joint-e8/e01-032812/frozen-routes-both-v2.json, joint-e8/e01-032812/margins-continuation-dev.json, joint-e8/e01-032812/margins-convomem-dev.json, joint-e8/e01-032812/margins-natural.json, joint-e8/e01-032812/margins-new-natural.json, joint-e8/e01-032812/margins-retained.json, joint-e8/e01-032812/xdev-selection.json, joint-e8/e01-034862/frozen-routes-both-v2.json, joint-e8/e01-034862/margins-continuation-dev.json, joint-e8/e01-034862/margins-convomem-dev.json, joint-e8/e01-034862/margins-natural.json, joint-e8/e01-034862/margins-new-natural.json, joint-e8/e01-034862/margins-retained.json, joint-e8/e01-034862/xdev-selection.json, joint-e8/e01/frozen-routes-both-v2.json, joint-e8/e01/margins-continuation-dev.json, joint-e8/e01/margins-convomem-dev.json, joint-e8/e01/margins-natural.json, joint-e8/e01/margins-new-natural.json, joint-e8/e01/margins-retained.json, joint-e8/e01/xdev-selection.json
- Migration changes at repo root: updated .gitignore, MOVE.md, HANDOVER.md. Created .gitattributes, scripts/restore_move.py, scripts/verify_move.py, transfer/move-20261218.sha256, transfer/move-20261218-removed.tsv.gz and the ignored InfiniteMem-Move-20261218/OneDrive/InfiniteMem-01.tar.gz through InfiniteMem-11.tar.gz plus Private/InfiniteMem-key.tar.gz. All 142,096 removed baseline file paths and sizes are in the compressed TSV. Temporary migration traces and test mirror removed. The two local Python environments and local runtime stay on the laptop. Git includes selected formerly ignored scripts and ledgers with no duplicate in the portable data. No index staging, commits, pushes, or uploads by Codex.

## Log (append; newest last)
<!-- Format per entry:
### YYYY-MM-DD HH:MM — short title
- What was done (exact command, PID/task if long-running, thread count)
- Files created / modified / deleted (paths, sha256 for data and checkpoints)
- Results (numbers, with the file they come from)
- Decisions and why; deviations from plan; anything left half-done and how to resume it
-->

### 2026-12-16 02:01:15 +04:00 — takeover
- Read HANDOVER.md, execution.md from Finding 1: board v2 through the end, then HANDBACK.md. Ran git status --short --branch and Get-Process python* (none). No new evaluation or training results. Recheck all e8 and e7 average receipts and both base SQLite stores before resuming. Repository root C:\Users\madha\Desktop\Projects\InfiniteMem. Only open dev boards for evaluation. Keep dev annotations out of training.

### 2026-12-16T02:03:41+04:00 ? recovery verified
- Created D/e8_recover.py. From root ran .\.venv\Scripts\python.exe -X utf8 -B outputs/requirement-binding/natural-v1/e8_recover.py | Select-Object -Last 5. Serial read-only. Passed 60/60 state, graph and head hashes (19 e8 receipts and e7 average), 7/7 pinned source hashes, swap receipt, 364 unique IDs ? 2 arms and PRAGMA quick_check on both databases. No remaining 028711 interrupted log or cache. Its complete existing curve ends in xdev_joint 2 exact / 4 complete of 32. No deletion required.
- SHA256 value-swap-fit.json 6de8c3cbf453f014d930e22d82fc93aee1750b75b81079748baef274133d6705, fullscale/routes-both-v2.jsonl 8dbc9ade425c22c0447dc8c0a7a145d141fc2b9c749eb188ce3122f123c68c16, base.sqlite3 135ae76f7afaf53c0f30fe42a2e221d56c30230710e53ee9b31aef1c6fcefa19, base.tokens.sqlite3 ba51ea38df60d3eaf0139f77a944d2943e43fb5d42eb7278ddf8dcb5d129b8fd.
- Next: add checkpointing to the evaluation scratch script, preserving raw scoring. Git Bash path is C:\Program Files\Git\bin\bash.exe.

SHA256 of verified files (state / graph / head in order per checkpoint, from each receipt.json):

- joint-e8\avg-002049-008198 add769236ef7cbc31514b22bb0acb8ea0f707440da752045059d66b10f5cb698 fbd4f6bfd9d93fb656e6bd648a8b00a2591c6e7411604aeca63beb7bb08819b5 415478120cf06b8c012b195aaafa10343658176d4f26d65abc2d206bdde14cd3
- joint-e8\e01 241d7e87f8710ba4c0b90a60fb67d35098e60183682b46aa2091ea0b90280cf7 c37a6e932ee22a658f916eb8939b70a5a87bf61b42705d0f5fb922a3a6930729 20fc609851c364f816c56ede18e7496954a5028a83c0debe57d1f67391a476f0
- joint-e8\e01-002049 33f3e49604c699d133f09625af8b71d830a1d9f81014afc9fc5b7249c3d47873 be5a583609bf4efdfa06d8ee80926287096355446a0b44f63ad5d47e30865e84 89fe8cc3b0d0010b8331aef7b4a57543e7ab9de0527fac770f4c29f016fbcb34
- joint-e8\e01-004098 89212b9c723037ba4096d5d36cae12ceb860d4cdfec8e605744b5a1a64d14319 1bc8a65f57ea983e6a49110adf5c1368149ad44b2da455bb23087b32d00250c9 2700a73443188abc70d0c4d683501d54ddd982ea7f221673fb9c0899c9fbeb5f
- joint-e8\e01-006148 9f8c5e247b0d046a72e88ef8c5985bd3a967375abe856a67ede3ff9db7ded64d 6f4b757a8e4da8bce8882e459bb33380c2a767f5b7a56ac29e6f2bca9bc03e27 0b6cb4a888c3afa9cc46e2bc4e398d426f857564b769961bb679edf7d774e6f0
- joint-e8\e01-008198 a9ff097215e08612b5916d315fad880a54a43a693e48b1cb25e7f5c0b6839ede 2f11d59dcec1c11c2ce0126a8e692c491efdd8c1992bc2bc0d1a55f1e639f99e 2556ed4dd0acf2696c17405afc513c62319dc8b359019045fcd0807b5b4881d3
- joint-e8\e01-010248 c0293111ad0f0ed56147cc9a7bf426528a761b186c33984fc050b923671e5570 948bcdf5a120df7c5e1ddf86585d285a95921450acb271646ea051c2ce2a622d 8ba23d489faf2c14b3189bcd08d4995e28e6136c53b21d50245f1ba24b08973c
- joint-e8\e01-012298 2b85846e9d8f648a0fcde8c9708bc73161793948555c471f8bf3f3514539739b b94bd71142fcf306ec25607da2c0f6fd82bef527e4982ff865500a557a28fbea 4b02578da07d350ee2a146c7e76ec73e84a23bb6ee51eddc58265cf8a0345afc
- joint-e8\e01-014352 e04e9b0393da88269f6619efe8eb12a82e35ee8440441987ba5da071bef7aef6 5bf8ea3f555f4ba27950161386ffc45b7deb2d921d7ad71284f216d6f1fcdcdb b8cef954726472a26dad472cd3439ed1f399fa7d59c92b9d019469785d4a6f38
- joint-e8\e01-016407 e380f0466f336b86a371adf8a10a476cb12dab8dab54b60dc4b14bf950e52ab7 77d448db26818200b814405aa735b2ce0494732100c9437ac8e2003fd4fa9f47 d91a106e2a717e8bf46847084e630850111f203fa581533deec3e2e2c8fb7558
- joint-e8\e01-018458 11c13c37dfc0ceff9839ae06f9763cb703a3682a41d803ab2d4312a2a35a057c 1c86a25fd63a17aba07df6414b766a45835aae25ab9b7f03e2252f08a20ad32f 9d2f35db17e2975dc2ee1f55cbd350f80c0390b6914d5022be6cde43b5ee0171
- joint-e8\e01-020510 a892a51e9560acec40e519e4dd15ba2f17114bc7e94c2f8c1533dc4016d59e7d fe969a80d465ab1276664512f8a9c4fa864f66297c5228675ef0a2d592c8fd02 0d3c1162a1b169c4aaf2e58318a7777a3800321cfb84de0c490b40f2c4d4d188
- joint-e8\e01-022558 e3b093a9cc0807b10fe26fb318a716ea7cf98e0e054b9b99f15f282a50d91ff8 52e39cb412db3347d8062ab23b9bd0ee92f3c5927164539e9db826e79089fb15 3edc77de7e115923f77edc076f4c14629482b2d9eec5557989d91df2546bb0fb
- joint-e8\e01-024610 ba87affb79c61a626136ec39f078276e944535b7ca3f251cac0ffabfbc3f8ccb 35bff44d69215b80728486cfcca0073155bd41ec607ae2aed3afc7a8c550a54a 9654945c370d8f5924464b42ac4653c35a6c603fbaa55d505fc5e28a887ec12f
- joint-e8\e01-026658 9d1cacfc7c0268de11af62dbbb9cc3e2f5318db5a9417370824971bd45d4ba5b 25c1ded4363168d65ad1d561918295ead11ab5e61fab1c8a81e8330f9c6e041f ba54dff6b703747c2ca3add17c22dac4348e0f90f717bb3587b7620886f4dc68
- joint-e8\e01-028711 8a0a03efe5864b5e148f3e4edaed7593855bf8296ab3c4c2ffdaa4dceb62632b 2ac680b84fc5518b0cd1b5c79ba218ab381b7577be2c5396b0c871180abdcb97 55a6f2102e9123a49fab7fc7c1d592dbfb8bc2f02557c774405b644c355fb073
- joint-e8\e01-030759 089e567abdb008e925b9307d07da2d1be4bf6e4fbceef9c5ad8ba215daa581f0 e8bec01c90d7c466dd9e162fb6022417cc75e8730f8b4cbb35c770c288a2e430 b7b9cd2b1edef3c8637ba7c79d1e2cf9fab5f766b347a573e87e1b889527a349
- joint-e8\e01-032812 9d05a701229415cac862a94bf9e3aa55b53e26a8a4ed0f1d4ed7d7c1e4d921ef b3c1211440b08681af1f95880b5ce26df777fdc9fc32cf3d32107db9eba3742d 7f25ca010d4ab4c2440a213e2282f559c1bf2325a1daf59af4402e7cd8de0677
- joint-e8\e01-034862 cb51f2fe5f3dfbce6902827176bbd13047dc11b34709e79a040c3550710a082f bc76390b6d15e7bc6c806603b2cbfa3e6436feec2ee85443be4e8109f86e65d0 ac7a430973adea02cbc3c450c60b443fc54274a7f006db3c29f9c97427729ba5
- joint-e7\avg-002051-006156 60fedae95e562954d30006d37f14400a884ec0a34383f3bcd09fc08831f0e513 8edcc36fa9381da816b3adde71e3ef000c30241df5d9f313d6778ff87b58e0b4 17c0707b74b033f5d1ae95b36211c59d56959d20cc4af8366c74488ae1b7f93e

### 2026-12-16T02:04:42+04:00 ? Serial queue started
- .\.venv\Scripts\python.exe -X utf8 -B -u outputs/requirement-binding/natural-v1/e8_serial.py (PID 12292). FROZEN_THREADS=1 and OMP, OpenBLAS, MKL thread limits 1. Curve uses existing 3-thread ONNX settings. No inference or route changes. Replay scratch script now commits a validated per-request prefix and publishes the complete cache atomically. Prefixed input hashes include routes, model, head, base, cases and code. Successful publication removes the temporary prefix. Logs published only after validation.
- SHA256 fullscale_frozen.py 7c555e75cd82b1d3188b03496609154460e930dd3daf5b0a6fa78a8ae36b2759, e8_serial.py 2a6a63d1bd827972404c284608d3b3cbe34fe49182cfed834cf7cbc57cbfb122, e8_recover.py afe956fc7e0d4ebfc8d8c1a129a26bc60b2f79835bac307753703bab9f2dac4e

### 2026-12-16T02:04:42+04:00 ? frozenv2 e8 028711 launched
- C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\fullscale_frozen.py outputs\requirement-binding\natural-v1\fullscale\routes-both-v2.jsonl outputs\requirement-binding\natural-v1\joint-e8\e01-028711 > outputs\requirement-binding\natural-v1\frozenv2-joint-e8-028711.log.part 2>&1. PID 13044, ONNX threads 1. On success rename to frozenv2-joint-e8-028711.log.

### 2026-12-16T02:06:14+04:00 - 028711 progress and scoring review
- Queue in shell session 86486, venv supervisor launcher 10588 -> Python 12292 -> venv replay launcher 13044 -> worker 19020. Get-Process -Id 10588,12292,13044,19020 | Select-Object Id,CPU,StartTime. 5/364 complete at check in outputs\requirement-binding\natural-v1\joint-e8\e01-028711\frozen-routes-both-v2.resume. No second CPU job.
- Read existing frozenv2-joint-e8-*.log TOTAL rows and curve-joint-e8-*.log xdev rows. Example 024610: 144 exact, 253 complete, 2400 store + 63 other case + 106 gold-conversation surplus of 2920 selected. Use denominator 364 for overall, 359 routable only. No decision before remaining results.
- Inspection found usefulness_live.py treats supporting content as verified unnecessary, counts refusals as correct empty, loses source order in sets, measures characters with an extra comma and omits paired exact. Correct evaluator only. Keep genuine Compression and all routing unchanged.

### 2026-12-16T02:07:46+04:00 - Delivered-context evaluator revised
- D/usefulness_live.py SHA256 92e62793e53764f98691ec97d59edb3547922b705bd458aaf034095791d03ca1 -> b2179b3d0cd504928fbe13e8306d8418c023475df764714d361d45f90b60087a. Static compile passed. No inference change. Allowance-specific paired exact and complete, messages/chars/tokens with median/p95, status-based empty accuracy excluding failures, separate losses for refusals vs packing, live latency and peak. Character and token contributions use fully serialized count minus empty prompt, preserve delivery order, separate marginal costs by group. Treat unresolved support and alternative extras as unverified. Explicit no_history_needed with only empty accepted and explicit continuation scope are evidence, otherwise only annotation-backed exclusions count as verified unnecessary. No prepack evidence trace for Compression, report unavailable. Added --partial for early records and --xdev for separate board.
- Next test accounting on constructed edge cases and later first live rows. No live results yet. Serial job unchanged.

### 2026-12-16T02:08:23+04:00 - Initial evaluator checks
- Used .\.venv\Scripts\python.exe -X utf8 -B - via stdin, capped BLAS/OMP at 1, constructed two equivalent accepted options and simulated deliveries from board_cases(['natural'])[0]. Count-only capacity 8064. Passed both arms, alternative, verified distractor, unknown surplus, refusal and empty checks. No inference. Saved expanded checks in D/usefulness_smoke.py SHA256 e1348791e0a3af402acbe59384b57d15822dbceaa7202707486e22360265c40a including packing loss and support. These are fixtures, not live scores.

### 2026-12-16T02:08:43+04:00 - Expanded evaluator smoke checks passed
- OMP_NUM_THREADS=MKL_NUM_THREADS=OPENBLAS_NUM_THREADS=1 .\.venv\Scripts\python.exe -X utf8 -B outputs/requirement-binding/natural-v1/usefulness_smoke.py passed including the additive cost, packing-vs-refusal loss and support checks. Test again on genuine early records with --partial. No claims from simulated deliveries. 028711 saved 16/364 from outputs\requirement-binding\natural-v1\joint-e8\e01-028711\frozen-routes-both-v2.resume.
- Decision before late results: use all 364 as the board denominator, examine retention of complete cases, surplus from all sources (not a negative label), xdev exact and completeness especially earlier and joint, and paired value-swap probe behavior together. A checkpoint gaining exact through lost evidence is not an automatic winner. Compare e7 average as training-start reference. Report routed subset separately. Do not tune routing or thresholds.
- Future f1 command (PowerShell from repo root, set $D='outputs/requirement-binding/natural-v1' and $CKPT to selected path, keep terminal and append log). Use a new directory only. Confirm pins again first. The purpose is to test matched identifying-value comparisons with no added bulk exclusions. Keep controls and failed checkpoints.
```
outputs\setup\torch-cpu\Scripts\python.exe -X utf8 -B -u $D/run_module.py research.context_development.requirement_binding_joint_training $D/joint-f1 --threads 3 --template-cap 1500 --sgd-cap 3500 --natural $D/continuation-fit2.json --natural $D/natural-requests-fit.json --natural $D/xconv-fit2.json --natural $D/xconv-fit2-elsewhere.json --natural $D/scale-fit-v2.json --natural $D/scale-fit-both-v2.json --natural $D/scale-fit-idv-v2.json --natural $D/value-swap-fit.json --emphasis natural-requests-fit=3 --emphasis xconv-fit2-elsewhere=3 --emphasis scale-fit-both-v2=2 --emphasis scale-fit-idv-v2=2 --emphasis value-swap-fit=3 --certified $D/certified-exclusions.json --start $CKPT --exactness 0.5 --exactness-negative-only --conversation-relation >> $D/joint-f1.log 2>&1
```
- Only run this after live comparison. Probe all snapshots, curve and board-v2 replay serially. If no improvement over e8 flat control near 8k, stop only owned training PID at snapshot and record. Next controlled diagnosis should isolate value change vs order, availability of non-identifying originals and multi-message dependence. No architecture change or additional teacher. No commit, checkout, reset, restore, push, protected data, production, OS or dependency changes.

### 2026-12-16T02:33:02+04:00 - 028711 passed the prior power-off interval
- Get-Process python* | Select-Object Id,CPU,StartTime,WorkingSet64 and (Get-Content -Raw outputs\requirement-binding\natural-v1\joint-e8\e01-028711\frozen-routes-both-v2.resume | ConvertFrom-Json).rows.Count. PID 19020 accrued 1666 CPU seconds in 1693 wall seconds (one thread). 120/364 saved. No diagnosis of the original shutdown cause from this check. Continue serially.

### 2026-12-16T10:43:44+04:00 - Overnight interruption, owner requests recovery
- Old session 86486 and all its PIDs ended. No Python running on return (Get-Process python*). git status --short --branch unchanged from takeover. Get-WinEvent -FilterHashtable @{LogName='System';Id=41,1074,6005,6006,6008,1001,42,107;StartTime=[datetime]'2026-12-16T02:00:00'} plus XML EventData on both 41 events and System levels 1-3. Kernel-Power 41 at 03:01:41 with BugcheckCode 30 decimal (0x1E), SleepInProgress 0. volmgr 161 at 03:01:35 reports dump creation failed. The second 41 at 10:36:24 reports BugcheckCode 0, SleepInProgress 5. No WHEA boot errors, no power button timestamps. EventLog 6008 lists 02:48:59 and 10:06:48. The first timestamp predates the last saved resume file write (03:01:05), so do not use it to infer the exact failure instant. No evidence of a second replay after the first reboot. Cause unresolved.
- Get-FileHash SHA256 matches prior e8_serial.py, e8_recover.py and fullscale_frozen.py. Prefix joint-e8/e01-028711/frozen-routes-both-v2.resume readable with 244/364 cases, SHA256 364351b95dcd1c551e3107cb235f8653affae47c0f4c29f23bec32fb2df80bde. Only interrupted log frozenv2-joint-e8-028711.log.part is 0 bytes. Recheck all hashes, both SQLite stores and route prefix, then remove empty log and resume with one thread.

### 2026-12-16T10:44:20+04:00 - Post-crash verification and cleanup passed
- .\.venv\Scripts\python.exe -X utf8 -B - via stdin using e8_recover.check() and prefix checks. All 20 receipts (60 hashes), 7 e8 code pins, swap file, 728 route keys, SQLite PRAGMA quick_check on both base stores passed. Swap, routes, base.sqlite3 and base.tokens.sqlite3 SHA256 all match the 02:03 handback values. Prefix: 244 unique ordered case IDs and matching board and routed selections without duplicates. All six 028711 curve caches parse with expected counts 31/51/224/282/162/227. No final frozen cache. Deleted only the verified zero-byte D/frozenv2-joint-e8-028711.log.part via Path.unlink(). Preserve prefix, full input key validated again in replay before inference.

### 2026-12-16T10:44:25+04:00 ? Serial queue started
- .\.venv\Scripts\python.exe -X utf8 -B -u outputs/requirement-binding/natural-v1/e8_serial.py (PID 3932). FROZEN_THREADS=1 and OMP, OpenBLAS, MKL thread limits 1. Curve uses existing 3-thread ONNX settings. No inference or route changes. Replay scratch script now commits a validated per-request prefix and publishes the complete cache atomically. Prefixed input hashes include routes, model, head, base, cases and code. Successful publication removes the temporary prefix. Logs published only after validation.
- SHA256 fullscale_frozen.py 7c555e75cd82b1d3188b03496609154460e930dd3daf5b0a6fa78a8ae36b2759, e8_serial.py 2a6a63d1bd827972404c284608d3b3cbe34fe49182cfed834cf7cbc57cbfb122, e8_recover.py afe956fc7e0d4ebfc8d8c1a129a26bc60b2f79835bac307753703bab9f2dac4e

### 2026-12-16T10:44:25+04:00 ? frozenv2 e8 028711 launched
- C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\fullscale_frozen.py outputs\requirement-binding\natural-v1\fullscale\routes-both-v2.jsonl outputs\requirement-binding\natural-v1\joint-e8\e01-028711 > outputs\requirement-binding\natural-v1\frozenv2-joint-e8-028711.log.part 2>&1. PID 15840, ONNX threads 1. On success rename to frozenv2-joint-e8-028711.log.

### 2026-12-16T10:45:07+04:00 - Replay resumption verified
- Codex shell session 59494. Get-Process python* | Select-Object Id,CPU,StartTime,WorkingSet64: queue PID 3932, launcher 15840, active ONNX worker 20456, additional venv launcher 13456. The full input digest check inside fullscale_frozen.py passed. Read outputs\requirement-binding\natural-v1\joint-e8\e01-028711\frozen-routes-both-v2.resume with Python json.loads, SHA256 of json.dumps with rows sliced to [:244] matches the pre-restart file exactly. Progress advanced from 244 to 245/364, hence no restart from zero. Empty .log.part until completion is expected. Existing serial queue continues. No system settings changed.

### 2026-12-16T11:13:00+04:00 ? frozenv2 e8 028711 complete
- frozenv2-joint-e8-028711.log SHA256 7640d84297590d4a53fb3fe6d8de8af0c192877ad2d6ac9dfbedfb422a178c94. Raw development measurements only.
- joint-e8\e01-028711\frozen-routes-both-v2.json SHA256 fb88d5e89e1915cd1c34efbf59cb7763e8e8d36c5b3c8c45ce92e3d994c7d87e

```
outputs\requirement-binding\natural-v1\joint-e8\e01-028711
board                           n     routable        exact          exR     complete     selected     surStore surCaseOther  surGoldConv
natural                        51           50           26           26           42          182          120            0           17
new-natural                    31           31           10           10           24          167          127           11            9
harder                         42           42            4            4           27         1941         1733           98           57
retained                       60           60            1            1           50         3030         2775            0          114
convomem-dev                   60           56           17           17           41          267          222            1            7
continuation-dev               60           60           37           37           50           83           19            6            7
continuation-dev2              60           60           39           39           50           64            3            3            8
TOTAL                         364          359          134          134          284         5734         4999          119          219
```

### 2026-12-16T11:13:00+04:00 ? curve e8 030759 launched
- "C:\Program Files\Git\bin\bash.exe" -eo pipefail outputs/requirement-binding/natural-v1/curve_point.sh outputs/requirement-binding/natural-v1/joint-e8/e01-030759 > outputs\requirement-binding\natural-v1\curve-joint-e8-030759.log.part 2>&1. PID 14628, ONNX threads 3. On success rename to curve-joint-e8-030759.log.

### 2026-12-16T11:13:00+04:00 ? Queue halted
- RuntimeError('curve e8 030759 rc=3221225794, inspect outputs\\requirement-binding\\natural-v1\\curve-joint-e8-030759.log.part'). Inspect last launch and any .part log before retrying.

### 2026-12-16T11:15:51+04:00 - Windows curve launcher correction
- Earlier queue exited after 028711 was published correctly (134 exact/284 complete out of 364, 4999 store + 119 other + 219 same-dialogue surplus, frozenv2-joint-e8-028711.log). Git Bash failed before starting 030759 with Win32 error 5 creating its signal pipe. No 030759 curve files created. Removed the 134-byte failed launch log only. In e8_serial.py SHA256 25be1c404dacc9557c5713d6e8c3485c2e8c7a14520732ad2bbcdaefbaa74381, use sys.executable -X utf8 -B to call capture_margins.py CKPT new-natural natural continuation-dev convomem-dev retained, margin_sweep.py with same args selecting fields 1,2,9,penultimate exactly as in curve_point.sh, then xdev_selection.py CKPT. Existing settings retained, no new dependencies. Test against cached 028711 before continuing.

### 2026-12-16T11:15:55+04:00 - Direct curve parity passed
- C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\e8_serial.py --curve outputs\requirement-binding\natural-v1\joint-e8\e01-028711 on the existing caches matched every line of curve-joint-e8-028711.log after newline normalization (12 lines). No new inference or change to the cached data.

### 2026-12-16T11:16:00+04:00 - Serial queue started
- .\.venv\Scripts\python.exe -X utf8 -B -u outputs/requirement-binding/natural-v1/e8_serial.py (PID 12440). FROZEN_THREADS=1 and OMP, OpenBLAS, MKL thread limits 1. Curve uses existing 3-thread ONNX settings. No inference or route changes. Replay scratch script now commits a validated per-request prefix and publishes the complete cache atomically. Prefixed input hashes include routes, model, head, base, cases and code. Successful publication removes the temporary prefix. Logs published only after validation.
- SHA256 fullscale_frozen.py 7c555e75cd82b1d3188b03496609154460e930dd3daf5b0a6fa78a8ae36b2759, e8_serial.py 25be1c404dacc9557c5713d6e8c3485c2e8c7a14520732ad2bbcdaefbaa74381, e8_recover.py afe956fc7e0d4ebfc8d8c1a129a26bc60b2f79835bac307753703bab9f2dac4e

### 2026-12-16T11:16:00+04:00 - curve e8 030759 launched
- C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\e8_serial.py --curve outputs\requirement-binding\natural-v1\joint-e8\e01-030759 > outputs\requirement-binding\natural-v1\curve-joint-e8-030759.log.part 2>&1. PID 11568, ONNX threads 3. On success rename to curve-joint-e8-030759.log.

### 2026-12-16T11:16:24+04:00 - 030759 curve producing files
- Shell 79231, queue PID 12440 and curve launcher 11568. Get-Process python* and Get-ChildItem D/joint-e8/e01-030759 showed margins-new-natural.json and margins-natural.json by 11:16:15, capture PID 13652. Sequential three-thread curve then one-thread replay. The failed Bash launch left no artifacts.

### 2026-12-16T11:18:57+04:00 - curve e8 030759 complete
- curve-joint-e8-030759.log SHA256 e9a113038cdb6657f1cf1d215dd277244caa02fbcb5b75a1251337d6b1de9db9. Raw development measurements only.
- joint-e8\e01-030759\margins-new-natural.json SHA256 4ebd30e5215f7a29d1c0d4127c722ddec2c2774e8821dbb8f1175b5acd6bb47a
- joint-e8\e01-030759\margins-natural.json SHA256 6cc2f519f56a1fe6efb136083561db77ce8e603ef82d474f5169852d0e444864
- joint-e8\e01-030759\margins-continuation-dev.json SHA256 259fce47b285b3cdeb7ef43226a03e733a5587683d8190defcb0239fe556d82b
- joint-e8\e01-030759\margins-convomem-dev.json SHA256 2827e329405cfdac998e4f322ed25040c07b8d743f09246ca97cf85023726bbb
- joint-e8\e01-030759\margins-retained.json SHA256 80cc2b410b7c658d7eb83d700b29c31475997f004844e55b15726af1f2d3741b
- joint-e8\e01-030759\xdev-selection.json SHA256 9c6180d092743a4e600b392061b73d5fb7a1b10859418b6563181ae375d71af2

```
board n 0 separable
new-natural 31 12 11
natural 51 32 28
continuation-dev 224 179 161
convomem-dev 282 253 244
retained 162 30 0
outputs\requirement-binding\natural-v1\joint-e8\e01-030759
scenario                            n        exact     complete gold_current miss_current   gold_other   miss_other  sur_current    sur_other
xdev_current_scoped                65           35           44           87           27            0            0           39            0
xdev_earlier_implicit              65           26           31            0            0           87           45           28           14
xdev_earlier_scoped                65           27           30            0            0           87           47           30           10
xdev_joint                         32            2            3            0            0           86           57           10            6
```

### 2026-12-16T11:18:57+04:00 - frozenv2 e8 030759 launched
- C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\fullscale_frozen.py outputs\requirement-binding\natural-v1\fullscale\routes-both-v2.jsonl outputs\requirement-binding\natural-v1\joint-e8\e01-030759 > outputs\requirement-binding\natural-v1\frozenv2-joint-e8-030759.log.part 2>&1. PID 22360, ONNX threads 1. On success rename to frozenv2-joint-e8-030759.log.

### 2026-12-16T12:41:57+04:00 - frozenv2 e8 030759 complete
- frozenv2-joint-e8-030759.log SHA256 4ef3037cfb4e64c7dc803eb9c34e8d566515a7f64871e4e933d2b47a4d615086. Raw development measurements only.
- joint-e8\e01-030759\frozen-routes-both-v2.json SHA256 d97c677588faf2511b08195220ba12ed381ccf62391ae022d41126c3fb64dadb

```
outputs\requirement-binding\natural-v1\joint-e8\e01-030759
board                           n     routable        exact          exR     complete     selected     surStore surCaseOther  surGoldConv
natural                        51           50           27           27           39          123           69            0           13
new-natural                    31           31           11           11           22           92           59            9            8
harder                         42           42            5            5           19          692          606           35           11
retained                       60           60            0            0           24         1459         1291            0           58
convomem-dev                   60           56           17           17           37          155          117            2            3
continuation-dev               60           60           42           42           51           76           18            5            1
continuation-dev2              60           60           41           41           51           70            7            4            8
TOTAL                         364          359          143          143          243         2667         2167           55          102
```

### 2026-12-16T12:41:57+04:00 - curve e8 032812 launched
- C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\e8_serial.py --curve outputs\requirement-binding\natural-v1\joint-e8\e01-032812 > outputs\requirement-binding\natural-v1\curve-joint-e8-032812.log.part 2>&1. PID 19628, ONNX threads 3. On success rename to curve-joint-e8-032812.log.

### 2026-12-16T12:45:02+04:00 - curve e8 032812 complete
- curve-joint-e8-032812.log SHA256 463b577392f46bf197ac8358e0d082eae836fba86b2b3a3044d5bc02a4c8141c. Raw development measurements only.
- joint-e8\e01-032812\margins-new-natural.json SHA256 947ea381a8f0afaa30f7f63ca4f9d6c9c7030d1455e2bd60fb2f1a598f805323
- joint-e8\e01-032812\margins-natural.json SHA256 1791c455d6c25757d0754c1fa3e160fe5adbf2d6bf94d54a980cec5a268c4d01
- joint-e8\e01-032812\margins-continuation-dev.json SHA256 34c4a863dab8346b765b1a76711b6ee189a84a0b0d201d3efd1e863ddac3f2db
- joint-e8\e01-032812\margins-convomem-dev.json SHA256 f082c8d2eb3d5bb621c748d9a9e7d37a01afce80209ac461c66c8ae884062225
- joint-e8\e01-032812\margins-retained.json SHA256 3129a39c3b6edc941140991aba5d9daf414536b4c695ceb03f3445ccc734508e
- joint-e8\e01-032812\xdev-selection.json SHA256 cb88fca31221b14cbb3c87815652092ed149a1c0790c9c22fe643431b1620563

```
board n 0 separable
new-natural 31 11 12
natural 51 27 27
continuation-dev 224 182 173
convomem-dev 282 255 241
retained 162 47 0
outputs\requirement-binding\natural-v1\joint-e8\e01-032812
scenario                            n        exact     complete gold_current miss_current   gold_other   miss_other  sur_current    sur_other
xdev_current_scoped                65           34           40           87           31            0            0           35            0
xdev_earlier_implicit              65           25           29            0            0           87           48           33           11
xdev_earlier_scoped                65           23           25            0            0           87           53           41            6
xdev_joint                         32            3            4            0            0           86           61           19            5
```

### 2026-12-16T12:45:02+04:00 - frozenv2 e8 032812 launched
- C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\fullscale_frozen.py outputs\requirement-binding\natural-v1\fullscale\routes-both-v2.jsonl outputs\requirement-binding\natural-v1\joint-e8\e01-032812 > outputs\requirement-binding\natural-v1\frozenv2-joint-e8-032812.log.part 2>&1. PID 17996, ONNX threads 1. On success rename to frozenv2-joint-e8-032812.log.

### 2026-12-16T14:04:04+04:00 - frozenv2 e8 032812 complete
- frozenv2-joint-e8-032812.log SHA256 8de7b7137aaa825c1bc117d7889cc7faf0989f2045f539ad00e4c1b4857b1511. Raw development measurements only.
- joint-e8\e01-032812\frozen-routes-both-v2.json SHA256 99e08324362912ca8ceac2ef6319b79a1f0b3e781a047cf611c943d3557bae12

```
outputs\requirement-binding\natural-v1\joint-e8\e01-032812
board                           n     routable        exact          exR     complete     selected     surStore surCaseOther  surGoldConv
natural                        51           50           29           29           38          127           76            0           11
new-natural                    31           31           10           10           22          100           62           12            8
harder                         42           42            4            4           23         1165         1024           68           26
retained                       60           60            0            0           42         1968         1785            0           52
convomem-dev                   60           56           18           18           39          236          196            1            5
continuation-dev               60           60           44           44           52           70            8            5            4
continuation-dev2              60           60           45           45           52           64            0            4            8
TOTAL                         364          359          150          150          268         3730         3151           90          114
```

### 2026-12-16T14:04:04+04:00 - curve e8 034862 launched
- C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\e8_serial.py --curve outputs\requirement-binding\natural-v1\joint-e8\e01-034862 > outputs\requirement-binding\natural-v1\curve-joint-e8-034862.log.part 2>&1. PID 3952, ONNX threads 3. On success rename to curve-joint-e8-034862.log.

### 2026-12-16T14:07:29+04:00 - curve e8 034862 complete
- curve-joint-e8-034862.log SHA256 e05d919cd79d92e935c6ecd552d42a1b82f30da168c0c1ce9d81147e29703a59. Raw development measurements only.
- joint-e8\e01-034862\margins-new-natural.json SHA256 7f63c054fc50ed4b42217b7c4a916f561f48512a5de36aa5cb988360cc232b35
- joint-e8\e01-034862\margins-natural.json SHA256 cc11aca3df09f59f2696b8a7303c5387841df5c626373a5a2d2c42fe7ed1016b
- joint-e8\e01-034862\margins-continuation-dev.json SHA256 69a9a297b99b09c06b74e149b4d6b068bfabf36ae65c2fc90a5a151e794e3bd0
- joint-e8\e01-034862\margins-convomem-dev.json SHA256 63483088ae36721e458371d803d9560700b5977cb4aff7855d5acf4d77bfa456
- joint-e8\e01-034862\margins-retained.json SHA256 592593190e7d0fbeb3b08acec592e308db8b30adc8b8842cf54c3f8c33f547c7
- joint-e8\e01-034862\xdev-selection.json SHA256 7845deebc3cf4f1451aa5fb3775a7ce721cf731e14dacd14eb749da67910f984

```
board n 0 separable
new-natural 31 10 11
natural 51 30 32
continuation-dev 224 183 167
convomem-dev 282 241 246
retained 162 23 0
outputs\requirement-binding\natural-v1\joint-e8\e01-034862
scenario                            n        exact     complete gold_current miss_current   gold_other   miss_other  sur_current    sur_other
xdev_current_scoped                65           37           45           87           26            0            0           38            0
xdev_earlier_implicit              65           24           28            0            0           87           48           34           10
xdev_earlier_scoped                65           21           23            0            0           87           55           47            5
xdev_joint                         32            3            4            0            0           86           62           16            3
```

### 2026-12-16T14:07:29+04:00 - frozenv2 e8 034862 launched
- C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\fullscale_frozen.py outputs\requirement-binding\natural-v1\fullscale\routes-both-v2.jsonl outputs\requirement-binding\natural-v1\joint-e8\e01-034862 > outputs\requirement-binding\natural-v1\frozenv2-joint-e8-034862.log.part 2>&1. PID 20844, ONNX threads 1. On success rename to frozenv2-joint-e8-034862.log.

### 2026-12-16T15:26:34+04:00 - frozenv2 e8 034862 complete
- frozenv2-joint-e8-034862.log SHA256 a24357fa23d890255c8e1afcf0c720281eb724caad67dbd51f4ed5aa7a5e7111. Raw development measurements only.
- joint-e8\e01-034862\frozen-routes-both-v2.json SHA256 e767b5a57fd86743cedc81f4a51ee902b65e220d779e4d042145fc12c6cce6a5

```
outputs\requirement-binding\natural-v1\joint-e8\e01-034862
board                           n     routable        exact          exR     complete     selected     surStore surCaseOther  surGoldConv
natural                        51           50           28           28           39          108           54            0           14
new-natural                    31           31           12           12           24           77           43           11            3
harder                         42           42            5            5           16          858          761           42           24
retained                       60           60            0            0           39         1949         1770            0           53
convomem-dev                   60           56           17           17           40          182          143            1            3
continuation-dev               60           60           43           43           51           69            8            5            4
continuation-dev2              60           60           46           46           51           59            1            3            4
TOTAL                         364          359          151          151          260         3302         2780           62          105
```

### 2026-12-16T15:26:34+04:00 - curve e8 final launched
- C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\e8_serial.py --curve outputs\requirement-binding\natural-v1\joint-e8\e01 > outputs\requirement-binding\natural-v1\curve-joint-e8-final.log.part 2>&1. PID 16380, ONNX threads 3. On success rename to curve-joint-e8-final.log.

### 2026-12-16T15:30:01+04:00 - curve e8 final complete
- curve-joint-e8-final.log SHA256 84b3ca88477c2517d4aa4ea3ef689b969705a39f6abb4c4ca2bab2b49c8f48df. Raw development measurements only.
- joint-e8\e01\margins-new-natural.json SHA256 b7f571b1b9cba49ccd8ba3fa32a20b0a2ea33eee8b5e660d64ee9985dc689f7c
- joint-e8\e01\margins-natural.json SHA256 8932b7688a6f4b6f0ae8e615fae60679ce021b94c57d4d61a5c1291e5b60e500
- joint-e8\e01\margins-continuation-dev.json SHA256 89a72445f5dbcc063c4ca5a7963e48e790bc2d1375baea47496a0d216c88d1b5
- joint-e8\e01\margins-convomem-dev.json SHA256 adec6ec8da9fa0652ac7aabb028d3a20a2b5a48480b044439b95d2d6b55aaf63
- joint-e8\e01\margins-retained.json SHA256 a9762c000d1d09ba3500366214ebb9d0f30d8a535fde7bbb6756c8035ba268f4
- joint-e8\e01\xdev-selection.json SHA256 4c10d5ac25daafff33496942979c5f434ec6fcc4ba36cf7757bb51aeb8f5c04a

```
board n 0 separable
new-natural 31 13 12
natural 51 30 18
continuation-dev 224 184 141
convomem-dev 282 252 226
retained 162 16 0
outputs\requirement-binding\natural-v1\joint-e8\e01
scenario                            n        exact     complete gold_current miss_current   gold_other   miss_other  sur_current    sur_other
xdev_current_scoped                65           38           42           87           30            0            0           22            0
xdev_earlier_implicit              65           23           25            0            0           87           53           29            2
xdev_earlier_scoped                65           19           20            0            0           87           62           39            2
xdev_joint                         32            4            4            0            0           86           63           16            2
```

### 2026-12-16T15:30:01+04:00 - frozenv2 e8 final launched
- C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\fullscale_frozen.py outputs\requirement-binding\natural-v1\fullscale\routes-both-v2.jsonl outputs\requirement-binding\natural-v1\joint-e8\e01 > outputs\requirement-binding\natural-v1\frozenv2-joint-e8-final.log.part 2>&1. PID 7172, ONNX threads 1. On success rename to frozenv2-joint-e8-final.log.

### 2026-12-16T16:49:28+04:00 - frozenv2 e8 final complete
- frozenv2-joint-e8-final.log SHA256 4237dd740f0c381739b70f71788a9c2631c755f1f1bf85121c37444cc888f14c. Raw development measurements only.
- joint-e8\e01\frozen-routes-both-v2.json SHA256 b4e981169103b1a0b196f46a5a2d828b4b9dc8ee0bddba864d7791fcf1cbcbfb

```
outputs\requirement-binding\natural-v1\joint-e8\e01
board                           n     routable        exact          exR     complete     selected     surStore surCaseOther  surGoldConv
natural                        51           50           25           25           35          102           58            0           12
new-natural                    31           31           11           11           23           54           20           11            5
harder                         42           42            5            5           14          576          503           30           11
retained                       60           60            0            0           16          694          586            0           20
convomem-dev                   60           56           19           19           30          101           74            1            2
continuation-dev               60           60           42           42           51           66            5            5            4
continuation-dev2              60           60           50           50           53           61            0            4            4
TOTAL                         364          359          152          152          222         1654         1246           51           58
```

### 2026-12-16T16:49:28+04:00 - Remaining e8 replay queue verified
- Complete caches and logs through final. No checkpoint selected.

### 2026-12-16T16:52:32+04:00 - Candidate shortlist and probe driver
- Final raw 152 exact but 222 complete vs 150/268 at 032812. Compare late candidates plus 020510 and 022558 as earlier controls. Include 028711 high completeness even with large surplus. Probe only retained development. No optional late average at this point, test observed recall and binding first. New D/ledger_updates.py SHA256 6a8bbbd5accf6fd2d4ba351d7a2a0284a84e0f9b366ce98288c1a2bc0445a0b5 and D/serial_probe.py SHA256 d3f0e6a76a4d942003a0079ffff8ffb5bf8325ae8779afff2425ee63bc0f74f6. Shell command from root with $D='outputs/requirement-binding/natural-v1': .\.venv\Scripts\python.exe -X utf8 -B -u $D/serial_probe.py $D/joint-e8/e01-020510 $D/joint-e8/e01-022558 $D/joint-e8/e01-024610 $D/joint-e8/e01-028711 $D/joint-e8/e01-030759 $D/joint-e8/e01-032812 $D/joint-e8/e01-034862 $D/joint-e8/e01. One at a time, one thread, skips valid 60-case results.

### 2026-12-16T16:52:37+04:00 - Probe e01-020510 launched
- PROBE_SPLIT=dev C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B -u outputs\requirement-binding\natural-v1\binding_probe.py outputs\requirement-binding\natural-v1\joint-e8\e01-020510 > outputs\requirement-binding\natural-v1\joint-e8\e01-020510\binding-probe-dev.log.part 2>&1. PID 11380, 1 thread. Checkpoint hashes in preceding ledger.

### 2026-12-16T16:53:21+04:00 - Probe e01-020510 complete
- outputs\requirement-binding\natural-v1\joint-e8\e01-020510\binding-probe-dev.log SHA256 1b3c594f4e0632c640230108b65ac243fd672ba6933112aa0ff0f98047861640
- outputs\requirement-binding\natural-v1\joint-e8\e01-020510 {"n": 60, "gold_only_exact": 13, "gold_only_complete": 23, "pair_exact": 1, "pair_complete": 28, "pair_selects_rival": 42, "pair_rival_originals": 199, "pair_gold_originals": 158, "swap_rival_originals": 274, "swap_gold_originals": 144, "swap_moves_to_rival_only": 12, "swap_still_selects_gold": 48, "swap_selection_unchanged": 5}

### 2026-12-16T16:53:21+04:00 - Probe e01-022558 launched
- PROBE_SPLIT=dev C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B -u outputs\requirement-binding\natural-v1\binding_probe.py outputs\requirement-binding\natural-v1\joint-e8\e01-022558 > outputs\requirement-binding\natural-v1\joint-e8\e01-022558\binding-probe-dev.log.part 2>&1. PID 12660, 1 thread. Checkpoint hashes in preceding ledger.

### 2026-12-16T16:53:24+04:00 - Prepare dev comparison
- Created D/compare_e8_dev.py SHA256 7cdc835ebfead9740c9000e01975f0ff6c64f0fe6bc06f1f488c6c1ef13fe7e8. Serial queue session 35341 still probing. The script checks each raw cache against all 364 cases and its log, compares all surplus sources, xdev and probe. Also checks if the raw set could fit the character allowance before reply closure using empty-shell serialized_cost plus exact object and comma lengths. This is a diagnostic only. Actual delivered performance requires the live run.

### 2026-12-16T16:54:07+04:00 - Probe e01-022558 complete
- outputs\requirement-binding\natural-v1\joint-e8\e01-022558\binding-probe-dev.log SHA256 2726c8c2ef07b0e5907f287c489ad32c32cc9b4d2ef58964196f2209dd37c8c9
- outputs\requirement-binding\natural-v1\joint-e8\e01-022558 {"n": 60, "gold_only_exact": 13, "gold_only_complete": 27, "pair_exact": 2, "pair_complete": 30, "pair_selects_rival": 41, "pair_rival_originals": 154, "pair_gold_originals": 166, "swap_rival_originals": 248, "swap_gold_originals": 153, "swap_moves_to_rival_only": 8, "swap_still_selects_gold": 52, "swap_selection_unchanged": 4}

### 2026-12-16T16:54:07+04:00 - Probe e01-024610 launched
- PROBE_SPLIT=dev C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B -u outputs\requirement-binding\natural-v1\binding_probe.py outputs\requirement-binding\natural-v1\joint-e8\e01-024610 > outputs\requirement-binding\natural-v1\joint-e8\e01-024610\binding-probe-dev.log.part 2>&1. PID 6344, 1 thread. Checkpoint hashes in preceding ledger.

### 2026-12-16T16:54:52+04:00 - Probe e01-024610 complete
- outputs\requirement-binding\natural-v1\joint-e8\e01-024610\binding-probe-dev.log SHA256 d4fc82607470ba18e589a2125ce1380745f55991f93f899b0a3fde8bf1614800
- outputs\requirement-binding\natural-v1\joint-e8\e01-024610 {"n": 60, "gold_only_exact": 8, "gold_only_complete": 19, "pair_exact": 0, "pair_complete": 26, "pair_selects_rival": 51, "pair_rival_originals": 189, "pair_gold_originals": 161, "swap_rival_originals": 307, "swap_gold_originals": 159, "swap_moves_to_rival_only": 7, "swap_still_selects_gold": 53, "swap_selection_unchanged": 4}

### 2026-12-16T16:54:52+04:00 - Probe e01-028711 launched
- PROBE_SPLIT=dev C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B -u outputs\requirement-binding\natural-v1\binding_probe.py outputs\requirement-binding\natural-v1\joint-e8\e01-028711 > outputs\requirement-binding\natural-v1\joint-e8\e01-028711\binding-probe-dev.log.part 2>&1. PID 13800, 1 thread. Checkpoint hashes in preceding ledger.

### 2026-12-16T16:55:37+04:00 - Probe e01-028711 complete
- outputs\requirement-binding\natural-v1\joint-e8\e01-028711\binding-probe-dev.log SHA256 f33d235a6a8a097444cc87cca704a5207f54e55ca45c8bd5d8a0a1dfb973e480
- outputs\requirement-binding\natural-v1\joint-e8\e01-028711 {"n": 60, "gold_only_exact": 17, "gold_only_complete": 45, "pair_exact": 0, "pair_complete": 44, "pair_selects_rival": 58, "pair_rival_originals": 202, "pair_gold_originals": 188, "swap_rival_originals": 225, "swap_gold_originals": 209, "swap_moves_to_rival_only": 0, "swap_still_selects_gold": 60, "swap_selection_unchanged": 18}

### 2026-12-16T16:55:38+04:00 - Probe e01-030759 launched
- PROBE_SPLIT=dev C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B -u outputs\requirement-binding\natural-v1\binding_probe.py outputs\requirement-binding\natural-v1\joint-e8\e01-030759 > outputs\requirement-binding\natural-v1\joint-e8\e01-030759\binding-probe-dev.log.part 2>&1. PID 10908, 1 thread. Checkpoint hashes in preceding ledger.

### 2026-12-16T16:56:27+04:00 - Probe e01-030759 complete
- outputs\requirement-binding\natural-v1\joint-e8\e01-030759\binding-probe-dev.log SHA256 0ee0438741cde3465a3d26c58512013fdc31aa6c20a98268a4af8aa8484b28c3
- outputs\requirement-binding\natural-v1\joint-e8\e01-030759 {"n": 60, "gold_only_exact": 11, "gold_only_complete": 29, "pair_exact": 1, "pair_complete": 34, "pair_selects_rival": 51, "pair_rival_originals": 213, "pair_gold_originals": 184, "swap_rival_originals": 318, "swap_gold_originals": 190, "swap_moves_to_rival_only": 3, "swap_still_selects_gold": 57, "swap_selection_unchanged": 13}

### 2026-12-16T16:56:27+04:00 - Probe e01-032812 launched
- PROBE_SPLIT=dev C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B -u outputs\requirement-binding\natural-v1\binding_probe.py outputs\requirement-binding\natural-v1\joint-e8\e01-032812 > outputs\requirement-binding\natural-v1\joint-e8\e01-032812\binding-probe-dev.log.part 2>&1. PID 20972, 1 thread. Checkpoint hashes in preceding ledger.

### 2026-12-16T16:57:16+04:00 - Probe e01-032812 complete
- outputs\requirement-binding\natural-v1\joint-e8\e01-032812\binding-probe-dev.log SHA256 586c1a2156fd37cab3e80890992dc88642f2026a17e70d75c1f1a9d8d9cf0d62
- outputs\requirement-binding\natural-v1\joint-e8\e01-032812 {"n": 60, "gold_only_exact": 20, "gold_only_complete": 31, "pair_exact": 0, "pair_complete": 28, "pair_selects_rival": 45, "pair_rival_originals": 146, "pair_gold_originals": 144, "swap_rival_originals": 265, "swap_gold_originals": 149, "swap_moves_to_rival_only": 10, "swap_still_selects_gold": 50, "swap_selection_unchanged": 8}

### 2026-12-16T16:57:17+04:00 - Probe e01-034862 launched
- PROBE_SPLIT=dev C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B -u outputs\requirement-binding\natural-v1\binding_probe.py outputs\requirement-binding\natural-v1\joint-e8\e01-034862 > outputs\requirement-binding\natural-v1\joint-e8\e01-034862\binding-probe-dev.log.part 2>&1. PID 10764, 1 thread. Checkpoint hashes in preceding ledger.

### 2026-12-16T16:58:06+04:00 - Probe e01-034862 complete
- outputs\requirement-binding\natural-v1\joint-e8\e01-034862\binding-probe-dev.log SHA256 ec35886ff27d51877e14f9b124c1b30df5d90efe96f0c01773a6f76cf77fb174
- outputs\requirement-binding\natural-v1\joint-e8\e01-034862 {"n": 60, "gold_only_exact": 10, "gold_only_complete": 19, "pair_exact": 0, "pair_complete": 20, "pair_selects_rival": 41, "pair_rival_originals": 131, "pair_gold_originals": 129, "swap_rival_originals": 257, "swap_gold_originals": 130, "swap_moves_to_rival_only": 12, "swap_still_selects_gold": 48, "swap_selection_unchanged": 3}

### 2026-12-16T16:58:06+04:00 - Probe e01 launched
- PROBE_SPLIT=dev C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B -u outputs\requirement-binding\natural-v1\binding_probe.py outputs\requirement-binding\natural-v1\joint-e8\e01 > outputs\requirement-binding\natural-v1\joint-e8\e01\binding-probe-dev.log.part 2>&1. PID 7036, 1 thread. Checkpoint hashes in preceding ledger.

### 2026-12-16T16:58:55+04:00 - Probe e01 complete
- outputs\requirement-binding\natural-v1\joint-e8\e01\binding-probe-dev.log SHA256 654eca5ccc972266bc182b80ddcc9b98dc150c13cf713a86fce534ed08e84291
- outputs\requirement-binding\natural-v1\joint-e8\e01 {"n": 60, "gold_only_exact": 4, "gold_only_complete": 8, "pair_exact": 1, "pair_complete": 16, "pair_selects_rival": 29, "pair_rival_originals": 77, "pair_gold_originals": 102, "swap_rival_originals": 213, "swap_gold_originals": 84, "swap_moves_to_rival_only": 20, "swap_still_selects_gold": 40, "swap_selection_unchanged": 4}

### 2026-12-16T16:58:55+04:00 - Probe queue verified
- All requested open dev probes complete.

### 2026-12-16T16:59:26+04:00 - e8 comparison before the single late average
- C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\compare_e8_dev.py. Sources D/frozenv2-joint-*.log, D/curve-joint-*.log, per-checkpoint frozen-routes-both-v2.json and binding-probe-dev.log. All raw logs cross-checked against 364 unique open dev requests, 359 routable. Extras mean outside the closest accepted set, including unverified content. Over 6k and complete within 6k use actual object lengths with commas and shell before closure, not delivered results. xdev E/C exact and complete out of 227, then 65/65/65/32 subsets. Probe columns of 60 each are gold-only complete / pair exact / pair complete / pair takes rival / swap takes only rival / swapped selection unchanged. Dash means no new probe. Swap-only is a destination measure, not proof of a correct switch.

| Snapshot | Exact | Complete | Selected | All extras | Store extras | Over 6k | Complete within 6k | xdev E/C | Current, implicit, earlier, joint E/C | Probe |
|---|---|---|---|---|---|---|---|---|---|---|
| e7-avg-002051-006156 | 95 | 214 | 2661 | 2365 | 2190 | 29 | 198 | 85/107 | 34/46 24/31 25/27 2/3 | - |
| e8-002049 | 103 | 200 | 1272 | 1023 | 902 | 3 | 198 | 82/104 | 37/44 23/30 20/27 2/3 | - |
| e8-004098 | 116 | 179 | 1346 | 1114 | 1028 | 10 | 176 | 74/90 | 36/44 18/23 18/21 2/2 | - |
| e8-006148 | 103 | 202 | 2706 | 2418 | 2286 | 29 | 185 | 84/97 | 41/46 22/26 19/22 2/3 | - |
| e8-avg-002049-008198 | 122 | 215 | 1863 | 1578 | 1457 | 24 | 205 | 83/98 | 38/45 23/26 21/25 1/2 | - |
| e8-008198 | 134 | 206 | 1348 | 1080 | 951 | 4 | 205 | 66/85 | 35/45 17/20 13/18 1/2 | - |
| e8-010248 | 121 | 229 | 2510 | 2192 | 2016 | 27 | 219 | 90/112 | 38/46 27/32 21/29 4/5 | - |
| e8-012298 | 131 | 217 | 1990 | 1692 | 1561 | 16 | 211 | 82/100 | 33/43 23/27 23/26 3/4 | - |
| e8-014352 | 136 | 243 | 2679 | 2360 | 2200 | 25 | 227 | 83/102 | 36/44 23/28 21/26 3/4 | - |
| e8-016407 | 135 | 207 | 1788 | 1508 | 1400 | 21 | 196 | 75/93 | 37/43 18/24 19/24 1/2 | - |
| e8-018458 | 123 | 267 | 3997 | 3626 | 3388 | 47 | 235 | 73/102 | 30/46 20/28 20/24 3/4 | - |
| e8-020510 | 139 | 257 | 3003 | 2644 | 2454 | 39 | 234 | 83/105 | 37/48 23/27 21/26 2/4 | 23/1/28/42/12/5 |
| e8-022558 | 141 | 235 | 2612 | 2280 | 2128 | 28 | 222 | 86/95 | 39/43 23/26 22/24 2/2 | 27/2/30/41/8/4 |
| e8-024610 | 144 | 253 | 2920 | 2569 | 2400 | 37 | 229 | 80/100 | 34/44 23/29 21/25 2/2 | 19/0/26/51/7/4 |
| e8-026658 | 135 | 234 | 2977 | 2656 | 2464 | 31 | 213 | 72/87 | 32/40 19/22 18/21 3/4 | - |
| e8-028711 | 134 | 284 | 5734 | 5337 | 4999 | 66 | 231 | 77/115 | 33/46 23/32 19/33 2/4 | 45/0/44/58/0/18 |
| e8-030759 | 143 | 243 | 2667 | 2324 | 2167 | 30 | 229 | 90/108 | 35/44 26/31 27/30 2/3 | 29/1/34/51/3/13 |
| e8-032812 | 150 | 268 | 3730 | 3355 | 3151 | 45 | 235 | 85/98 | 34/40 25/29 23/25 3/4 | 31/0/28/45/10/8 |
| e8-034862 | 151 | 260 | 3302 | 2947 | 2780 | 35 | 234 | 85/100 | 37/45 24/28 21/23 3/4 | 19/0/20/41/12/3 |
| e8-final | 152 | 222 | 1654 | 1355 | 1246 | 13 | 216 | 84/91 | 38/42 23/25 19/20 4/4 | 8/1/16/29/20/4 |

- Final highest exact 152 trades 46 complete vs 32812, gold-only complete 8 vs 31, and xdev complete 91 vs 98. 28711 over-retrieves (5337 extras, rival in 58/60, 66 raw over budget). 30759 has strong xdev but takes rivals on 51/60. 34862 balances exact and feasible completeness, but xdev earlier complete and probe completeness weakened. Test one uniform mean of the last four regularly spaced saves (28711,30759,32812,34862), matching the earlier four-point smoothing design. Final is only 425 views after 34862 and would overweight one short interval. Motivation is variance in recall and surplus, no new labels or architecture. Keep all snapshots. No further averaging sweep.

### 2026-12-16T16:59:42+04:00 - Include late mean in integrity checks and queue
- Updated D/e8_serial.py 3f210d11eac3d010db4e64145baec0affe851fbf97e3a113d499b877370c3de8 to include avg-028711-034862 after existing verified logs, and D/e8_recover.py f25d6890be8ed2caa25565a271f2de4d3ba603ac4a15af5f27f652168db63810 to require its hashes if present. All original checkpoints remain required.

### 2026-12-16T16:59:57+04:00 - Build late e8 mean
- outputs\setup\torch-cpu\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\run_module.py research.context_development.requirement_binding_average outputs\requirement-binding\natural-v1\joint-e8\avg-028711-034862 outputs\requirement-binding\natural-v1\joint-e8\e01-028711 outputs\requirement-binding\natural-v1\joint-e8\e01-030759 outputs\requirement-binding\natural-v1\joint-e8\e01-032812 outputs\requirement-binding\natural-v1\joint-e8\e01-034862 --threads 1, one thread, PID 7392, via stdin driver PID 16432. Temporary sibling -pending until complete.

### 2026-12-16T17:00:12+04:00 - Late mean built and verified
- outputs\requirement-binding\natural-v1\joint-e8\avg-028711-034862 head.npz 7102f67e29011d37e3a4921805409e4453f8f1a149a9988643185590cbcad76a, model.onnx 1ab405143acdf497fbf6ae49f6d4b85b3d11345bdaf3e8b0a6d50f22a309c6ab, receipt.json 7f1e4328bea3044f4bf61448984a54066fbffe237a145af1dc54e2a79ccbcb61, rendering.json 5473956887bc187e66d06ec0f43148229a87be8d6e3c6a6c08b8acd244cb54c7, train.pt 36a673b09df965a41c0a3a501dac4c60dc7f195bfd5bf5483c8aeeded0a2ce95. Sources ['outputs\\requirement-binding\\natural-v1\\joint-e8\\e01-028711', 'outputs\\requirement-binding\\natural-v1\\joint-e8\\e01-030759', 'outputs\\requirement-binding\\natural-v1\\joint-e8\\e01-032812', 'outputs\\requirement-binding\\natural-v1\\joint-e8\\e01-034862'], ['8a0a03efe5864b5e148f3e4edaed7593855bf8296ab3c4c2ffdaa4dceb62632b', '089e567abdb008e925b9307d07da2d1be4bf6e4fbceef9c5ad8ba215daa581f0', '9d05a701229415cac862a94bf9e3aa55b53e26a8a4ed0f1d4ed7d7c1e4d921ef', 'cb51f2fe5f3dfbce6902827176bbd13047dc11b34709e79a040c3550710a082f']. All hashes match, zero answering calls.

### 2026-12-16T17:00:12+04:00 - Serial queue started
- .\.venv\Scripts\python.exe -X utf8 -B -u outputs/requirement-binding/natural-v1/e8_serial.py (PID 11632). FROZEN_THREADS=1 and OMP, OpenBLAS, MKL thread limits 1. Curve uses existing 3-thread ONNX settings. No inference or route changes. Replay scratch script now commits a validated per-request prefix and publishes the complete cache atomically. Prefixed input hashes include routes, model, head, base, cases and code. Successful publication removes the temporary prefix. Logs published only after validation.
- SHA256 fullscale_frozen.py 7c555e75cd82b1d3188b03496609154460e930dd3daf5b0a6fa78a8ae36b2759, e8_serial.py 3f210d11eac3d010db4e64145baec0affe851fbf97e3a113d499b877370c3de8, e8_recover.py f25d6890be8ed2caa25565a271f2de4d3ba603ac4a15af5f27f652168db63810

### 2026-12-16T17:00:12+04:00 - curve e8 avg-028711-034862 launched
- C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\e8_serial.py --curve outputs\requirement-binding\natural-v1\joint-e8\avg-028711-034862 > outputs\requirement-binding\natural-v1\curve-joint-e8-avg-028711-034862.log.part 2>&1. PID 19332, ONNX threads 3. On success rename to curve-joint-e8-avg-028711-034862.log.

### 2026-12-16T17:03:17+04:00 - curve e8 avg-028711-034862 complete
- curve-joint-e8-avg-028711-034862.log SHA256 37708bc0529ee5f7f974f72edc5f3691ad735fd7a94c85af22f5586b0c00187d. Raw development measurements only.
- joint-e8\avg-028711-034862\margins-new-natural.json SHA256 07a01d454f8c53bd79a6a660d193b6628ce08f9148dffba016af4a41d8316a01
- joint-e8\avg-028711-034862\margins-natural.json SHA256 2701a3ccd0c19f21fe81c1ae19e0311af07a5254042b52c2541fe6afaa258f80
- joint-e8\avg-028711-034862\margins-continuation-dev.json SHA256 1d364f36ffaea07947b51adec59aa3391e33e6f7212efaf653778d6c8e148972
- joint-e8\avg-028711-034862\margins-convomem-dev.json SHA256 08fa3219be120ee7f37655d8fce2fb9ce3a462c6fc24933c5cfd2396c8e1e05e
- joint-e8\avg-028711-034862\margins-retained.json SHA256 dfd12ecb1a3ca4675c6f907ba2ca4ec3b8205bd11525c065b026d6c05120f85a
- joint-e8\avg-028711-034862\xdev-selection.json SHA256 07cf0fea8e482c56b09f374922a6fb5e1431719013fa7438474df5a194f314ce

```
board n 0 separable
new-natural 31 12 12
natural 51 31 31
continuation-dev 224 182 164
convomem-dev 282 250 252
retained 162 40 0
outputs\requirement-binding\natural-v1\joint-e8\avg-028711-034862
scenario                            n        exact     complete gold_current miss_current   gold_other   miss_other  sur_current    sur_other
xdev_current_scoped                65           35           45           87           25            0            0           38            0
xdev_earlier_implicit              65           25           29            0            0           87           46           36           12
xdev_earlier_scoped                65           26           28            0            0           87           47           39            7
xdev_joint                         32            3            4            0            0           86           59           14            5
```

### 2026-12-16T17:03:17+04:00 - frozenv2 e8 avg-028711-034862 launched
- C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\fullscale_frozen.py outputs\requirement-binding\natural-v1\fullscale\routes-both-v2.jsonl outputs\requirement-binding\natural-v1\joint-e8\avg-028711-034862 > outputs\requirement-binding\natural-v1\frozenv2-joint-e8-avg-028711-034862.log.part 2>&1. PID 9476, ONNX threads 1. On success rename to frozenv2-joint-e8-avg-028711-034862.log.

### 2026-12-16T18:20:09+04:00 - frozenv2 e8 avg-028711-034862 complete
- frozenv2-joint-e8-avg-028711-034862.log SHA256 c2c7f0beed30f58ad6f8155fd18445a723b51416c093bc38c7740896fac71489. Raw development measurements only.
- joint-e8\avg-028711-034862\frozen-routes-both-v2.json SHA256 22576c408001d6fde4cb35837fc924f0228acb899372e460c7984bc7a335f15a

```
outputs\requirement-binding\natural-v1\joint-e8\avg-028711-034862
board                           n     routable        exact          exR     complete     selected     surStore surCaseOther  surGoldConv
natural                        51           50           27           27           38          130           76            0           15
new-natural                    31           31           10           10           24          106           68           11            8
harder                         42           42            4            4           24         1517         1358           81           34
retained                       60           60            0            0           40         1881         1697            0           55
convomem-dev                   60           56           18           18           39          181          143            1            3
continuation-dev               60           60           44           44           53           71            8            5            4
continuation-dev2              60           60           43           43           51           67            2            3           11
TOTAL                         364          359          146          146          269         3953         3352          101          130
```

### 2026-12-16T18:20:10+04:00 - Remaining e8 replay queue verified
- Complete caches and logs through final. No checkpoint selected.

### 2026-12-16T18:20:10+04:00 - Probe avg-028711-034862 launched
- PROBE_SPLIT=dev C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B -u outputs\requirement-binding\natural-v1\binding_probe.py outputs\requirement-binding\natural-v1\joint-e8\avg-028711-034862 > outputs\requirement-binding\natural-v1\joint-e8\avg-028711-034862\binding-probe-dev.log.part 2>&1. PID 13080, 1 thread. Checkpoint hashes in preceding ledger.

### 2026-12-16T18:21:02+04:00 - Probe avg-028711-034862 complete
- outputs\requirement-binding\natural-v1\joint-e8\avg-028711-034862\binding-probe-dev.log SHA256 6a5fe1017b5ea12bdbaa1a5aa0115982ccfc2649ff0543bfd989b66d07164534
- outputs\requirement-binding\natural-v1\joint-e8\avg-028711-034862 {"n": 60, "gold_only_exact": 18, "gold_only_complete": 27, "pair_exact": 1, "pair_complete": 28, "pair_selects_rival": 43, "pair_rival_originals": 138, "pair_gold_originals": 136, "swap_rival_originals": 248, "swap_gold_originals": 141, "swap_moves_to_rival_only": 8, "swap_still_selects_gold": 52, "swap_selection_unchanged": 6}

### 2026-12-16T18:21:02+04:00 - Probe queue verified
- All requested open dev probes complete.

### 2026-12-18T15:24:31+04:00 - Owner switched task to machine migration after unclean shutdown
- No Python active. Get-WinEvent System 41/6008 at 18:23 on Dec 16. The late mean replay and probe finished by 18:21:02, before reboot. No .part or .resume in the job tree. No live run or f1 started. Read MOVE.md, HANDOVER.md, scripts/lean_plan.py, scripts/pack_outputs.py, TRANSFER.md and Git status/eol. Original lean plan predates e8 and would discard current checkpoints. Do not run it. Verify recovery, inventory files and plan conservative pruning, preserve protected custody and every required checkpoint. No Git commit or push.

### 2026-12-18T15:28:12+04:00 - Recovery checks passed, trace transfer dependencies
- .\.venv\Scripts\python.exe -X utf8 -B D/e8_recover.py passed all 20 e8 and e7 mean receipts, pins, 728 keys and both quick checks. Route, value-swap, and two DB digests unchanged. Inventory via os.walk totals outputs 12985016270, datasets 518463904, model cache 186483624 bytes including old environments. Created scripts/verify_move.py SHA256 a42e8bdc2afe54bcf80bdc07c78f33662c814ff141815e71d2dd3bc8687ff09d to check model and open board dependencies without training, protected evaluation or answering calls.

### 2026-12-18T15:31:05+04:00 - Inputs traced and source checkout protected
- Serial one-thread verification with .\.venv\Scripts\python.exe -X utf8 -B -u scripts/verify_move.py evaluation and outputs\setup\torch-cpu\Scripts\python.exe -X utf8 -B -u scripts/verify_move.py training. Saved temporary outputs/move-evaluation.txt and outputs/move-training.txt (150 and 72 paths). Both passed, including loading live settings, pinned map, model and training ancestor, materialization of 12695 views and 8181 pairs. No training or answering. Set .gitattributes for five LF and two CRLF pins. .gitignore only exposes research scripts and ledgers plus setup/acquire.py in outputs. The new move directory and old archive names are ignored. No edits to pinned sources. No Git writes to index or history.

### 2026-12-18T15:33:36+04:00 - Reviewed migration inventory
- .venv\Scripts\python.exe -X utf8 -B .experiment-tmp/move18/plan.py, then reviewed metadata and added source dialogues, provenance, original custody records, e8 preflight and old archive entries. Final reviewed.json SHA256 87c7035120b27f5cac6f6a4b8fd7ddcbadbe9e7e0b3dd576cfbfa4470e7c9eb2. 19785 non-Git data files, 9392519682 bytes. 142092 obsolete derived files marked pending verification. Kept all traced inputs, current fits including preimages pinned by e7 and v2, all existing binding checkpoints and averages, source data, wave inputs, custody, registrations and verification receipts. Ignored path-bound runtimes stay on the laptop. Omit superseded derivations, old experimental outputs, duplicated setup and tools, expired probes and generated caches. Preserve sealed artifacts by opaque byte copy only. No migration deletions yet.

### 2026-12-18T15:34:10+04:00 - Pack portable data
- .\.venv\Scripts\python.exe -X utf8 -B -u .experiment-tmp\move18/pack.py PID 22628, one CPU thread. Inventory SHA256 87c7035120b27f5cac6f6a4b8fd7ddcbadbe9e7e0b3dd576cfbfa4470e7c9eb2. Independent gzip-compressed tar archives, all paths relative to root. No Git source or virtual environment in upload. The key is separate in Private. No decryption or uploads.

### 2026-12-18T15:34:39+04:00 - Volume packaged
- InfiniteMem-Move-20261218\OneDrive\InfiniteMem-01.tar.gz files 1, bytes 195955858, SHA256 5ae34f81e1991e8a7ceef5eb79c6bd0d87097db42bdc2b04b8df3fec228bc794.

### 2026-12-18T15:34:43+04:00 - Restore utility ready
- Added scripts/restore_move.py SHA256 38a2d10c886213f390b7f1bf486728666760a52f95677a0574175689ef676c4b. Python 3.12 standard library only. Authenticate volumes against the Git checksum list before writing. Refuse non-regular entries, redirected paths, duplicates and conflicting existing contents. --key points to the separate offline key package. No key printing or Set B decryption.

### 2026-12-18T15:35:06+04:00 - Volume packaged
- InfiniteMem-Move-20261218\OneDrive\InfiniteMem-02.tar.gz files 9, bytes 193544730, SHA256 f84325e5c14d7b0c8a313bbe0b6076e544d209d03e60788a4fa5fd370e3308cd.

### 2026-12-18T15:35:18+04:00 - Git path review
- Removed duplicate exception rules from .gitignore and preserved the prior /experiments/outputs/ exclusion. git check-attr -a confirms the five LF/two CRLF policy is scoped to the planned training files. Largest Git file is the existing sealed blob, 35,301,168 bytes. Key and migration folder excluded.

### 2026-12-18T15:35:36+04:00 - Volume packaged
- InfiniteMem-Move-20261218\OneDrive\InfiniteMem-03.tar.gz files 7, bytes 211836566, SHA256 773f101f3d6e3859eeb490de6b2ee714767ecfdbd584901d469f48f7d27cc90a.

### 2026-12-18T15:36:04+04:00 - Handover refreshed
- Replaced stale e7 resume and split-copy steps in HANDOVER.md with the verified e8 stopping point, original constraints, links and next steps. Late mean D/frozenv2-joint-e8-avg-028711-034862.log 146 exact, 269 complete, 3583 extras. Probe 1 pair exact, 28 pair complete, 43 selecting rival, 8 swap to rival only out of 60. All earlier jobs finished. No checkpoint selected.

### 2026-12-18T15:36:09+04:00 - Volume packaged
- InfiniteMem-Move-20261218\OneDrive\InfiniteMem-04.tar.gz files 9, bytes 227879096, SHA256 98aa2328fa2b06e6a82c711627acc4e5c9ec5c9dd0528427396ce8774dce0f88.

### 2026-12-18T15:36:49+04:00 - Volume packaged
- InfiniteMem-Move-20261218\OneDrive\InfiniteMem-05.tar.gz files 12, bytes 298765263, SHA256 720a64351d4149c15715d422e4e96eb8bd41eae8c4b39d83968110d3e2c106f7.

### 2026-12-18T15:37:41+04:00 - Move guide updated
- MOVE.md SHA256 9429168709800aed6bc61b87378ead474b3de47b2fdc820c228b3af36236d79e. Includes owner Git steps, exact directory layout, checksum validation, secure separate key handling, pinned setup and expected verification results. No upload or commit performed.

### 2026-12-18T15:38:03+04:00 - Volume packaged
- InfiniteMem-Move-20261218\OneDrive\InfiniteMem-06.tar.gz files 16, bytes 810185078, SHA256 9e57c8730b9037560660675bfd9ed69a1a569fa192cbc629c502307b37e77017.

### 2026-12-18T15:38:51+04:00 - Volume packaged
- InfiniteMem-Move-20261218\OneDrive\InfiniteMem-07.tar.gz files 17, bytes 763288759, SHA256 66dc64a79cd2b7471525e4d6232081b5f7e8a28a3c6c63c1b1ced4891016486d.

### 2026-12-18T15:39:14+04:00 - Prepared verification and bounded cleanup
- .experiment-tmp/move18/test_restore.py SHA256 244c25cd13f53cf270df936072c1a61db48dcf36ebfec90f143de4f03c9e1b95, cleanup.py SHA256 7feba550da233d0d3d3c1eab0805152f22353869d16a20cd1c12c63c80b91fec. Cleanup requires a successful verification marker bound to the reviewed inventory and archive checksum list. Git dry-run add attempted no writes but could not acquire .git/index.lock in the read-only sandbox. Verified visible paths via git ls-files -co --exclude-standard, git check-ignore and git diff --check. No index modifications.

### 2026-12-18T15:39:25+04:00 - Volume packaged
- InfiniteMem-Move-20261218\OneDrive\InfiniteMem-08.tar.gz files 25, bytes 568753643, SHA256 f72a082bfcd74f6ff7ee843bd3f5b473d019a00cc2e1c3391adf3b20bb7f187d.

### 2026-12-18T15:39:27+04:00 - Include removal record in Git instructions
- MOVE.md SHA256 8959c5ef3a9d2b588900821c32260eb85ceec0d65efdf6fafd4f251f9bf37c34. Git path list includes the removal inventory (relative names and byte sizes only). Archive files stay ignored. Checking Git-visible paths with read-only commands.

### 2026-12-18T15:40:03+04:00 - Volume packaged
- InfiniteMem-Move-20261218\OneDrive\InfiniteMem-09.tar.gz files 38, bytes 660886055, SHA256 89905dc26c5e9928e704f75433a70be3de076fa2967f3ad85b2543ce8bd30805.

### 2026-12-18T15:40:19+04:00 - Volume packaged
- InfiniteMem-Move-20261218\OneDrive\InfiniteMem-10.tar.gz files 354, bytes 193478844, SHA256 59c0ce38a52c6e8783531a19ea538c21894b2c6154a1b4477e40e96514272268.

### 2026-12-18T15:42:51+04:00 - Volume packaged
- InfiniteMem-Move-20261218\OneDrive\InfiniteMem-11.tar.gz files 19297, bytes 156623125, SHA256 062ca5b820c532ff46163025fef59c717932ecc7b8433f45641ffc41a0b0ba0c.

### 2026-12-18T15:42:51+04:00 - Volume packaged
- InfiniteMem-Move-20261218\Private\InfiniteMem-key.tar.gz files 1, bytes 259, SHA256 54757037592b8b55c9ee6ae575fa10fba18fabb1d3ef146e5e1b8b4a66c0f166.

### 2026-12-18T15:42:51+04:00 - Package complete
- 11 upload files plus one private volume. transfer\move-20261218.sha256 SHA256 5d7a4d1e425d0989e9d17b3883fd3a848fc0bc265f8c203d598858e369b91472. Verify before cleanup.

### 2026-12-18T15:42:56+04:00 - Restore rehearsal
- .\.venv\Scripts\python.exe -X utf8 -B -u .experiment-tmp\move18/test_restore.py, PID 15180. Copy git ls-files -co --exclude-standard (without .git) into C:\Users\madha\Desktop\Projects\InfiniteMem\.experiment-tmp\move18\trial. Simulate .gitattributes conversion of seven files. Run scripts/restore_move.py with the OneDrive folder and separate --key, byte-compare all payloads and execute readiness checks. Existing isolated Python interpreters used by absolute path. No Git index writes.

### 2026-12-18T15:43:04+04:00 - Rehearsal step
- From trial root: C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B -u scripts/restore_move.py C:\Users\madha\Desktop\Projects\InfiniteMem\InfiniteMem-Move-20261218\OneDrive --key C:\Users\madha\Desktop\Projects\InfiniteMem\InfiniteMem-Move-20261218\Private\InfiniteMem-key.tar.gz, PID 15352.

### 2026-12-18T15:46:22+04:00 - Long Windows path found during rehearsal
- Session 81948 verified all 12 archive digests and restored 10 volumes. WinError 3 on the eleventh, during rename under a nested trial path over 260 characters. No source or old results removed. Added Windows extended-length paths to scripts/restore_move.py (f55f40dfafdf158121a4785e3318d78c2a4fd0694d8d4a7e96d84b8d03f6b4ee) and the trial hash reader (670cbd60ced508e3df4c65986da49d11f73e869abd8822325009fbd017301d1e). A 288-character scratch path in the same destination passed create/read/resolve/unlink. No OS settings changed. Rerun same test with all volumes and existing identical files.

### 2026-12-18T15:46:27+04:00 - Restore rehearsal
- .\.venv\Scripts\python.exe -X utf8 -B -u .experiment-tmp\move18/test_restore.py, PID 1448. Copy git ls-files -co --exclude-standard (without .git) into C:\Users\madha\Desktop\Projects\InfiniteMem\.experiment-tmp\move18\trial. Simulate .gitattributes conversion of seven files. Run scripts/restore_move.py with the OneDrive folder and separate --key, byte-compare all payloads and execute readiness checks. Existing isolated Python interpreters used by absolute path. No Git index writes.

### 2026-12-18T15:46:28+04:00 - Rehearsal step
- From trial root: C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B -u scripts/restore_move.py C:\Users\madha\Desktop\Projects\InfiniteMem\InfiniteMem-Move-20261218\OneDrive --key C:\Users\madha\Desktop\Projects\InfiniteMem\InfiniteMem-Move-20261218\Private\InfiniteMem-key.tar.gz, PID 14676.

### 2026-12-18T15:55:58+04:00 - Extraction verified
- 19785 data files matched original lengths and SHA256. Ordered aggregate SHA256 1ea8d5b89e27fcda76a4bf916aeb3e132aed2704c9f2b0a2db9f4937795c68fb. Separate key compared byte-for-byte, trial key removed. No decryption. All seven source EOLs reproduced.

### 2026-12-18T15:55:58+04:00 - Rehearsal step
- From trial root: C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B scripts/verify_move.py evaluation, PID 12200.

### 2026-12-18T15:56:21+04:00 - Staged check passed
- OK: checkpoints, code, fitting pins, both databases, boards, live settings, map, meter and ONNX / INPUT outputs/requirement-binding/natural-v1/xconv-fit2.json.

### 2026-12-18T15:56:22+04:00 - Rehearsal step
- From trial root: C:\Users\madha\Desktop\Projects\InfiniteMem\outputs\setup\torch-cpu\Scripts\python.exe -X utf8 -B scripts/verify_move.py training, PID 15128.

### 2026-12-18T15:56:42+04:00 - Staged check passed
- OK: inherited roster and trainable backbone 12695 8181 / INPUT outputs/requirement-binding/verified-published-slot-bindings.json.

### 2026-12-18T15:56:42+04:00 - Rehearsal step
- From trial root: C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\compare_e8_dev.py, PID 22644.

### 2026-12-18T15:56:44+04:00 - Staged check passed
- | Snapshot | Exact | Complete | Selected | All extras | Store extras | Over 6k | Complete within 6k | xdev E/C | Current, implicit, earlier, joint E/C | Probe | / | e8-final | 152 | 222 | 1654 | 1355 | 1246 | 13 | 216 | 84/91 | 38/42 23/25 19/20 4/4 | 8/1/16/29/20/4 |.

### 2026-12-18T15:56:44+04:00 - Rehearsal step
- From trial root: C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\usefulness_smoke.py, PID 22052.

### 2026-12-18T15:56:46+04:00 - Staged check passed
- PASS: alternatives, verified distractor, unknown surplus, refusal, empty, both arms / PASS: alternatives, verified distractor, unknown surplus, refusal, empty, both arms.

### 2026-12-18T15:56:46+04:00 - Rehearsal step
- From trial root: C:\Users\madha\Desktop\Projects\InfiniteMem\outputs\setup\torch-cpu\Scripts\python.exe -X utf8 -B -m pytest -p no:cacheprovider -q tests/test_fullscale_rival_waves.py tests/test_scale_slot_scope.py tests/test_value_swap.py, PID 12860.

### 2026-12-18T15:56:53+04:00 - Trial restore verified
- Staged readiness checks and three test modules passed. Proof in verification marker .experiment-tmp/move18/verified.txt. Test used a clean source mirror with existing pinned environments, not a new Python install.

### 2026-12-18T15:57:24+04:00 - Verified cleanup started
- .\.venv\Scripts\python.exe -X utf8 -B -u C:\Users\madha\Desktop\Projects\InfiniteMem\.experiment-tmp\move18/cleanup.py --apply, PID 9784. Manifest transfer\move-20261218-removed.tsv.gz SHA256 90d8e5dc2fd24e9ae1a343c9ac12fe5150e18f208201c5c98128f981df72c437 lists only obsolete paths and sizes. Verified restored mirror, manifest hashes, Git exclusion, canonical paths, regular files, sizes and modification times. Deleting only that list. All active checkpoints and sealed material excluded. No Git checkout, reset, staging, commit or push.

### 2026-12-18T15:58:57+04:00 - Obsolete outputs removed
- Removed 142092 superseded output files (2803112092 bytes) plus four old transfer files (5764124520 bytes). Combined 8567236612 bytes. Full path/size list in transfer\move-20261218-removed.tsv.gz, SHA256 90d8e5dc2fd24e9ae1a343c9ac12fe5150e18f208201c5c98128f981df72c437. Original research assets and installed environments retained. Verified proof digests ['87c7035120b27f5cac6f6a4b8fd7ddcbadbe9e7e0b3dd576cfbfa4470e7c9eb2', '5d7a4d1e425d0989e9d17b3883fd3a848fc0bc265f8c203d598858e369b91472', '1ea8d5b89e27fcda76a4bf916aeb3e132aed2704c9f2b0a2db9f4937795c68fb'].

### 2026-12-18T15:59:32+04:00 - Final inventory verified
- Scanned output/data/cache names and sizes. All 19785 archived files still in place. No reviewed deletion remains, no new unaccounted data. Compressed removal manifest matches all 142096 paths exactly. Retiring only temporary verification files outputs/move-evaluation.txt, outputs/move-training.txt and the checked absolute .experiment-tmp/move18 directory, including trial copy.

### 2026-12-18T15:59:44+04:00 - Verification scratch retired
- Deleted only the named temporary trace files, .experiment-tmp/move18 trial and helpers after proof, plus empty temporary parent. No archival source files changed.

### 2026-12-18T16:00:48+04:00 - Transfer complete for owner
- All 54 modified or untracked Git-visible paths covered by MOVE.md path list (git ls-files -mo --exclude-standard), no staged changes. No matching key material in changed text. git diff --check passed. Repeated .\outputs\setup\torch-cpu\Scripts\python.exe -X utf8 -B D/run_module.py pytest -p no:cacheprovider -q tests/test_fullscale_rival_waves.py tests/test_scale_slot_scope.py tests/test_value_swap.py after cleanup: six passed. .\.venv\Scripts\python.exe -X utf8 -B D/compare_e8_dev.py passed after cleanup, including both means. No Git or cloud actions by agent. Owner suggested commit: Preserve e8 research, add value-swap supervision and verify portable restores. The transfer is ready, research paused for migration.

### 2026-12-18T16:46:19+04:00 - Downloads copies verified
- Owner requested a Downloads copy and plaintext key. PowerShell [IO.File]::Copy(source,destination,$false) for the 11 upload volumes, private key archive and .env.protected as InfiniteMem-key.txt. Get-FileHash -Algorithm SHA256 matched all archives to transfer/move-20261218.sha256 and the text key to its original. Get-ChildItem -Force confirmed the upload folder contains exactly 11 archives, 4,281,197,017 bytes, maximum 810,185,078. No key contents printed, no decryption, no upload or Git action. Original files retained.

### 2026-12-18T17:06:32+04:00 - New-machine instructions now start at the repository root
- Rewrote MOVE.md for the agent on the already cloned machine, with root-first archive discovery, optional standalone text key or archived key, rebuild, validation and autonomous continuation. Updated .gitignore for loose archives, private files and transfer folders. Prior Downloads copies and archive contents are unchanged.

### 2026-12-18T17:07:44+04:00 - New-machine GPU assessment requested
- Added MOVE.md section 4 and linked it from HANDOVER.md. Check GPU, drivers, memory, supported runtimes, optional synthetic backward pass, and trainer constraints. Inspected current joint trainer CUDA/HIP guard, CPU ONNX provider and CPU tensor conversions. No new-machine hardware result yet. No installations or training changes. The MOVE.md restore block passed synthetic root, missing key, text key, archive key and conflict tests with the extractor stubbed.

### 2026-12-18T17:08:09+04:00 - Standalone guide ready
- Verified all three MOVE.md PowerShell blocks parse. [IO.File]::Copy to Downloads\MOVE.md, then Get-FileHash checked against the working tree. SHA256 7654d30415a065db4066a0183b4dd7f70a08b4655adadab40c92c0934818a469. No new archive or Git push required to deliver this standalone guide.

### 2026-12-18T17:09:52+04:00 - GPU trial clarified
- MOVE.md section 4 now requires a GPU backward pass when available and a timed fitting-only training step subject to existing permissions. Use GPU training if parity, checkpoint compatibility and speed are verified. Report concrete blockers. This local version supersedes the earlier Downloads copy.
