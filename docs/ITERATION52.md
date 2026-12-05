# Iteration 52 — Provenance-aware evidence selection

Verified speaker metadata restored the missing **name-to-speaker link in all 15 short Iteration 45 references**, without adding a message. Fourteen of the archived reference answers failed to connect the supplied fact to the person in the question. The fifteenth repeated the relevant facts and disagreed with the rubric about what counted as blindness. Restoring the speaker name does not address that decision.

The four-way replay changed **zero selected originals in 486 cases**. Metadata enriched 158 of 344 human–assistant cases within the existing allowance. Bundling supporting originals recovered zero evidence and zero reviewed support. Keep the provenance mechanism experimental. The original-unit mechanism showed no selection benefit.

## What Iteration 45 established

Each of the 15 short references contained one original user turn with no occurrence of the named participant. Compression included a source-verified naming turn in all 15. It included the exact reference turn in 14. In the remaining case, Isabella's reference was “Nope, now I'm living Japan for my master course!” Compression used other originals, including statements about her studies, to support the answer. These are archived completion grades. The answers to changed prompts were not generated again.

| Case | Original evidence | What provenance can resolve |
| --- | --- | --- |
| Yusaku's favorite authors | “I like Haruki Murakami and Kazuo Ishiguro.” | The short reference answer explicitly said it could not identify Yusaku as the user. The release binds the turn to Yusaku. The shortest naming turn in Compression discussed playing violin, a separate subject. |
| Mia's favorite Harry Potter character | “My favourite Harry Potter character is Ron, he is a really funny character” | The short answer said the history did not mention Mia. The verified speaker field attributes the fact and reason to Mia without adding another subject. |
| Ella's luggage | “it was quite an adventure. walking alone in the dark, not knowing much japanese and getting on the swrong train twice!” | Naming Ella identifies the speaker. The turn also depends on the luggage episode. Compression included “Wow, Ella! That sounds like quite an adventure you had. I'm glad to hear you eventually got your luggage back.” A speaker field cannot establish which experience the fragment describes. |
| Ella's cat RC | The user said “she's completely blind in one eye and half in the other.” | The short answer repeated the visual impairment but answered “No.” The rubric expected “Yes” with the qualification. This disagreement survives a correct speaker label. |

All 15 records have original text, exact-match answer receipts, evidence overlap and naming witnesses in the per-case results. Speaker attribution identifies who made a statement. It does not attribute every person or action mentioned in the statement to that speaker.

## Comparison and safeguards

- **A — Compression.** The replay used archived scores and checked exact ordered original IDs, candidate counts and the serialized length against the prior receipts. The existing 6,000-character limit stayed in force.
- **B — Provenance enrichment.** The experimental renderer offered a compact table linking the existing conversation ID and original role to the verified release speaker. It kept the selected IDs, source text and chronology intact. The turn ID, conversation ID, role, timestamp and original text had to match the pinned release. If the table would exceed the 6,000-character payload or the inherited 7,400-byte answering-prompt guard, the original payload was delivered.
- **C — Evidence units.** Compression's selected originals formed a protected set. Before final serialization, a selected turn and its existing earlier reply-parent chain could be offered together. A source-verified first-person turn could also be paired with the smallest available original self-introduction or unambiguous naming turn already in the candidate pool. The added originals and their explicit parents had to fit together. An original from a different conversation, a missing or forward parent and an unverified speaker could not establish a unit. This conservative test could add support but did not make room by dropping an earlier original.
- **D — Combined.** B provided attribution when it fit. C could still offer a verified original reply dependency. A conversation with verified user attribution did not also need a naming-only offer.

This differs from Iteration 7's reply-component fallback by using directional verified ancestors and exact speaker provenance. Iteration 32 used independently reviewed old–new connections and gained 30 evidence groups without loss. Iteration 36 found all ten nearby pairs in existing bundles, with six split or missed at packing. Iteration 37 promoted whole local exchanges and gained three required groups while losing two. This experiment offered only support with a verifiable source relationship. Similarity and adjacency supplied no operational link. Labels and reviewed support were joined for measurement after the arm outputs had been fixed.

## Results

The diagnostic panel contained 186 previously reviewed Iteration 45 Set A questions. It included all 44 human–assistant questions, 124 ConvoMem cases and 18 RUMBA cases. Expansion covered all 344 permitted LUFY questions, the only Set A corpus to which this exact speaker mapping was applied.

| Population | Cases | Metadata enriched | Cases with a required user original given verified attribution |
| --- | ---: | ---: | ---: |
| LUFY human–assistant | 344 | 158 | 148 |
| Families containing one of the 15 attribution failures | 289 | 136 | 129 |
| Family-separated archived questions | 7 | 4 | 2 |
| Family-separated replay-only questions | 48 | 18 | 17 |
| RUMBA and ConvoMem controls | 142 | 0 | 0 |

The two family-separated rows share **two conversation-family components**. The 48 replay-only cases were new to this attribution diagnostic, with no claim that they had never appeared in an earlier experiment. This is evidence of portability across those families, with limited power to generalize beyond them. B also has identical outputs by construction where the exact speaker metadata map is empty. The 5,564 other permitted Set A receipts were verified against their existing archive for that comparison. C and D were not expanded to the non-LUFY cases outside the diagnostic panel after producing no demonstrated original-delivery improvement.

| Observed measure | A | B | C | D |
| --- | ---: | ---: | ---: | ---: |
| Required groups delivered | 475 | 475 | 475 | 475 |
| Complete-question evidence recall | 420/486 | 420/486 | 420/486 | 420/486 |
| Reviewed essential support occurrences delivered | 3 | 3 | 3 | 3 |
| Reviewed useful background occurrences delivered | 25 | 25 | 25 | 25 |
| Explicitly irrelevant occurrences delivered | 6 | 6 | 6 | 6 |
| Broken registered or reply dependencies observed | 0 | 0 | 0 | 0 |
| Observed incorrect metadata assignments | 0 | 0 | 0 | 0 |
| Original messages delivered, summed | 8,996 | 8,996 | 8,996 | 8,996 |
| Median serialized characters | 5,929.5 | 5,953 | 5,929.5 | 5,953 |
| Maximum serialized characters | 6,000 | 6,000 | 6,000 | 6,000 |
| Exact archived answer matches, out of 186 | 186 | 167 | 186 | 167 |

Each arm recorded **zero gains and zero losses** against A for required groups, direct evidence, essential support and useful background. The audit had sparse reviewed support and irrelevant labels. It cannot establish that unnamed or unreviewed turns were unnecessary. No measured human–assistant case had zero required evidence groups. The fixture with an identically worded introduction in a different conversation confirmed that names stay scoped to the correct original source and role. The study did not establish reliable attribution inside unlabelled, multi-human conversations.

B and D attached names to 2,933 original-message occurrences. The table cost a median of 90 characters when attached. It failed to fit in 186 of 344 LUFY contexts. C recorded 586 identity-unit offers blocked by space. D recorded 368 such offers. Several offers can refer to the same witness, so these are decision events. No unit was added and there was no omitted valid explicit reply parent for the treatment to recover. The fixture exercised successful grouping with adequate room. The natural-conversation result applies to this no-displacement rule and cannot predict what would happen if a later attempt displaced other originals.

The 19 changed B/D prompts in the archived panel had no exact answer match. No new answers exist for them, for replay-only cases, or for any of the 15 enriched short references. Correct metadata and answer quality are separate results.

## How much context speaker attribution needs

For the 15 forensic cases, each calculation used the same original reference message and the same serialized question. A separate diagnostic then added either the verified metadata or the shortest qualifying naming original already in Compression. This comparison measures the cost of expressing attribution. The naming original may also contain facts or background that a name field cannot replace.

| Forensic context | Median characters |
| --- | ---: |
| Original short reference | 506 |
| Short reference with verified metadata | 576 |
| Short reference with the shortest original naming witness | 818 |
| Full Compression context | 5,909 |

Verified metadata saved **223 characters per case at the median** compared with adding a naming original. For Yusaku the sizes were 529 versus 741. This establishes that speaker attribution can fit in far less space than a naming exchange. It does not establish that short references are sufficient substitutes for full contexts. The luggage episode demonstrates why supporting content beyond a person's name still matters. B and D increased the full context where they annotated it.

## Cost and verification

| Timed CPU-only pass | Median ms | P95 ms | Maximum ms |
| --- | ---: | ---: | ---: |
| A, archived Compression assembly and parity check | 1.92 | 5.80 | 24.53 |
| B, extra metadata pass | 0.32 | 1.17 | 12.26 |
| C, extra unit pass | 0.38 | 13.99 | 61.93 |
| D, extra metadata and unit passes | 0.56 | 9.99 | 47.22 |

The Windows evaluation process reached **189.7 MB** peak working set, within the 250 MB target and 500 MB ceiling. This peak includes the offline replay harness and archive data. A and the incremental passes shared a process, so the peak cannot isolate per-arm RAM. Rebuilding the scratch index and replaying discovery from archived scores took 19.35 ms median, 58.28 ms P95 and 95.21 ms maximum. No live end-to-end retrieval or loaded-model RAM claim follows from the archive replay. No embedding, model or answering inference was run.

The three focused fixtures passed. The repository suite ran with two existing real-embedding tests deselected, yielding 173 passes. Ruff and the dependency check passed. The frozen roster excluded protected family components from all replayed cases. The legacy conversational loader transiently loaded the shared original LUFY release, which contains rows outside the selected population, before passing permitted cases to the replay. No Set B benchmark, ciphertext or outcomes were processed and no reserved family was evaluated. The archive comparison did not change Compression or production files.

Keep the verified source attribution finding. The packed-context experiment provides no basis for adopting the unit selector. It also provides no basis for removing original supporting context or claiming an answer-quality gain.

[Receipts and statistics](../outputs/iteration52/summary.json) · [Frozen protocol](../outputs/iteration52/protocol.json) · [Family split](../outputs/iteration52/attribution-strata.json) · [Per-case records](../outputs/iteration52/cases)
