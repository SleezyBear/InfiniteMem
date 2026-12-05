# Iteration 46 — Context-aware memory representations

## Status

The 41-case pilot completed all nine arms with the pinned CPU MiniLM. Both contextual tie-break arms passed the frozen gate. Message-level tie-breaking was selected by the development-family rule and completed the 6,050-case expansion in 13.22 hours. All 1,017 completed Iteration 45 receipts were preserved.

The expanded arm gained **85 required groups** and lost **22**, displaced **six** verified useful background instances, and introduced **one** broken dependency. Complete evidence recall rose from **5,081 to 5,123 questions**. The human–assistant LUFY subset gained **10 groups** and lost zero. The wider evaluation failed the zero-loss requirement. See [the full replay report](../outputs/iteration46/final-report.md) for the per-corpus breakdown and resource measurements.

## Pilot results

| Fallback order | Required groups gained / lost | Reviewed direct originals gained / lost | Useful background gained / lost | Complete evidence questions |
|---|---:|---:|---:|---:|
| Compression | 0 / 0 | 0 / 0 | 0 / 0 | 24 |
| Standalone, exact ties | 4 / 0 | 1 / 0 | 3 / 2 | 27 |
| Standalone, whole phase | 8 / 0 | 6 / 1 | 11 / 8 | 31 |
| Whole exchange, exact ties | 4 / 0 | 1 / 0 | 3 / 1 | 27 |
| Whole exchange, whole phase | 9 / 3 | 6 / 4 | 16 / 3 | 29 |
| Context-aware message, exact ties | 4 / 0 | 1 / 0 | 4 / 1 | 27 |
| Context-aware message, whole phase | 9 / 2 | 8 / 2 | 15 / 4 | 30 |
| Context-aware sentence, exact ties | 3 / 0 | 1 / 0 | 5 / 0 | 26 |
| Context-aware sentence, whole phase | 9 / 1 | 7 / 1 | 16 / 5 | 31 |

All variants had zero verified essential-support changes and added zero broken dependencies. All four authored no-memory controls still activated, and the authored cohort had zero required-group changes. Each variant recovered one required group on seven human–assistant LUFY questions and lost none. The standalone score obtained the same improvement. On generated dialogues, message tie-breaking gained three groups in RUMBA and zero in ConvoMem. Sentence tie-breaking gained two in RUMBA and zero in ConvoMem. Broad within-phase contextual reordering recovered more evidence and displaced previously delivered evidence.

The passing message tie-break gained support, evidence or useful background across three development components and two validation components. In those folds it lost zero protected items. Its one useful-background loss was in the reused diagnostics, outside the frozen promotion folds. On 22 conversational required-versus-irrelevant pairs scored by all four representations, standalone won 16, whole-exchange won 18, message pooling won 15, and sentence pooling won 14. The two rated separate-experience pairs were ordered correctly by all four.

### Controlled contextual contamination

| Target and preceding statement | Standalone | Whole exchange | Target tokens only, with context |
|---|---:|---:|---:|
| Yoga time update after yoga registration | 0.375 | 0.689 | 0.617 |
| Reimbursement after yoga registration | 0.067 | 0.530 | 0.294 |
| Same time update after unrelated car wash | 0.375 | 0.265 | 0.348 |
| Same time update after piano registration | 0.375 | 0.409 | 0.419 |

The irrelevant reimbursement message scored 0.066 with the same target-token pooling applied without background. The yoga background raised it to 0.294. Target pooling reduced the whole-exchange contamination and retained a false boost. The context-aware score also distinguished the yoga update from the identically worded update following a piano registration. The controls contain only single-sentence targets, so message and sentence pooling agree on all four.

### Pilot computational costs

| Measurement | Median | P95 | Maximum |
|---|---:|---:|---:|
| Joint update producing message and sentence vectors | 3.34 s | 47.33 s | 48.33 s |
| Whole-exchange control update | 3.18 s | 51.21 s | 53.63 s |
| Combined experimental indexing | 6.86 s | 99.50 s | 101.64 s |
| Query encoding and scoring for the three experimental representations | 16.85 ms | 47.54 ms | 49.24 ms |
| Message tie-break and fallback assembly | 0.83 ms | 1.97 ms | 2.57 ms |

Peak working set was 233.1 MB across the pilot process. Standalone scores covered all 5,234 candidate slots. Each contextual representation covered 4,929. Median raw message and sentence index payloads were 232 kB and 674 kB per history. The 25,000-message authored history had zero eligible links. Its experimental indexing took 176 ms and stored a 12 kB SQLite index. That result measures scanning a large unlinked history. The slowest observed updates were linked conversational histories.

MiniLM returned 384-dimensional token representations. With archived standalone masking and pooling the parity cosine was 1.0000001. The overflow check accounted for all 880 target tokens across four windows. The graph accepted 512 tokens and rejected 513. The wrapper records the ONNX Runtime exception for that expected rejection. All comparison arms use the frozen 256-token window.

## What changes in this experiment

Iteration 9 indexed whole reply and adjacent exchanges. Its contextual alternatives gained 13 packed LUFY turns in the compared fold and introduced losses elsewhere. Iteration 27 scored candidate text together with retrieved surroundings. Related background raised the score of all six matched irrelevant targets. Iteration 32 showed that verified links can help assembly when the needed messages are already in the pool. Iteration 38 verified that five incomplete Compression contexts had enough space for a sufficient reviewed alternative. Iteration 44 showed why exposing more replacement choices and training more ranking models was insufficient with the available signals.

The reviewed indexing and relevance experiments pooled or judged their complete inputs. The pinned MiniLM code already retrieves `last_hidden_state` from ONNX. Iteration 46 tests pooling only the target's token rows after a forward pass that also includes preceding originals. It measures whether those token rows retain useful context while discriminating against related but irrelevant targets.

## Frozen program

The pilot covers 16 previous selection and support diagnostics, 12 development and five internal-validation questions from distinct Set A family components outside the diagnostic families, four authored no-memory controls, and four authored scale or assembly cases. The largest history has 25,000 messages. Family separation refers to the pilot's components. The underlying Set A release has appeared in previous retrieval benchmarks. The registered ranker reserve and Set B are excluded.

| Representation | Source of the score |
|---|---|
| Standalone | Raw original MiniLM semantic score from the verified archive |
| Whole exchange | Existing reply and alternating-turn exchange text pooled as a whole. The score is assigned only to its newer source, so a future reply cannot influence an earlier stored vector |
| Context-aware message | Target-token mean across the original message, followed by L2 normalization |
| Context-aware sentence | Target-token mean per original sentence-like span. The strongest observed span score maps to its intact message |

Each representation is tested with two fixed fallback orderings. The first breaks exact existing score ties inside the same fallback phase. The second compares represented offers within the same phase while leaving unrepresented positions in place. The initial whole-bundle pass, admitted seeds, full expanded pool, phase order, dependencies, original serialization and 6,000-character allowance stay fixed. The unchanged Compression receipt is verified for every question. Both contextual variants share token rows. Original standalone embeddings remain in use for discovery.

The index uses only earlier messages identified by existing relationships and builds before the query is received. It uses the pinned encoder's 256-token preprocessing window. It covers all target tokens with overflow windows and records how many background tokens were omitted to make room. Long targets may use windows with no background. The physical runtime probes at 512 and 513 tokens are diagnostic. The experiment continues to use 256 even if the graph accepts a longer input. The full original message is delivered for either target-pooling mode.

The evaluator counts gains and losses separately and reports reviewed support, separate experiences, two-state delivery, explicit irrelevance, and broken dependencies. Session annotations are treated as session-level hits. Unreviewed originals remain unknown. Four controlled contamination examples compare related and unrelated targets and backgrounds. They also score the target without background using the same target-only pooling, to separate the effect of adding context from the effect of removing special tokens from the pool. The actual effect of each representation is also measured through final assembly.

Expansion opens only for a proposed representation that gains useful information in at least two family-separated conversational components in each fold with zero recorded required, reviewed direct, supporting, or useful-background losses and no added broken dependencies in either fold. The winner is chosen by development family gains among qualifying arms, using frozen arm order for ties. The wider scope contains 6,050 of the 6,090 registered Set A cases after excluding 40 reserved-component cases. It reuses applicable pilot receipts. A 500 MB process peak stops execution. The 250 MB target is reported independently. Elapsed updates, additional encoder time, storage, indexed scoring and final packing are recorded separately. The large-history profile is an authored stress measurement.

## Execution and isolation

Run from the repository root after Iteration 45 releases its lock. The same command resumes a partial execution using its frozen protocol and completed per-case receipts.

```powershell
& '.\.venv\Scripts\python.exe' -sB '.\outputs\iteration46\execute-frozen.py'
```

Iteration 46 holds the original runner lock until it exits. The execution adapter verifies both the archived Iteration 45 protocol pinned by Iteration 46 and the current Iteration 45 protocol. It accepts the two approved runner revisions by confirming that only the runner source checksum changed. It also handles the expected 513-token failure from ONNX Runtime. The frozen comparison sources and settings remain unchanged. The runner writes Iteration 46 artifacts and runs Iteration 45's offline preflight again on exit. Pilot results are in `feasibility.json`, `contamination.json`, `summary.json`, `measurements.json` and the `cases` receipts.
