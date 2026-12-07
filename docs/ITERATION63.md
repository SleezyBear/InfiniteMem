# Iteration 63 — Answer checks and actual Qwen context capacity

**All 26 audited omissions fit in the actual Qwen window alongside the complete stock context and known support.** All 26 still exceeded the stock 6,000-character packing allowance. Complete discovered pools were a different result. Only one of the 12 pools that could be reconstructed fit the model window.

## The four approved requests

All four responses passed frozen model, request and receipt verification. The two single-removal calls reused the exact stock controls, so four new calls produced three paired comparisons. New and archived answers were reviewed by opaque card ID against the original evidence. The input counts below are the server's actual counts. Times are observed remote responses and were recorded across runs.

| Comparison | Stock → tested answer | Qwen input tokens, stock → tested | Remote seconds, stock → tested |
| --- | --- | ---: | ---: |
| Shared drive, stock → tentative | Wrong → **complete and grounded**. It distinguished the earlier Google Drive upload from the migration to Microsoft OneDrive. | 2,350 → 2,350 | 28.59 → 83.62 |
| Ethiopian Yirgacheffe, remove the business order-tracking turn | Wrong → **partial**. It named the beans but still denied that the record identifies a past purchase. | 2,516 → 2,384 | 85.15 → 84.76 |
| Hollywood Bowl, remove Dave's Boston comment | Wrong → wrong. It still declined to infer from Calvin's stated enjoyment of live audiences. | 1,990 → 1,886 | 60.67 → 61.25 |

This is **one complete, grounded gain and zero losses**. The OneDrive answer is worded less directly than “the drive is now on OneDrive,” but it names OneDrive as the newer host in contrast to the original upload. The earlier single-addition controls proved that particular turns could cause interference in small contexts. These removal controls show that deleting either turn alone does not fully repair the original larger context.

[Exact answers, grades and metrics](../outputs/iteration63/verification-results.json) · [Four verified receipts](../outputs/iteration63/verification-answers/complete.json)

## Verified token accounting

The loaded model was Qwen3.5-4B Q4_K_M with an **8,192-token** context and **128 reserved output tokens**, leaving **8,064 input tokens**. Complete input counts include the system instructions, question, stored originals and chat framing. The no-history requests for these same questions used 100–135 tokens, with a median of 106, for the instructions, question, empty history and framing. Those counts were not subtracted again when determining headroom.

The local counter read the installed Qwen GGUF vocabulary, token types, merge table and chat template metadata without loading its weights. It used the Qwen3.5 byte-level split and the text-only, reasoning-off branch of the template. The tokenizer and framing reproduced **all 1,017 archived Iteration 45 native input counts** and **all four new native input counts**, with no differences. The ledger records the local metadata digest. The Pavilion's model binary was not separately hashed. No character-to-token conversion was used. [llama.cpp Qwen vocabulary implementation](https://raw.githubusercontent.com/ggml-org/llama.cpp/master/src/llama-vocab.cpp) · [LM Studio prompt-token counting procedure](https://github.com/lmstudio-ai/docs/blob/main/1_python/4_tokenization/index.md)

| Capacity check | Result |
| --- | --- |
| Confirmed found-but-excluded answer failures audited | 26, comprising Iteration 59's 24 known selection failures and the two later exact discoveries |
| Actual stock Qwen input | 1,511–2,721 tokens, median 2,261 |
| Stock input headroom after reserving output | 5,343–6,553 tokens, median 5,803 |
| Stock plus reviewed missing originals and known support | **26/26 fit**, at 1,827–2,851 input tokens |
| Added token cost | 104–705 tokens |
| Smallest headroom remaining after addition | 5,213 input tokens |
| Complete discovered pool | **1 fit, 11 exceeded, 14 unknown** |
| Complete pool Qwen input where measurable | 6,402–66,611 tokens |
| Stock serializer after adding missing originals | 6,091–7,851 characters. All 26 exceed the existing 6,000-character limit. One also exceeds the separate 7,400-byte answering guard. |

Every add-only comparison retained every original that Compression delivered and added the reviewed necessary witness, known essential support and available mandatory reply ancestry. This does not establish that unreviewed helpful background is complete. Exact complete-pool replays reproduced the stock original list and archived candidate count on 12 questions. The remaining 14 lack a verified full candidate inventory in the authorized archives. Five add-only cases had more than one chronological placement permitted by the archived source order. Every permitted placement gave the same token count. Those cases have verified capacity counts, but no fabricated exact order or frozen request.

[Per-question actual headroom, counts, source IDs and scope limitations](../outputs/iteration63/capacity-ledger.json)

## What capacity can explain

The 6,000-character gate forced the omitted originals to compete for room, although the model window had enough space for the specific additions in all 26 cases. This separates a **packing-budget limitation** from a **model-window limitation**. It does not establish that a larger packed input will yield a correct answer. The OneDrive test improved at the same measured token count by changing the content. The coffee and Hollywood Bowl tests show that interference can persist after a single known distractor is removed.

Iteration 29's complete-collection condition gained two answers and lost three against Compression. Those collections were much smaller at the median than the exact full pools here. Iteration 38 found fitting reviewed witnesses without establishing a true capacity failure, and its qualified references still needed relevant support. Iteration 53 recovered evidence by reclaiming serialized space, while Iterations 54 and 58 showed that cheaper serialization and better evidence delivery do not guarantee grounded answer improvements. This study therefore sets aside cases where no full pool can fit and compares delivery on exact frozen contexts only. [Iteration 29](ITERATION29.md) · [Iteration 38](ITERATION38.md) · [Iteration 53](ITERATION53.md) · [Iteration 54](ITERATION54.md) · [Iteration 58 verification](ITERATION58_ANSWER_VERIFICATION.md)

## Smallest additional answer panel

**Two new requests** establish the first three-arm test, reusing Mia's archived stock answer. A **third request** checks a case whose complete pool cannot fit. The proposal makes no changes to the benchmark or operational limits.

| Case | Archived stock | Proposed evaluator-only context | Verified input tokens |
| --- | --- | --- | ---: |
| Mia's A-levels | Stock answer gives only Geography, 2,721 tokens | Keep stock and add the single omitted original listing all four subjects | 2,851 |
| Mia's A-levels | Same archived stock answer | Include all 49 original discovered candidates | 6,402 |
| Kyoto instead of Tokyo | Stock says both cities, 2,393 tokens | Keep stock and add the single firsthand Kyoto switch | 2,533 |

Mia's comparison can show whether allowing all candidates helps or causes interference after sufficient information is present. Kyoto tests whether additional room alone preserves the correction when all the earlier itinerary material remains. The successful Iteration 62 Kyoto request had displaced earlier material and is a useful comparison, but its complete request differs. These are mechanism tests on two selected questions. They cannot establish population-wide dominance. Full-pool inputs that exceed the actual model window were excluded from inference proposals. The 49-candidate Mia request fits the model but exceeds the frozen answering byte guard. It is packaged only as a future evaluator comparison.

[Three proposed requests, none executed](../outputs/iteration63/proposed-capacity-panel.json)
