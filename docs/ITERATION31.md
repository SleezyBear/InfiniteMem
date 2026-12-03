# Iteration 31 — Cross-conversation relationships and memory requests

## Part A — Relationship experiment

The previous relation experiments established that identifying the right
starting event is a distinct problem from following a correct link.
Iteration 20 recovered 57 of 58 groups when manually supplied with
starting turns and verified links. Iteration 30 found both state turns
in all 111 registered ConvoMem change cases, but delivered both in only
79. The current association index proposes continuation links within a
conversation. This experiment tested links across conversations without
changing that index.

The panel contains all 111 ConvoMem change cases and 46 broader Set A
questions. Eighteen across the two cohorts come from existing relationship
review files, including 15 in the broader cohort.
The original family-level split yields 117 development and 40 internal
validation questions. The change stratum itself is imbalanced, with
95 development and 16 validation questions. A first offline attempt
failed coverage verification because six already reviewed ConvoMem
questions were assigned the conversational adapter. The corrected
protocol routes every reviewed question through its registered source
adapter. The rejected protocol is preserved. No experimental scores
from that failed attempt were accepted.

The link builder takes a prefix of original messages only. It uses
text cues for updates, reasons, consequences, clarifications and
background, then looks for distinctive word overlap in earlier
same-role messages from a different conversation. A stricter variant
also requires a shared adjacent term pair and a clear lead over the
next candidate. The builder never sees questions or labels, and it
does not update earlier decisions using future turns. The experiment
attaches reachable, provisional links to archival Compression bundles
and puts their partners immediately after the owner in fallback
priority. Both variants use the same 6,000-character allowance and
preserve original messages and serialized chronology. These links are
not claims that the newer message supersedes the older one.

| Result | Word overlap | Overlap with phrase and margin guards |
| --- | ---: | ---: |
| Registered change pairs linked, of 111 | 26 | 9 |
| Both state turns delivered, baseline 79/111 | 92/111 | 79/111 |
| Development evidence gains / losses | 12 / 0 | 1 / 0 |
| Validation evidence gains / losses | 4 / 1 | 0 / 1 |
| Gains from evidence outside the original pool | 0 | 0 |
| Reviewed support gains / losses | 0 / 2 | 0 / 0 |
| New annotated broken dependencies | 0 | 0 |
| Explicitly irrelevant messages added | 0 | 0 |
| Unjudged messages added in turn-labelled contexts | 144 | 24 |
| Applied validation links audited, useful / incorrect / uncertain | 2 / 10 / 3 | 2 / 3 / 1 |

The gains all came from delivering evidence Compression already found.
Some resulted from changes in what fit when the assembler visited
earlier bundles. On three of the four gains in validation the rule did
not create the annotated update link. Neither variant gained a group
on the broader panel. Some support disappeared even where the group
metric did not change.

The word-overlap rule linked the original yoga class to the 6 PM
reschedule and recovered the update. The guarded rule correctly linked
the LA Fitness cancellation to older frustration with that gym, which
was confirmed by the surrounding original turns. The same guard also
linked a handout request for the API Integration course to a separate
Lead-versus-Contact job aid. Both described a one-page deliverable.
Both variants lost a previously delivered personal-laptop update in a
different question. Shared words helped locate candidates and could
not establish which episode they concerned.

Known-negative counts reflect the released or previously reviewed
labels. They do not imply that the new unjudged content was helpful or
harmless. The applied-link sample used a deterministic hash order, with a
single retrospective review. Four of the checked uncertain or useful
pairs were checked against adjacent original turns. The baseline and
experimental pool, raw-edge, and gain/loss receipts are preserved under
`outputs/iteration31/`.

Median/P95 link construction was 10.22/27.08 ms. Added per-question
work in this offline replay, including packing and scoring the replay
outputs, was 2.75/4.28 ms for word overlap and 0.42/3.61 ms for the
guarded variant. Peak process working set was 183.9 MB, including
temporary stores and the evaluation harness. Incremental production
RAM was not isolated.

## Part B — Completed requester feasibility pilot

This is a separate 12-question pilot with unchanged Compression and the
exact previous Qwen3.5-4B Q4_K_M answer settings. The roster includes
explicit and indirect memory cues, a distributed answer, changing
information, three advice questions with helpful personal background,
two genuinely self-contained questions and two questions for which
memory is needed to check the case but remains insufficient. The
archived current context contains the current question alone across all
conditions. This limitation prevents claims about rich current threads.

The requester receives no retrieved history. It may return a small
JSON recall request with a search phrase, or indicate that no recall is
needed. The JSON decision is shared between the two triggered arms.
One uses the original question. The other searches the generated phrase
through the existing CPU embedder and Compression, then packs against
the original question. Identical answer prompts reuse the earlier
stateless answer receipts when available. Invalid output is recorded
separately and the triggered arms use the no-history answer. The
terminal process requires its existing `LM_API_TOKEN`. No token is
printed or written. Model identity and settings are verified before
requests. Each completed request is persisted for resume.

The frozen pilot requires zero missed necessary requests, zero invalid
outputs and zero evidence or answer regressions to qualify. Query
reformulation must produce at least one gain without losses to justify
further work. Requests for helpful background are tracked separately
from unnecessary requests. Report requester generation, local indexing
and searches, answer time, answer correctness, stale claims, unsupported
claims, delivered evidence and invalid output separately. The
relationship changes from Part A are absent from every requester arm.

### Receipt verification and request decisions

The completed run contains exactly 12 comparison receipts and 12
requester receipts, with no pending requests. Verification matched
the frozen panel and code hashes, the prior answer receipt hashes,
the request hashes, the empty requester history and the exact
directed delivery IDs. The same loaded Qwen instance returned every
new response and reported zero reasoning tokens. A completed receipt
can contain an invalid model response. Both generated searches have
saved local retrieval and new answer receipts.

| Frozen category | Questions | Valid recall | Valid skip | Invalid |
| --- | ---: | ---: | ---: | ---: |
| Necessary and answerable from history | 5 | 2 | 0 | 3 |
| Necessary to check, evidence insufficient | 2 | 0 | 0 | 2 |
| Helpful background | 3 | 0 | 0 | 3 |
| Self-contained | 2 | 0 | 0 | 2 |

Qwen made two of seven necessary requests and missed five. It made no
unnecessary requests on the two self-contained questions, but neither
produced a valid skip. All ten invalid responses said `"action":"none"`
with an extra `query` field, four null and six empty strings. The frozen
schema required the action alone, and the runner treated invalid decisions
as no retrieval. Interpreting those ten as skips after the fact removes
the format error while leaving all five missed necessary requests and
all three missed opportunities for helpful background.

### Delivered evidence and answer quality

Recall is measured against the frozen evaluator rubric. Equivalent
school-list witnesses count as one group. The two insufficient cases
have evidence that helps check the premise and no answer-bearing fact,
so they are reported separately.

| Measure | Automatic Compression | Triggered, original question | Directed, Qwen phrase |
| --- | ---: | ---: | ---: |
| Required groups on five answerable memory questions | 4/6 | 2/6 | 2/6 |
| Those questions with all required groups | 3/5 | 2/5 | 2/5 |
| Helpful supporting turns | 2/3 | 0/3 | 0/3 |
| Checkable evidence on insufficient cases | 2/2 | 0/2 | 0/2 |
| Correct answers under the frozen rubric | 9/12 | 6/12 | 6/12 |
| Incorrect reliance on outdated facts | 2 | 0 | 0 |

The generated airline and recruitment-trip phrases preserved the
same required groups and the same correct answers as searching the
original question. Neither phrase gained or lost a required group.
The airline result used 17 messages instead of 19 and the school
result stayed at 15. No generated query was produced for yoga, the
laptop update, or the van pickup. The pilot therefore cannot tell
whether a directed search would recover those cases if requested.

The triggered arms lost three previously correct answers, for the
van pickup, evening hobbies and virtual team-building. Both acknowledged
the two insufficient cases and answered the two self-contained cases
correctly. The laptop and yoga answers changed from stale assertions
to abstentions, and neither improved to a correct current-state answer.
There were no material unsupported claims under the earlier grading
rule, which records stale answers separately. Automatic and unchanged
answer prompts reuse verified Iteration 29 replies. The directed arm
contributed two new answers, manually spot-checked against the evidence.

Requester latency was 9.47 s median, 25.04 s P95 and 25.04 s maximum.
P95 uses nearest rank, which selects the maximum with 12 observations.
The two directed searches took 16.8 and 19.6 ms locally after separate
2.44 and 2.27 s setup. The two fresh directed answer calls took 82.42
and 73.66 s remotely. There is no fresh matched end-to-end timing for
all three arms because identical answer prompts reused prior replies.

**Decision.** Keep automatic Compression as the reference. This pilot
does not support giving the single initial request authority to skip
retrieval. The two query reformulations provide no demonstrated
recall benefit. An additional retrieval-related model call would
increase latency and was not tested or warranted here.

## Part C and recommendation

Part A did not pass the frozen gate. The word-overlap method fell short
of five validation gains, lost required evidence and support, and failed
the link audit. The stricter method gained no validation groups and also
lost one. The conditional Part C comparison therefore did not run.
Counts of genuinely capacity-limited cases after an improved link
method and answer gains from added background remain unmeasured.
Retain unchanged Compression and the reviewed relationship cases.
The results do not justify retaining either automatic relationship rule
or starting the comprehensive benchmark.

The complete existing test suite passed 149 tests. Ruff lint, formatting
for both experimental scripts, and the dependency check passed. The
requester mock verified schema validation, an empty history before the
decision, and the frozen non-thinking request settings. The live pilot
then ran from the authenticated user terminal. No extra requests were
made to score its receipts.
