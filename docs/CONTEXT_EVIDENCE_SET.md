# Direct evidence-set prediction

This experiment tests whether selecting the next required original can recover memories that the preceding whole-context scorer recognized individually but omitted. It compares delivered original messages under the existing 6,000-character allowance. No answering model was called. The work is isolated from production Compression.

## Why the earlier selector dropped necessary originals

The archived replay reproduced all 12 earlier decisions, with the original token representations and scorer. Every case offered a complete context that was eligible under the old preservation check. The unrestricted scorer still chose stock in all 12. The best complete offer ranked 2nd to 353rd and trailed Compression by 0.511 to 1.819 raw logit points.

Removing the required original from the best complete offer left every per-clause maximum unchanged in 11 of 13 removal comparisons. Other aggregate features could still change and the complete offer often received a little credit for the missing message. The effect was within 0.0012 raw points in two high-ranked examples. The model had no explicit representation of whether a particular contribution was still absent.

- **Dev's hairstyle.** “i just got a perm recently and was wondering how to care for short to mid length curly hair as a man” ranked second individually. Removing it lowered the best complete offer's score by 0.00114 points.
- **Client uptime.** The seventh-ranked original supplied the “Acknowledge, Align, Assure” method. Removing it increased the score slightly, even though the context no longer carried the recorded method.
- **Yoga correction.** The original said the studio “let me switch my registration to the 6 PM class instead.” The best context carrying that correction ranked eighth. Removing the correction left the clause maxima unchanged.

The original text and counterfactual scores are recorded in `outputs/context-selection-evidence-set/predecessor-audit.json`. The counterfactuals are diagnostic and never enter training.

## What was trained

One head predicts whether each original contains direct evidence, useful support or a known competing fact. A typed pair head estimates support, complementarity, equivalence, separate experience and supersession. It uses the inherited token and pooled features, chronology, speaker role, lexical overlap and reply pointers. Conversation identity is excluded from those learned inputs. The primary action head predicts which original would add missing information given the partial set and the question clauses still poorly covered. It predicts a stop action alongside source actions. One complete source-verified alternative can satisfy training even when another sufficient alternative remains unselected.

During live selection, the existing router supplies originals. Predicted additions are packed with their native antecedents, within the unchanged cost. Originals from Compression are retained where they fit. Under pressure, the model's direct and support predictions determine the order in which the remaining baseline originals are considered. Learned pair scores influence the next action and create no persistent links. Exact original serialization handles chronology, attribution fields and text.

Training draws from source-checked Taskmaster spoken dialogues, ExplainMeetSum meetings and committees, Topical-Chat human conversations, approved benchmark development archives and controlled cases. A known distractor can oppose a source in training. Unjudged messages keep unknown labels. Earlier constructor proposals contribute partially complete states, including reviewed competing originals where available. Authored templates supply most explicitly typed correction and supersession examples, which limits transfer evidence for these distinctions.

The final split excludes all evaluated families and source sessions from training and development. Two early development runs compared an action model with and without explicit query-coverage inputs and added supervised support counterexamples. The audit then found seven earlier development rows sharing families with the exposed archive regression, covering zero identical cases or sessions. Those rows were removed before the final fit. Earlier models and receipts remain in the development subdirectories. No evaluation panel was scored until the final model and population were pinned.

The final artifact uses 668 training questions from 262 families and 170 development questions from 65 families. Its three small heads are fitted in stages against 3,608 reviewed membership rows, 7,071 direct-versus-competing comparisons and 33,916 action rows. The latter contain 908 states built from prior constructor choices. Unknown pairs and originals have masked targets. The receipt records only 201 positive support links and 76 positive supersession links. Type-specific transfer remains sparsely supervised, even with enough examples to train the small heads.

## What actually reached the context

| Panel | Questions | Compression complete | Direct prediction complete | Paired gains | Paired losses |
| --- | ---: | ---: | ---: | ---: | ---: |
| Scoped known archive | 46 | 34 | 8 | 1 | 27 |
| Previously exposed natural panel | 18 | 14 | 3 | 0 | 11 |
| Previously exposed crowded cases | 8 | 8 | 0 | 0 | 8 |
| Fresh human–human conversations | 19 | 18 | 5 | 0 | 13 |
| Authored structured controls | 60 | 60 | 60 | 0 | 0 |

The candidate inventory contained at least one full witness in all 151 cases. The primary model recovered Dev's perm, which Compression omitted. It failed to recover the other 11 known omissions, including the 6 PM yoga correction and the uptime guidance. Of the 34 sufficient stock contexts, seven remained sufficient. None of the four previously unused natural repairs was completed. The primary model delivered one additional reviewed original on that panel, and that question still lacked other required information.

In all eight exposed crowded conversations, answer evidence was removed and messages from other discussions of the same article took some of the space. Those added turns were not exhaustively judged for usefulness. One clear example lost the speaker's reference to their parents discussing Marilyn Manson while introducing eight donor turns. Another lost the speaker's two TV memories, reduced the target conversation from five messages to one, and introduced 16 donor turns. On the fresh questions, the model lost the YouTube discussion that supplied both concern about the daughter's viewing and difficulty supervising it. The sole fresh question Compression missed asked which actor a speaker meant by “him” in Austin Powers 3. The source locator establishes Michael Caine in the preceding turn. The prototype did not complete that pair either.

The behavior differs from the preceding context ranker. This model did take direct actions, but in the known archive it marked a median of 19 originals as the core, 15 of them absent from Compression. Across the fresh questions the median core was 18. That often consumed the budget before the stock originals could be retained. The resulting core was complete in only 8/46 archived questions and 5/19 fresh questions. Any review-based counterfactual that manually chose only sufficient actions would bypass the failed decision.

Every fresh loss coincided with adding messages from a different conversation. The ledgers establish displacement; only case-specific source review establishes what any individual donor message meant. The training population contained 203 cases with multiple valid witnesses, but zero registered cases whose entire required witness was empty. The stop head therefore learned from satisfied partial sets and received no examples of stopping before selecting anything. Many longer training histories also supplied labels only for a compact reviewed subset. Those differences help explain why development completion did not carry over, but the frozen experiment does not isolate their individual causal effects.

The verifier found no newly broken explicit reply links. Required originals were still removed from 27 previously sufficient archive contexts. The archive's separately recorded dependency IDs had no removals. This does not establish that inferred support and attribution were preserved, since implicit support can be part of a missing witness and reviewed background coverage is sparse. The complete source IDs, action order, additions, removals and scope traces are in the per-panel receipts and `delivery-diagnostics.json`.

### Category coverage

| Reviewed category | Authored final context | Authored predicted core |
| --- | ---: | ---: |
| Corrections and reasons | 12/12 | 12/12 |
| Historical state | 12/12 | 10/12 |
| Separate experiences | 12/12 | 11/12 |
| Implicit attribution and supporting turns | 12/12 | 12/12 |
| Genuinely ambiguous event references | 12/12 | 4/12 |

The 60 authored histories were small enough that Compression already delivered every registered witness. All configurations returned the same final contexts there. All 60 also retained at least one explicitly marked distractor already present in Compression. Their core scores diagnose the learned selections but do not demonstrate a delivery improvement. Fresh natural results were 2/4 for speaker attribution, 1/3 for complementary information, 1/3 for direct recall and 1/2 for support. The historical-state, implicit, preference and reason strata together were 0/7. These are small strata and measure the registered witness, not answer accuracy or all background quality.

## Ablations

Values are complete delivered contexts. The primary configuration and minimum of four improved independent families with no reviewed losses were registered before opening the fresh panel.

| Configuration | Known archive /46 | Exposed natural /18 | Crowded /8 | Fresh natural /19 |
| --- | ---: | ---: | ---: | ---: |
| Compression | 34 | 14 | 8 | 18 |
| Direct joint actions | 8 | 3 | 0 | 5 |
| Actions without pair or remaining-coverage inputs | 9 | 3 | 1 | 6 |
| Joint actions trained on only one reference | 4 | 2 | 1 | 4 |
| Joint actions without remaining-coverage inputs | 10 | 5 | 3 | 8 |
| Membership only | 13 | 3 | 1 | 10 |

Multiple-reference training helped relative to training on one acceptable witness in three of the four panels. The relationship inputs helped slightly relative to the plain action head only when remaining-coverage inputs were removed. The best fresh ablation still lost eight previously sufficient answers' evidence and gained none. The development session also showed the precision–coverage trade-off. The final joint head completed 132/170 reviewed cores and admitted a known distractor on 25, versus 139 and 27 without the remaining-coverage input. The small held-out authored patterns did not expose the same crowded-history behavior.

## CPU resources and newly indexed memories

Each timing row used seven indexed requests in a clean CPU process. With seven observations, the nearest-rank P95 equals the maximum. The “Total” timings include Compression, routing, token interactions and selection. Peaks are whole-process Windows working set, in decimal MB.

| Initial history and profile | Compression median | Total median / P95 / max | Direct decision median | Initial indexing | Append one original | Peak |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 25,000 mixed | 231 ms | 370 / 818 / 818 ms | 37.5 ms | 29.7 s | 586 ms | 138.8 MB |
| 25,000 dense | 318 ms | 464 / 514 / 514 ms | 2.9 ms | 29.0 s | 414 ms | 146.1 MB |
| 2,500 unique mixed | 350 ms | 437 / 544 / 544 ms | 28.6 ms | 21.1 s | 564 ms | 127.9 MB |
| 2,500 unique dense | 36 ms | 97 / 410 / 410 ms | 2.8 ms | 25.1 s | 456 ms | 133.0 MB |

Runtime initialization took 1.23–1.45 s. The 25,000-message generator reuses surface text across separate stored events. The unique-text measurements cover 2,500 originals. The full 25,000-unique-text workload is unmeasured. The run used only the ONNX CPU provider, and the three trained heads occupy 49,734 bytes on disk. The worst measured working set met the 250 MB target.

After an append, the new correction was present in the routed inventory for 28/28 requests without retraining. Compression delivered it in 28/28. Direct packing delivered it in 15/28, including 0/7 in the 25,000 mixed profile and 1/7 in the unique mixed profile. It preserved both original versions whenever it delivered the correction on this probe. All four resource scenarios passed the existing conversational-inference exclusion check. Fast visibility of new originals is established. Reliable delivery of those originals failed.

## Verdict and artifacts

The model failed the mandatory recovery, preservation, same-topic and independent-improvement gates. CPU memory was within target, but the experiment did not establish reliable selection at the measured latency. The decisive bottleneck in this version was choosing too many plausible additions and displacing evidence already in Compression. The gains on curated complete-set distinctions did not translate to reliable decisions across crowded source histories.

- `research/context_evidence_set/README.md` gives the reproduction commands.
- `outputs/context-selection-evidence-set/joint.npz` contains the trained primary weights.
- `frozen-evaluation.json`, `training.json`, `populations.json`, `independence.json` and the per-panel result files under that directory record the evaluation specification, supervision, split checks and decisions.
- `resources-25000.json` and `resources-2500-unique.json` contain full per-request measurement receipts.

Verification checked 19 frozen inputs and code files and all 39 preceding-phase artifact pins. All 72 reused archive and natural regression baseline contexts matched their previous original-ID receipts exactly. The existing suite passed 190 tests and the three new tests passed. Ruff and the dependency check passed. Zero answering-model requests were made.
