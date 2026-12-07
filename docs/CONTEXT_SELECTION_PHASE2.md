# Context selection model, second feasibility phase

## What changed

Phase 1 found a complete proposed context for only one of 12 known omissions. Phase 2 replaces its sparse set of proposals with construction from distinct parts of the question. It tests each available starting message, searches for complementary information using the shared encoder and a learned missing-information direction, and includes explicit reply ancestors before fitting each proposal to the original 6,000-character allowance. A short reply and its preceding question can be offered together. That proximity rule does not establish a persistent link. Short episodes provide another proposal when they fit. The evaluator separately tests whether a complete proposal existed and whether the system selected it.

The same quantized MiniLM CPU encoder supplies evidence, same-experience and sufficiency heads. Training contrasts complete original evidence sets with sets missing one fact, sets missing a grounding turn, and sets containing a plausible substitute from another conversation. The weakest question facet influences the set score. Runtime receives only the question, original messages and available source metadata. Each chosen context is serialized from intact originals, in their original order and within the existing cap. The original Compression implementation and phase 1 files are separate from this experiment.

The live implementation uses normalized int8 indexing projections alongside the existing source database. It scans each original's projection, combines the scan with the word and anchor indexes, and only loads and scores full messages on the resulting routes. Reply closure is applied after routing. This removes per-query materialization of all original text and exhaustive relation comparisons. Routing is approximate, so the offline exhaustive comparison and the actual live evaluation are reported separately.

[Implementation and reproduction](../research/context_selection_phase2/README.md)

## Supervision and source quality

| Population | Cases | Source and grouping |
| --- | ---: | --- |
| Training | 355 | Spoken Taskmaster-1, six instruction groups |
| Validation | 45 | Different conversations and instructions from three Taskmaster-1 task types |
| Independent test | 30 | 20 Taskmaster-2 flight cases with a different real session as a distractor and 10 rare-topic Topical-Chat conversations |
| Authored controls | 9 | Exposed in phase 1, scored separately |
| Archive regression | 58 | Exact authorized histories and fixed Compression traces where available. 14 confirmed and 44 previously sufficient contexts |

The builder verified author span offsets and matched values with corroborating turns, then admitted supported role and slot assignments. It rejected ambiguous competing annotations and flagged generic anchors such as transcript `for` at a ticket-count span. The audit records 2,297 corroborated slots across all scanned inputs. The final training allocation includes 284 cases with at least one potentially interchangeable evidence group and 10 with a rejected earlier value. Taskmaster participants are human speakers in assigned task scenarios. The new open-topic conversations are human–human. Neither provides independent naturally occurring longitudinal human–assistant supervision. Taskmaster questions were generated from source slots, which makes phrasing and scenario diversity narrower than the number of examples suggests.

A post-freeze source audit reviewed two training conversations per instruction group. Of 24 facets, 21 passed and three needed qualifications. One relative appointment date is framed only as a preference and lacks its preceding appointment question. Two other facets blur the distinction between requested and confirmed values. This is a small single-review audit. The corroboration counts measure agreement in source records, separate from inter-reviewer agreement. Coverage remains sparse for provenance across sessions, free-form reasons, endorsement of assistant suggestions, ambiguous references and later changes to the same natural experience.

Train, validation and test share zero conversation IDs and zero identical verbatim histories. The 10 new Topical-Chat article families also differ from the 12 in phase 1. The independent test was pinned before evaluation, after validation and the exposed replay. The `full` model was selected as the test of the proposed full training method and failed to qualify as an acceptance candidate on development. Comparisons of test variants are diagnostic and cannot serve as repeated independent model selection. The public data's presence in the encoder's pretraining is unknown.

[Taskmaster-1 release](https://github.com/google-research-datasets/Taskmaster/blob/master/TM-1-2019/README.md) · [Taskmaster-2 release](https://github.com/google-research-datasets/Taskmaster/blob/master/TM-2-2020/README.md) · [Topical-Chat data rights](https://github.com/alexa/Topical-Chat/blob/master/DATALICENSE)

[Data audit](../outputs/context-selection-phase2/data-audit.json) · [Partition audit](../outputs/context-selection-phase2/partition-audit.json) · [Training annotation audit](../outputs/context-selection-phase2/training-annotation-audit.json) · [Source-linked supervision](../outputs/context-selection-phase2/supervision.json)

## Training and validation

Training used the locally available shared encoder and four fits. The full model used 941 complete sets, 1,515 missing-fact sets, 208 missing-grounding sets, 1,515 foreign-experience substitutes and 924 continuation targets. These are examples derived from the 355 training conversations and share source histories.

On the same 45 validation conversations, Compression delivered 43 complete witnesses. The pair columns below test whether the set head assigned a higher score to a complete context than to a matched incomplete alternative. They are distinct from the final selection metrics. The 60-, 180- and 355-conversation fits use nested histories with the same six training instruction groups.

| Fit | Full proposals available | Guarded complete | Gains / losses | Removed fact judged weaker | Removed grounding judged weaker | Foreign experience judged weaker |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 60 conversations | 44/45 | 43/45 | 0 / 0 | 176/176 | 21/23 | 161/176 |
| 180 conversations | 44/45 | 41/45 | 0 / 2 | 176/176 | 21/23 | 171/176 |
| 355, omit foreign substitutes from sufficiency training | 44/45 | 41/45 | 0 / 2 | 176/176 | 23/23 | 108/176 |
| 355, all contrasts | 44/45 | 41/45 | 0 / 2 | 176/176 | 19/23 | 171/176 |

Foreign-experience contrasts improved that matched judgment from 108/176 to 171/176 at the same training size. That improvement plateaued after 180 conversations and yielded zero final-context gains. Complete-set contrasts constructed by deleting a fact were much easier than choosing which intact originals to deliver. The larger training set was worse at retaining question–answer grounding in this small check. The operational feature set does not reliably distinguish a repeated proposal from an endorsed or subsequently corrected fact.

[Training and model hashes](../outputs/context-selection-phase2/training.json) · [Full validation ledger](../outputs/context-selection-phase2/full-validation.json)

## Known omissions and preservation

| Condition | Complete proposals on 12 scored confirmed omissions | Omission cases made complete | Complete among 34 scored previously sufficient cases | Paired losses in that cohort |
| --- | ---: | ---: | ---: | ---: |
| Archived Compression | — | 0/12 | 34/34 | — |
| Phase 1 learned companion | 1/12 | 0/12 | 5/34 | 29 |
| Phase 2 unrestricted | 12/12 | 3/12 | 30/34 | 4 |
| Phase 2 guarded, protect the inferred stock witness per facet | 12/12 | 0/12 | 31/34 | 3 |
| Phase 2 guarded on exact Compression candidate inventory | 12/12 | 0/12 | 31/34 | 3 |
| Phase 2 guarded on simulated reduced frontier | 12/12 | 0/12 | 31/34 | 3 |
| Phase 2 preserve every stock original | 12/12 | 0/12 | 34/34 | 0 |

Constructing sufficient candidates was no longer the main limitation on these 12 known cases. All 12 verified evidence subsets were offered even with the original candidate inventory, so those recoveries did not need finding new originals. The unrestricted policy selected three complete witnesses, for the lead-scoring calendar, the client uptime method and Dev's vacation. It also recovered the direct yoga correction while leaving that case's reviewed witness incomplete. All four omitted originals were found in the old inventory. The guarded policy changed eight of the 14 confirmed contexts without recovering an omitted original. It lost three previously delivered requirements, about Finnegan's `Nature's Best` food, the switch to `AT&T Fiber`, and the appointment of Mark Johnson as the Apex Shippers technical lead. No new missing explicit reply ancestors were detected. The evidence loss still shows that source support cannot be inferred from satisfying that reply check alone.

| Previously omitted original | Included in a complete proposal | Selected by unrestricted | Selected by guarded |
| --- | --- | --- | --- |
| LinkedIn leads count double | Yes | No | No |
| Firsthand 90-minute dog walk, alongside the other durations | Yes | No | No |
| Acknowledge, Align, Assure for a client concerned about uptime | Yes | Yes | No |
| 7–10 AM protection for deep work | Yes | Yes | No |
| Studio confirmed the yoga registration change from 7 AM to 6 PM | Yes | Yes, partial witness | No |
| Dev's perm and curly hair description | Yes | No | No |

The yoga original states, “I called the studio and they were great about it, they let me switch my registration to the 6 PM class instead.” Finding this decisive turn did not ensure that the required originals appeared together. The archived calendar original supplies “blocking off 7 AM to 10 AM every day for ‘deep work’” and asks that no meetings be scheduled in that interval. The unrestricted policy could deliver that supporting detail. It could also take away a different case's direct firsthand correction. These are content checks, with no new answering-model calls.

The archive has 12 binary-scored omissions and 34 binary-scored preservation cases. Two version or subscription cases and ten previously sufficient cases lack complete witness labels for this check. Another 22 confirmed omissions and 65 previously sufficient cases lack exact authorized reconstruction in the input archive. This limits both the coverage and the scope of the verdict. The preserve-everything arm changed only one previously sufficient context and recovered no confirmed failures.

[Per-case archive ledger with selected original IDs and available witness flags](../outputs/context-selection-phase2/full-regression.json)

## Independent context validation

The independent evaluation used actual Compression retrieval with each original source history in SQLite. The same originals went to the full evidence-set builder, the simulated reduced frontier and the actual runtime. The cached short-message reproduction of Compression matched the live selection IDs on 32/39 cases, so the table uses the actual live baseline throughout. The 30 fresh cases contain two different source releases and share none of the training histories. The authored cases are listed separately.

| Condition | Taskmaster-2 flights, 20 cases | Topical-Chat, 10 cases | Authored controls, 9 cases | Paired gains / losses on fresh conversations |
| --- | ---: | ---: | ---: | ---: |
| Compression | 10 | 10 | 9 | — |
| Unrestricted exhaustive construction | 10 | 10 | 9 | 3 / 3 |
| Guarded exhaustive construction | 13 | 10 | 9 | 3 / 0 |
| Guarded without learned continuation | 13 | 10 | 9 | 3 / 0 |
| Guarded simulated reduced frontier | 13 | 10 | 9 | 3 / 0 |
| Guarded, actual live runtime with Compression incumbent | 12 | 10 | 9 | 2 / 0 |
| Actual live runtime without Compression incumbent | 11 | 10 | 9 | 6 / 5 |
| Keep every Compression original | 10 | 10 | 9 | 0 / 0 |

The guarded live path recovered the return date and morning preference for a Washington DC flight. One newly delivered original says, “I'll be flying on June 14th and returning on June 20th.” For Barcelona it added evening originals such as “I like to fly in the evening” and kept the first-class requirements. All 30 cases had complete proposals on the live path. The full-precision builder selected the missing Fresno morning original, while the live path with packed representations kept stock. The frontier simulation uses lexical overlap and unquantized rescoring after routing. The live implementation uses FTS, quantized rescoring and lazy hydration. The comparison establishes a live decision difference without isolating which of those implementation differences caused it.

The guarded live selector added 12 preidentified competing originals to three authored contexts while retaining their reviewed witnesses. One added statement described a changed gate lock at the school allotment when the question concerned the evening allotment. Another described an older daughter's school when the question asked about the younger daughter. Ten came from a distinct school fundraiser in the authored electrician scenario. No new explicit reply break was recorded. The measured gains therefore establish additional necessary departures or preferences in two conversations. They do not establish safe handling of conflicting contexts. A preidentified competing original is a potential distraction. Whether it harms an answer was outside this phase.

The median serialized context in the flights grew from 5,914 to 5,953 characters with the guarded live companion. Topical-Chat stayed at 3,575. The authored controls grew from 774 to 819. The new method did not demonstrate less crowding. The measurements count original characters in the full serialized request. Unreviewed contextual material remains unclassified.

[Frozen holdout](../outputs/context-selection-phase2/holdout-freeze.json) · [All independent comparisons and exact selected contexts](../outputs/context-selection-phase2/full-test.json)

## Live resources at 25,000 messages

The CPU-only profile used the existing four-logical-CPU Windows host and real SQLite writes, lexical indexing, quantized MiniLM inference, scanning, evidence-set construction and serialization. Each history contained 25,000 originals before the new correction and 25,001 after it. These are repeat-rich authored loads, each with 384 distinct filler texts and separate source IDs. Repeated source texts share exact embeddings. Rebuild time and worst-case selection on 25,000 diverse long histories remain unverified.

| Measurement | Mixed history | Dense history |
| --- | ---: | ---: |
| Phase 1 warm median retrieval | 696 ms | 751 ms |
| Phase 2 repeated-request median / P95 / max | 111 / 113 / 113 ms | 157 / 172 / 172 ms |
| Phase 2 distinct new requests, median / P95 / max | 113 / 139 / 139 ms | 103 / 166 / 166 ms |
| Phase 2 requests asking for multiple details, median / max | 112 / 226 ms | 165 / 244 ms |
| First selection after indexing | 136 ms | 208 ms |
| Single new correction write, including indexes | 364 ms | 476 ms |
| Phase 1 correction write on the comparable profile | 279 ms | 214 ms |
| Rebuild with batched writes | 23.7 s | 29.1 s |
| Entire Compression retrieval, single sample | 217 ms | 334 ms |
| Guarded second pass after Compression, single sample | 147 ms | 240 ms |
| End to end using Compression and the guarded companion, single sample | 364 ms | 574 ms |
| Index database on disk | 124.2 MB | 126.2 MB |

The selector timed seven repeated and seven previously unseen phrasings per history. The three multi-detail requests supply only a small timing probe. P95 is the maximum for the seven-sample rows. The model took 409 ms to load and the learned heads took 8 ms. Peak working set for the process was **142.2 MB**, down from **269.9 MB** in the comparable phase 1 profile. That meets the 250 MB target and 500 MB ceiling on these workloads. Median process CPU time for repeated requests was 109 ms mixed and 156 ms dense. Append time was worse than phase 1 in these samples. Two single measured appends cannot establish an update-latency distribution.

The optimized path scanned all 25,001 projections while scoring original messages in detail for a median of 273 mixed and 226 dense. In the dense profile, the coarse scan and FTS step still took about 90 ms per repeated request. In mixed history it took about 27 ms, and final set judgment took about 38 ms. Each of the two profiles processed one genuinely split multi-facet question, scoring 10 or 11 potentially relevant relationship pairs. The other two questions were reduced to one phrase by the scope heuristic, dropping a requested distinction before the learned set scorer saw it. The fast standalone numbers cannot be used as a cost estimate for the safer two-pass companion or for arbitrary long multi-facet queries.

The appended correction and its original both reached the context in all 34 measured repeated, new-phrasing and multi-detail requests. The separate fair shipment also reached 16/17 mixed and 7/17 dense contexts. Keeping the update therefore demonstrated immediate indexing and native dependency handling while leaving a real distinct-experience problem. The final profile corrected an index timing field overwritten by a loop counter, made the fresh-phrase test independent across the two histories, and added the multi-detail probe. The initial receipt and exact source pinned by the frozen evaluation remain available. The held-out evaluation was not repeated.

[Final live profile](../outputs/context-selection-phase2/full-profile-25000.json) · [Phase 1 resource comparison](../outputs/context-selection/coverage-heads-resources-bulk.json) · [Original profile receipt](../outputs/context-selection-phase2/profile-correction/full-profile-25000.json)

## Feasibility decision

| Requirement | Finding |
| --- | --- |
| Construct complete contexts when the source originals are available | Demonstrated on all 12 reconstructable scored omissions and all 30 fresh cases. The stronger constructor is worth preserving as research code. |
| Choose those contexts reliably | Failed on both preservation and known-failure recovery. Among the known omissions the guarded scorer chose no complete repair from 12 available. On fresh flight conversations the guarded live variant recovered two cases without a loss. Both results are needed to characterize the model. |
| Preserve previously sufficient contexts | Failed. The guarded policy lost three required originals on the exposed archive and two complete cases on validation. In the fresh panel the standalone live policy lost five previously complete flight contexts. Preserving all stock originals yielded no confirmed improvements. |
| Keep similar experiences distinct | Partial in matched comparisons and flight repair. The six instructed dialogue domains train concrete facts, while the three authored distractor regressions show that real execution can introduce material from unrelated experiences. A single same-experience probability cannot establish scope or verification. |
| Corrections, cancellations and historical versus current state | Immediate append and explicit reply ancestry worked for the measured update. The known yoga omission remained unresolved in the guarded variant. Three test correction cases already had sufficient stock contexts. The narrow correction supervision does not validate version or temporal-role judgment. |
| Attribution, preferences and endorsement | The ten open-topic dialogues preserved the required originals, and the two flight improvements preserved user sourcing. Speaker-role metadata distinguishes speakers in a supplied conversation. The losses involving newly switched internet service and the designated project lead removed firsthand user facts. The older-daughter distractor shows why attribution must be checked at the fact level. User-endorsed assistant reasoning was represented by an exposed authored case. |
| Dependencies, indirect references and useful support | The live path preserved tested explicit reply ancestry, and the five cases tagged as support retained their reviewed witness. The training audit and missing-grounding contrasts exposed an incomplete representation of untyped support. Across-session reasons and important background remain underrepresented. |
| Complementary and interchangeable originals | Multiple evidence sets were proposed, and two full multi-fact flight witnesses were recovered live. The separate Topical-Chat cohort already had all reviewed witnesses. Broad natural generalization, especially for requirements implicit in the question, remains unproven. |
| Self-contained and insufficient history | One exposed case per category was preserved. This is too little to establish how the selector responds to uncertainty. An empty store is outside the supported prototype path. |
| CPU, original preservation and lifecycle | CPU-only. Exact full-text serialization was checked against the originals for all 1,463 measured prototype contexts across validation, regression and test. The read barrier blocked retrieval during a staged inference lifecycle, and immediately indexed updates needed no retraining. |
| RAM and latency at scale | The measured prototype passes both RAM thresholds. Standalone retrieval is substantially faster, with weaker preservation. The guarded companion adds a second pass after Compression, and a new write took hundreds of milliseconds. The current implementation has no evidence-backed case for negligible overhead across all required workloads. |

**Full-scale development is premature.** The main functional bottleneck shifted from proposing complete sets to distinguishing a complete set from a well-scored incomplete one. The two independent flight recoveries warrant keeping the evidence-set builder and the low-memory execution path for research. Sustained improvement requires verified supervision about which originals establish the event, time, source and necessary support, paired with realistic alternatives. The data study found both a shortage of those natural examples and measurable ambiguity in the new slot supervision. Existing measurements give no basis for expecting larger amounts of the same slot data or more candidate enumeration alone to fix the losses.

The experiment changed only isolated research code and its artifacts. It made zero answering-model calls and used no protected data. All 19 phase 1 pins, the held-out freeze and training artifact hashes verified. The existing 16 focused assembly and correction tests passed, as did the research Ruff checks and the environment dependency check.

[Verification receipt](../outputs/context-selection-phase2/verification.json) · [Artifact hashes](../outputs/context-selection-phase2/artifact-pins.json)
