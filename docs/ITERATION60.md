# Iteration 60 — Target confirmed memory-system failures

The four approved Qwen calls completed. The new context produced a complete, grounded answer on **two of four** probes and a partial answer on the other two. The 36 confirmed Iteration 59 failures were audited separately. Exact stock packing could be replayed for **14 of 36** cases, including **10 of the 24** confirmed selection failures. No retrieval or selection policy was implemented.

## Four approved calls

The same Qwen3.5-4B Q4_K_M model, settings and question were used within each pair. New answers and archived controls were graded by opaque card ID. The changed sources and speaker fields can still reveal the nature of a probe. These four comparisons concern earlier uncertainties outside the existing 36 confirmed cases, so their outcomes do not retroactively change that roster.

| Question | Archived → new | What changed in the answer | New input/output tokens | New remote time |
| --- | --- | --- | ---: | ---: |
| Koki’s comedy show | Wrong → partial | Verified attribution let the model say Koki likes M1. It still declined to identify M1 as a comedy show, a category not stated in that single memory. | 207 / 27 | 18.10 s |
| Yusaku’s outdoor activity | Wrong → complete and grounded | The same original with its verified speaker yielded “Yusaku loves skiing.” | 208 / 12 | 10.80 s |
| Nate’s nickname for Joanna | Partial → partial | The full-name greeting helped distinguish the two forms, but the answer called both Joanna and Jo nicknames. | 269 / 15 | 12.19 s |
| Solo versus group travel | Partial → complete and grounded | Adding the two existing reflections helped the answer explain planning, autonomy and reduced social coordination. The effect of each reflection alone is unknown. | 722 / 49 | 36.56 s |

No response asserted an outdated fact. The nickname answer still contained an unsupported classification. The added travel support increased the measured prompt from 451 to 722 tokens and the recorded remote time from 13.99 to 36.56 seconds. The two speaker-field probes made the prompt slightly smaller in this wire format. Differences in output length and run timing matter for interpreting latency.

[Verified answer receipts](../outputs/iteration60/verification-answers/complete.json) · [Full answers, grades and token counts](../outputs/iteration60/verification-results.json)

## Selection failures

The 24 selection failures comprise 18 omitted direct originals or sets of originals, three omitted explicit updates, two omitted supporting details and one omitted dietary constraint. The full ledger records each missing original, the exact delivered occupants and their marginal character costs, and source-channel and offer details wherever the trace could be reconstructed. The stock allocator uses a 6,000-character limit. The later compact extensions are a different packing path and were not substituted for the archived Compression answer context.

| Evidence recovered for the 24 selection failures | Affected answers |
| --- | ---: |
| Exact archived score order and stock fallback rejection reproduced | 10 |
| Exact original known found and omitted, but seed order and decisive offer unavailable | 14 |

The ten exact cases account for **11 decisive original turns** because SFMOMA needed a clarification and its answer. All 11 were already admitted as direct seeds. The whole-bundle pass found room for four of them provisionally, but at least one bundle omission caused the stock fallback to restart with an empty accepted set. The later seed-exchange pass rejected all 11 against earlier accepted material. Each rejected unit was a single intact turn in these cases, so mandatory reply-group size did not cause these particular misses. Eight targets were overtaken by a higher fused score, and three crossed the limit after a turn tied on fused score but ordered earlier. Nine had only a semantic-channel score. A tie adjustment alone would leave the higher-score cases unaddressed.

For the other 14 selection failures, the archived exact-original or singleton-group membership proves discovery. Adding any required original to the already-delivered context would have exceeded 6,000 characters. That identifies a real competition for room in the final context, but does not establish whether the original was a seed or a neighbour, its fused score, or which offer first prevented delivery. Three ConvoMem cases lacked the scoped original prefix needed to join their existing score traces. Eleven LoCoMo and LongMemEval selection cases had the original answer contexts and found groups, but no saved full source-score and bundle order. Reopening mixed releases or rerunning embeddings was outside the approved scope.

### Explicitly changed information

- **Yoga, 7 AM → 6 PM.** The user said the studio switched the same registration. It was seed 65 with a fused score of 0.439894. An earlier turn describing how the morning class felt moved the hypothetical update total from **5,882 to 6,257 characters**. The final direct offer was rejected at **6,257** and the context kept the 7 AM registration. The archived context with both states answered 6 PM. For a future matched check, dropping only the 401-character yoga-mat recommendation gives a 5,472-character control. Adding just the update gives a 5,856-character context that still preserves the old registration and the morning-class explanation.
- **Japan, Tokyo → Kyoto.** The user explicitly changed the destination. The update was seed 49. A Tokyo itinerary turn moved the hypothetical update total from **5,797 to 6,116**. The bundle pass had accepted the later update once, but the fallback restarted and rejected its direct offer at **6,377**. The successful answer used the original Tokyo plan and the explicit Kyoto replacement.
- **Jolene and surfing.** The delivered turn described preparation. Two found later turns explicitly said she had not tried or gone surfing. They corrected a model answer that inferred participation from preparation. The exact offer sequence is unavailable.

[All 24 selection diagnoses and all 36 cases](../outputs/iteration60/case-notes.md) · [Original messages, scores and packing decisions](../outputs/iteration60/trace-ledger.json)

## Seven removal-only recoveries

All seven successful contexts preserved the verified answer witness. None of the removed turns was registered as reviewed essential support or background, but some supplied useful local detail. The removals occurred together in the successful historical comparisons. That establishes a context effect, with the role of individual turns still open.

| Case | Plausible source of interference | Useful information removed with it |
| --- | --- | --- |
| Team announcement | Separate director role-play uses “strategic communication,” while repeated assistant confirmations invite a generic reply. | Legitimate concerns about urgent messages, collaboration and whether teammates will respect the focus block. |
| Table tennis | Tennis at the same park, with friends and an every-other-week schedule, invites transferring the wrong sport and frequency. | Genuine history about tennis, which helps explain the contrast. The BM25 answer still had tennis material and appropriately qualified the answer. |
| Meeting redirection | Pricing negotiation and an aggressive procurement lead redirected the answer toward negotiating rather than providing a meeting phrase. | Actual meeting-grounding advice and the user's concern about keeping the discussion on track. |
| Dwell subscription | The obsolete Aperture state was repeated by the assistant while the firsthand Dwell update was already present. | Photography context explains why Aperture was previously relevant. Both firsthand states were retained in the successful answer context. |
| Coffee beans | Business-order tracking and several customer accounts share words with the request about a coffee order. | The assistant correctly repeated Yirgacheffe, and the user said they would grind the beans. |
| Steak recipe | The later plan to make peperoncino is a different action from the explicit wish to learn steak. Other recipe exchanges broaden the topic. | Additional steak tips and genuine pasta interests. The case establishes intent confusion, not a claim that pasta information is false. |
| Hollywood Bowl | Named tours, Tokyo and a Boston venue comment compete with a conditional inference about a different venue. | Several originals independently reinforce Calvin's enjoyment of large stages. The successful single-turn context still supported a qualified inference. |

Dwell is the one removal-only case with full score parity. Aperture and Dwell shared the **0.627954** fused score at ranks 1 and 2. That score does not encode supersession, and its apparent confidence did not prevent the outdated choice. The six other cases lack an exact historical ranking trace for this comparison. Lexical overlap is an observable confound, especially tennis versus table tennis and coffee versus business orders. It does not establish which turns the model used or prove that current lexical/semantic features reliably separate factual contradiction, unrelated episodes and worthwhile support.

## Five remaining confirmed failures

- **Dog-walk average and birthday charlotte:** The scoped archive had independently verified original prefixes of the same RUMBA histories. Joining those prefixes to the original question score traces reproduced the exact delivered contexts. The 90-minute walk was seed 80 and rejected at **6,223 characters**, after an earlier mini-bangs turn crossed the budget threshold. The tradition of making a festive charlotte was seed 11 and rejected at **6,155**, after an earlier kindergarten turn crossed it. Both original unknown-discovery cases are now confirmed packing misses. This yields **26** cases with known discovery followed by omission when combined with the original 24.
- **Initial tomato plants:** The BM25 context recovered five tomato plants and correctly left chili plants unspecified. Compression's final context plus the exact tomato turn would have required **6,466 characters**. This abstention-stratum receipt has no exact candidate list or stock offer trace. The result cannot distinguish undiscovered from discovered-and-omitted. The earlier external encoder's cache was process-local.
- **Element Financial:** Both 8.0 and assistant corroboration of 9.0 were delivered. The firsthand go-live confirmation was found, provisionally included in the bundle pass and rejected at **6,236** by fallback. The stronger answer added the firsthand update and removed the older statements. Two unexecuted contrasts separate removing the two explicit old-state turns from adding the firsthand confirmation.
- **Chicago weekend:** Compression already delivered both firsthand crowd-avoidance turns. BM25 removed 15 turns, mostly work or unrelated advice, and added two assistant acknowledgements. One new contrast keeps just the three shared preference turns from the successful context so the added acknowledgements can be evaluated separately.

## Ranked corrective proposals

1. **Protect a verified explicit update when its earlier state is selected.** The direct opportunity is three selection failures (yoga, Kyoto and surfing), with Element Financial and Dwell as two additional context-interference checks rather than promised recoveries. Use original text and an already verified same-event relationship or a direct old-value reference. Preserve the old state for chronology, and establish the answer effect using the single matched pair before any implementation. Iterations 32, 35 and 36 supply useful verified-link examples; the broad local-exchange changes in 37 and 58 lost useful material. Checking existing links and exact lengths should be inexpensive, but a wrongly linked event can turn an earlier true fact into a false superseded one. The archive does not establish a reliable general extractor for such links.
2. **Protect the specific supporting turn that makes a delivered statement usable.** The three targeted selection opportunities are Dr. Bell's nearby clinic, the SFMOMA clarification/reply and the potluck dietary constraint. The new travel result separately demonstrates that two existing explanatory turns can improve an answer, while the mixed nickname result warns that simply including a naming turn can create a new error. Require evidence that the same subject, decision or preference is involved. This would differ from folding whole exchanges into a bundle. It can reuse existing source/relationship metadata when verified and should require little extra CPU. A robust way to detect cross-conversation supporting constraints is still missing, and useful competing evidence could be displaced.
3. **Test removal only when there is a concrete competing claim or separate episode.** Seven answers improved with smaller contexts, but none of those historical contrasts identified one harmful turn. The prepared controls isolate plausible contributors such as the later peperoncino plan, the pricing rehearsal and the Aperture endorsement. In contrast with Iteration 39's general redundancy screen, each proposed change preserves the verified evidence and tests a named hypothesis. Exact-source suppression would be cheap if an independently verified competing claim were available. The cost and risk lie in identifying it correctly. The Hollywood Bowl case shows why dropping superficially related background wholesale could remove useful corroboration.
4. **Hold broad ranking changes.** Eighteen direct-selection answers show clear delivery opportunities, and the audit newly localizes another two. They do not justify a projected gain of 20 from changing scores. Higher-ranked thematic neighbours and exact ties both contributed, the same candidate sometimes fit in the earlier bundle pass, and old plateau, direct-first and immediate-fallback variants produced losses. Retain stock behavior until a concrete intervention preserves prior answers and essential support on independent histories.

These are diagnostic proposals. Their runtime costs are estimates about work already present in the system, not measured costs of unimplemented policies.

## Unresolved questions and proposed controls

Twelve exact follow-up requests are saved and **none ran**. Seven isolate a candidate distractor or coherent neighbouring episode using an existing archived comparator. One for Chicago removes only the two new assistant turns from the successful BM25 context. Two contrasts each for yoga and Element Financial separate targeted removal from restoring the firsthand update. All proposed contexts preserve intact originals and fit the existing limits. The tomato discovery question needs an authenticated historical candidate trace rather than another answer call. The 14 partial selection diagnoses similarly need full authorized traces before any claim about precise ranking or packing order.

[Unexecuted comparison requests](../outputs/iteration60/proposed-context-comparisons.json)
