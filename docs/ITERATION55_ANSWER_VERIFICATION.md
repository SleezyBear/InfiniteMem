# Iteration 55 — Formatting answer verification

All **12 approved requests** completed using the same frozen Qwen3.5-4B Q4_K_M instance and settings as Iteration 54. The panel re-used **24 verified responses** as controls and kept the original text, order, timestamps and relationships fixed. Each new answer was graded with condition names hidden before comparison with the existing controls. The seven attribution probes were selected to include five known failures and two prior successes. The five field-label probes were chosen for earlier regressions. The results describe those targeted samples.

| Comparison | Cases | Complete answers, control → probe | Grounded complete, control → probe | Median Qwen input tokens, control → probe |
| --- | ---: | ---: | ---: | ---: |
| Name lookup table → verified name beside the speaker role | 7 | 2 → 7 | 2 → 7 | 175 → 167 |
| Positional compact rows → explicit field labels | 5 | 3 → 3 | 0 → 2 | 834 → 1,020 |

**Inline attribution recovered all five earlier misses and preserved both positive controls.** It correctly linked Mia to Ron, Koki to Kevin De Bruyne, Keiko to her stated hobbies and Thailand trip, and Watanabe to Jiro ramen. The stock short-reference median was 225 tokens. Inline attribution used 167, and also used eight fewer tokens at the median than the separate name table.

**Explicit field labels improved grounding in two answers.** Ethan's answer kept Swain and omitted the unsupported statement that Ethan no longer played. Keiko's occupation answer gave her student status and supported interests, replacing an answer with a weak claim about climbing as a general preference. Two earlier completeness failures persisted. The model still substituted Ankimo for Jiro and climbing for hanging out with friends. The Thailand answer correctly named the destination but attached tiger viewing to the first day without support. Stock with those same full originals delivered five grounded complete answers out of five. Explicit fields retained a substantial token saving compared with stock, with 1,020 versus 2,726 median input tokens, while falling short of stock answer quality.

The new API calls took **23.6 seconds median**, **43.1 seconds P95 and maximum**, and **4 minutes 48 seconds** in summed response time. Median observed latency was 12.4 seconds for inline names versus 13.1 for its archived control, and 34.8 seconds for labeled fields versus 33.1 for its archived control. These are service response times from separate runs, with no controlled speed comparison.

Inline names address the observed lost-link problem on this panel. Explicit fields alone did not fix the remaining full-context errors. The result gives no new evidence about retrieval changes or performance on a broader population.

[Per-case answers, grades and token measurements](../outputs/iteration55/formatting-answer-results.json) · [Verified response inventory](../outputs/iteration55/formatting-answers/complete.json)
