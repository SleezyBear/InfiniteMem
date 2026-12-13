# InfiniteMem handover (2026-12-13): read this first on the new machine

This file replaces the chat history. A new session in any folder can continue from it. The
detailed ledger is `outputs/requirement-binding/natural-v1/execution.md` (it is in the copied
`outputs/` folder). All paths below are relative to the repository root.

## Goal and binding rules (from the owner's directives)

Build a trained, non-generative informational-necessity model. It must select exactly the
necessary intact historical originals: facts, support, collective sufficiency, indirect
references, corrections, reply dependencies, alternatives and no-memory requests. It must not
be a relevance ranker, span extractor, summarizer, QA model, handcrafted rules or a generative
agent.

- **Stage 1**: at least 95% exact context selection on unseen representative requests, with
  recall preserved, originals intact and non-generative inference. Measure RAM and latency,
  but they may be loose for now.
- **Stage 2**: CPU-only, 250 MB peak, about 1 s at 25,000 originals.

Without asking the owner, do not:
- replace the backbone (mxbai-edge-colbert-v0-17m with the last 4 layers adapted) or the
  requirement-binding architecture;
- add teachers or training services (Qwen stays stopped, zero answering-model calls);
- install dependencies beyond the pinned ones below;
- change OS, security or accounts;
- add infrastructure or spending;
- change production behavior or memory storage and association policies;
- open protected populations.

Git: the owner commits; do not commit, push or reset unless asked.

Also binding:
- Preserve existing original-message handling, memory update timing and guarded write-access
  policies.
- No generative LLM inside memory operations.
- Never label unannotated information as unnecessary without establishing that it is
  unnecessary (mechanical certificates: `research/context_development/requirement_certified_exclusions.py`).
- Conversation identity provides context; it must not determine necessity. No handcrafted
  conversation-selection rules.
- Keep genuine Compression frozen as the baseline. Report the characters (6,000) and
  matched-tokens (8,064) allowances separately. Only the actually delivered context counts
  for qualification.
- Never use evaluator labels, gold conversation identities or necessary-message counts in
  routing or selection.
- Protected and closed: the 109 confirmation requests, the 100 final validation
  conversations, the 76 reserved questions, and Set B.
- Execution policy: diagnose it, correct it, verify the correction, continue. Return control
  only on Stage 1 success, an external limit, or a blocker that needs new authorization. Keep
  detailed local records, not repeated summaries. Never run two CPU-heavy jobs at once.

Authorized 2026-12-12, research runtime only:
- (A) a bounded window of recent prior turns of the current conversation (24, prior
  messages only);
- (B) bounded, non-recursive ±2 expansion of conversations the existing retrieval already
  reached.

Both are label-free and implemented in `research/context_development/route_additions.py`. The
legacy stages keep the unchanged frame, and only the trained selector sees the extension.

Authorized 2026-12-13 for the move: breaking Set B's Windows DPAPI seal, provided no model
ever sees it. Set B is now `protected/setb-sealed-v1.bin` (AES-256-CBC + HMAC-SHA256). Its key
is `.env.protected`, which is never committed. Decrypt it only for an authorized final
evaluation, with `scripts/protected_bundle.ps1 decrypt`.

## Where things stand

- **Routing (verified)**: with both additions, 355 of 364 dev requests are routable in 25k
  stores, up from 200. The unchanged configuration matches its earlier routes 728/728, with
  0 lost, 0 duplicated and 0 future originals. On the cross-conversation dev board, 194 of 227
  are routable, up from 161.
- **Supervision**: `scale-fit-both.json`, 2,387 verified rows re-routed under both additions
  (about 1,100 routed originals each).
- **Training**: e7 (`outputs/requirement-binding/natural-v1/joint-e7`) starts from
  e6@14362 and is planned for 34,945 views. Snapshots e01-002051 and e01-004105 exist.
  Training is **stopped at e01-004105**. Peak RAM was 6.4 GB, at about 3 s per view on the
  old 4-core machine.
- **e7@2051 replay** on the combined dev routes
  (`natural-v1/fullscale_frozen.py fullscale/routes-both-v1.jsonl CKPT`):
  - 87/364 exact (e6@14362: 75), store surplus 2,976 (6,620);
  - retained board 0/60, harder 5/42;
  - retained open board 18 (e6: 44), which is a rehearsal regression to watch.
  - Recomputed after the prune: still 87/364, with identical selections.
- **e7@4105**: not evaluated yet.
- **Open finding 1 (evaluator)**: the full-scale wave stores mix many cases' slot dialogues.
  42/60 retained and 12/34 harder requests have a rival dialogue in their store stating the
  same identifying value (`natural-v1/store_ambiguity.py`,
  `fullscale/routes-both-v1-ambiguity.json`), so those labels are not valid there.
  Proposed fix: rival-aware wave assignment (board v2), then recapture routes.
- **Open finding 2 (model)**: about 90% of the slot-board surplus comes from non-matching
  dialogues of the same service. Hypothesis, unconfirmed: the scale-fit SGD rows leave other
  same-service dialogues unlabeled, so the model never sees "same service, different scope"
  negatives. Candidate correction: a certificate from published SGD slot state and canonical
  values (same service; identifying slot stated with a different canonical value, never the
  request's value), added to the certifier and rebuilt into the supervision.

## Next steps

1. Set up and verify the new machine (below).
2. Evaluate e7@4105: `bash outputs/requirement-binding/natural-v1/curve_point.sh <ckpt>` and
   the frozen replay above. Resume e7 (command below) while you work on the two findings. Use
   the trainer's snapshots to track the learning curve.
3. Fix finding 1 (board v2 waves), then confirm or refute finding 2. If confirmed, extend the
   certifier, rebuild `scale-fit-both`, and train the next run from the best checkpoint.
4. Run the live full-scale evaluation of the best checkpoint with both allowances, all
   failure categories, and xdev:
   `python -m research.context_development.requirement_binding_fullscale run --routing both --checkpoint CKPT --tag T`
   (also `--boards xconv-dev`). Compare live raw selections with the frozen replay to
   revalidate replay parity under the new routing.

## New-machine setup (any folder)

- `datasets\` and `.model-cache\` arrive as folders. `outputs\` arrives as parts
  `infinitemem-outputs.tar.gz.part.000`, `.001`, and so on (made by `scripts/pack_outputs.py`).
  In the repo root, join them with
  `cmd /c "copy /b infinitemem-outputs.tar.gz.part.* infinitemem-outputs.tar.gz"`
  and extract with `tar -xzf infinitemem-outputs.tar.gz`. The archive leaves out
  `outputs\setup\python312` and `outputs\setup\torch-cpu`, which are rebuilt below.

- Use Python 3.12.10, x64.
- **Evaluation environment `.venv`**:
  - `py -3.12 -m venv .venv`
  - `.venv\Scripts\pip install -r requirements.lock -r requirements-semantic.lock`
  - `.venv\Scripts\pip install -e . --no-deps`
- **Training environment** (separate, CPU torch only):
  - `py -3.12 -m venv outputs\setup\torch-cpu`
  - `outputs\setup\torch-cpu\Scripts\pip install torch==2.7.1 --index-url https://download.pytorch.org/whl/cpu`
  - Run training through `outputs\setup\torch-cpu\Scripts\python.exe outputs\requirement-binding\natural-v1\run_module.py <module> ...`.
    It adds the repo, `src` and `.venv\Lib\site-packages` to the path, so create `.venv` first.
- The Set B key arrives as `outputs\SETB-KEY-env-protected.txt` (renamed so cloud upload shows
  it). Move it to `.env.protected` in the repo root; never commit it.
- The copied `outputs\setup\python312` and `torch-cpu` folders are tied to the old path.
  Delete them and rebuild as above.
- **Verify before training**:
  - checkpoint receipt hashes (`state_sha256` for `train.pt`, `graph_sha256` for
    `model.onnx`, `head_sha256` for `head.npz`) for joint-e7/e01-004105, joint-e7/e01-002051
    and joint-e6/e01-014362;
  - the training-input pins printed in `joint-e7-training.log`;
  - `PRAGMA quick_check` on `natural-v1/fullscale/base.sqlite3` and `base.tokens.sqlite3`;
  - the frozen replay of e7@2051, which must give 87/364 (delete its cached
    `frozen-routes-both-v1.json` first to force recomputation).
- **Resume e7** from `D=outputs/requirement-binding/natural-v1`:
  ```
  outputs/setup/torch-cpu/Scripts/python.exe -X utf8 -B $D/run_module.py research.context_development.requirement_binding_joint_training $D/joint-e7 --threads 3 --template-cap 1500 --sgd-cap 3500 --natural $D/continuation-fit2.json --natural $D/natural-requests-fit.json --natural $D/xconv-fit2.json --natural $D/xconv-fit2-elsewhere.json --natural $D/scale-fit.json --natural $D/scale-fit-both.json --emphasis natural-requests-fit=3 --emphasis xconv-fit2-elsewhere=3 --emphasis scale-fit-both=2 --certified $D/certified-exclusions.json --start $D/joint-e6/e01-014362 --exactness 0.5 --exactness-negative-only --conversation-relation
  ```
  The plan records `threads: 3`, and a different value is rejected. To use more cores, start
  a new run directory with `--start $D/joint-e7/e01-004105`.

## What the copied data contains

The data was pruned to what further work needs (`scripts/lean_plan.py`):
- every file the traced entry points read;
- the e7 run and e6@14362;
- the requirement-binding working set;
- the SGD, CCPE and ConvoMem core sources and the 25k registration;
- protected populations and custody records;
- small records;
- the MiniLM and mxbai model caches.

Other benchmark datasets can be re-downloaded from `docs/datasets.manifest.json` with
`outputs/setup/acquire.py`.
