# Iteration 45 — Overnight evaluation of unchanged Compression

This study compares answers from the qualified Pavilion Qwen3.5-4B Q4_K_M model. InfiniteMem prepares all memory contexts before the answering run. Production BM25 and experimental Compression use the existing policies under the same 6,000-character assembly allowance.

## Frozen panel and planning estimate

| Source | Answering questions | Family units in the panel |
|---|---:|---:|
| ConvoMem | 124 | 20 components |
| LongMemEval | 27 | 27 question/evidence families |
| RUMBA | 18 | 14 components |
| LUFY | 44 | 12 components |
| LoCoMo | 32 | 8 source dialogues |
| Authored controls and stress | 13 | 13 authored units |

The roster contains **258 questions and 1,290 condition slots**. Exact prompt deduplication reduces this to **1,017 distinct inputs**. The qualified model configuration has **82 matching prior answers**, leaving **935 new requests** if the loaded model identity still matches. The 48 fresh Iteration 38 API samples averaged 47.9 seconds, with median 30.7 seconds, P95 92.7 seconds and maximum 97.2 seconds. At the same mean, the entire new workload would take approximately **12 hours 26 minutes**. Sequentially costing the actual frozen order at that mean yields approximately **243 complete questions** within the budget. The Pavilion's new timings will determine actual coverage.

E has separately reviewed additions in **19 questions**. Another **19 prepared cases** have no whole-original reference within the conditions used for this freeze and are retained in `excluded.json`. Eighteen are RUMBA and one is LongMemEval. Their exclusion leaves capacity and sufficient support uncertain. The longest serialized answering input is **6,212 UTF-8 bytes** before the system instructions and native chat template. The manifest pins the question ordering, both reference artifacts, the exclusions and the scripts. The offline checks passed, including 165 existing tests, Ruff, dependency checks, and mocked response, deduplication, recovery, receipt-integrity and deadline tests. The Pavilion is checked when the authenticated runner starts.

## Initial retrieval observations

On the frozen panel, Compression delivers **232/329** registered groups compared with production's **166/329**. It gains 85 groups and loses 19 in paired comparisons. On the human–assistant LUFY subset, each policy delivers **36/51** groups, with eight gains and eight losses for Compression. These are retrieval results from the selected panel. Answer quality, grounding, latency on the new run and the practical value of additional background remain pending.

## Conditions and references

| Condition | Historical messages supplied |
|---|---|
| A | None |
| B | Original production two-seed BM25 with whole-bundle assembly |
| C | Original Compression with its existing fallback |
| D | Whole original messages selected by source review or the release evidence mapping |
| E | D and additional whole originals judged useful where the review supports that comparison |

The benchmark supplies no separate preceding live chat for these questions. Histories are historical inputs. The question is identical across arms. The Qwen instructions, temperature 0, disabled thinking and 128-token answer allowance are identical across arms. `--check` checks the frozen prompts offline. Launch checks the loaded model and the qualified 8,192-token configuration. It also checks actual provider input and output token counts for every receipt. The offline UTF-8 bound reserves room for the system instructions and chat template. No source turns are truncated.

Iteration 38 reviews and fresh coding-agent source judgments are recorded separately from release annotations. A release evidence set gives a useful reference with uncertain minimum sufficiency and incomplete background review. If E has no independently judged additions, it repeats D and carries no background-effect observation. Prompt deduplication reuses one answer for identical conditions. Whole annotated sessions that exceed the allowance are excluded from the five-condition answer panel and retained as offline diagnostics. A large annotated session does not prove that a smaller sufficient exchange would exceed the allowance.

Set A sampling balances datasets, question types, family components and packed successes and omissions. The older answer diagnostics are tagged separately. The previous Set A replay covered the whole registered population, so a family without a located targeted review still comes from a previously replayed benchmark. The external LoCoMo sample excludes the two dialogues used in Iteration 41 and counts whole dialogues as families. LongMemEval selects related ID groups and disjoint annotated answer sessions, excludes the earlier Iteration 41 source examples and counts question/evidence families. Reused LongMemEval distractor histories limit conversation-level independence. LoCoMo, ConvoMem and RUMBA are generated conversations. RUMBA uses session-level evidence. LongMemEval is a constructed benchmark combining question and history sources. LUFY supplies human–assistant exchanges. Authored controls never enter a natural conversation aggregate. PersonaMem and HaluMem were reviewed for suitability. Their available mappings would need additional original-turn grounding for this comparison. Set A and external evaluation artifacts used here exclude Set B and the reserved ranker families.

## Launch and resume

From the InfiniteMem repository in the PowerShell terminal that already has `LM_API_TOKEN`, run:

```powershell
& '.\.venv\Scripts\python.exe' -sB '.\scripts\iteration45_run.py'
```

This command creates the run manifest on first launch after the authenticated model check. The runner dispatches requests sequentially until the frozen panel is complete. It writes each completed receipt atomically. A disconnected request stops the run and preserves completed responses. Existing manifests retain their historical deadline. Progress and completion reports show an empty deadline because the runner no longer applies an overall time limit.

Run the same command after an interruption. The runner checks saved receipts first, then automatically retries pending requests that have no completed receipt or exact archived response. Before retrying, it archives the previous pending marker. A transport failure stops the current invocation and leaves the request eligible for the next resume. A response lost before it was saved may have been generated by the server. The runner keeps the existing per-request timeout, frozen request schedule and completion verification.

Read `outputs/iteration45/answers/progress.json` to check counts. `complete.json` distinguishes a completed panel from a time-budget stop. `verification.json` pins the saved receipts. The grading cards omit condition names and give graders the question, answer and original evidence. The separate answer map identifies conditions after grading. Some conditions are recognizable from the supplied context, including empty history.

## Post-run reporting

Run the report tool after the answering run. It checks receipt hashes and publishes coverage, paired retrieval metrics and actual API and token measurements. Pass `--grades` with the JSON object keyed by blind card ID after offline coding-agent review. The object uses the dimensions in `protocol.json`. For grounded facts, judge against the originals actually supplied. Record ambiguous or disputed grades, and diagnose failures after revealing condition identities. The evidence tables distinguish delivery of registered groups from the more limited measurements of exact support, useful background and updated state. Interpret comparisons with D and E separately for the verified references and report how many cases were eligible for each inference.

```powershell
& '.\.venv\Scripts\python.exe' -sB '.\scripts\iteration45_report.py'
```

Resource results distinguish local indexed retrieval, history preparation and API time. Set A Compression contexts were rebuilt from archived score channels and checked against the frozen receipt. Fresh end-to-end Compression latency is available on the external cohort. Its process peak includes the preparation harness and excludes Pavilion inference. The separately reported authored stress cases cover 2,500 and 25,000 turns using archived Compression. The panel does not estimate answer quality for natural 25,000-turn histories.
