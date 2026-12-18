# InfiniteMem machine handover, 18 December 2026

Restore and check the move with [MOVE.md](MOVE.md) before starting new work.
The active research record is [HANDBACK.md](outputs/requirement-binding/natural-v1/HANDBACK.md).
It contains the complete resumable task and the commands for the next experiment.
The [execution ledger](outputs/requirement-binding/natural-v1/execution.md) has the detailed results.
The older transfer notes and e7 resume commands are historical.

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

Set B stays sealed in the tracked file `protected/setb-sealed-v1.bin`.
Never decrypt it for this development work. Keep `.env.protected` out of Git,
the shared data archives, logs and model inputs. No development run needs this key.
Also keep the SGD natural history confirmation file closed.

## Resume point

The owner requested a machine transfer after repeated unexpected restarts on the laptop.
All e8 training, the five remaining single-thread board-v2 replays, and the late uniform
average's curve, replay and probe finished before the last recorded restart. Stage 1 is
unmet. No live-v2 evaluation, model selection decision or joint-f1 training has started.
Preserve all checkpoints. Do not launch the old e7 watcher, e8 queue, either old prune
script or the previous split-archive packer.

1. Follow MOVE.md from the repository root, including the new machine GPU training
   assessment in section 4. Report hardware support separately from trainer readiness.
   Keep the verified CPU workflow intact. Use one CPU-heavy job at a time. Keep
   frozen replays at FROZEN_THREADS=1, live evaluation at one thread and training at
   three threads. Never silently replace mismatched files or normalize the training
   source bytes. The seven line-ending rules in .gitattributes are intentional.
2. Run `.\.venv\Scripts\python.exe -X utf8 -B outputs/requirement-binding/natural-v1/compare_e8_dev.py`.
   Choose on completeness, exactness, surplus, cross-conversation generalization and the
   binding probe together. The best raw exact result was 152/364 with only 222 complete.
   The late mean reached 146 exact and 269 complete. These are open development results
   before assembly and packing. Extra messages may be unverified.
3. Record the choice, then run the live comparison against genuine Compression on both
   allowances with both approved routing additions and rival-separated waves. Check early
   records with usefulness_live.py --partial and verify raw parity. Repeat separately
   on xconv-dev with a distinct tag. The runner resumes by request and arm.
4. Run the matched identifying-value experiment from the selected checkpoint using the
   recorded joint-f1 command in HANDBACK.md. Check its probe at every snapshot against
   e8, plus curves and replays. Stop early near 8,000 views if the probe is flat.
   Continue controlled testing of retained and harder cases. Keep development annotations
   separate from fitting, and never convert unverified content into negative labels.

After any unclean restart, verify hashes and both base SQLite files with e8_recover.py.
Inspect interrupted outputs and resume only validated data. Update both ledgers at
each meaningful step. Do not change system settings or stop unrelated processes.
