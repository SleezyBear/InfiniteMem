# Iteration 30 — Context allowance and changing information

## Method

This retrospective replay uses the frozen 6,090-case Set A Compression
roster, original messages, and archived BM25, anchor and semantic
channels. It compares 3,000, 6,000, 12,000 and 24,000 serialized
characters and the unrestricted expanded candidate pool. The limits are
comparison points for this experiment. They do not define a production
policy. The original bundle order, expansion, and reply-aware assembly
rules remain fixed. Changing the allowance can change which branches of
the existing assembler run and which bundles fit. Delivery sets need
not be nested.

The replay reused the archived whole-pool outcome where the complete
pool fit within 3,000 characters. The other cases reconstructed bundle
relationships in temporary stores without any encoder. The comparison
checks seed counts, pool counts, unrestricted evidence and serialized
size, and the full archived 6,000-character receipt. It computes relative
gains and losses by evidence-group identity. It only counts explicitly
labelled irrelevant sources and their serialized size. Characters include
source metadata and the question shell. The token estimate is characters
divided by four, including that metadata. It is a rough comparison and
cannot establish what will fit a particular conversational model.

The Set A scope contains 4,699 synthetic, 500 ConvoMem, 547 RUMBA and
344 LUFY cases. RUMBA uses session-level evidence. The other releases
use their registered turn evidence. NoLiMa is outside this Set A
replay. Its earlier result can be consulted in the published Checkpoint
4 aggregate. No new Set B work was performed.

## Allowance results

All 6,090 cases completed. The replay used the entire archived outcome
directly for 3,330 cases and reconstructed the remaining 2,760 without
model inference.

| Characters | Found | Delivered / 22,447 | Complete / 5,461 answerable | Gain / loss vs. 6,000 | Labelled irrelevant sources | Total serialized chars | P95 chars |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3,000 | 22,441 | 20,308 | 4,451 | 24 / 1,748 | 6,590 | 13,202,912 | 2,993 |
| 6,000 | 22,441 | 22,032 | 5,110 | 0 / 0 | 14,699 | 20,291,657 | 5,986 |
| 12,000 | 22,441 | 22,195 | 5,245 | 176 / 13 | 27,092 | 32,118,654 | 11,983 |
| 24,000 | 22,441 | 22,304 | 5,331 | 276 / 4 | 45,891 | 51,723,840 | 23,977 |
| Unrestricted | 22,441 | 22,441 | 5,455 | 409 / 0 | 116,223 | 201,724,940 | 223,800 |

12,000 restored 43.0% of the 409 originally omitted available groups
before subtracting losses, or 39.9% net. 24,000 restored 67.5% gross
and 66.5% net. The additional 12,000 characters from 12,000 to 24,000
raised delivered recall by 109 groups, compared with the 163-group
rise from 6,000 to 12,000. Larger allowances still leave 137 available
groups undelivered at 24,000, including the four lost relative to the
baseline. The unrestricted condition delivers all available groups and
still misses six groups absent at discovery. 347 questions at 6,000
omitted at least one available group.

| Dataset | Cases | Found / required | 3,000 | 6,000 | 12,000 | 24,000 | Unrestricted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Synthetic | 4,699 | 20,598 / 20,599 | 19,013 | 20,535 | 20,573 | 20,578 | 20,598 |
| ConvoMem | 500 | 683 / 685 | 466 | 544 | 595 | 643 | 683 |
| RUMBA | 547 | 801 / 803 | 560 | 629 | 681 | 724 | 801 |
| LUFY | 344 | 359 / 360 | 269 | 324 | 346 | 359 | 359 |

RUMBA accounted for six of the 13 lost groups at 12,000. Its unrestricted
median context was 234,218 characters. ConvoMem's unrestricted median
was 40,789. Across histories of up to 250 messages, delivery at
6,000 / 12,000 / 24,000 was 17,747 / 17,862 / 17,931. For
251–2,500 messages the respective totals were 4,089 / 4,137 / 4,177.
The 51 histories of 25,000 or more already delivered all 196 groups
at 6,000. Their registered workloads are synthetic and behave differently
from the crowded natural contexts. The results artifact also reports
dataset-by-history, single and multi-group questions, ConvoMem release
categories, synthetic tags and the two original folds separately.

Every one of the 409 omitted groups had a witness that could fit at
6,000 by itself with the question and its recorded ancestor links.
This is a per-group proof. It does not establish that all the required
groups can fit together, or that those witnesses fit while retaining
everything already delivered. Iteration 15's 407/409 theoretical result
and these observations answer different counterfactuals. The measured
budget changes show that occupied space matters, and that the order
and grouping rules decide which evidence receives it.

The 12,000 condition adds 12,393 explicitly irrelevant sources and
3.99 million serialized irrelevant characters above baseline. At
24,000 the increments are 31,192 sources and 10.03 million characters.
The external releases in this replay do not label negatives, so a zero
irrelevance count there means no measured negatives. All 333 strict
no-memory queries still received context at every allowance, including
the same 999 explicitly irrelevant source occurrences. The same single
annotated dependency stayed broken even without a budget, indicating
the parent was absent from the expanded pool rather than excluded by
packing. Across the five conditions the rough P95 token estimates
were 748, 1,496, 2,996, 5,994 and 55,950. Actual model context tokens
depend on the tokenizer and the prompt envelope.

The strongest next retrieval test is a larger, recall-first evaluation
on carefully curated downloaded datasets, with larger-context
comparators and explicit current-state, original-state and change
questions. Increasing the allowance buys measurable recall, but it is
too coarse to serve as the sole correction. A distinct promising
experiment is to retain both sides of verified cross-episode updates,
with the referent and necessary support intact. An answering failure
despite sufficient context needs separate treatment. Neither change
has been implemented.

## Changing information

There are 111 registered ConvoMem `changing_evidence` cases in the
500-case Set A ConvoMem stratum. They each label two turns, all from
distinct original episodes. The roles *earlier* and *later* here refer
to original source sequence. ConvoMem supplies no message timestamps.
The benchmark labels identify evidence and do not say the old statement
should always be discarded. Compression's raw archived channels
contained the later turn in all 111 cases. It was a direct seed in 110,
and the expanded pool contained both turns in all 111.

| Allowance | Both delivered | Earlier only | Later only | Neither |
| --- | ---: | ---: | ---: | ---: |
| 3,000 | 60 | 38 | 5 | 8 |
| 6,000 | 79 | 24 | 3 | 5 |
| 12,000 | 90 | 18 | 1 | 2 |
| 24,000 | 106 | 4 | 0 | 1 |
| Unrestricted candidate pool | 111 | 0 | 0 | 0 |

At 6,000 characters, 29 later turns were missing, including 24 cases
where the old turn was delivered alone. These are evidence-delivery
failures, and the benchmark does not measure how many caused stale
answers. The cohort is deliberately enriched for changes. It cannot
estimate how often people change their plans in everyday conversation.

The laptop's Dell XPS 15 plan was turn 109 and the Lenovo ThinkPad
decision was turn 145. The yoga class moved from 7 AM at turn 59 to
6 PM at turn 135. Both new turns were stored in the original prefixes,
scored by an archived retrieval channel, admitted as seeds and present
in the Compression pool. Both old turns were included at 6,000 and
12,000 characters while the revised turns were excluded. Both revised
turns reached the context at 24,000. Each new turn could fit by itself
with the question and recorded dependencies, at 655 and 599
serialized characters respectively. These were packing failures. The
Iteration 29 answering model named the older values from the shorter
Compression context and the revised values when it received them in
the candidate arm.

The original episodes had neither explicit reply links between the
two turns nor recorded required dependencies linking them. The
current derived graph only connects provisional continuation cues to
earlier turns in the same conversation. No retained expansion linked
the two annotated turns in any of these 111 cases. An older state can
establish the identity of the subject of a later ambiguous update. For
the API Integration module, both the old Draft state and the new
approval reached the reviewed sufficient context in Iteration 29. Qwen
still answered Draft. That is a separate answer-use failure after the
evidence reached the model.

Examples include Chloe's postponed wedding, a cancelled Monday Python
class replaced by a self-paced course, a newly chosen potluck dish,
replacement of a sales engineer, and a venue move. The ConvoMem
changing stratum covers these examples without reporting standardized
subtype labels. There is no matched, verified incidence estimate for
changed employment, original-versus-current wording or unrelated
same-person episodes. RUMBA's dated sessions can help build such
comparisons if the exact source turns are adjudicated. LUFY and the
unrestricted archive lack a comparable update label.

The local LongMemEval Oracle has 72 answerable `knowledge-update`,
six unanswerable `knowledge-update` and 133 temporal-reasoning rows
including six marked for abstention. Small and Medium reuse those
underlying questions, so they are growth conditions. HaluMem includes
update flags but maps its evidence primarily to derived memory content.
PersonaMem covers preference evolution with uneven direct turn labels.
LoCoMo has dated, turn-attributed event history. These are promising
sources for a carefully curated evaluation, subject to chronology,
source mapping, release overlap and separate grading of old-state and
current-state questions. The metadata review does not establish replay
performance on those collections.

## Preparing an LLM-triggered retrieval test

The current `LMStudio.complete` sends an already assembled payload.
Its `Completion` records text, finish reason, usage and timings.
It recognizes a tool-call finish but does not expose structured
arguments. The turn lifecycle holds a persisted guard during answering
inference. That guard remains important across a requester stage and an
answer stage.

In a subsequent authorized offline experiment, have the existing
answering model choose `none` or `retrieve` in a small validated
schema. A retrieve request can include a focused search phrase. It
cannot modify policies, expose labels, or write memory. The existing
retrieval path runs only after the requester call has finished, and
the answer call receives chronological original turns. Keep ambiguous
options and their dependencies. Detect invalid calls separately from
valid decisions to skip. If simulating a fallback to automatic
retrieval, report both the original failure and any recovery. Prior
format failures in Iteration 29 make that accounting especially
important.

Use the same histories, real questions, answering model, generation
settings and evidence rubric for automatic Compression, triggered
retrieval with the original user text, and triggered retrieval with the
model's generated search text. Add a diagnostic oracle for the decision
to retrieve. This distinguishes missed requests from weak query
reformulation, discovery, packing and answer-use failures. Measure
missed necessary requests, unnecessary requests, invalid requests,
query-induced gains and losses, unrestricted and delivered evidence,
dependencies, factual answers, stale answers, abstention, input tokens
and requester/retrieval/answer latency separately. Stratify by update
type, question time reference, history sizes and dataset. The full
curated downloaded-data evaluation comes before everyday testing.
This iteration implements no requester or tool calls.

## Artifacts and checks

Run from the workspace using the pinned existing Set A files. Each
stage refuses to overwrite an existing receipt.

```powershell
& .\.venv\Scripts\python.exe -sB scripts/iteration30.py convomem
& .\.venv\Scripts\python.exe -sB scripts/iteration30.py conversational
& .\.venv\Scripts\python.exe -sB scripts/iteration30.py synthetic
& .\.venv\Scripts\python.exe -sB scripts/iteration30.py summary
```

Per-case receipts, update traces, and both summaries are under
`outputs/iteration30/`. The test suite passed 149 tests. Ruff lint
and formatting and the dependency check passed.
