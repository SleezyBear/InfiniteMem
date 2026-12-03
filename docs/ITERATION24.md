# Iteration 24 — Live assessment of directly competing memories

## Scope

This offline experiment uses the existing pinned CPU MiniLM embedder and
the pinned quantized MiniLM-L2 cross-encoder from
[Iteration 22](ITERATION22.md). For every request, the live discovery path
is compared with the archived Compression seed order and exact expanded
source IDs. The recorded Compression assembly metrics are checked as well.
Original conversation indexing is reconstructed at the registered
question-prefix boundaries, so the experiment retains the original
embedding batch boundaries. Timing starts after this indexing. The
original 6,000-character assembly condition and whole original messages
are used for every policy.

The three development pilot histories contain 15, 120 and 887 actual
candidates from 96, 191 and 998 historical messages, respectively. The
small pool is the smallest fresh natural development pool in the
available roster. The crowded case has an original packing omission.
The prior 887-candidate stress case is reused for performance only.
Its family and the other pilot families are excluded from relevance.

The relevance roster is frozen before any model result is read. It has
20 development and 20 internal-validation questions. It excludes **all**
families used in Iteration 22's relevance cohort, whose saved scores
supported Iteration 23. It includes strict no-memory, replies,
association, correction and capacity controls. No unused validation
RUMBA or LUFY families remained under this rule. The validation
natural cases are original ConvoMem questions. The development
natural cases cover all three original collections. Where necessary,
ConvoMem supplies additional unused natural families. This limits
the breadth of the fresh validation claims.

## Four conditions

| Policy | Candidate assessment and offline use |
| --- | --- |
| A | Unchanged Compression. |
| B | Score all original connected exchanges. On overflow, order the original fallback by those scores. |
| C | Reproduce the Iteration 23 same-fused-band selection and local slot ordering. Score the actual subset with fresh logits. |
| D | Score only original connected exchanges that touch a direct replacement pair. Preserve the rest of the original pack. |

For D, identify rejected components that could fit, and admitted
components from the same fused-score band and fallback phase. A pair
qualifies when both share a query term and removing the incumbent
allows the challenger to fit alongside the rest of the original pack.
Of the incumbents that qualify, use those with the smallest whole
message cost sufficient to make the exchange feasible, including ties.
Where both have original lexical or semantic scores, at least one
comparable channel must favor the challenger and no comparable channel
may favor the incumbent. This requires actual positive corroboration.
The model has to prefer the challenger strictly before a swap is
performed. Ties and conflicting signals leave the incumbent in place.

No candidate count is imposed. The one-component replacement is a
definition of direct capacity competition. It deliberately excludes
attempts requiring multiple incumbents to be removed together.
Explicit reply components remain atomic, all nonparticipating original
memories stay in the output, and resulting context may leave slack
unused. Labels are used after selection for the paired comparison.
Retaining other sources does not prove the displaced component was
unnecessary. Its possible evidence and dependency loss is measured.

## Performance method

Run each policy in a separate fresh process, sequentially, with the
original embedder present. Use the existing CPU provider and two-thread
configuration. All cross-encoder passes use one pair at a time, including
the full-pool comparison. Iteration 22 found this faster on the dense
case, and it also avoids conflating a change in pair membership with
a change in padding neighbors. No saved cross-encoder logits are used.
No conversational model is run by the experiment.

Each pilot case supplies a first indexed request and three subsequent
requests. The larger cohort, when eligible, supplies one indexed request
per policy per question. Models are loaded separately from request timing.
Peak request working set is sampled every 5 ms; process high-water marks
cover indexing, model load and inference and enforce the 500 MB ceiling.
The warm path includes actual query encoding, retrieval, packing and
model assessment when called. Decision time is recorded after the
ordinary fallback trace, and complete paired request deltas also reflect
collecting that trace. A direct sum of decision, scoring and post-score
time excludes that shared baseline path.

The declared pilot stop rule is a 500 MB process ceiling for any policy
or a median additional D cost above 1,000 ms on the dense case. That
one-second study screen reflects the known multi-second cost already
rejected for interactive use. The 250 MB preferred target is recorded
separately. The larger replay is gated on the pilot receipt. On-demand
comparison adds the separately measured load time to qualifying requests
and leaves skipped requests unloaded in that counterfactual. It does
not assume that unloading releases memory immediately or that the
first actual score incurs no initialization cost.

## Pilot results

The original three cases did not trigger D. To measure a real D call
before the larger experiment, a label-free scout reconstructed the
frozen decision rule on the first 24 unused development cases ordered
by archived pool size. It selected the case with the largest qualifying
D exchange set in that pass. The extra case has 232 candidates and
four eligible replacement pairs. It is excluded from the relevance
cohort. No gate, raw-channel rule or latency threshold changed. The
same pilot latency screen was applied to that real call as to the
dense skip path.

Each cell below reports the number of exchanges assessed and the
median additional time. The unrounded median, P95, maximum, first
request and sampled working-set distributions are in the summary.

| Pilot pool | A warm complete retrieval, median | B full exchanges / added time | C band exchanges / added time | D direct exchanges / added time |
| --- | ---: | ---: | ---: | ---: |
| Small, 15 | 2.1 ms | 7 / 90.7 ms | 0 / <0.01 ms | 0 / <0.01 ms |
| Crowded, 120 | 12.3 ms | 61 / 613 ms | 49 / 473 ms | 0 / 1.02 ms |
| Dense, 887 | 111 ms | 656 / 13.91 s | 83 / 1.67 s | 0 / 5.54 ms |
| Direct rule active, 232 | 38.1 ms | 167 / 1.65 s | 82 / 773 ms | 16 / 192 ms |

On the 232-candidate case, D's model stage was **188.6 ms median** and
total indexed retrieval was **223.4 ms median**. Complete B and C
medians for that case were **1.678 seconds** and **804.7 ms**.
There were three measured warm repetitions per policy, so the
nearest-rank P95 is the maximum. D's worst additional time on that
case was **196.7 ms**. D enacted three replacements and changed no
registered group on that case. B recovered one group on the crowded
120-candidate pilot question. Neither C nor D recovered it. On the
dense question D's low cost was the cost of deciding to skip.
C did less real inference there and cut added time by approximately
88%, while still taking 1.67 seconds.

Dense per-request sampled maxima were **140.9 / 195.0 / 190.6 /
163.6 MB** for A/B/C/D. The corresponding process high-water marks,
including loading and indexing across the three cases, were
**199.6 / 223.6 / 222.3 / 221.9 MB**. The activated D case peaked at
**152.1 MB** in its measured warm request window, and **181.2 MB**
for the entire process. Full assessment of the same case peaked at
**154.4 MB** in the warm request window and also **181.2 MB** for
the process. Inference work fell much more than peak RAM.
The pilot passed both the explicit feasibility screen and the
250 MB target.

## Reproduction

The frozen model cache and prior Set A archive are required. Run the
three-case pilot and the qualifying-case scout before the relevance
folds. The runner refuses the larger experiment unless the pilot
assessment records a pass.

```powershell
& .\.venv\Scripts\python.exe -sB scripts/iteration24_cohort.py
foreach ($policy in @('A','B','C','D')) {
  & .\.venv\Scripts\python.exe -sB scripts/iteration24.py pilot $policy
}
& .\.venv\Scripts\python.exe -sB scripts/iteration24_activation.py scout
foreach ($policy in @('A','B','C','D')) {
  & .\.venv\Scripts\python.exe -sB scripts/iteration24_activation.py $policy
}
& .\.venv\Scripts\python.exe -sB scripts/iteration24_report.py pilot
foreach ($stage in @('dev','validation')) {
  foreach ($policy in @('A','B','C','D')) {
    & .\.venv\Scripts\python.exe -sB scripts/iteration24.py $stage $policy
  }
}
& .\.venv\Scripts\python.exe -sB scripts/iteration24_report.py all
```

`outputs/iteration24/` contains the frozen roster and protocol,
pilot guard, individual policy receipts for each fold, and
`summary.json`. The timing summaries distinguish scored questions
from the distribution across all questions, including skips.

## Fresh relevance results

| Approach | Development calls / exchanges | Development groups gained / lost | Validation calls / exchanges | Validation groups gained / lost |
| --- | ---: | ---: | ---: | ---: |
| A — Compression | 0/20 / 0 | 0 / 0 | 0/20 / 0 | 0 / 0 |
| B — Full pool | 20/20 / 1,110 | 3 / 3 | 20/20 / 880 | 2 / 1 |
| C — Same score band | 12/20 / 409 | 1 / 1 | 12/20 / 505 | 2 / 1 |
| D — Direct competition | 6/20 / 59 | 0 / 0 | 3/20 / 42 | 1 / 0 |

In validation, B and C recovered the same two groups and lost the same
previously delivered group. D recovered one of those two and kept
all groups delivered by A. D's recovery was a directly labelled
original turn. The corresponding question asked who was responsible
for the Allied Innovations training. D scored 24 exchanges, compared
with all 126 exchanges under B and 37 under C. Across the combined
folds D gained one group and lost none, with **nine consultations
and ten replacements**. C matched B only in validation. It missed two
of B's development gains after calling the model. B gained five groups
and lost four across the fresh folds.

D skipped four of the ten fresh questions on which Compression omitted
available evidence. For the five groups actually recovered by B, D
skipped two, consulted on other exchanges and missed two, and recovered
one. Eight of D's nine calls yielded no measured gain in required
evidence or supporting messages, and no reduction of explicitly
irrelevant context. In validation D scored 5, 13 and 24 exchanges on
the three calls. This is substantially less work than B, and the
trigger was too narrow to retain most of B's recoveries.

An evaluator-only postmortem found a feasible one-component swap for
**all five** of B's recoveries. Three had a physically feasible swap
inside the original score band and fallback phase. Only one had a
challenger that passed D's complete eligibility rule. For example,
the recovered potluck dish could fit via a same-band swap, but D
qualified no exchange and skipped the request. On the question about
a grandmother's animals, D scored 11 exchanges, none of which contained
a witness for the newly recovered group. This distinguishes failure to
find the right competition from failure to score a selected alternative.
The audit uses original labels after the experiment and provides no
operational selection rule. See `outputs/iteration24/recovery-audit.json`.

There were zero newly broken annotated dependencies and no changes
in annotated supporting parent coverage. The measured explicitly
irrelevant context was unchanged. Development included 13 labelled
irrelevant source occurrences, with 1,710 characters, and validation
included 12, with 1,975 characters, in each mode. Most natural turns
lack exhaustive negative labels. Each policy still delivered memory
on all eight strict no-memory controls. B scored all eight. C and D
skipped the model on all eight.

## Actual indexed request costs

The table shows **median / P95 / maximum** across the 20 requests in
each validation policy. The model time includes tokenization and
the CPU model call. Zero time includes the requests that skipped it.

| Policy | Gate, ms | Model assessment, ms | Additional stages, ms | Complete indexed request, ms | Sampled request peak, MB |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 0.001 / 0.002 / 0.004 | 0 / 0 / 0 | <0.01 / <0.01 / <0.01 | 20.3 / 28.8 / 29.7 | 131.5 / 134.0 / 134.4 |
| B | 0.087 / 0.301 / 0.324 | 219.5 / 1,228.0 / 1,335.2 | 220.2 / 1,229.8 / 1,337.0 | 231.7 / 1,255.9 / 1,365.1 | 157.6 / 160.2 / 162.3 |
| C | 0.213 / 0.913 / 1.066 | 164.4 / 630.5 / 1,135.9 | 165.0 / 632.0 / 1,138.3 | 175.3 / 654.8 / 1,167.7 | 156.5 / 159.7 / 160.5 |
| D | 0.606 / 1.254 / 1.909 | 0 / 95.2 / 190.3 | 0.606 / 97.0 / 192.1 | 21.4 / 122.2 / 215.9 | 155.4 / 158.1 / 158.1 |

On the three validation calls that used D, measured median added
time was **97.0 ms**, the slowest added time was **192.1 ms**, and
complete request time was **122.2 ms median / 215.9 ms maximum**.
In development D had **87.9 ms median** added time when it called
the model and **359.4 ms maximum**. Development D's complete
request distribution across all cases was **24.1 / 339.3 / 419.6 ms**.
The comparable development extra-time P95s for B and C were
**5.83 s** and **1.35 s**. The full development distributions,
separate first pilot requests, and per-policy wall time components
are preserved in the aggregate and case receipts.

Highest development process working sets for A/B/C/D were
**207.6 / 231.9 / 231.4 / 231.6 MB**. Validation peaks were
**181.6 / 182.1 / 182.1 / 181.8 MB**. Every measured process stayed
under 250 MB, including the 887-candidate pilot, and therefore also
under 500 MB. Reducing work did not reliably reduce process
high-water marks. Model residency, index preparation and single-pair
activation sizes still matter.

The cross-encoder took **133–166 ms** in the ordinary observed load
runs and **920 ms** in the coldest observed pilot load. Immediately
after loading it used approximately **22–23 MB** additional resident
RAM with the embedder already present. For validation D, a scenario
that loads the model afresh only on its three calls would add the
measured **136 ms** load to each. On consulted questions this gives
a modeled **233 ms median** and **328 ms maximum** extra, before any
additional first-inference effect. Keeping it loaded is the faster
choice at the point of a call. Deferring the first load avoids
resident overhead until the first use. Repeated unloading and its
memory effects were outside the experiment.

## Assessment

Direct assessment made inference much cheaper when it was invoked,
and kept all existing registered evidence on this panel. The detector
was too restrictive to identify useful competitions reliably. Narrow
assessment gained one group across 40 fresh questions and missed four
of the five recovered by the full-pool experiment. The broader
same-band route preserved validation gains at lower cost than full
assessment, but also preserved its loss.

The next test is a **capacity-based shortlist audit before another
inference run**. On a fresh paired panel, measure which feasible
replacement pairs the exact-band and lexical/semantic eligibility
tests discard. Compare shortlist size against the known recovery
opportunities. This targets the measured failure in selecting what
to assess, and would establish whether further model calls are
justified. The current results support continuing with Compression.

## Verification

All **149 tests** passed. Ruff lint, formatting, and dependency
checks passed. The final receipt audit verified all pilot results,
160 relevance policy-case receipts, family exclusions, the paired
recovery analysis, and the observed RAM peaks. The changes and
results are confined to the offline Set A experiment.
