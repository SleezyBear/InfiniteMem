# Iteration 27 — Answer scoring with retrieved context

This offline experiment compares the pinned MiniLM-L2 passage ranker with
the publisher's AVX2 QNLI DistilRoBERTa export. Each run loads one relevance
model. The existing embedding engine is resident for RAM accounting. The
experiment reconstructs Compression from its archived BM25, anchor and
semantic scores and original expansion, then verifies the archive's seed,
pool and delivery measurements. Context selection uses those existing search
results and graph edges. It cannot call either model or compute embeddings.

The panel has 20 development and 20 internal-validation questions, chosen
before either relevance model ran. It favors unused Set A families, uses
original chronological prefixes for the previous-question comparison, and
includes reply and correction controls. The roster intended to include
strict no-memory controls, but the four tagged rows failed the archived
strict flag check. They are excluded from any abstention conclusion.
The candidate pool is
complete on every selected case. The roster uses small and crowded strata
for the pilot. The two chronological families in each fold contribute an
early and a late question at distinct registered prefixes. Their complete
pools are used, including the larger validation pools. These are
case-selection strata for an offline measurement.

| Arm | What the scorer receives |
| --- | --- |
| A | Original candidate alone |
| B | Each original connected exchange, in original order |
| C | Candidate plus a distinct exchange located through the existing expansion links and archived search ranking |
| D-current | Candidate plus an exchange containing an earlier A score leader for this question |
| D-prior | Candidate plus an exchange containing a score leader recorded on a strictly earlier question from the same conversation family |
| E-current | Candidate, its connected exchange and D-current's background |
| E-prior | Candidate, its connected exchange and D-prior's background |

The promising list is determined by rank, without a learned threshold.
Its entries are leads to original message identities. A lead must be in the
current Compression pool. Original prefixes are checked by message identity.
The two current-question arms account for their first scoring pass. The
previous-question arms reuse the first pass of earlier questions. That pass
is reported separately as A and would add a cost if it had to be run solely
to supply the ledger. Score leaders can be wrong. The recorded ledger
preserves the original question, prior scope, source identities and scores;
its experimental file is separate from memory storage.

The candidate leads contextual inputs to preserve its text in the model's
512-token window, and every clipped source identity is recorded. B preserves
Iteration 22's original exchange order. A full original message is still
used for offline packing, with Compression's existing 6,000-character
experimental condition. An evaluator-only diagnostic adds background alone,
the candidate with that background, verified negative text nearest in
length and a separate experience where annotations permit. Those contrasts
have no effect on ranking or on the ledger.

## Frozen criteria

The two-case pilot per model checks compatibility, elapsed time and the
500 MB hard ceiling before scoring the panel. A pilot arm taking over
60 seconds on either question stops that model's panel. For another round
of investigation, an approach must improve question-weighted separation of
necessary turns from explicit negatives by at least five points in both
folds against the matching MiniLM condition for QNLI, or its own A for a
context arm. The comparison must have at least five validation questions
with both labels. It also requires no increase in registered or supporting
evidence losses or in misleading judgments due to answer-only background,
warm P95 added time at most one second, and peak RAM within the 500 MB
ceiling. The 250 MB target is reported independently. No expansion or
integration follows without approval.

## Execution decision

QNLI completed both pilot cases and four development cases. Every arm
exceeded one second on all four development cases. Under nearest-rank
P95, even finishing the other 36 questions under one second would leave
the full panel above that criterion. Across the four cases, each arm
lost one to three previously delivered groups, and none gained a group.
The process was stopped on cost, and the four checkpointed rows were
retained with `complete: false`. QNLI internal validation was skipped.
These four cases do not establish comparative ranking accuracy.

## MiniLM results

Both 20-question folds completed. Only three development questions and
two validation questions had both a necessary turn and an explicit
negative. The matching eligibility requirement was five validation
questions. The figures below are descriptive.

| Arm | Groups gained / lost, dev | Groups gained / lost, validation | Validation assessment per question, median / P95 / max |
| --- | ---: | ---: | ---: |
| A | 1 / 1 | 1 / 0 | 0.50 / 2.40 / 3.28 s |
| B | 0 / 2 | 1 / 0 | 0.60 / 2.89 / 3.46 s |
| C | 1 / 5 | 1 / 5 | 1.28 / 6.84 / 12.86 s |
| D-current | 0 / 3 | 1 / 3 | 1.64 / 10.45 / 11.81 s |
| D-prior | 1 / 1 | 1 / 0 | 0.47 / 2.83 / 12.92 s |
| E-current | 3 / 3 | 1 / 1 | 2.35 / 14.20 / 15.40 s |
| E-prior | 1 / 2 | 1 / 0 | 0.99 / 7.89 / 13.19 s |

All comparisons use unchanged Compression as the delivery baseline.
In the six controlled MiniLM comparisons that paired a verified negative
with a direct evidence turn, the negative candidate's passage score rose
in all six and matched or exceeded the best individual evidence score in
four. On the workout-routine question the negative scored −6.34 alone,
the original routine turn scored −0.23, and the combined input scored
−0.04. The score belongs to the input as a whole.

Only two of four later questions reused a prior lead in the current pool.
D-prior added no registered recovery beyond A on those later questions.
E-prior lost a group on one later development question that A kept.
None of the preceding questions had a leader labelled irrelevant there.
The experiment therefore leaves cross-question error propagation and
longer accumulation open. Reversing the same-question assessment order
changed 3,743 input selections. The two directions disagreed materially
on the small labelled development subset.

MiniLM peaked at 209.5 MB and QNLI at 254.2 MB with the embedder resident.
No labelled necessary or supporting turn was clipped in the completed
MiniLM folds, though longer model inputs were truncated. No arm met the
requirements for larger testing.

## Reproduction

From the project root, use the existing environment and the two verified
local model caches. Run these model processes sequentially.

```powershell
& .\.venv\Scripts\python.exe -sB scripts/iteration27.py prepare
& .\.venv\Scripts\python.exe -sB scripts/iteration27.py pilot --model minilm
& .\.venv\Scripts\python.exe -sB scripts/iteration27.py pilot --model qnli
& .\.venv\Scripts\python.exe -sB scripts/iteration27.py dev --model minilm
& .\.venv\Scripts\python.exe -sB scripts/iteration27.py dev --model qnli
& .\.venv\Scripts\python.exe -sB scripts/iteration27.py validation --model minilm
& .\.venv\Scripts\python.exe -sB scripts/iteration27.py validation --model qnli
& .\.venv\Scripts\python.exe -sB scripts/iteration27_report.py
```

The commands describe the comparison before applying the stop decision.
The protocol and per-model receipts are in `outputs/iteration27/`. The
publisher revision and SHA-256 hashes are in
[`scripts/iteration27_model.json`](../scripts/iteration27_model.json).
