# Evaluation-baseline audit

This audit corrects the stock-context methodology used in the late SEL5/SEL6 experiments.

## Invalid comparisons

The following results used artificially restricted stock contexts and are **not** valid
improvements over Compression:

- HaluMem strict independent **18/0** and alternative **29/1 characters / 29/0 tokens**:
  stock was the first 20 messages.
- HaluMem development **11/0** and **13/0**: first 20 messages.
- PersonaMem independent **5/0 characters / 74/0 tokens**: first 5 messages.
- PersonaMem development **6/0 characters / 46/0 tokens**: first 5 messages.
- Any statement that these results beat the production baseline.
- The isolated 25,000-message semantic-stage timings are not an end-to-end pipeline
  comparison.

These artifacts are retained; they are development evidence only, not acceptance.

## Genuine Compression comparisons

The archive, previous, fresh-omission, crowded, development and held-out synthetic
panels use the actual runtime/Compression stock. The LoCoMo development and exposed
seven use the actual runtime stock. Their existing results remain genuine, subject to
their exposure status.

## Actual Compression first-20 samples

| Population | Arm | Compression before | After | Gains | Losses |
| --- | --- | ---: | ---: | ---: | ---: |
| PersonaMem independent | characters | 10/20 | 10/20 | 0 | 0 |
| PersonaMem independent | matched tokens | 12/20 | 13/20 | 1 | 0 |
| HaluMem independent | characters | 10/20 | 11/20 | 1 | 0 |
| HaluMem independent | matched tokens | 13/20 | 14/20 | 1 | 0 |

The full 120-case PersonaMem Compression run is in progress; the full HaluMem
Compression run follows once the host memory returns below the single-evaluation
ceiling.

## PersonaMem character feasibility

For all 120 independent PersonaMem cases, the source-verified complete evidence group
fits within 6,000 characters: **120 feasible, 0 infeasible**. Of the 111 character-arm
incompletes under the first-five baseline, every one has a sufficient intact-original
combination that fits. The character failure is selection failure, not an unavoidable
capacity limit. No gate is waived.

## Training correction

All future training and development must use the actual Compression stock and the same
full candidate availability. The first-five/first-20 stock configurations may be kept
only as historical diagnostics. The next training set must be built from genuine
Compression failures: contexts where the necessary evidence is available, the capacity is
sufficient, and Compression's delivered stock still lacks a witness.

## Witness-semantics corrections (SEL6 continuation)

Two case-construction defects were found while rebuilding the genuine-Compression
training population. Historical numbers are preserved but are **not** valid acceptance
evidence.

### LoCoMo collective evidence

The LoCoMo builder intended every annotated evidence dialogue to be necessary. It stored
all evidence ids in one `groups` entry, and `witnesses()` treats each entry as an
alternative. Every prior LoCoMo evaluation therefore counted a context complete when
**any one** evidence message was present, not all of them. The builder now stores
`[[item] for item in evidence]`, so the product requires one item from each evidence
group. The 80 development cases retain the same ids and histories; the corrected board is
37/80 (characters) and 53/80 (matched tokens) at stock, with 28 and 12 feasible gains.
All earlier LoCoMo numbers, including the exposed seven and the SEL5 development
diagnostic, are marked invalid and cannot be compared to the corrected board.

### HaluMem duplicate case ids

HaluMem case ids used the first 24 characters of the question inside a session. Repeated
question prefixes produced duplicate ids: the independent 120-case file has only 114
unique ids, so six cases were counted twice in earlier totals. The builder now includes
the session index and question ordinal. The early development file was regenerated with
unique ids for the corrected training population; the exposed independent file was not
reused for acceptance.

### PersonaMem

PersonaMem stores the best one or two user turns as alternatives in one group, so the
any-of interpretation is intended and remains valid. The earlier PersonaMem acceptance
claim is still invalid for the separate reason that it used a first-five stock baseline.

## Thread-aware evidence semantics (SEL7 continuation)

A second semantic defect was found in the annotated evidence groups. Several cases list a
short question turn and its answer as separate required groups. Requiring both is not a
necessary-information test: the answer turn carries the information. `witnesses()` now
merges any two groups whose members are adjacent turns in the same conversation, have
opposite roles, and at least one is a question. All other groups remain required. The
merge is applied before the Cartesian product, so it also works for multi-facet cases.

This preserves PersonaMem (one alternative group per case) and leaves genuinely
collective multi-turn evidence required. It corrects archive and synthetic cases where a
question fragment was counted as separately necessary. Historical strict results remain
on disk; all current results use the merged semantics.

### LoCoMo evidence audit

Across the ten conversations there are 423 questions with more than one annotated
evidence turn. 177 have answer-token overlap in every turn; 246 contain at least one turn
with no answer-token overlap; 100 have no answer-token overlap at all (often reasoning or
boolean answers). The annotated list mixes answer-bearing turns, redundant alternatives
and conversational support. The strict all-of board is preserved, and an answer-grounded
facet board (`locomo-*-facets.json`) is retained as a diagnostic. The facet board assigns
each answer item to the evidence turn(s) that support it; turns supporting no answer item
are optional. It is not used to claim acceptance because 46/120 independent cases fall
back to an alternatives group when no item maps cleanly.

No dataset-specific routing was added to the deployed selector.
