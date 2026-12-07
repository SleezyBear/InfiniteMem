# Iteration 58 — Immediate fallback and readable serialization

Immediate fallback recovered additional registered evidence, but neither ordering passed the preservation gate. With ordinary ordering it gained three registered evidence groups across development and validation, lost zero groups and displaced one reviewed background turn. With semantic plateau ordering it recovered six more groups than plateau alone while displacing three reviewed background turns. The plateau version still lost two validation session hits and the LA Fitness cancellation compared with ordinary compact expansion. The refined serializer cut MiniLM token counts by about half against the original format on identical messages. The follow-up found that it did not preserve answer quality on the full-history probes.

## Verification of the two registered losses

Both losses remain in the registered results. RUMBA credits delivery by annotated session, while this audit examines the exact turns the reader received.

- **“What gemstones do I like?”** Ordinary compact delivered the user's question about a bracelet chain resembling fishing line and the assistant's “cord chain” or “figjam chain” explanation. Both are related jewellery discussion. Neither turn establishes a liked gemstone, supports the attribution of a gemstone preference or supplies useful background for answering this question. The plateau context instead added a question about prices, talk about Maya's friend's metal preferences and an assistant explanation about metal choices. The reference is moonstone (adularia), amethyst and garnet. The bracelet-session hit under ordinary compact did not support that answer. Immediate fallback with ordinary ordering added the user's original wording about preferring the name *adularia*, so it delivered a second registered session and a clue about one stone. The name preference alone does not establish the full requested set.
- **“How many brothers do I have?”** Ordinary compact delivered “What should I give my younger brother for finishing kindergarten?” and a separate original identifying Oleg as the user's brother and age 13. The first is genuine kinship evidence. It supplies the second distinguishable brother reference when read with the age information, although neither turn alone states the total. The plateau context dropped both and introduced a Murmansk birthday visit for an unnamed brother plus the assistant's response. A single unnamed birthday visit cannot distinguish the two brothers. The plateau retained a registered hit for Oleg's session through other material while removing the turn that explicitly identified him. Immediate fallback left both versions of this comparison unchanged at the group level.

[Exact messages, original memberships and registered outcomes](../outputs/iteration58/registered-loss-audit.json)

## Packing comparison

Every arm begins with all originals delivered by unchanged Compression. A uses ordinary compact expansion, B adds immediate fallback, C uses Iteration 57's frozen semantic plateau order and D combines that order with immediate fallback. B and D try the whole current bundle first. When that fails, they immediately offer the direct seed and its verified mandatory reply ancestry as one unit. The existing later seed, structural and graph passes still run. The same 6,000-character cap and 7,400-byte guard apply. Original text, source order, discovery, admission, scoring, candidate membership and production code were preserved. Both old controls reproduced archived source IDs, payload hashes and registered groups on all 121 questions.

Iteration 7 explored provenance packing as a different allocation strategy. Iteration 36 diagnosed an existing fallback whose local neighbours could be separated. Iteration 37 tried a whole local exchange at the later fallback stage and recovered three required originals while losing two. Iteration 55 offered all direct seeds before optional neighbours. Iteration 58 keeps each whole-bundle offer in its existing position and changes the timing of the direct unit only after that offer fails.

| Panel | Cases | A groups / complete | B groups / complete | C groups / complete | D groups / complete |
| --- | ---: | ---: | ---: | ---: | ---: |
| Diagnostic | 30 | 15 / 0 | 15 / 0 | 32 / 14 | 33 / 15 |
| Development | 53 | 77 / 43 | 78 / 44 | 82 / 47 | 83 / 48 |
| Validation | 38 | 47 / 32 | 49 / 32 | 46 / 32 | 50 / 34 |

| Matched comparison | Diagnostic required gains / losses | Development | Validation | Reviewed background lost across panels |
| --- | ---: | ---: | ---: | ---: |
| B vs A | 0 / 0 | 1 / 0 | 2 / 0 | 1 |
| D vs C | 1 / 0 | 1 / 0 | 4 / 0 | 3 |
| D vs A | 18 / 0 | 7 / 1 | 5 / 2 | 2 |

The last row also gained eight background occurrences, lost one reviewed essential-support original, added one reviewed dependency break and lost two reviewed direct originals. Each matched fallback comparison had zero reviewed direct losses, essential-support losses, new reviewed or native reply breaks and changes in explicitly labelled irrelevant originals. Unreviewed removals and additions remain unclassified. B changed 84 added and 84 displaced message occurrences. D relative to C changed 171 added and 170 displaced. Median validation context sizes for A/B/C/D were 5,988 / 5,985 / 5,982 / 5,981 characters. The experiment did not materially reduce context volume.

The background losses concerned a fish being about a year old (D vs C, development), a question about osteoarthritis treatment in the traumatologist history (D vs C, validation), and a backless top for a company party in the tattoo history (both matched fallback comparisons, validation). These are preserved as reviewed background regressions. The actual effect of losing them on the answers was unmeasured. On the 14 human–assistant development cases, immediate fallback left the group totals at 16 for the ordinary pair and 18 for the plateau pair. On 14 separated human–assistant validation cases all four arms delivered every registered group and completed every question.

### How often the original order wasted a fitting offer

An opportunity is an absent direct seed with its mandatory dependencies fitting at the time its whole bundle fails. A wasted offer is such a unit whose seed is absent from the final context after the normal fallback passes. Counts are case–seed occurrences. They say how often timing mattered and do not establish whether each seed was useful.

| Control | Feasible offers | Wasted offers | Questions with a wasted offer | Wasted seeds recovered by its immediate variant |
| --- | ---: | ---: | ---: | ---: |
| Ordinary compact | 880 | 801 | 65/121 | 76 |
| Semantic plateau | 774 | 715 | 84/121 | 141 |

Among the 33 diagnosed originals, ordinary compact had zero target seeds with this exact timing failure. Semantic plateau had two. The LinkedIn decision fit at 5,655 characters against a later 6,212-character offer, and D recovered it. The Friday PTO approval fit at 5,872 characters and later required 6,129, but earlier immediate additions still prevented D from recovering it. A/B delivered 0/28 diagnosed direct originals, C delivered 16/28 and D delivered 17/28. All four missed all five optional targets.

**Lungo.** The earlier 5,994-character opportunity belonged to Iteration 57's separate lexical-plus-plateau order. The first 6,253-character failed bundle there contained lungo as a neighbour. Lungo's own bundle also failed later at 6,467, while its direct unit still fit at 5,994. In the delayed seed pass it took 6,037. Replaying that archived order solely to test the diagnosis reproduced all three points. Immediate fallback admitted an earlier April coffee request, then later whole-bundle decisions changed. When the actual lungo seed arrived it required 6,034 characters and still missed. Under the two main immediate arms the seed required 6,068 and 6,005. The broader timing problem is real, and a local early offer cannot reserve room against other early offers.

**LA Fitness.** A and B kept the user's cancellation of the LA Fitness membership and new Phoenix Rock Gym membership. C and D kept the newer Phoenix membership and an older LA Fitness workout, while dropping “I cancelled my LA Fitness membership the same day.” The user’s old membership was established in A/B by the cancellation wording itself. D still introduced the previously identified reviewed dependency break. It did not correct the ordering that displaced the cancellation.

No variant passed the predeclared expansion gate. The evaluation stopped at the frozen panels, leaving 4,795 further cases in the 4,916-case authorized archive. Protected questions and reserved families were excluded.

[Paired outcomes and resources](../outputs/iteration58/summary.json) · [Case-level gains and losses](../outputs/iteration58/paired-evidence-changes.json) · [Lungo replay trace](../outputs/iteration58/lungo-diagnostic.json)

## Readable serialization

The refined format keeps a question and named JSON message objects. Each message shows role, original timestamp and verbatim text. Verified speakers appear inline as they did in the successful Iteration 55 attribution trial. Conversation blocks carry short local aliases, reusing a block's alias when the same conversation returns after another one. Only reply targets that need to be addressed visibly receive turn aliases. A trace outside the prompt retains full source IDs, original conversation IDs, model fields and original reply IDs. This keeps source order and supports tracing without displaying every opaque identifier or a timestamp lookup table.

| Format on the same 121 Compression contexts | Median characters | Median MiniLM tokens | Total MiniLM tokens | Fits both guards |
| --- | ---: | ---: | ---: | ---: |
| Original serializer | 5,943 | 2,599 | 306,580 | 121/121 |
| Iteration 53 compact | 3,231 | 968 | 124,098 | 121/121 |
| Refined named fields | 3,688 | 1,188 | 149,822 | 121/121 |

Refined reduced aggregate characters by **34.3%** and aggregate MiniLM tokens by **51.1%** against the original. It used **20.7%** more MiniLM tokens than compact. These are locally measured serialization counts, using the pinned MiniLM tokenizer as a proxy. They exclude Qwen's system prompt and chat framing. Round-trip checks verified text, order, roles, timestamps, conversation membership, replies and verified speakers. The 121-context comparison included 217 inline speaker attributions verified against source records. The separate attribution panel exercises known identities with the exact archived answering evidence.

The prepared panel requires **12 new Qwen calls on eight questions**, all within the same character and byte limits. Five slots cover earlier field-format regressions, five cover prior attribution failures and two are attribution successes. Each slot has verified original-format, compact and Iteration 55 response controls. The full-history field-format checks and short attribution checks should be reported separately when grading. The archived original-format comparison includes four requests over 6,000 characters in the answering-envelope serialization. These are historical controls. All proposed requests fit at most 3,518 characters/bytes and keep the archived generation settings. The separately approved verification completed all 12 calls.

[Serialization measurements](../outputs/iteration58/serialization.json) · [Prepared answering panel](../outputs/iteration58/proposed-answer-panel.json)

## Resource cost and disposition

Validation assembly medians for A/B/C/D were **3.38 / 3.61 / 2.92 / 3.02 ms**. B added **0.49 ms median, 4.77 ms P95 and 5.31 ms maximum** relative to its paired control. D added **0.45 ms median, 2.55 ms P95 and 2.86 ms maximum** relative to C. The replay used archived orders. Timing starts with the fixed candidate bundles and excludes retrieval, model/index initialization and result auditing. The offline packing process peaked at **239.7 MB** including the archive and audit state, below the 250 MB target and 500 MB ceiling. Peak incremental RAM by arm and end-to-end live retrieval latency were unmeasured.

Verification passed 181 tests, Ruff and the dependency check. Three parameterized test cases that would perform real embedding inference were excluded.

Keep ordinary packing as the reference. Immediate fallback recovers some genuine late omissions, but it can still crowd out other useful information. The remaining affirmative result is a readable, smaller prompt representation. The follow-up did not support advancing this serializer as a general replacement.

[Completed answer verification](ITERATION58_ANSWER_VERIFICATION.md)
