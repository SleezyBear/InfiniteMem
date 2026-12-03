# Iteration 23 — Selective relevance assessment

## Scope and procedure

This diagnostic reuses the two 100-question Set A folds in
[Iteration 22](ITERATION22.md). It reconstructs unchanged Compression
pools from the original histories and archived raw retrieval channels.
For all 200 questions, it checks the source identities and reproduces the saved Compression and full-pool exchange assembly metrics. It uses saved logits
and never constructs or calls a model. Temporary indexing is graph and
lexical preparation only. The development and internal-validation
families remain separate. These questions were exposed in Iteration 22,
and the conclusions are retrospective even where the two folds agree.
No gate was trained on expected answers.

The diagnostics use the ordinary whole-bundle attempt and the existing
reply-aware fallback. A rejected component is feasible by itself if its
whole original messages fit inside the unchanged 6,000-character
condition. Candidates are never filtered or shortened.

| Replay | Question trigger and assessment scope |
| --- | --- |
| Compression | Use the original pack. |
| Full-pool exchange scoring | Reproduce Iteration 22, including calls on questions whose first pack fits. |
| Overflow only | Use the full exchange pass only when the original whole-bundle attempt omitted something. |
| Difficulty signals | Use the full exchange pass for feasible rejected components showing a score-band tie, split exchange, conflicting channel winners or a correction cue. |
| Same-band exchanges | Score original connected exchanges that touch accepted or rejected components in the same exact fused-score band and fallback phase. Reorder only the competing slots within each band. |
| Broader frontier exchanges | Use the union of contenders from the difficulty signals. Reorder only those occupied priority slots. |

A lexical-semantic disagreement means the highest original lexical
and semantic alternatives are disjoint and lie on opposite sides of
the packing boundary. The correction cue looks for ordinary update
phrases in a rejected turn that shares terms with the question and
belongs to an exchange crossing the boundary. These phrases do not
establish a contradiction. The original exchange is scored whole
apart from the pre-existing model input window. Model logits only
change order among selected slots in the local replays. The existing
packer keeps reply components together and emits original messages
in chronological order.

The primary simulations use fixed rules and no adjustable candidate
count. Single-signal full-pool projections and score gap summaries
were computed afterwards and are exploratory.

## Why the seven recoveries and two losses occurred

The seven validation evidence-group recoveries occurred across five
questions. Each group was already available to Compression. All seven
reappeared in Iteration 22's individual-message condition as well, so
connected scoring was not necessary for those group-level gains. On
RUMBA an evidence group is a session, and the individual and exchange
methods can deliver different messages within the same session.

| Validation question | Groups gained or lost | What the original packing trace shows |
| --- | --- | --- |
| Primary sales KPI | +1 | The turn naming the number of sales-qualified leads would have taken Compression to 6,289 characters. Exchange ordering tried it earlier and accepted it at 2,897. |
| Name of the dog's groomer | +1 | The booking turn naming The Zen Dog went from a rejected 6,142-character attempt to an accepted 5,985-character attempt. The individual scorer also recovered it, and did so earlier in the packing order. |
| Favorite vacation destination | +1 | The response identifying Italy missed by 91 characters. The exchange scorer moved the original turn from attempt 28 to attempt 3 and it fit. |
| Preferred gemstones | +3 | Compression filled the budget with earlier content, including a New Year poem. Exchange ordering delivered evidence from three gemstone sessions. Individual ordering also reached all three sessions but accepted different witnesses for two of them. |
| Preferred fruits | +1 | The banana session became reachable in both model conditions. Individual ordering displaced a previously delivered fruit group. Exchange ordering preserved it. |
| City for the September 3–5 trip | -1 | Compression accepted the turn naming Vologda on its second attempt, at 1,418 cumulative characters. Exchange ordering delayed it until the proposed pack was 6,148. The individual scorer kept this group. |
| Pets | -1 | Compression accepted the registered parrot-session witness first. The model promoted other pet-related material, including a separate dog experience, ahead of it. The parrot witness would have brought the exchange pack to 7,015 characters. Both model variants lost the group. |

These are ordering failures. All seven recovered groups have a witness
that fit as supplied. In both losses the missing witness had fit in the
original pack. The audit records the original attempt order, cumulative
character costs and early differences. Messages from other sessions are
not assumed to be irrelevant merely because the evaluator credited a
different session. The fruit case demonstrates a useful role for
connected scoring, and the Vologda case demonstrates the opposite risk.

## Which signs predicted difficulty?

Compression omitted some evidence that was available in the pool on
24 development and 11 validation queries. Full exchange scoring
recovered groups on 12 development and five validation queries.
Question counts differ from evidence-group counts.

| Observable sign | Development flagged / omitted-evidence questions caught | Validation flagged / omitted-evidence questions caught | Validation full-assessment gain questions caught |
| --- | ---: | ---: | ---: |
| Initial overflow | 60 / 24 | 58 / 11 | 5/5 |
| Fused tie across the packing boundary | 58 / 24 | 56 / 11 | 5/5 |
| Original connected exchange split across that boundary | 60 / 24 | 58 / 11 | 5/5 |
| Lexical and semantic winners on opposite sides | 9 / 5 | 8 / 3 | 1/5 |
| Connected correction cue | 10 / 6 | 9 / 0 | 0/5 |
| Exact tie at the top of the candidate rankings | 58 / 20 | 50 / 10 | 4/5 |

Overflow was a necessary condition for the Iteration 22 packing rule
to change delivery. It did not establish that a call was useful.
A packing-boundary tie was common even when all registered evidence
already fit. Split exchanges were equally broad. Channel disagreement
was more selective but missed eight of 11 validation omissions and
four of the seven recoverable groups. Correction cues did not transfer
from development. A top-score tie alone missed a recoverable validation
group. The combined difficulty trigger consulted on exactly the same
cases as overflow in this panel.

Model ranking confidence did not establish correctness. On each
fold, two evidence-bearing queries had a unique fused winner that
was explicitly irrelevant, despite the baseline packing all credited
groups. Across the two folds those wrong winners led by as much as
0.125 fused-score points. Among
validation omissions the median gap was zero. It was also zero when
all available evidence was delivered. A zero gap is too common to
act as a standalone trigger.

## Selective replay results

| Replay | Dev calls | Dev groups gained / lost | Validation calls | Validation exchanges / unique memories assessed | Validation groups gained / lost | Validation calls with no group gain |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Compression | 0 | 0 / 0 | 0 | 0 / 0 | 0 / 0 | 0 |
| Full pool | 100 | 12 / 6 | 100 | 6,066 / 9,910 | 7 / 2 | 95 |
| Overflow or difficulty gate, full pool | 60 | 12 / 6 | 58 | 5,918 / 9,708 | 7 / 2 | 53 |
| Same-band exchanges | 58 | 13 / 3 | 56 | 2,897 / 5,029 | 6 / 0 | 51 |
| Broader frontier exchanges | 60 | 12 / 5 | 58 | 3,488 / 5,752 | 5 / 0 | 54 |

The three main selective routes did not skip any validation question
with an available evidence omission. The two local routes nevertheless
each missed two of the full-pool recoveries **after** consultation.
Same-band scoring retained five full-pool gains, added one different
group, and avoided both validation losses. Its three development losses
mean the rule cannot be treated as a preservation guarantee. The broader
frontier also retained five of seven full-pool validation gains, with
zero additional groups. Its broader scope did not dominate exact bands.

In validation, same-band scoring assessed a median of 41 exchanges
covering 71 distinct original memories per consulted question. The
maximum was 278 exchanges and 498 memories. It gained five exact
necessary source occurrences and lost none, and gained six supporting
source occurrences with none lost. Full-pool scoring gained eight
exact necessary sources and 12 supporting sources, and lost neither
on that annotation set, despite losing two registered session groups.
No observed method created a new annotated dependency break.
Same-band scoring delivered slightly more known irrelevant text than
Compression in validation, 10,905 versus 10,693 characters. All
12 strict validation controls still activated memory even though
none needed the additional scorer under the selective routes.

Of the 56 same-band calls, 51 had no group gain and 46 had no tracked
benefit at all. The broader definition counts a necessary or supporting
source gain or less explicitly irrelevant text as benefit even on a
group-neutral call. This remains a partial measure because many external
sources have no explicit negative judgment.

## Estimated latency and RAM

Only full-pool latency is measured model time from Iteration 22. For
the local conditions each question is anchored to that question's
recorded time, then scaled by the retained exchanges in their saved
order using the approximate padded work of batches of eight. Linear
and quadratic token costs and a count-only proxy are retained in the
summary. The token estimate uses saved passage tokens and approximate
question length. The latency estimates exclude loading, feature
collection, additional pack work and live measurement jitter.

| Validation replay | Warm mean model time | Warm median / P95 / worst |
| --- | ---: | ---: |
| Full pool, measured | 2.255 s | 298 ms / 12.84 s / 17.51 s |
| Overflow or difficulty gate, saved timing replay | 2.241 s | 298 ms / 12.84 s / 17.51 s |
| Same-band, estimated | 1.031 s | 134 ms / 5.58 s / 14.35 s |
| Broader frontier, estimated | 1.169 s | 268 ms / 5.58 s / 15.47 s |

For same-band assessment the count and linear-padding estimates put
the mean between 1.03 and 1.04 seconds and the worst between 14.35
and 15.02 seconds across all three estimates. The estimated mean
saving was approximately **54%**, while full-pool overflow gating
saved **0.6%** measured scoring time despite skipping 42 questions.
Most skipped questions had inexpensive candidate sets. The original
saved full-pool times reach 17.51 seconds even among same-band calls,
so there is no proven latency bound from this replay. Actual diagnostic
feature computation from an existing pack trace was 0.63 ms median,
16.11 ms P95 and 35.11 ms maximum. That excludes producing the trace.

Measured Iteration 22 load times were **134–915 ms** and the first
observed scoring call was **112 ms**. Keeping the model resident
avoids those per-call load costs and retains approximately **22.8 MB**
extra resident RAM immediately after loading. An on-demand instance
could avoid that resident increment on skipped requests if the process
actually releases it. Per-request unload behavior was not measured.
For same-band assessment, adding only measured load time on consulted
queries changes estimated P95 from 5.58 seconds to **5.72–6.50 seconds**,
before possible first-call overhead. Loading once on the first demand
and retaining the instance only defers those costs until the first call.

The dense full-pool pilot peaked at **390.5 MB**, above the 250 MB
target and below the 500 MB ceiling. Only **14 of 56** same-band
validation calls had a smaller largest batch-shape proxy. Assessing
half as many total passages can leave an equally large batch at the
peak. No measured selective peak or reliable MB reduction follows
from this diagnostic. The earlier small-pool profile peaked at
**182.5 MB**, and it cannot establish the limit for dense pools.

Most importantly, these logits came from full-pool batch composition.
Iteration 22 observed a maximum quantization-dependent logit shift of
0.889 when changing batch layout. A real selective call may change
rankings, latency, and peaks. The “zero losses” validation replay is
a result under saved scores.

## Decision and reproduction

The simplest useful signal is that whole-message packing overflowed.
It identifies when a ranking change can matter and saves many calls,
but it is a poor way to find which questions will benefit. Local
same-band comparisons best balanced gain, loss and assessment load
in this replay. There is no case for using them in production from
these results.

The next test should be **live same-band exchange assessment in shadow
mode** on a fresh family-separated Set A panel, with approval for
inference. Score the actual requested subsets, measure cold and warm
latency and peak RAM, and compare paired evidence retention against
Compression. This tests the logit and resource assumptions behind the
simulation while keeping live memory delivery unchanged.

```powershell
& .\.venv\Scripts\python.exe -sB scripts/iteration23.py dev
& .\.venv\Scripts\python.exe -sB scripts/iteration23.py validation
& .\.venv\Scripts\python.exe -sB scripts/iteration23_report.py
```

`outputs/iteration23/` retains the frozen protocol, both fold receipts,
the full aggregate, and all nine paired validation change traces.
