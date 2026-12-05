# Iteration 38 — Memory selection and answer quality

The frozen answering experiment is complete. All 57 unique answer
receipts passed schedule, configuration and hash verification. They
cover 72 condition results, with 48 new Qwen responses and nine exact
historical request matches. Answers were graded with condition names
masked before the grades were joined to the conditions.

## Answer quality

| Condition | Complete | Partial | Wrong | Abstained | Grounded and complete | Unsupported | Outdated |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Compression | 14/18 | 1 | 2 | 1 | 14 | 0 | 2 |
| Verified connections | 18/18 | 0 | 0 | 0 | 16 | 2 | 0 |
| Necessary | 15/18 | 1 | 0 | 2 | 15 | 0 | 0 |
| With background | 18/18 | 0 | 0 | 0 | 17 | 1 | 0 |

| Paired comparison | Complete gained / lost | Grounded and complete gained / lost |
| --- | ---: | ---: |
| Compression to verified connections | +4 / −0 | +3 / −1 |
| Compression to necessary | +4 / −3 | +4 / −3 |
| Compression to with background | +4 / −0 | +4 / −1 |
| Necessary to with background | +3 / −0 | +2 / −0 |

Verified connections and reviewed context with background each took
the reused diagnostics from 6/8 to 8/8 complete and the fresh questions
from 6/8 to 8/8. All arms answered both self-contained controls correctly.
Completeness grades the requested answer. Grounding also checks added
claims. The verified-connections answer gave the correct 6 PM yoga
time but said the original class was cancelled. The source confirms
the user's registration changed. The other overstatement was that
sketching needed no equipment.

| Condition | Input tokens median / P95 / max | Remote API seconds median / P95 / max |
| --- | ---: | ---: |
| Compression | 2,411 / 2,936 / 2,936 | 78.1 / 97.2 / 97.2 |
| Verified connections | 2,422.5 / 2,930 / 2,930 | 82.6 / 97.2 / 97.2 |
| Necessary | 351.5 / 665 / 665 | 12.8 / 19.7 / 19.7 |
| With background | 640.5 / 890 / 890 | 26.2 / 36.4 / 36.4 |

These are answer-request timings from receipts, including exact
historical matches. The nearest-rank P95 equals the maximum in each
18-item arm. The timings cover the remote API. The cost of automatically
producing reviewed contexts was outside this experiment.

## Why answers changed

- **Selection.** Compression omitted a reviewed sufficient set on
  five of 16 natural questions. All five had a sufficient set or verified
  substitute in the original candidate pool that fit with the reviewed
  background. Three of those five also produced incomplete or wrong
  answers. Verified links restored the full reviewed witness for the
  yoga time and Mia's A-level subjects. They also delivered SFMOMA-specific
  guidance that supported a complete answer, although the frozen
  sufficient-set check still marked that context incomplete. Compression
  answered the hobbies and LinkedIn questions correctly with incomplete
  reviewed sets.
- **Use of updates.** Compression supplied an original 8.0 reference
  and a later timeline note confirming Element Financial's 9.0 migration.
  Qwen answered 8.0. Verified connections and both reviewed arms answered
  9.0. The comparison leaves open whether direct wording, ordering or
  other changes to the surrounding context fixed it.
- **Background.** Across 12 genuinely different input pairs, adding
  reviewed background improved completeness on three reused diagnostics
  with zero losses. Two improvements were grounded: practical weeknight
  hobby ideas and asynchronous, low-bandwidth team activities. The third
  reached the expected work-order status but asserted that the user had
  updated the CRM, while the delivered message only requested the update.
  Background added useful explanation on four questions and
  personalization on two, with zero losses on either measure.
- **Capacity.** No hard-cap failure or discovery miss was confirmed
  among the incomplete Compression contexts. Every reviewed
  necessary-plus-background context fit as original messages. The review
  leaves potentially useful support beyond those curated sets unresolved.

The results support prioritizing delivery of already-found updates and
their essential supporting messages. Verified connections were supplied
manually, and three incomplete reviewed sets remained. The experiment
measures the value of accurate connections in this panel. Its small,
deliberately challenging sample and single condition-masked review
limit generalization.

The grading decisions and paired results are in
`outputs/iteration38/answers/human-grades.json` and
`outputs/iteration38/answers/graded-results.json`.

## Frozen comparison

The 18-question panel has eight reused ConvoMem diagnostics, eight
fresh natural questions and two reused self-contained controls.
The fresh questions use distinct registered source components from
the diagnostic questions and from one another. They comprise two
ConvoMem, three LUFY and three RUMBA cases. Fresh means new to this
answering comparison. The project has used their Set A releases for
retrieval evaluation before. The selection was fixed before reviewing
these answers. The natural questions deliberately include crowded
histories, so this panel cannot estimate an overall application error
rate.

Four conditions use the same 6,000-character assembly allowance and
the same qualified Qwen3.5-4B Q4_K_M model with an 8,192-token context
and a 128-token output limit. The runner uses the previous answering
prompt, temperature zero and reasoning off. It submits original turns
in chronological order, with their stored attribution. Compression
was matched against the archived retrieval receipts.

1. **Compression** uses the unchanged archived retrieval.
2. **Verified connections** uses the existing experimental packing
   mechanism with reviewed connections. Both endpoints must already
   be in the original pool. Inputs differ from Compression on nine questions.
3. **Necessary** uses reviewed original evidence and essential support.
4. **With background** adds reviewed original context that could help
   explain or tailor the answer. Twelve questions have an actual
   background contrast. The other six use identical inputs for these arms.

The test produces 72 condition results from 57 unique requests. Nine
historical receipts match the full request exactly and are eligible for
reuse if the live instance matches the saved configuration. Identical
condition inputs within this experiment also share one response.
No model call selects, links, stores or evaluates memories.

## Evidence and space before answering

| Condition | Registered evidence groups, of 25 | Median serialized characters | Maximum |
| --- | ---: | ---: | ---: |
| Compression | 18 | 5,931 | 6,000 |
| Verified connections | 23 | 5,922 | 5,998 |
| Necessary | 20 | 794 | 1,868 |
| With background | 25 | 1,520 | 2,213 |

On five of 16 natural questions, Compression omitted a reviewed
sufficient set or verified substitute even though at least one such
witness was already in the pool. Examples include the updated yoga
time, Mia's A-level subjects and the SFMOMA visit guidance. Verified
connections restored a reviewed sufficient witness on two questions,
leaving three of these five incomplete. The paired comparison gained
five registered groups and lost zero. These measurements describe what
was delivered before answering.

All 16 natural questions could fit their reviewed sufficient evidence
and selected useful background. The three RUMBA cases had entire
annotated-session unions exceeding 10,000 serialized characters.
Each had shorter original messages that delivered its reviewed facts
and background together. Session annotation size therefore does not
establish a hard-cap failure. The review did not establish an
exhaustive set of all potentially useful background for any case.
The modest panel has no verified instance where necessary evidence
and the reviewed useful support cannot fit. Broader capacity limits
remain unresolved.

The evaluation grades complete, partial, wrong and abstained answers
from condition-blinded cards first. A separate review checks each
claim against the supplied history for grounding, unsupported or
outdated claims, and useful explanations or personalization. The
review records which original sources support these improvements.
Actual input tokens come from the API receipt. The answer-grade
aggregate records paired gains and losses and separates the twelve
genuine background contrasts from identical-input controls.

The frozen protocol, prompt inputs, evaluation rubric and reviewed
source choices are under `outputs/iteration38/`. The answering runner
reads the existing terminal's `LM_API_TOKEN` without logging it. It
resumes from verified completed receipts. The grading utility can
prepare an arm-blinded grounding file from the completed receipts.

The 161 existing tests, Ruff lint and formatting, and dependency
checks passed. A disposable transport fixture verified request deduplication,
historical reuse, resume and grade aggregation without contacting LM
Studio.
