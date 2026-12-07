# Iteration 64 — Packing against Qwen’s actual context capacity

The larger packing budget recovered every reviewed missing original in **6 of 12 reconstructable answer failures**. Six still missed a necessary original, and 14 more could not be replayed from a verified candidate inventory. The median request grew from about **2,400 to 8,000 input tokens**. A larger budget can help, but the current packing order still misses information that easily fits alongside the stock context.

## Comparison and coverage

- **A, stock Compression.** The archived candidate pool, admission, scores, ordering, relationships, 6,000-character allowance and original serialization.
- **B, token-based Compression.** The same Compression passes and originals, with a limit of **8,064 input tokens** in the configured **8,192-token** window. The complete formatted prompt counts against the limit, including instructions, question and chat framing. **128 tokens** remain reserved for output. Packing can stop below the limit when the existing passes finish.
- **C, add-only diagnostic.** The stock context plus reviewed missing originals and known essential support. All 26 additions fit at **1,827–2,851 input tokens**, as established in Iteration 63. Several have unresolved order within the archive and carry a verified count only. This condition uses evaluator knowledge solely to measure what fits.

The replay verified the archived stock IDs and character count, exact stock request and native token count on every replayed case. The 12 failure replays also matched the archived pool count and exact complete-pool token count. Ten used a question-specific archive and two used a verified same-family history prefix with the frozen score trace. The 44 successful replays comprise 27 question-specific archives and 17 such prefixes. Of the other 65 sufficient and appropriate stock cases, 25 lacked an authorized roster match and 40 lacked a complete verified history prefix. Results describe the available cases and do not estimate recovery or regression rates across the full population.

[Replay plan](../outputs/iteration64/replay-plan.json) · [Per-case ledger and unavailable cases](../outputs/iteration64/analysis.json) · [Iteration 63 token verification](ITERATION63.md)

## Three authorized Qwen requests

All three responses passed receipt, model and request validation. The native input counts matched the local tokenizer exactly. Source review found **two distinct questions with a complete, grounded improvement versus stock, and zero losses in these comparisons**. The two Mia requests test different contexts for the same question.

| Question and context | Answer | Native input / output tokens | Remote response |
| --- | --- | ---: | ---: |
| Mia, archived stock | Partial. Names Geography alone. | 2,721 / 21 | 22.80 s |
| Mia, stock plus the missing original | Complete. Geography, English, Psychology and Japanese. | 2,851 / 16 | 90.22 s |
| Mia, full candidate pool | Complete. Same answer as add-only. This is also the exact token-packed B request. | 6,402 / 16 | 205.98 s |
| Kyoto, archived stock | Incorrect current plan. Gives both Tokyo and Kyoto. | 2,393 / 11 | 72.78 s |
| Kyoto, stock plus the firsthand correction | Complete. Kyoto instead of Tokyo. It matches the answer under the earlier trimmed correction control. | 2,533 / 11 | 83.91 s |

The three new answers had no unsupported or outdated claims. Mia's full-pool request took **2.28×** as long as the add-only request in this run for the same answer and output token count. Absolute timings vary across runs, and the archived stock controls were recorded at different times.

[Verified receipts and source-based grades](../outputs/iteration64/verification-results.json) · [Receipt manifest](../outputs/iteration64/verification-answers/complete.json)

## Confirmed omissions

| Original omission | Stock input tokens | Token-based input tokens | Add-only input tokens | Reviewed missing originals recovered |
| --- | ---: | ---: | ---: | ---: |
| Lead-generation platform | 2,413 | 8,042 | 2,563 | 0/1 |
| Average dog-walk duration | 2,175 | 7,985 | 2,319 | 0/1 |
| Client uptime call | 2,268 | 8,064 | 2,438 | 0/1 |
| Lead-scoring project calendar | 2,272 | 8,025 | 2,424 | 0/1 |
| Potluck recommendation | 2,487 | 8,036 | 2,631 | 1/1 |
| Mia’s A-level subjects | 2,721 | 6,402 | 2,851 | 1/1 |
| Daughter’s birthday dish | 1,866 | 8,015 | 2,020 | 1/1 |
| Dev’s favorite vacation destination | 2,495 | 7,984 | 2,606 | 1/1 |
| Yoga registration time | 2,430 | 8,029 | 2,575 | 0/1 |
| Best time to visit SFMOMA | 2,459 | 8,011 | 2,710 | 2/2 |
| Kyoto instead of Tokyo | 2,393 | 8,001 | 2,533 | 1/1 |
| Dev’s hairstyle | 2,580 | 8,011 | 2,709 | 0/1 |

The 12 token-based contexts added **475 originals** in total, including **seven** reviewed missing originals, and retained every stock original. The remaining 468 additions include material of unreviewed usefulness. Only Mia’s complete discovered pool fit the window. Packing recovered the original account of the Kyoto switch, but it also added earlier Tokyo itinerary details. Its 8,001-token request differs from both archived Kyoto answer-verification contexts.

The yoga replay shows why capacity alone cannot solve this. At **8,029 tokens**, the context still omitted the user’s firsthand statement that the studio had switched the registration from 7 AM to 6 PM. It added an assistant’s “A 6 PM class sounds like a much better fit” and the user’s “I'll let you know how the 6 PM version goes,” both weaker than the explicit confirmation. The stock context plus the firsthand message fits at **2,575 tokens**. The dog-walk replay likewise added training-duration advice for Bucks without delivering the original that states the actual walking duration.

## Previously successful contexts

Among **44** sufficient and appropriate stock cases, the new limit changed **43** requests and added **1,469** originals. It removed two short original acknowledgments and lost **zero previously delivered reviewed necessary or essential-support originals**. Neither replay group gained a broken explicit reply dependency. These checks cover known support, and unreviewed background and extra turns may still affect answers.

The temporal review covers eight of these successes. All eight retained their reviewed current information. The gym-membership case newly restored the old statement, “I signed up for their ‘Basic’ plan for now,” alongside the later upgrade to Premium. This is a concrete regression risk in a question that stock answered correctly. The Q3 Refresh campaign replay added an assistant turn discussing broad West Coast targeting and Southwest fit alongside the later California-and-Arizona brief. No inference was run for either expanded request. Only the Sato nationality case reused an exact successful answer, because the requested input stayed identical.

## Local cost

The first replay tokenized the complete prompt at every fit check. A second replay cached exact token counts at Qwen’s JSON object boundaries and reproduced all 56 ordered original lists, complete-pool counts and request hashes. Each final count also matched a full prompt re-encode. These are local packing measurements using archived score channels. They exclude model response, initial indexing, score generation and tokenizer startup.

| Measurement | Median | P95 | Maximum |
| --- | ---: | ---: | ---: |
| Failure cases, A input tokens | 2,422 | 2,721 | 2,721 |
| Failure cases, B input tokens | 8,013 | 8,064 | 8,064 |
| Stock successes, A input tokens | 2,447 | 2,876 | 2,936 |
| Stock successes, B input tokens | 8,010 | 8,060 | 8,062 |
| Failure cases, A local packing | 2.6 ms | 4.5 ms | 4.5 ms |
| Failure cases, B local packing with cached counts | 49.7 ms | 221.5 ms | 221.5 ms |
| Stock successes, A local packing | 2.5 ms | 7.8 ms | 33.4 ms |
| Stock successes, B local packing with cached counts | 43.5 ms | 219.1 ms | 284.1 ms |

Whole-request counting took a median of **2.8 s** on failure cases and **2.6 s** on stock successes, with a worst case of **15.8 s**. Peak working set of the full study process was **300.7 MB** with whole-request counting and **300.2 MB** with cached counts. The process included the tokenizer, replay archives and reconstruction machinery. It exceeded the **250 MB** target and stayed below the **500 MB** ceiling. This measurement cannot establish steady-state production RAM. Qwen ran remotely and its RAM is outside these figures.

## Pending answer verification panel

Four additional requests isolate the main uncertainties. The panel reuses exact stock answers, both Mia results and the earlier Kyoto controls. It is saved for approval.

| Question | Proposed input | Input tokens | What it establishes |
| --- | --- | ---: | --- |
| Kyoto | Token-packed context | 8,001 | Whether naturally recovered correction survives added Tokyo itinerary material |
| Gym membership | Token-packed context | 8,056 | Whether reintroducing Basic harms the previously correct Premium answer |
| Yoga | Token-packed context | 8,029 | Whether indirect 6 PM references are enough to answer correctly |
| Yoga | Stock plus firsthand switch | 2,575 | Whether adding the exact omitted information corrects the answer by itself |

[Prepared requests](../outputs/iteration64/proposed-answer-panel.json)

## Decision

The 6,000-character limit contributes to real omissions. Using the model's full available capacity fixed Mia's answer and recovered known omissions in five more replayed contexts whose exact token-packed answers remain unverified. It also left six witnessed omissions unresolved and changed nearly every previously successful request. The added input and the verified reappearance of an outdated membership state are reasons to withhold adoption. The four proposed checks distinguish benefits from avoidable context interference before any decision to replace the packing budget.

Ruff, dependency checks and 14 existing assembly and correction tests passed.
