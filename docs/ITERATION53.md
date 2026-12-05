# Iteration 53 — Lossless context serialization and capacity optimization

The original Iteration 45 payload used a median of **5,941 characters**. The compact payload carried the same ordered originals in **3,355 characters**, slightly below the earlier 3,469-character projection. The median paired saving was **2,558 characters**, measured by subtracting within each question. Across 217 archived natural-conversation cases with complete candidate pools, using the reclaimed room recovered **34 required groups and 27 complete questions**, with zero losses. It also admitted 9 explicitly irrelevant originals and thousands whose relevance has not been adjudicated. The format change and the policy to spend the recovered room have different consequences.

## What the existing allowance measures

Compression's existing packing code serializes a full question object and an array of full Message objects. It meters that compact JSON accurately. The historical answering runner then serializes a different object with question text, full messages, and default JSON spaces. The archived panel's median answering input was 6,011 characters before the system prompt even though the median packing payload was 5,941. The runner also enforced a 7,400-byte guard. Neither number counts tokenized content or chat-template overhead.

| Iteration 45 archive | Cases | Median A characters | Median B characters | Median paired saving | Median non-text fraction of A |
| --- | ---: | ---: | ---: | ---: | ---: |
| All | 258 | 5,941 | 3,355 | 2,558 | 55.8% |
| Histories through 250 messages | 170 | 5,942 | 3,235 | 2,708 | 56.5% |
| Histories over 250 messages | 80 | 5,941 | 4,196 | 1,435 | 42.2% |
| Human–assistant conversations | 44 | 5,929 | 2,918 | 2,982 | 60.2% |
| Verified selection failures | 12 | 5,943 | 3,317 | 2,652 | 56.4% |
| Speaker-attribution disagreements | 15 | 5,909 | 2,989 | 2,982 | 60.0% |

Eight authored control cases lack a recorded history size in the ledger. Independent component medians need not add to the median payload. Per case they account for the exact serialized length.

| Baseline component | Median characters |
| --- | ---: |
| Verbatim original message text | 2,623 |
| JSON keys, quotes, separators and other formatting | 1,592 |
| Full message and conversation IDs | 1,088 |
| Full question object | 241 |
| Speaker roles | 112 |
| Model fields | 84 |
| Reply fields | 72 |
| Timestamps | 60 |
| Additional escapes inside original text | 0 |

The non-text share reached 75.2% at P95. Essential model-facing information includes the complete text, roles, chronology, timestamps, source boundaries and reply links when present. Full database hashes, repeated key names, role-agnostic nulls and per-turn model identifiers can remain available in a private trace map. A verified speaker name is distinct from a model ID. A question's complete internal object, including its timestamp, is recoverable through the map. The historical answering request passed only the question text.

## Wire representation and the five arms

The compact payload uses fixed-column message rows in original order. Short aliases refer to a turn, conversation and shared timestamp. A reply names its turn alias, or explicitly reports that its source is outside the pool. Named attribution lists only exact verified original turn aliases. Different conversation aliases stay distinct even when the displayed name matches. Full stored IDs, original model and reply fields, and the complete question object are retained in the private round-trip map. In the fixed-context audit the compact payload used a median of 3,355 UTF-8 bytes. Its separate trace map used 1,806 bytes at the median. A compact payload and its map together used 5,138 bytes at the median versus 5,942 for the stock payload. The map never enters the answering input. Character and UTF-8 byte meters were checked against the rendered payload. Unicode, escapes and reply fixtures confirmed that the reconstructed messages equal the originals.

| Arm | Tested behavior |
| --- | --- |
| A | Existing Compression payload and exact archived ordered originals |
| B | Compact payload with the same originals and order |
| C | Compact payload with A protected. Offer more of the fixed candidate pool using existing whole bundles, then the original seed, structural and graph order |
| D | C plus verified speaker attribution available in the earlier scoped receipts |
| E | D plus a prior offer for the smallest verifiable source unit, using Iteration 52's explicit earlier parents and source-backed naming witnesses |

All arms used the 6,000-character allowance. The compact arms also applied the inherited 7,400-byte answering guard to the exact delivered wire. C–E carried every A original forward. They could add an existing parent chain atomically but could not fetch a new candidate, shorten a message, or score evidence with evaluation labels. Existing source IDs remain in the receipts. The answer-verification panel includes the full trace map for each compact request.

## Evidence and attribution in the prioritized cases

**The 12 verified selection failures.** The complete reviewed reference, including verified useful background where available, fit alongside all original Compression selections in **11 of 12** cases with the compact format. The stock representation exceeded 6,000 characters for all 12 unions. That calculation describes fit. It deliberately does not select evidence using the reference. In the remaining LongMemEval case, the union took 7,851 stock characters and 6,116 compact characters. That combination was too large, while the minimum sufficient context remains unestablished.

Six of the 12 had an exact archived pool, bundle order and original histories for C–E. The compact extensions recovered at least one reviewed omitted original in **four of six**. They recovered the full reviewed omission in two, both human–assistant cases. In the other four replay cases, one or more reviewed originals stayed out. The other six cases have exact A/B and fit measurements, with C–E selection unresolved.

- **Mia's A-levels.** The compact extension delivered “For my alevels I took Geography, English, Psychology and Japanese.” It was already in the pool. This restored the registered evidence group.
- **Dev's hairstyle.** The extension delivered “i just got a perm recently and was wondering how to care for short to mid length curly hair as a man”. The earlier reference answer still failed even when supplied the relevant original, so there is an independent answering risk.
- **Yoga registration.** The update said “the 7 AM experiment was a spectacular failure” and described switching the registration. The two reviewed omitted originals fit with baseline at 3,528 characters. Ordinary-ranked additions took the resulting context to 5,987 characters. The current registration turn was still absent and would bring that context to 6,228 characters. Capacity was reclaimed and then allocated to earlier candidates.
- **LinkedIn lead generation.** The extension recovered an assistant turn about automation for LinkedIn leads. It still omitted the user message explaining that LinkedIn leads would count double for the sales incentive, and it omitted the review's report on lead and conversion rates. The full reviewed union alongside A needed only 4,203 characters. Recovering a nearby turn is different from delivering the decision and reason.

- **Work order #W90210.** The expanded context recovered “Just finished up the server diagnostic. The issue is resolved. Go ahead and update the case status in the CRM to 'Completed'.” It retained the earlier state as well. Across the natural replay, reviewed old and new states were jointly delivered in 11 additional cases.
 
**The 15 speaker-attribution disagreements.** Exact source metadata restored the speaker field in all 15 separately measured short references. The compact attributed references had a median of 345 characters. Only one of these questions had a complete permitted archived pool for all five arms. Metadata identifies the author of Ella's “it was quite an adventure” turn. The luggage collection still requires episode support. Her cat-blindness case remains an answering interpretation problem. The local replay did not generate answers for changed prompts.

Across the natural replay, 36 of 82 reviewed omitted message-level originals present in the pool were recovered. All 46 remaining originals fit alongside A individually but no longer fit after earlier ranked additions. This is evidence about selection priority within the compact allowance. It does not establish that all 46 fit jointly across their respective contexts. The compact extension also delivered all 17 unique per-case identity-witness occurrences from nine cases where Iteration 52's unit-only arm reported a space block. E supplied no additional gain over D on those cases.
 
The historical answering model was remote Qwen3.5-4B Q4_K_M. Its exact tokenizer is absent from the local cache. Archived A requests used 2,328 input tokens at the median, with a 0.82 correlation between packing characters and actual input tokens over the heterogeneous panel. The pinned local MiniLM tokenizer counted 2,422 versus 973 tokens at the median for the old answer input and compact input, excluding chat-template text. Those are actual MiniLM token counts and only a proxy for Qwen. The experiment makes no claim about actual Qwen token savings or latency for the changed prompts.

## Broader Set A replay

All five arms ran on **4,916 permitted cases**, covering all 4,699 authored cases and 217 natural-conversation cases with scoped original and candidate archives. This includes 51 histories of 25,000 messages, 101 of 2,500 messages and candidate pools up to 512 originals. The remaining **1,134 natural-conversation cases** lacked an authorized complete replay archive. Those comprise 336 ConvoMem, 316 LUFY and 482 RUMBA. They must remain outside selection claims. The separate fixed-delivery Iteration 45 audit includes 258 contexts, with overlapping cases.

| Arm | Required groups delivered | Gains / losses | Complete questions, of 4,287 with registered evidence | Support gained | Background gained | Explicitly irrelevant added | New broken dependencies |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 20,795 | — | 4,144 | — | — | — | — |
| B | 20,795 | 0 / 0 | 4,144 | 0 | 0 | 0 | 0 |
| C | 20,888 | 93 / 0 | 4,230 | 3 | 28 | 12,204 | 0 |
| D | 20,888 | 93 / 0 | 4,230 | 3 | 28 | 12,204 | 0 |
| E | 20,888 | 93 / 0 | 4,230 | 3 | 28 | 12,204 | 0 |

No arm lost reviewed support or useful background. C–E repaired one reviewed dependency. All 629 authored cases with no registered required group received some context in A and continued to do so in B–E. This is an evidence-label count, which does not establish that every question in that stratum genuinely needs no memory.

| Replay stratum | Cases | Added required groups in D | Newly complete questions | Explicitly irrelevant added | Other original additions outside message-level labels |
| --- | ---: | ---: | ---: | ---: | ---: |
| LUFY human–assistant | 28 | 15 | 11 | 3 | 554 |
| RUMBA | 25 | 4 | 2 | 4 | 177 |
| ConvoMem | 164 | 15 | 14 | 2 | 3,071 |
| Authored | 4,699 | 59 | 59 | 12,195 | 0 |
| Natural cases in the original validation fold | 72 | 10 | 8 | 1 | 1,188 |

RUMBA's registered labels identify whole sessions. Its unreviewed added turns may represent a required session, so the final column is not an irrelevance estimate. The overwhelming majority of the authored additions were explicitly irrelevant under their fixture labels. In 25,000-message histories the median payload dropped from 1,167 to 652 characters and the baseline already delivered all 196 registered groups. Large history alone did not produce a crowded candidate pool in that stratum. The natural set had the denser candidate pools and broader baseline omissions.

D added previously verified attribution to 217 turn occurrences across 12 human–assistant cases, with no incorrect assignment in the source check. C and D differed in which originals were delivered in five cases. Their evidence totals were identical. D and E had identical original deliveries across all 4,916 cases. The authorized archives contain only a subset of the source speaker maps from the original run. The measured 12 cases are verified deliveries with available exact maps, not an estimate of what complete provenance metadata would cover.

## Computational cost

| CPU-only operation | Median ms | P95 ms | Maximum ms |
| --- | ---: | ---: | ---: |
| Rehydrate archived pools or replay authored retrieval, including scratch indexing where needed | 76.82 | 227.72 | 6,128.43 |
| Build the compact-format tables | 0.10 | 1.69 | 24.27 |
| B compact serialization and round-trip verification | 0.17 | 0.46 | 3.52 |
| C additional selection | 0.05 | 7.12 | 55.69 |
| D additional selection | 0.05 | 6.13 | 36.34 |
| E additional selection, including the unit pass | 0.06 | 5.46 | 36.61 |

Natural-case D selection took 4.42 ms median and 9.80 ms at P95. The natural median wire sizes were 5,943 for A, 3,226 for B and 5,985 for C–E. The median text increased from 2,610 to 4,955 characters in D. D serialization and verification took 0.41 ms median and 0.81 ms at P95 on that panel. On the 25,000-message authored cohort, the one-case-at-a-time scratch retrieval replay took 3.79 seconds median. The final D selection took 0.04 ms median. Scratch replay is a reconstruction cost and does not measure normal retrieval against an already indexed live history.

The peak Windows working set was **253.1 MB**, 3.1 MB above the 250 MB target and below the 500 MB ceiling. It includes the evaluator, preloaded archives and existing tokenizer. The resource result does not certify a production process with retrieval models loaded. The 4,916 case receipts occupied 37.4 MB on disk. The existing test suite passed with **175 tests** and two real-embedding checks deselected to preserve the inference restriction. Ruff and the dependency check passed.

## Decision

The lossless format is worth keeping as an experiment and testing against actual answers. It isolates a substantial serialization cost while preserving every originally selected message. The automatic use of the saved capacity is insufficiently selective. It recovers real evidence, but admits large amounts of explicitly irrelevant authored material and leaves important updates behind several earlier selections in natural conversations. Verified attribution offers a compact way to identify the speaker. Neither the metadata nor the evidence-unit pass recovered more required groups than the compact extension alone. A production change would require separate approval and evidence from the prepared answer panel.

## Evaluation integrity

The Iteration 52 write-up understated what its shared loader did. Source inspection and existing registration metadata establish the following without reopening any mixed release:

- Both replay entry points called the legacy conversational loader. Its LUFY branch decoded the full turns JSONL, then decoded all 497 QA records and constructed question and evidence objects **before** applying the allowed family and variant filters. This included 142 Set B QA rows in the registered release inventory. The turn rows contain speaker names, dates, roles, IDs and original content. The QA rows also contain the question, answer and evidence IDs. The JSON decoder materialized each answer string. The adaptation read question text and evidence IDs but did not use the answer field.
- The RUMBA branch decoded the full JSONL while grouping by conversation index, including on LUFY-only passes. The registered inventory has 1,543 questions, including 996 Set B records and 40 questions in the two reserved Set A components. The decoded dictionaries include original history, question, answer, evidence and source metadata. RUMBA question and evidence objects were built only for selected dialogue groups, then filtered by the allowed question IDs. Both reserved components were RUMBA and excluded from the replay roster. A release inventory count describes registered records, not exact lines read or repeated decoding across processes.
- The ConvoMem branch read complete selected Set A source files and filler files into dictionaries before addressing the registered row. That transiently exposed neighboring records from those files. Set B uses different registered source components. The archived runner has no per-line read log, so these observations describe the data reachable by the audited code and frozen manifests rather than an invented exact byte trace.
- Iteration 52 receipts covered the permitted roster only. They did not contain held-out benchmark outcomes. The issue was broader transient release access, including protected questions and labels, before roster filtering. The archived choices and scores used only rostered cases. Iteration 53 used published scoped archives and registered authored fixtures. It opened zero raw mixed-population release files. Automatic approval review rejected a proposed raw format probe because it would read mixed files ahead of filtering. The remaining natural cases require an already materialized allowlisted export of originals, candidate bundles and official labels. No permission changes were made.

An evaluator-only correction reconciled 16 Iteration 38 sources which store evidence locators as turn ordinals. The ordinals were resolved to exact stored IDs and verified against both the Iteration 45 original-evidence archive and Iteration 47 A outcomes. The correction changed scoring only, after the selected lists had already been recorded. Original receipts and the separate correction are retained. The final provenance audit separately removed one operational name mapping that was available only through an evaluator-selected short reference. The affected case was replayed for D and E with the approved source map. The required group remained recovered. The short-reference naming treatment remains in the diagnostic answering panel.

## Prepared answer verification

The prepared panel contains **18 questions**, **90 condition slots** and **54 distinct new requests** after exact-input deduplication. It covers the 15 attribution disagreements and one representative natural recovery per corpus. It includes the archived stock controls, compact same-original controls, necessary-reference comparisons with and without speaker attribution, and C–E recovery contexts. The artifact holds the exact request settings, reusable receipt hashes, question material and private source maps. With separate authorization, use the same answering model and rubric, blind graders to condition, count actual tokens from receipts, and score correctness, grounding, attribution and updated information. No calls were executed.

[Consolidated machine results](../outputs/iteration53/summary.json) · [Archived context and failure audit](../outputs/iteration53/iteration45-audit.json) · [Residual selection audit](../outputs/iteration53/remaining-selection-audit.json) · [Evidence-locator correction](../outputs/iteration53/evidence-correction.json) · [Attribution-scope correction](../outputs/iteration53/attribution-scope-correction.json) · [Prepared answer verification](../outputs/iteration53/answer-verification-panel.json)
