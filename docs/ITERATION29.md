# Iteration 29 — Architecture and evidence understanding

## Decision

Keep Compression as the experimental reference. It is suitable for
practical answer testing. The independent retrieval evidence does not
justify production promotion or training a separate evidence model today.
The next decision depends on whether better evidence actually improves
answers from the existing conversational model.

LM Studio was unavailable on the configured loopback endpoint
`http://127.0.0.1:1234/v1`. The endpoint refused connections both inside
and outside the sandbox. No running LM Studio backend, listener, installed
launcher in the checked locations, or model cache at the expected path
was found. The local config has no explicit model ID. The README records
`google/gemma-4-e2b` as the initial model. The current loaded model,
runtime parameters and actual conversational model size could not
be verified. No installation, server setting, download, or alternative
backend was used. Zero verifier calls and zero answer calls ran.

## What is established

The original architecture preserves verbatim source messages with stable
IDs, speaker, chronology and provenance. SQLite retains original messages
while graph and search indexes can be rebuilt. The stateless answering
harness sends the supplied messages. The turn lifecycle guards against
overlapping model inference and indexing, including failures with
uncertain completion. Early BM25, graph and hybrid tests made recall,
reply dependencies, chronology and resource limits measurable. The
subsequent unified control and Compression work made evidence discovery
substantially stronger and reduced the unwieldy candidate volume at scale.
[Project constraints](PROJECT_CONSTRAINTS.md) · [Hybrid experiments](ITERATION6.md) ·
[Packing and dependencies](ITERATION7.md) · [Unified retrieval](ITERATION9.md)

Checkpoint 4 finished 6,457 cases, 5,406 batches, 25,828 policy outcomes
and 88 cold profiles. Only its existing aggregate was consulted.

| Existing held-out result | Production two-seed BM25 | Unified control | Compression | Corrected rescue with Tiered |
| --- | ---: | ---: | ---: | ---: |
| Available evidence groups / 21,560 | 14,350 | 21,540 | 21,540 | 21,549 |
| Delivered evidence groups / 21,560 | 14,314 | 20,955 | 20,990 | 20,990 |
| Complete questions / 6,457 | 3,206 | 5,292 | 5,327 | 5,327 |
| Recorded broken dependencies in packed context | 13 | 0 | 0 | 0 |
| Strict no-memory questions that got history / 326 | 326 | 326 | 326 | 326 |

The corrected candidate failed the frozen gain requirement because it
delivered zero additional groups over Compression. Its nine extra available
groups did not reach the final context. On the 51 registered histories
with 25,000 messages, Compression retained all 215 groups while reducing
direct sources from 387,661 to 217 and expanded sources from 815,696 to
236 versus unified control. The same run measured the maximum cold engine
working set at 172.6 MB and the panel peak at 229.6 MB. Cold Compression
profiles were 1.42 s median, 44.64 s P95 and 46.34 s maximum. Production
profiles were 53 ms median, 3.26 s P95 and 3.77 s maximum. These profile
times include the frozen preparation procedure and are not conversational
response latency. [Checkpoint 4 aggregate](../outputs/checkpoint4/independent/aggregate.json)

Compression left 570 groups out of its delivered context. Of these, 550
were present before packing, leaving 20 unavailable at discovery. The
largest measured deliverability gap is sharply concentrated on the
harder strata. NoLiMa went from 109/116 groups available to 25 delivered.
ConvoMem went from 673/674 to 538 delivered. RUMBA went from 1,402/1,409
to 1,142 delivered. The full aggregate contains thousands of synthetic
cases. It should not be extrapolated directly to day-to-day conversations.

## Architectural review

- Iterations 15–16 separated evidence available to the packer from the
  content it delivered. Space competition explained many omissions.
  Available space and physical interchangeability say little about need.
- Iterations 17–21 separated event identification from following links.
  Subject and information-type rules were weak on indirect references.
  With a known starting turn, manually verified links delivered 57/58
  evidence groups in Iteration 20. The automatic search found 55/56
  starting turns somewhere in the pool and ordering them was harder.
  Accurate relationship paths remain useful. Proximity, names and ties
  are weak substitutes for episode identity and grounded causal links.
  [Anchor and relationship results](ITERATION20.md) · [Ranking failures](ITERATION21.md)
- Iterations 22–26 showed that connected exchanges can improve passage
  ranking, while model confidence and consultation gates still missed
  recoveries or dropped useful evidence. Cheaper selective assessment
  cannot repair a wrong judgment. Iterations 27–28 found that a high score
  for joined text can reflect the background, repetition, or stale facts.
  Iteration 28's marginal rule rejected three necessary turns and accepted
  seven of 26 unnecessary additions after development calibration.
  [Selective assessment](ITERATION24.md) · [Candidate contribution](ITERATION28.md)

Finding a plausible passage, identifying what it establishes, and deciding
whether the answer still needs it are different operations. Exact necessity
also depends on the other evidence, the answering model and the scope of
the question. Two messages can each be enough, two individually incomplete
messages can jointly be enough, and an otherwise accurate message can be
obsolete. Multiple plausible interpretations may justify retaining
alternatives or asking for clarification. The feasible goal is a small
sufficient collection with conservative handling of uncertainty. A unique
minimal set for every question is an unsuitable correctness target.

## Prepared answer experiment

`scripts/iteration29_prepare.py` freezes 38 questions, split into 19
development and 19 internal-validation questions. It keeps reviewed
Iteration 28 examples and substitutes four new ConvoMem validation
families absent from the recent experiment rosters. A complete-text
review distinguishes registered evidence, checked distractors, obsolete
information, supporting context and unknowns. New adjudications had
one reviewer and the underlying Set A positives come from source
annotations. There is no second independent human adjudication.
Old validation items are exposed examples and must be reported
separately from the four fresh ones.

The frozen panel has 16 natural and 22 controlled questions. The rubric
marks 28 sufficient for the requested fact or tailored answer, four
insufficient, two ambiguous and four needing no history. Natural
Compression delivery matched the archived source count, serialized
character count and evidence-group IDs for all 16 original questions.
On those 16 cases, already-indexed retrieval measured
23.90 / 31.45 / 31.45 ms median / P95 / max for Compression and
1.35 / 2.30 / 2.30 ms for production. Initial indexing was separate
at 1.92 s median. This small run's process peak, including the
embedding model and preparation code, was 182.5 MB. Median original
history characters sent by the planned natural B, C, E and production
conditions were 2,717, 430, 216 and 703. These are text lengths and
contain neither the question nor request framing. Backend tokens and
response times are unavailable. The controlled fixtures have three
historical turns each and are reported separately.

For example, the API Integration course changed from Draft to Approved
for Delivery. The older message that names the module can still identify
the referent of the later update. The meal-planning case requires all
three categories. The two-conference hotel example can support a conditional
answer for April or a clarification without claiming that April was
intended. The arithmetic controls are answerable without any history.

The prepared package contains a separate evaluator rubric and original
messages for these conditions. The model must receive a single condition's
selected messages and question. Never send the whole case record, arm
map, ideal IDs, annotations, expected answers, or condition names.

| Condition | Input |
| --- | --- |
| A | Question and no history |
| B | Unchanged Compression delivery on the original prefix |
| C | Complete manually assembled experimental candidate set |
| D | A subset of C generated by the verifier |
| E | Reviewed sufficient evidence, retaining alternatives on ambiguous questions |
| Production | Unchanged two-seed BM25 delivery on the original prefix |

The verifier receives only C. Ask it to return source IDs for direct
evidence, necessary support, verified irrelevance and uncertain evidence,
links from newer to superseded messages, whether history is needed,
whether the collection is sufficient, and a short source-backed reason
for each decision. Allow multiple alternatives. D must retain uncertain
but potentially useful sources and use original order. Invalid IDs or
unparseable output count as verifier failures. Preserve C as the delivery
fallback in that case and report the fallback separately.

Start with three development questions covering a direct fact, a correction
and ambiguity. Confirm unequivocal termination, parseability, prompt-token
telemetry, request latency and ability to observe the backend working
set before the full panel. If the backend cannot report loaded model
details or token telemetry, record the missing fields. Use the same
loaded model, context setting, sampling and request output limits for
all answer conditions. Keep verifier and answer calls sequential and
record the actual runtime parameters. Run stateless requests and preserve
invalid or truncated outputs. The existing answers must never be fed
back into an answer or verdict.

Blind answer review to condition. Grade requested facts or applicable
constraints, obsolete claims, unsupported claims, and whether the
answer properly qualifies or abstains. Audit each verifier reason against
the cited original turns. Record lost required/support IDs and confirmed
irrelevant IDs separately from unjudged IDs. Compare B and E first to
estimate practical headroom, C and D to test the cost and benefit of a
selection pass, and C against B for the advantage of broader reviewed
context. E is a diagnostic reference and does not guarantee the best response.
Report paired gains and losses by fold and freshness. Measure model-reported
prompt tokens separately from serialized characters, and measure
retrieval, verifier, answer and total request latency and distinct
memory and backend working sets. A serial verifier's time belongs in D's
total. The conversational full model stays outside the CPU memory engine
budget. No existing acceptance criterion is changed.

## Investment decision

There is a measured ceiling on how much a selector can repair.
A verifier that sees only B cannot recover evidence already lost in
packing. A verifier given a broader candidate collection could address
some of the 550 available-but-undelivered groups, provided it protects
other evidence. No answer accuracy, token saving or end-to-end speedup
has been measured for that approach. Compacting the prompt may cut
answering time, but the additional serial verifier might cost more than
it saves. Easier source attribution, reusable semantic computations
and explicit dependency preservation have lower initial cost.

A small verifier could learn narrower judgments such as whether an
explicit update replaces a named previous value. Analogous results do
not establish reliable handling of ambiguous identity, cross-session
support, competing valid evidence sets or no-memory decisions. Training
would require conversational examples pairing original IDs and facts,
multi-message dependencies and alternatives, adjudicated true negatives,
stale versus current states, and separate labels for insufficient,
ambiguous and self-contained questions. Family-level splits, independent
adjudication and hard negatives are essential. Public benchmarks can
seed coverage for evidence, reasoning and updates. Source annotations
rarely cover all useful or interchangeable sets in genuine personal
conversations, so in-domain adjudication would still be needed. Data
volume, labeling effort and any training compute should only be sized
after a demonstrably useful teacher or oracle gap. Inference would
require separate CPU latency and peak-RAM testing. The 250 MB engine
target and 500 MB ceiling still apply. Earlier selective gates give no
reason to assume confident errors can be identified cheaply in advance.

To decide whether a separate model is worth building, first measure
whether the answering LLM improves with a verified sufficient set and
whether it can handle the complete candidate set at similar quality
with lower total latency. Keep Compression as the reference. If the
oracle advantage is small, prioritize practical use and retrieval
efficiency. If the oracle advantage is large, locate failures in
packing, event anchoring, dependency preservation or answer use before
choosing a new architecture.

## Research

- [Complementary Evidence Identification](https://aclanthology.org/2021.eacl-main.234/)
  models sufficiency and diversity of sets in addition to passage
  relevance and improves complementary evidence selection on open-domain QA.
  [FEVER](https://aclanthology.org/N18-1074/) separates support, refutation
  and insufficient evidence. Both are useful sources of evaluation
  structure. Neither establishes safe filtering of conversational turns.
- [MuSiQue](https://aclanthology.org/2022.tacl-1.31/) constructs connected
  questions whose reasoning steps depend on one another.
  [LongMemEval](https://arxiv.org/abs/2410.10813) measures multi-session
  reasoning, temporal retrieval, updates and abstention on 500 questions.
  Use their distinctions while keeping original dialogue intact.
- [TinyBERT](https://aclanthology.org/2020.findings-emnlp.372/) reported
  a four-layer student 7.5× smaller and 9.4× faster than its BERT-base
  teacher on its evaluation. It demonstrates that compression can work
  for an established supervised task. The figures do not predict
  feasibility for our labels, working set, runtime or CPU.
- [Lost in the Middle](https://aclanthology.org/2024.tacl-1.9/) observed
  reduced answer performance when evidence was buried in long context.
  A broad candidate arm should be measured. It is unsuitable as the
  automatic remedy for a weak verifier.

## Artifacts and checks

The original inputs, evaluator-only rubric and pinned manifest are in
`outputs/iteration29/`. The existing suite passed all 149 tests. Ruff
lint, formatting of the preparation script and the dependency check passed.
Only Set A retrieval references were freshly replayed.

## Pavilion execution

The offline runner uses the existing Pavilion LM Studio native REST
endpoint, `http://192.168.1.173:1234/api/v1`. It reads the bearer token
from the launching terminal's `LM_API_TOKEN`, keeps it in memory, and
never includes it in receipts. It requires one already-loaded
Qwen3.5-4B Q4_K_M instance that advertises reasoning off. The request
uses `reasoning: "off"`, temperature 0, `store: false`, and 128 output
tokens for all answer conditions. The verifier uses a separate prompt
and a 768-token output budget. Requests are sequential and no request
contains the answer key. The observed model configuration, timing,
token usage and stop conditions are recorded under `outputs/iteration29/qwen35/`.

The runner first records 12 fixed development answers. For two
self-contained questions it supplies no history. The insufficient and
wrong-event examples test acknowledgment of missing evidence. The
wrong-event case includes the tempting competing memory. All qualifying
requests are exact matches for full-panel answer requests and are reused.
The runner then waits for `qualification-review.json`. Independent review
must bind all 12 receipt hashes and record correctness, invented personal
facts and instruction following. Fewer than 11 correct, any invented
personal fact, any instruction-following failure, or a wrong response on
either insufficient case stops the comparison.

Completed response files are reused on restart. A leftover
`*.pending.json` with no corresponding final receipt means completion
is unknown. First confirm the Pavilion is idle and determine whether
the request actually completed. Preserve the pending marker for audit.
If a retry is justified because the request did not complete, move that
specific marker outside the active run directory before using the same
launch command. A response that is wrong, blank, or malformed is still
a completed experimental result. An invalid verifier result is recorded
and its complete candidate collection is used as the comparison fallback.

[LM Studio native chat API](https://lmstudio.ai/docs/developer/rest/chat) ·
[Loaded model metadata](https://lmstudio.ai/docs/developer/rest/list)

## Completed Pavilion results

Deployed model metadata identified Qwen3.5-4B Q4_K_M GGUF with an
8,192-token context. Qualification passed 12/12 with no invented personal
facts, both insufficient-evidence cases correct, and zero reasoning tokens.
Median API time was 12.92 s at a median 3.22 generated tokens per second.
The comparison finished 38 cases, 228 answer conditions and 38 verifier
calls. Twelve answers were reused from qualification. The first verifier
interruption has a retained marker. Recovery increased only the API read
timeout, preserved completed responses and kept generation settings fixed.
The sum of saved API request durations was 2 h 22 min, excluding downtime
and any server work from the interrupted request without a final receipt.

| Condition | Correct, dev / validation | Correct, total | Material unsupported claims | Stale reliance | Median / P95 API input tokens | Median / P95 observed path time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A — No history | 4 / 4 | 8/38 | 1 | 0 | 106 / 130 | 11.23 / 20.17 s |
| Production BM25 | 15 / 14 | 29/38 | 1 | 1 | 349 / 908 | 18.40 / 39.48 s |
| B — Compression | 18 / 17 | 35/38 | 0 | 2 | 348 / 2,491 | 14.20 / 83.99 s |
| C — Complete candidate collection | 18 / 16 | 34/38 | 0 | 0 | 349 / 547 | 11.16 / 24.39 s |
| D — Verifier-selected | 17 / 16 | 33/38 | 0 | 0 | 346 / 547 | 99.02 / 223.51 s |
| E — Reviewed sufficient context | 17 / 16 | 33/38 | 1 | 1 | 238 / 297 | 12.04 / 24.36 s |

The observed path adds the separately measured local retrieval duration
for production and Compression, and the extra remote verifier call for
D. It excludes manual candidate collection and manual evidence review
time. Tokens are the answering API's input counts, including framing and
the question. D also consumed 414 input and 235.5 output tokens per
verifier request at the median. Verifier latency was 90.44 / 202.16 /
254.50 s median / P95 / maximum. The execution did not measure Pavilion
working set. The earlier 182.5 MB peak was local panel preparation with
the embedding model resident. That number excludes Qwen.

All arms handled the four insufficient and four history-independent
questions. D retained history on all four history-independent questions.
On the 16 natural questions, production, Compression, C, D and E got
8, 13, 12, 11 and 11 correct. Their median observed times were 32.07,
77.13, 19.56, 171.32 and 17.62 s, respectively. On the four fresh
validation questions, production got one correct and each of the other
history arms got three. That subset is too small to establish a robust
difference among the experimental arms.

Compression improved seven answers and lost one versus production.
C improved two and lost three versus Compression. C supplied the newer
ThinkPad and 6 PM yoga decisions that Compression omitted. Compression
helped on three advice questions because its longer history included
previous suggestions that the short reviewed excerpts omitted. E
improved three and lost five versus Compression. Its evidence included
the newer API Integration approval, yet Qwen chose the older Draft
status. A strict grader counts generic hobby suggestions as incomplete
when they fail to show the requested low-cost alternative to the
shopping loop. Crediting the generic but potentially low-cost
alternatives would still leave D behind C.

### Verifier audit

The verifier produced nine valid verdicts. Twenty-nine triggered the
predeclared fallback to C. Twenty-six used a Boolean where the protocol
required a history-needed string. The remaining failures included
missing reasons, incomplete ID coverage, and a response that hit the
output cap. Malformed responses are implementation and instruction
following failures for this prompt. Several valid verdicts also made
substantive errors, independently of formatting.

The valid outputs changed seven candidate sets and removed nine
messages. Five were confirmed irrelevant, one was superseded, one was
unjudged, and two were needed under the rubric. The latter established
United MileagePlus and the user's protected 7–10 AM work block. The
verifier called both irrelevant. It also called a generic greeting
support for the whiteboard question after its own explanation said the
greeting added no specific information. Its Livestorm rationale correctly
identified the platform and reason but claimed it superseded unrelated
planning turns. The yoga verdict identified the genuine update and
also linked it to an unrelated turn. Four of nine structurally valid
verdicts matched the rubric's sufficiency condition. D gained zero
answers and lost one versus C.

### Final investment decision

Keep Compression as the experimental baseline and do not develop a
specialized verifier from these results. The measured verifier produced
one fewer correct answer than the same candidate sets without a verifier
and added about 90 s at the median. A more reliable and faster verifier
could help some decisions, but even the reviewed evidence arm had no
aggregate answer advantage over Compression here. That arm is a useful
reference for evidence sufficiency. It cannot bound the performance of
every possible context and it did not include all useful prior advice.

The best near-term use of effort is practical testing of Compression
against the existing fast production baseline, with explicit checks that
corrections and their referents survive delivery. This addresses a real
observed failure while avoiding a second generation call. The cost and
accuracy of any new filter or architectural change still require a
separate evaluation and explicit authorization.

The reproducible manual answer grades, receipt hashes, paired differences,
verification outcomes and latency distributions are saved in
`outputs/iteration29/qwen35/graded-results.json`. Only this prepared Set A
panel was sent to the Pavilion. The panel is small, includes 22 controlled
questions, and has four fresh natural questions. One evaluator graded
the answers with the frozen rubric, and the model, prompt and hardware
were fixed. These results are feasibility evidence for that setup.
