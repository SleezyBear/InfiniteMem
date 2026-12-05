# Iteration 55 — Direct-first packing and serialization regression diagnosis

## Frozen comparison

**A** is unchanged Compression. **B** is Iteration 53's compact extension without attribution, previously named C. **C** holds the same compact wire and candidate pool constant while giving direct seeds their first packing opportunity before optional neighbours. **D** adds the exact source-verified attribution available in the scoped archives. Attribution consumes the same allowance and cannot evict A originals.

The direct-first packer starts with all A originals. It offers each remaining seed in existing rank order with its known native reply-parent chain. It continues past an oversized or unresolved unit. It then offers structural neighbours and graph neighbours in their existing order. Chronology governs final presentation. It uses the same 6,000-character allowance and 7,400-byte guard as the compact experiment. Relevance scores, candidate discovery, original texts and production code were preserved.

## The 46 previously diagnosed omissions

The 46 required originals came from 43 questions. C and D recovered the same **13 of 46**. One of these had a separately verified supporting original that was retained. Another recovered the required turn but missed its separately verified context. The other 11 recovered targets had no additional verified requirement recorded. That information cannot establish that every useful relationship reached the context.

| Result | Required originals |
| --- | ---: |
| Recovered with known support present or no additional verified requirement | 12 |
| Recovered but missing a verified supporting original | 1 |
| Still crowded out by earlier direct seeds | 28 |
| Still crowded out in the optional-neighbour pass | 5 |
| Unable to fit with the baseline alone or missing a mandatory operational reply parent | 0 |

All 41 direct targets got their opportunity before optional neighbours. The policy corrected the earlier privilege given to optional neighbours. Twenty-eight direct targets still lost to earlier ranked seeds. The five optional-only targets were never direct seeds, so the new sequence still gave them a late opportunity. The ledger records the competing originals, the first offer that put the required unit over budget, and the exact rejected proposal. Reviewed dependencies are measured after selection. Only native operational dependencies constrain the packer.

- **Koki's DJ controller.** Direct-first delivered “i want ddj-400.” Eleven optional neighbours from B were no longer delivered, including adjacent turns from earlier exchanges. The policy did not need to decide whether the two repeated “ok” turns in the prior context were redundant.
- **The team's primary KPI.** B recovered the older Sales Qualified Leads turn. C and D also delivered the Q3 update naming Lead-to-Opportunity Conversion Rate. The only actual answering result remains Iteration 54, where the current update was absent. The new delivery is a confirmed retrieval gain, with answer quality pending.
- **The sales playbook migration.** Direct-first recovered the original that states the move from Google Drive to Microsoft OneDrive. It still omitted the previously reviewed message about which folder to use.
- **SFMOMA crowding.** Both the required timing and crowd information and its reviewed clarifying question reached the delivered context.
- **The yoga class update.** The target reported the change after the 7 AM registration failed. At direct offer 17, an earlier user turn about running shorts and what to wear consumed enough room to bring the context plus the yoga unit to 6,170 characters. The later update never fit. This is now competition among ranked seeds.

[All 46 case-by-case decisions](../outputs/iteration55/crowding-ledger.md) · [Full competing originals and fit data](../outputs/iteration55/crowding-ledger.json)

## Serialization and attribution regressions

This analysis reused the verified Iteration 54 requests, responses and grades. It checked stored IDs, original roles, dates, conversation membership, order and verbatim text by round-tripping the compact wire and its trace map. The [paired audit](../outputs/iteration55/serialization-audit.json) records 37 changed comparison slots involving correctness, grounding, attribution or outdatedness, including overlaps between the short-reference comparisons. No answering inference was run.

The full-context comparison had five degradations on at least one grading dimension. Each pair contained the same ordered original messages, full timestamp values and a single conversation. The audit found no lost conversation boundary, changed timestamp value or ID collision. The outer structure changed in all five. Explicitly named role and timestamp fields became positional cells, exact stored IDs became short aliases, and shared timestamp values moved into a lookup table. Those changes co-occurred. The existing panel does not isolate an individual formatting cause.

| Full-context regression | Observed difference | What the evidence supports |
| --- | --- | --- |
| Watanabe's ramen | The answer changed from Jiro to Ankimo. “Do you know Jiro ramen?” was present in both prompts. | Unsupported substitution despite identical evidence. Why Qwen picked another name remains unobserved. |
| Keiko's hobbies | The complete list lost hanging out with friends and substituted climbing. | The answer favored other genuine details over the explicit list. The compact field and ID changes co-occurred with the loss. |
| Keiko's Thailand trip | The answer treated assistant-recommended destinations as Keiko's plans. | Confusion about role or assertion status is plausible. The actual role values and timestamps were preserved. |
| Ethan's favourite champion | The model still answered Swain but added that Ethan no longer played. | The grounding review found the extra assertion weakly supported. The requested fact was correct. |
| Keiko's occupation | Student status stayed correct, but the model padded the answer with interests including climbing. | The interpretation of side information changed. The extra detail is weakly supported as a preference. |

Compact short references sometimes gave a correct fact without independently attributing the original. The archived results counted nine complete answers under these prompts, and only one met the earlier review's grounding standard. The audit retains those grades. A matching benchmark answer alone does not prove its identity claim was supported. Adding verified names produced six paired gains in grounded completeness and zero losses in that measure, but one factual gain and two losses. For Isabella, Qwen read the verified name and then treated a master's course as inconsistent with being a student.

### Five overlooked speaker names

| Case | Verified map entry | Original text supplied in the named short prompt | What went wrong |
| --- | --- | --- | --- |
| Mia's favourite Harry Potter character | Mia → turn 15 | “My favourite Harry Potter character is Ron, he is a really funny character” | Qwen gave the right character for an unnamed user and denied a link to Mia. |
| Koki's favourite player | Koki → turn 9 | “my favorite player is kevin de bruyne.” | Qwen repeated De Bruyne while leaving Koki's preference unresolved. |
| Keiko's hobbies | Keiko → turn 3 | “my hobby is to listening music, watching movies, and hanging out with my friends” | Qwen quoted the list but claimed Keiko's name was absent. |
| Keiko's Thailand plan | Keiko → turn 11 | “By the way, I will travel to Thailand next week.” | Qwen assigned the trip to an unnamed user even with the name and date linked to the turn. |
| Watanabe's ramen | Watanabe → turn 20 | “Do you know Jiro ramen?” | Qwen denied both the name and the specific ramen, although the short prompt supplied them. |

The stock Compression contexts name each person in surrounding assistant text. The original short references omit those naming turns. Verified short prompts contain a unique exact name-to-turn mapping, with no competing turn or conversation. The mapping requires Qwen to join the name table to a positional turn identifier. The failure pattern makes that separation worth testing. It does not show whether Qwen overlooked the table, ignored recognized metadata, or followed another interpretation of what counted as evidence.

### Prepared answer verification

The [formatting-only panel](../outputs/iteration55/proposed-answer-panel.json) needs **12 new calls**, all within the existing context and byte limits. Each proposal includes the exact request, its previous compact control, the original stock control and the source trace map.

- **Five full-context regressions** get short, explicit field labels on every message object, with the same short conversation identifiers and shared timestamps. Original roles, text, source order and relationships stay fixed. On these cases, the local MiniLM tokenizer medians were 2,751 for stock, 886 for existing compact and 1,335 for the labeled proposal. The proposal retains about three quarters of the measured proxy savings.
- **Five overlooked names and two positive controls** get the verified name adjacent to the role on the exact implicated row. The separate name map is removed. All original source fields and wording are held fixed. The local proxy medians were 153 tokens for stock short, 135 for the named short control and 124 for the inline proposal.

These counts use the existing local tokenizer. There are no new Qwen token or answer-quality measurements for these alternatives. Previously completed controls are reusable by exact request hash.
## Full authorized replay

All four configurations were evaluated on **4,916 authorized Iteration 53 cases**. The 952 actual packing replays covered 217 natural-conversation histories and 735 authored controls. For the remaining 3,964 authored cases, the verified A originals already covered the whole candidate pool, and no verified attribution applied. Those cases are proven equivalents with no remaining candidates. The 101 histories of 2,500 messages and 51 histories of 25,000 messages were all in that group. The original frozen Set A archive has 1,134 additional natural cases without an authorized complete replay archive. They remain outside this comparison. No protected or mixed-population raw release was opened.

| Arm | Required groups delivered | Complete questions, of 4,287 with labels | Required-group gain / loss vs B | Complete-question gain / loss vs B | Explicitly irrelevant originals |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 20,795 | 4,144 | +0 / −93 | +0 / −86 | 14,741 |
| B | 20,888 | 4,230 | Reference | Reference | 26,945 |
| C | 20,867 | 4,212 | +19 / −40 | +16 / −34 | 26,934 |
| D | 20,867 | 4,212 | +19 / −40 | +16 / −34 | 26,934 |

**Every A original was retained in all arms.** Compared with A, C and D gained 72 required groups. Compared with B, they lost 40 groups while gaining 19, lost two reviewed essential supporting originals, and gained six useful-background occurrences while losing 15. C and D had two reviewed broken dependencies absent in B. One was new relative to A. The other was already present in A and had been repaired by B. No new native reply break was observed.

The evidence regressions are concrete. Direct-first kept the OneDrive migration announcement without the reviewed turn locating the Sales Enablement folder and its Playbooks subfolder. In the gym case it retained the Phoenix Rock Gym membership turn while dropping B's “I cancelled my LA Fitness membership the same day.” These are verified or reviewed content relationships, so preserving the native reply graph alone does not protect them.

| Population | Cases | C and D required groups vs B | C and D complete questions vs B | C and D explicit irrelevance vs B |
| --- | ---: | ---: | ---: | ---: |
| Natural conversation | 217 | +18 / −19 | +15 / −13 | −4 |
| LUFY human–assistant | 28 | +2 / −8 | +2 / −4 | 0 net |
| Authored controls | 4,699 | +1 / −21 | +1 / −21 | −7 net |
| Natural cases in the archived validation fold | 72 | +9 / −4 | +6 / −3 | −1 |

Attribution in D reached 12 human–assistant cases. It changed the delivery of some originals by consuming budget and left measured evidence-group, support, background, dependency and irrelevance totals identical to C. No answer-quality result follows from D's retrieval metrics.

## Unnecessary expansion

The 12,204 B additions marked irrelevant were reclassified by seed eligibility and actual packing route. “Direct” below means an original entered on its own offer. “Boarded with another bundle” means it was present in that offer already. “Mandatory closure” means an exact native reply-parent edge brought it in. The category is distinct from a reviewed dependency, which the experimental runtime never receives.

| First-entry route for explicitly irrelevant additions | B | C | D |
| --- | ---: | ---: | ---: |
| Entered on its own direct offer | 1,075 | 9,778 | 9,778 |
| Already in another whole bundle | 11,116 | 0 | 0 |
| Later optional-neighbour offer | 13 | 2,415 | 2,415 |
| Brought in by mandatory native closure | 0 | 0 | 0 |
| Total above unchanged A | 12,204 | 12,193 | 12,193 |

Across first-entry routes, B added 4,674 irrelevant originals that were eligible direct seeds and 7,530 expansion-only ones. C and D increased the seed-eligible count to 9,778 and cut expansion-only additions to 2,415. This yielded only **11 fewer explicitly irrelevant originals**, with **6,218 new irrelevant occurrences and 6,229 displaced** versus B. The authored portion went from 12,195 to 12,188. The natural portion went from nine to five. No additional irrelevant parent of a retained seed or baseline original was found by the separate native-dependency check.

In the authored C replay, 9,757 of the 9,775 added irrelevant eligible seeds had both lexical and semantic matches. The unchanged candidate rules could not justify excluding them merely because they lacked a second signal. The actual competition moved from optional neighbours to already-scored seeds. An offline subtraction audit kept A, delivered seeds and exact native parents fixed, and examined the optional originals in the finished C context. Dropping them would remove 2,415 irrelevant occurrences, but it would also remove four registered evidence groups, five reviewed required originals and two useful-background originals. Those are measured losses under subtraction, before any repacking. Neither a blanket neighbour rule nor a new score threshold is justified by this result.

All **333 strict no-memory cases** still received historical originals in every arm. C and D added zero originals on that set. The median serialized size was 1,799 characters in A and 1,305 in B, C and D. The reduced volume is a wire-format benefit. The unnecessary activation originates in the preserved baseline and lies outside this experiment's expansion rule.

[Route counts and paired outcomes](../outputs/iteration55/summary.json) · [Optional-subtraction audit](../outputs/iteration55/optional-removal-audit.json)

## Computational costs

| Operation | Cases measured | Median ms | P95 ms | Maximum ms |
| --- | ---: | ---: | ---: | ---: |
| Retrieve from scoped archives or reconstruct authored candidates from archived scores | 952 | 21.00 | 86.45 | 156.26 |
| Prepare compact-wire tables | 952 | 0.75 | 3.25 | 58.16 |
| B packing, prior measurements on the same replay cases | 952 | 2.59 | 17.64 | 55.69 |
| C direct-first packing | 952 | 1.81 | 10.18 | 29.08 |
| D direct-first packing on the attribution-active subset | 12 | 1.48 | 5.39 | 5.39 |
| C serialization and round-trip verification | 952 | 0.38 | 0.85 | 1.69 |

B timings are archived rather than taken in the same process. Retrieval timings include local reconstruction where needed and exclude original model inference. The offline Windows process reached **255.5 MB** peak working set, about 5.5 MB above the 250 MB target and below the 500 MB ceiling. This includes the loaded archives and test harness. It does not establish live retrieval RAM or isolate memory per arm.

Across the 217 natural cases, median serialized characters were 5,943 for A, 5,985 for B, 5,986 for C, and 5,988 for D. The local MiniLM tokenizer medians were 1,786 for B and 1,764 for C and D. No model ran to obtain these counts. Across all 4,916 cases, B, C and D had the same median of 1,173.5 characters and 413 local tokenizer tokens. The replay ceiling held in every case.

The verification suite passed **178 tests**, with two existing embedding-inference tests excluded. Ruff and the dependency check passed.

## Decision

Direct-first fixed the order in which already-admitted direct originals got their first chance, and recovered 13 known omissions. The full trial did not meet the preservation and usefulness goal against compact expansion. It exchanged substantial amounts of irrelevant content, lost more required groups than it gained, and lost two reviewed supporting originals. Do not adopt this packing policy. The independently testable result is the prepared formatting panel, which keeps the original selections fixed and can measure whether clearer field labels and inline verified speaker names avoid the specific observed answer regressions.
