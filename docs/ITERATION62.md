# Iteration 62 — Tentative corrections and confirmed context interference

**Kyoto is confirmed.** Unchanged Compression answered, “You are planning to visit both Tokyo and Kyoto.” The verified-reservation request answered, “You are planning to visit Kyoto instead of Tokyo.” The later original explicitly replaces the Tokyo itinerary with Kyoto, and the new answer preserves that distinction. This was the only new Qwen call. It used 2,279 input tokens, 11 output tokens and 75.29 seconds of recorded API time. The archived stock answer used 2,393, 11 and 72.78 seconds.

[Verified Kyoto receipt and stock comparison](../outputs/iteration62/kyoto-verification.json)

## Tentative automatic candidates

The experiment reused the six archived Iteration 61 narrow-cue proposals. No new relationship was generated or stored. A candidate received one optional packing offer after its earlier original was actually selected in the replay of stock accepted offers. The candidate, its existing reply component and any archived carrier had to be in the discovered pool and fit the remaining allowance. The packer reoffered subsequent stock units in their usual order. It delivered original messages in chronological order without adding a relationship claim to the prompt.

| Existing 104-case panel | Both exact reviewed states delivered | Demonstrated answer effect |
| --- | ---: | --- |
| Unchanged Compression | 78/104 | Reference |
| Verified reservation, reused | 97/104 | Yoga, Element Financial and Kyoto recovered through exact answer comparisons. W90210 stayed correct. |
| Tentative automatic offers | 79/104 | Yoga recovered through the exact Iteration 38 receipt. OneDrive remains answer-unverified. |

Five questions on the panel had an archived automatic candidate. Two already contained both originals, one did not select the proposed earlier state, and two changed context.

- **Yoga:** The tentative offer restored the 6 PM update and preserved the 7 AM original. It displaced a remark about how the early class and instructor felt. That remark could be useful to a different question. The actual answer request was identical to the verified reservation and the archived answer correctly gave 6 PM.
- **Shared drive:** The tentative offer kept the original Google Drive playbook location and supplied the user’s shorter “we’ve moved from Google Drive to Microsoft OneDrive” statement. It displaced a separate webinar invitation and preserved the playbook’s folder reference. This is sufficient to identify the current host, even though the answer has not been observed. Verified reservation supplied the distinct, fuller IT migration announcement, which is why the tentative variant did not receive a second exact-state benchmark gain. The automatic changes added or removed no registered evidence group and lost no reviewed essential support.

The known false sociology match was outside the 104 change questions. Its original archived hair question did not deliver the earlier sociology assignment, so the false edge never activated. The two document turns are 22,820 and 14,666 characters respectively. Either alone exceeds the unchanged 6,000-character allowance. The false association caused no context change under these gates. This specific result does not establish safety for short, topically similar false matches. Neither changed automatic context showed a demonstrated answer regression. Only one had an exact answer receipt.

[104-case comparison, original deltas and negative control](../outputs/iteration62/tentative-replay.json)

## Exact interference findings

| Case | What the controlled answer comparison established | Why the turn could be selected |
| --- | --- | --- |
| Ethiopian Yirgacheffe beans | Adding the user's business order-tracking comment containing “Where's my order?” caused a denial that coffee purchase information was present, even though the exact firsthand purchase remained. This was a separate business situation from buying coffee. | The historical context delivered both originals. The separate turn shares the literal query term “order,” while the firsthand purchase matches “coffee” and “beans.” The full archived offer trace is unavailable, so the exact selection route cannot be assigned to lexical scoring or expansion. |
| Hollywood Bowl | Adding Dave's Boston venue comment made Qwen abandon the qualified inference that Calvin would enjoy performing at the Hollywood Bowl. Calvin's direct enjoyment of connecting with crowds remained. The Boston comment is genuine encouragement about a different venue from a different speaker. | Both turns contain “performing” and are from the same source session, five turns apart. Stock delivered both. The exact score and offer trace was not retained, so direct matching versus expansion is unresolved. |
| Element Financial | Removing the two explicit 8.0 statements together corrected the answer to 9.0 using assistant corroboration already present. Adding the firsthand 9.0 confirmation to that reduced context preserved the correct answer. The old account readout and upgrade plan reflected an earlier valid state. The tests do not isolate either old statement individually. | The archived direct-seed ranks were **1** and **5** for the old statements versus **68** for the firsthand confirmation. Their fused scores were **0.636**, **0.628** and **0.440**. Strong lexical and semantic agreement with the company and version question favored the old states. The firsthand turn was discovered and later rejected by packing. |

These comparisons show why a general filter is unsupported. The successful coffee prompt keeps an intact purchase turn that itself opens with customer-health work. A work-topic filter could drop the evidence along with the interference. The successful Hollywood Bowl prompt relies on a venue-agnostic preference. Requiring the requested venue name in the original would discard that useful information. The archived Capitol Hill answer correctly recovers an earlier residence while keeping the Ballard update. Treating old values as intrinsically undesirable would damage that historical question. For Element Financial, the reliable signal is the source text establishing the same account's explicit version change, with attention to whether the question asks for the current state. Fused score and raw recency cannot establish that relationship on their own.

[Exact interference originals, receipts and available scores](../outputs/iteration62/interference-audit.json)

## Cost and remaining verification

Incremental tentative packing was **0.0023 ms median**, **0.0033 ms P95**, and about **0.08 ms** on each of the two active cases. The offline replay peaked at **242.9 MB**, including the loaded archives. This measures the optional offer over stored candidates, not online candidate generation or full retrieval latency. Three focused tests, Ruff and the dependency check passed.

The minimum next answer comparison is **two OneDrive requests**, because neither the exact stock nor the tentative context has an archived answer. Two other proposals each remove the single confirmed disruptor from its full stock prompt, to test whether the smaller-context interference result yields a practical repair in the original context. No further Element Financial inference is needed to establish the two-turn effect already measured. All four proposals remain unexecuted. No filtering rule, production change or permanent relationship mechanism was adopted.

[Four proposed requests](../outputs/iteration62/proposed-answer-panel.json)
