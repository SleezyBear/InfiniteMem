# Iteration 59 — Answer-driven diagnosis

**36 of 258 questions had a confirmed memory-context failure.** In each, an existing answer got the requested result from a source-checked alternative context. Of the 86 flagged Iteration 45 answers, 50 did not meet that standard. This analysis preserves the original answers, grades and benchmark metrics.

## Context adequacy across all 258 questions

| Compression context assessment | Questions |
| --- | ---: |
| Sufficient and appropriate for the answer, with archived support or exact-request follow-up evidence | 109 |
| Sufficient, with an answering-model failure and no demonstrated context defect | 11 |
| Sufficient for a qualified answer, but an alternative demonstrated that the context was less effective | 9 |
| Verified material missing and recovery demonstrated | 27 |
| Likely missing useful material, without a demonstrated recovery | 19 |
| Sufficiency undetermined | 78 |
| Registered target needed source correction or re-adjudication | 5 |

The **109/258** joint result is a conservative count under the available evidence, not a rate of ideal context. A correct answer can coexist with omitted useful background or an unnecessarily large prompt. The ledger records known support and background omissions separately and leaves ideal context unestablished. The 11 model-error contexts contained the required evidence; their wider quality was not independently established. Of the six evaluation defects in the failure audit, W90210 belongs in the 109 because the same answer is supported by an original in the delivered context.

Four questions were self-contained. On 25, history could change the personalization or recommended action, but generic advice was possible. The frozen targets for 208 needed history. On 16, the target called for an insufficiency-aware answer, sometimes with supporting partial history. Five other questions called for a qualified answer or clarification. Returning memories on a self-contained question was not counted as a failure on its own.

## The 86 flagged answers

| Diagnosis | Cases | Standard applied |
| --- | ---: | --- |
| Confirmed memory failure | 36 | Different archived context, source-checked grounded recovery |
| Possible memory failure | 19 | A relevant omission is apparent, with no verified recovered answer |
| Answering-model failure | 11 | Sufficient original evidence was supplied and no context correction was demonstrated |
| Evaluation defect | 6 | A source conflict or demonstrably wrong groundedness judgment explains the flag |
| Unresolved | 14 | The target, necessary evidence or causal comparison is ambiguous |

Confirmed cases span 16 ConvoMem, eight LoCoMo, six LongMemEval, four human–assistant LUFY and two RUMBA questions. Thirty-two recovery witnesses were originally delivered in the necessary-reference condition, two in BM25, one with no historical context and one in Iteration 54. The references were used only after checking the relevant turns. For example, the open-ended Koki interests and Keiko Thailand questions were kept unresolved because a rubric can prefer one particular fact even when the question allows another. A source session flag alone cannot turn a guess into a grounded recovery.

## Confirmed causes and priorities

| What the paired evidence shows | Cases | What the evidence supports pursuing |
| --- | ---: | --- |
| A found direct original was omitted | 18 | Inspect the documented omitted turns, with evidence delivery and actual answer recovery as the outcome. No safe general ordering correction is established. |
| A found subsequent update was omitted | 3 | Check targeted preservation of an exact correction alongside its earlier state. These three answers changed when the correction was supplied. |
| A found supporting original or user constraint was omitted | 3 | Check preserving specific source-linked support. The observed cases concern location, venue disambiguation and a dietary restriction. |
| Necessary information was omitted, exact discovery unknown | 3 | Recover existing exact candidate-membership evidence before choosing a discovery or assembly fix. No confirmed case establishes that the needed original never entered the candidate pool. |
| A smaller context with no added memories recovered the answer | 7 | Treat crowding as a targeted causal question. The removals were made as a set, and no individual original was proved harmful. |
| A firsthand update plus context changes improved an answer despite equivalent material already being supplied | 1 | Separate provenance and conflict handling from update discovery. |
| Several additions and removals changed the answer | 1 | Avoid assigning the recovery to a single mechanism without a matched comparison. |

The **24 cases with a verified found-but-omitted original** localize the issue to delivery after discovery. They do not estimate the success of a new packer. The archived compression path fuses lexical, anchor and semantic channels, admits a bounded seed prefix, expands adjacent and graph sources and passes those bundles to packing. The ledger links decisive originals to exact-source or group-level discovery where retained and names the scope of the paired change. With incomplete order-level traces, it does not infer which internal offer prevented inclusion. No genuine hard-capacity failure was established by these answer comparisons.

- **Yoga class:** Compression supplied the 7 AM registration. The later user original says the studio switched the registration to 6 PM. The trace records the update as found, and the answer using both originals correctly gave 6 PM. This supports preserving explicit updates, particularly when the old state is already selected.
- **Tim's study technique:** The omitted discovered turn says “25 minutes on, then 5 minutes off.” The archived answer over that turn correctly inferred Pomodoro. The original answer found no technique.
- **Dev's hairstyle:** Iteration 54 compact rendering of the identical Compression originals still failed. A compact extension added 37 originals, including Dev's firsthand perm and curly-hair statement, and recovered the answer. This is a delivery recovery with a decisive missing fact, not proof that only one added turn mattered.
- **Dwell subscription:** The explicit Dwell signup and Aperture expiration were already present. Keeping those same originals and removing other context produced the correct current subscription. This supports a context-level interference effect without identifying a specific distracting turn.
- **Element Financial:** The firsthand 9.0 confirmation was absent, but two delivered assistant turns reported 9.0. The cleaner reference added the firsthand update and removed other material, yielding 9.0. This case cannot be attributed to a lack of the version fact.
- **Tennis racket:** Purchase on March 10 and delivery on March 17 were both in the delivered originals. The response overlooked the delivery date. This is an answering-model failure.
- **W90210 and Evan:** Compression already contained the exact completion confirmation for W90210. The same answer was judged grounded in Iteration 38. Evan's dated original instead contradicts the registered year. These are evaluation issues, not retrieval failures.

Iterations 32 and 38 suggest exact, verified relationships can improve selected examples, but they do not establish a general connection fix for this cohort. The same evidence can also answer differently under a different format. Iteration 52 showed 15 unnecessary-reference attribution problems in otherwise correct Compression questions, and Iterations 54, 55 and 58 tested the format effects directly. Iteration 58's refined serializer lost answer quality on full histories, so a blanket switch is unsupported. Iterations 37, 39, 44, 47, 55, 57 and 58 supplied no recall-preserving generic selection correction that can be credited with addressing these cases. The next limited target is source-verified update/support preservation and the controlled attribution checks below. Treat the numbers above as diagnosed opportunities, not projected gains.

## Proposed controlled verification

**Four new calls** are prepared and none ran. All four reuse an existing exact request as the archived control and preserve the answering model, settings and original question.

| Question | Exact change relative to the archived control |
| --- | --- |
| Koki's M1 show | Keep the single original and add only its verified Koki speaker field. |
| Yusaku's outdoor activity | Keep the single skiing original and add only its verified Yusaku speaker field. A grounded “skiing” answer or a qualified preference should be distinguished from an unsupported exclusive ranking. |
| Nate's nickname for Joanna | Add his earlier “Hey Joanna!” original immediately before the existing “Hey Jo” original. This tests whether the name bridge resolves the previous contradiction. |
| What the solo and group trips reveal | Keep both firsthand accounts and add only their two existing assistant reflections, in the recorded order. This separates the effect of explanatory support from the other additions in the successful BM25 context. |

These probes can resolve four specific uncertainties, not the remaining failure count in aggregate. Another answer cannot by itself settle source defects such as Lake Tahoe’s state, the car-workshop duration or the proper name on a disputed check. Cases whose required context already failed need a demonstrably different evidence treatment before further requests would be informative.

The audit verified the 258-question roster, 1,290 answer slots and 1,017 distinct Iteration 45 receipts, including 82 reuses. Later receipts are joined by authorized question, exact request or unchanged originals as appropriate. No new answering or embedding inference was executed, and no algorithm was changed.

[All 258 question diagnoses and contexts](../outputs/iteration59/case-diagnostics.json) · [Individual confirmed cases](../outputs/iteration59/confirmed-cases.md) · [Proposed four-call panel](../outputs/iteration59/proposed-answer-panel.json)
