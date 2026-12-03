# Iteration 28 — Candidate contribution

**Decision.** Retire marginal contribution inferred from the current MiniLM
passage scorer. The failure was judgment quality. CPU and RAM passed the
frozen gates for this small workload.

## Frozen design

The panel contained 38 questions, with 19 per fold. Each fold had eight
original ConvoMem Set A questions from families absent from the Iteration
22, 24 and 27 rosters and eleven authored conversation controls. The
pre-inference review cross-checked natural candidate identities against
registered positive labels and read the complete selected source turns to
verify the background and distractor roles. Controlled cases were checked
against explicit facts and written reasons. No second human review was
available. Each fold includes two checked history-independent questions.
Development had ten matched necessary-versus-distractor pairs and
validation had eleven, including four supporting candidates. Ambiguous
candidate labels are reported separately from definite classification.

MiniLM scored both candidates alone, the shared background alone, each
candidate combined with the same background, and each candidate's
connected exchange. Natural exchanges contain same-conversation adjacent
turns and explicit replies where present. Controlled exchanges use their
authored local links. Whole original turns are presented in original
chronological order. This is an exchange baseline for the matched panel.
There is no retrieval pass, no full-pool reranking, and no packing replay.

The contribution rule subtracts the background score from each combination
score. For each method a single threshold was selected on development by
balanced accuracy, with sensitivity and then the lower threshold as
tie-breakers. Raw positive delta is also reported. With a fixed background,
subtracting its score leaves the relative order between the two candidates
unchanged. The subtraction can only change absolute acceptance decisions.

The frozen gates required at least 90% validation sensitivity, at most 10%
false positives, a ten-point advantage over the stronger simpler method in
both matched accuracy and balanced accuracy, zero rejected support and
zero positive decisions on the strict no-memory controls. The time and
RAM gates were 1 s P95 on the complete diagnostic question and 500 MB
process peak, with 250 MB as the preferred RAM target.

## Results

| Method | Correct matched pairs on dev | Correct matched pairs on validation | Necessary accepted | Unnecessary accepted | Validation balanced accuracy |
| --- | ---: | ---: | ---: | ---: | ---: |
| Individual | 6/10 | 7/11 | 10/11 | 12/26 | 72.4% |
| Connected exchange | 8/10 | 8/11 | 4/11 | 4/26 | 60.5% |
| Contribution delta, calibrated | 7/10 | 9/11 | 8/11 | 7/26 | 72.9% |
| Positive delta alone | 7/10 | 9/11 | 10/11 | 13/26 | 70.5% |

Compared with the exchange baseline, contribution corrected one matched
ordering and reversed no correct ones. Relative to individual scoring it
corrected two matched orders, yet its calibrated decision also rejected
two necessary candidates that individual scoring accepted. Calibrated
contribution preferred supporting information to the distractor in three
of four validation pairs and rejected one supporting candidate. It
accepted both redundant candidates, the same-person wrong-event candidate,
and both history-independent candidates. The ambiguous conference hotel
also crossed the contribution cutoff. The uncertainty result is diagnostic
and excluded from definite errors.

The cancelled Monday Python class illustrates the problem. Adding the
message about the self-paced replacement reduced the score by 2.29 logits.
For the book club, the background already says contemporary fiction.
Repeating the genre raised the score by 15.37, and adding an irrelevant
Meetup suggestion still raised it by 11.88. On the bike-pump question,
where the background supplies the location, both irrelevant additions
were correctly rejected. Extra context sometimes improved ranking and
also let surface plausibility outweigh contribution.

There were 222 serial model calls, with five or seven calls per question
after exact prompt deduplication. Inference median/P95/max was
3.10/11.18/17.07 ms and total assessment was 3.24/11.59/17.83 ms.
Validation question time was 14.19/66.42/66.42 ms. Model load took 139 ms
and peak process RAM was 132.6 MB with the existing embedding session
resident. Passage lengths were 29/127/223 tokens median/P95/max before
question and separators. No source was clipped. These are measurements of
the small fixed-input test.

## Implications for Iterations 15–28

- Iterations 15–16 separated evidence availability from delivery. Budget
  competition and irrelevant context were different symptoms. Treating
  physically feasible replacement as evidence of usefulness was unsafe.
- Iterations 17–18 showed the limits of surface rules for requested facts,
  referents and event identity. Iterations 19–21 found that reliable links
  are useful when a suitable starting turn is supplied, while the existing
  scores struggled to choose that starting turn. Finding the right event
  and following an established dependency remain distinct problems.
- Iterations 22–26 found a ranking benefit from some connected exchanges.
  Full-pool runs were expensive, selective runs missed recoveries, and high
  scores did not make destructive filtering safe. Iterations 27–28 showed
  that adding context and subtracting its score still leaves redundancy,
  evidence attribution and current-versus-obsolete state unresolved.

If more research is authorized, investigate a verifier of explicitly
identified evidence sets. It would predict whether a set supports a
requested fact or leaves it unresolved, and identify the supporting turns
and dependencies. Start with an oracle that supplies reviewed candidate
sets and test whether the verifier handles removal of a required link,
alternative valid support sets, and state updates. Published complementary
evidence identification models set sufficiency and diversity, and FEVER
distinguishes support, refutation and insufficient evidence. Neither
establishes success on personal conversations or our hardware.

- [Complementary Evidence Identification](https://aclanthology.org/2021.eacl-main.234/)
- [FEVER](https://aclanthology.org/N18-1074/)

## Reproduction

The frozen cases, labels, original turns and digests are saved in
`outputs/iteration28/protocol.json`. Scores and resource receipts are in
`outputs/iteration28/results.json`. The runner refuses to overwrite them.
The existing suite passed 149 tests. Ruff lint, formatting of the
experiment files and pip dependency checks passed.

```powershell
& .\.venv\Scripts\python.exe -sB scripts/iteration28.py prepare
& .\.venv\Scripts\python.exe -sB scripts/iteration28.py run
```
