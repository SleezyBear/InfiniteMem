# Iteration 21 — Ranking the starting memory

## Design

[Iteration 20](ITERATION20.md) isolated the starting-memory problem with
authored questions. This iteration uses the original natural questions
and does not run a packer. Normal Compression discovery, admission,
original source identities and expansion are the reference. The runner
replays saved unmodified score channels to reconstruct seed order and checks
seed counts, expanded counts and original evidence coverage against the
archived Compression receipts. Each ranking receives exactly the same
direct seeds. For the separate reachability analysis, it can see only
the original expansion recorded by replaying those seeds through the
unchanged relationships. No model encoding was repeated.

The main cohort is all 1,391 eligible external Set A RUMBA, LUFY and ConvoMem
cases in the existing grouped protocol. It includes 1,040 development and
351 internal-validation questions. A separate cohort contains all
333 existing strict no-memory controls. These controls are the registered
synthetic Set A population. The natural registry requires historical
evidence, so its eligible roster does not supply a comparable strict
no-memory sample.

The source-reviewed panel comprises four distinct families per corpus
and fold. Cases are selected by the lowest
`SHA256("iteration21-start/<family>/<variant>")` across the full eligible
natural scope. The reviewer read the original query, registered evidence
turns or sessions, and nearby original turns, ahead of inspecting score
channels or ranking output. The reviewed slices are frozen and source IDs
are checked by replay. Labels distinguish plausible starting turns,
turns already containing the answer, other known irrelevant turns,
and wrong experiences. More than one turn may be useful. Some wording
was ambiguous and one broad advice question could be answered without
memory, with history offering personalization. Sources outside the
reviewed judgments remain unjudged. Review of source slices by one
reviewer limits what can be inferred about all relevant starts.

### Ranking conditions

| Condition | Ranking rule |
| --- | --- |
| Fused | Keep the entire highest fused tier, including score ties. |
| Fused then raw cosine | Keep the highest original semantic cosine within that exact highest fused tier. |
| Fused then raw BM25 | Keep the best original lexical order within that exact highest fused tier. Within-query division by the best BM25 value preserves the raw order. |
| Raw cosine | Measure the highest original cosine across the existing seeds, regardless of fused tier. |
| Fixed links | Within the highest fused tier, use the strongest raw cosine of a turn in the seed's frozen expansion. |

Exact ties retain all tied turns. A refinement with no measured value
keeps the prior tier. A missing channel does not supply an invented
raw score. No arbitrary top-k or acceptance threshold was added. This
does not make a release decision. The rankers return candidates for
measurement only. An ambiguous reference remains unresolved in the
annotations even when a score happens to single out a turn.

[Iteration 14](ITERATION14.md) used raw cosine to order already admitted
sources and lost packed evidence. This comparison isolates whether the
raw score itself adds useful discrimination before delivery. It also
checks a separate raw lexical signal and a fixed-neighborhood signal
without retesting admission cutoffs or learned fusion weights.
[Iteration 13](ITERATION13.md), [Iteration 17](ITERATION17.md) and
[Iteration 18](ITERATION18.md) document earlier weaknesses of topical
scores, request type and subject matching.

The natural registry uses evidence turns for LUFY and ConvoMem, and
evidence sessions for RUMBA. A RUMBA session hit can be a wholly different
turn in the right session. Registry hits are therefore coverage measures.
Direct answers and independently judged starts are measured only in the
source-reviewed panel. The relationship measure takes the union of the
ranked roots and their original one-step expansion, before packing.
Paired gains and losses count group changes versus the fused tier for
the same query. No actual delivery, budget or support dependency was
changed.

## Reproduce

```powershell
& .\.venv\Scripts\python.exe -sB scripts/iteration21.py dev
& .\.venv\Scripts\python.exe -sB scripts/iteration21.py validation
& .\.venv\Scripts\python.exe -sB scripts/iteration21_report.py
```

Run from the repository root with the locally pinned Set A sources.
`outputs/iteration21/` contains the source-review excerpts, full roster,
frozen protocol, per-case fold receipts and summary. The runner verifies
`tests/fixtures/iteration21_annotations.json` against the original turn
identities. The result files retain the complete measured candidate tiers,
paired group changes, latencies and memory samples.

## What makes the scores tie

The highest fused score tied on **938/1,391** natural questions (67.4%).
Development had **719/1,040** top ties and internal validation had
**219/351**. The median tied tier had three starts, P95 had 19 and the
largest had 137. Almost every natural question had a tie somewhere
among the admitted seeds (1,390/1,391).

The frozen scorer buckets the original channel values, looks up a
calibrated value for each bucket and averages the available channel
votes with frozen weights. Calibration maps adjacent buckets to the
same vote in places. All **6,547,697** pairs of equally scored seeds had
the same vector of calibrated channel values and missing channels.
The raw cosine differed somewhere in **all 938** tied top tiers, and
raw BM25 differed in **934**. The median span between the lowest and
highest original cosine in a tied tier was **0.141**. Only two of the
938 tied top tiers were entirely semantic-only. The compression of
differences affects ordinary multi-signal natural queries as well as
the semantic-only plateaus identified in earlier iterations.

Score resolution and evidence discrimination are separate. For the
wedding dress question, the green-dress recommendation and earlier
discussion had the same fused score, about 0.6355. Raw cosine ranked
the general advice before the final recommendation (0.729 vs 0.685).
The same tier also included an otherwise unjudged turn asking about color. For
the banquet question, the correction from three to five had no BM25
vote and scored 0.5107. The earlier topical responses with both votes
scored 0.6355. A broad RUMBA session metric gives credit to turns from
that session even when the turn with the correction ranks lower.

Among the reviewed cases with both an admitted useful turn and an
admitted judged distractor, fused and raw cosine each put the useful
turn strictly ahead on **10/11** and behind on one. BM25 agreed with
the useful side in **7/7** comparable cases. It had no comparable
measurement on the other 17. The small pair panel gives limited
evidence for replacing the fused order. In the sake case, the Nagano
preference had a slightly stronger raw lexical match than the
neighboring Dassai price, while raw cosine preferred the Dassai turn.
Both collapsed to the same fused score below the highest tier. A
top-tier lexical tie-break could never reach either one.

## Evidence reach, before delivery

The full fixed expansion contained **1,843/1,848** registered groups.
The following figures count groups covered by the highest ranked
turns and by those turns' unchanged one-step links. RUMBA session
coverage and exact-answer measures appear separately in the receipts.

| Ranking | Ranked roots | Groups in top tier | Groups with fixed links | Prior reachable groups gained / lost |
| --- | ---: | ---: | ---: | ---: |
| Fused, all top ties | 5,971 | 1,125 | 1,317 | — |
| Fused, raw cosine within top tier | 1,392 | 718 | 926 | 0 / 391 |
| Fused, raw BM25 within top tier | 1,541 | 693 | 876 | 0 / 441 |
| Raw cosine across all admitted seeds | 1,391 | 664 | 883 | 54 / 488 |
| Fused, strongest fixed neighbor | 1,460 | 702 | 913 | 0 / 404 |

The three within-tier refinements choose subsets of the reference tier.
With the same links their measured gains must be zero. Their practical
promise would be to leave the right roots in a much smaller shortlist.
They did narrow the shortlist but dropped substantial evidence. Raw
cosine alone could add a candidate from another band. On the **453**
questions where fused already had a unique winner, raw cosine gained
**15** reachable groups and lost **49**. This comparison largely controls
for shortlist size and still shows an unfavorable tradeoff.

Keeping the existing links recovered **192** groups beyond the fused
roots alone. Using the strongest neighbor as a tie-break lost **311**
reachable groups in development and **93** in validation. The fixed
links can help reach evidence. This experiment gives weaker support
for using their topical scores to decide which episode should be the
starting point.

All five rankers returned a nonempty tier for **333/333** strict
no-memory controls, even when only one turn ranked highest. The
source-reviewed general sales advice question likewise ranked at
least one memory under every method, although it could be answered
generally. Rank quality cannot substitute for an independent judgment
that a question needs history.

## Runtime

The brief, in-memory ranking pass had a pooled median of **0.0246 ms**
for fused, **0.0202 ms** for fused plus cosine, **0.0184 ms** for fused
plus BM25, **0.0356 ms** for raw cosine and **0.0288 ms** for the
fixed-neighbor condition. P95 was at most **0.122 ms**. The median
paired added pass time was **0.0101 ms** for raw cosine and **0.0024 ms**
for fixed neighbors, with lower measured times for the two within-tier
raw passes. Timing reflects these implementations and local execution;
it does not establish a production speedup. Peak traced temporary
Python allocation for any rank-only pass was **2,872 bytes** across
24 profiled cases. Archived channels, frozen expansions, native SQLite
memory and application delivery are outside that incremental figure.

## Which turns were useful?

The original score-blind review identified at least one admissible useful
turn on all 24 queries and an admissible starting turn on 22. On 22
queries there was more than one admissible useful turn. The first pass
was intentionally limited to evidence excerpts and nearby turns. It
left 22 distinct selected turns unjudged across the five methods.

A supplemental pass classified the union of those 22 turns using a
view with scores and method names omitted. This is a post-run coverage
audit by the same reviewer. A few examples were already visible during
case debugging. It keeps the original judgments separate and never
changes the ranking. The additional judgments are in
`tests/fixtures/iteration21_pooled_judgments.json`, with source IDs
verified against the preserved union review. This audit credited a
third turn containing the correct invoice number, which both raw
refinements ranked first. The registered turn-level metric did not
credit that alternative. Three turns remain genuinely unjudged in the
union and are never treated as irrelevant.

| Ranking | Queries with a valid start | Queries with a direct answer | Queries with either | Queries with multiple useful turns | Incorrect turn occurrences, of which separate | Unjudged occurrences |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Fused | 12 | 15 | 20 | 11 | 14, including 10 | 2 |
| Fused, raw cosine within top tier | 7 | 12 | 19 | 0 | 5, including 3 | 0 |
| Fused, raw BM25 within top tier | 7 | 11 | 18 | 0 | 5, including 3 | 1 |
| Raw cosine | 7 | 12 | 19 | 0 | 4, including 2 | 1 |
| Fused, strongest fixed neighbor | 9 | 12 | 20 | 1 | 4, including 2 | 0 |

These columns overlap. The 24-query denominator includes both
reference ambiguities and the optional-memory query. With all ties
retained, nine questions had multiple useful top turns and every
top turn had been judged useful. Four had multiple valid starting
turns, independently of direct answers. Narrowing the tier suppressed
some wrong episode matches, but also suppressed useful alternatives.
The fixed-neighbor method ranked a direct answer on five development and seven internal-validation queries. The full fused tier did so on seven and eight, respectively.

The scheduling and cancellation records received the same fused score
in the dentist example. Raw BM25 preferred the scheduling record; raw
cosine preferred the cancellation. A missing absolute time for “this
week” is a separate issue. The original fused method singled out one
of the two reviewed ambiguous cases. Every refinement singled out
both. This is a measure of overcommitment risk, since none of the
rankers resolves the intended reference. In the drinks question,
matching the word “drinks” brought up work on a café menu while the
user's own preferences appeared in matcha and coffee conversations.
That difference is about whose preference is being expressed.

End-to-end offline replay took **330.69 s** in development and
**54.43 s** in internal validation. Peak process working set was
**153.1 MB** including the historical replay and outputs. Development
overlapped the test suite. The incremental ranking numbers above are
the relevant runtimes for comparing signals, since shared candidate
preparation was outside the timer.

## Decision

The original scores are informative enough to distinguish most exact
ties numerically. They do not reliably indicate which tied turn
contains the requested fact, concerns the correct event, or reflects
the latest state. Raw signals sometimes find better evidence and help
explain failures. Their measured losses give no reason to invest in
another general weighting or tie-break change. Existing neighborhoods
are useful for finding evidence once a plausible start survives. A
neighbor's score is insufficient to establish relevance by itself.
Broad Compression remains the appropriate reference.

The next step is one offline test of a **query–evidence verifier** on the
same fixed candidates. Ask whether an original turn or connected
exchange supplies the requested fact about the identified event. Include
matched wrong-event and superseded-state alternatives, credit direct
answers and multiple valid starts, and allow an insufficient-evidence
result. This tests a different signal from similarity and can establish
whether direct evidence alignment is worth investing in without altering
retrieval or delivery.

All **144 tests** passed. Ruff lint and formatting checks passed, as did
the dependency check. The implementation and results are confined to
the offline Set A experiment.
