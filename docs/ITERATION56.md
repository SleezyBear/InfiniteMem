# Iteration 56 — Where retrieval scores lose necessary memories

**The clearest loss of information is in calibration.** Against the 430 higher-ranked direct seeds that actually used space before a missing target's offer, raw cosine favored the required original in 352 comparisons. Calibration tied the two semantic votes in 309 of those comparisons. Most of those ties crossed different bins, because the fitted table maps several bins to the same value. Raw cosine still preferred some wrong alternatives, and the ranking probes exposed losses on reviewed comparisons. The results do not establish a replacement scoring policy.

## Scope and exact replay

The audit covered all **33 remaining originals across 30 questions**. Twenty-eight were direct seeds and five were optional neighbours. The [case-by-case diagnosis](../outputs/iteration56/case-diagnoses.md) identifies every target, its rank, the earlier turn that exhausted its room, and the numerical scoring mechanism. The [scoring ledger](../outputs/iteration56/scoring-ledger.json) contains 5,425 fully scored source occurrences. Of those, 4,479 were in the Compression pools and 2,949 were direct seeds. It includes all ranked sources, including those below admission.

For each source the ledger preserves original text, role, sequence, timestamp and conversation, distinct raw and normalized BM25 scores, per-term SQLite BM25 contributions, anchor hits and vote eligibility, raw cosine, per-channel bin and vote, weight and effective weight, missing channels, final fusion, exact tie size and operational seed rank. It records the expansion offers and exact B/C/D packing events with content hashes checked against the Iteration 55 results. It also records delivery under unchanged Compression. Native source histories came from the previously scoped archives. The audit rebuilt only their lexical indexes and checked both the full BM25 list and each score's sum of term contributions against the archived originals. Semantic scores and anchors came from pinned traces.

The comparison units differ deliberately. There are **1,846** target versus higher-ranked seed pairs before packing. There are **430** pairs against higher-ranked seeds that actually entered the direct-first extension before the target's offer, excluding the protected A context. There is one exact fitted-to-unfittable crossover trigger per direct miss. Of the 430 prior consumer occurrences, 428 had no independent judgement, one was reviewed background and one explicitly irrelevant. “Rival” means a source competing for capacity. These counts cannot classify unreviewed sources as irrelevant.

## Exact failure mechanisms

| Mechanism | Pairs among all 1,846 higher-ranked seeds | Pairs among the 430 prior consumers | Targets affected among 28 | Decisive triggers among 28 |
| --- | ---: | ---: | ---: | ---: |
| A target cosine advantage disappeared within the same bin | 243 | 39 | 16 | 2 |
| A target cosine advantage disappeared across different bins with the same calibrated vote | 990 | 270 | 23 | 18 |
| Equal fusion put the earlier source sequence first | 587 | 141 | 13 | 11 |
| Unequal channel availability broke a tie on the channels both sources shared | 795 | 193 | 20 | 13 |
| Unequal channel availability overturned a target win on the shared calibrated votes | 86 | 36 | 6 | 1 |
| Fusion overcame at least one calibrated channel favoring the target | 153 | 43 | 8 | 1 |
| Rival had a stronger shared raw cosine | 460 | 78 | 20 | 7 |
| Rival had stronger shared raw BM25 | 352 | 57 | 6 | 3 |
| No shared raw channel strictly favored the target | 452 | 74 | 20 | 7 |

Mechanisms overlap. The target column counts distinct original targets against the 430 prior consumers. A source sequence is the archived insertion order. It does not always establish the chronology of events across conversations. The **587** earlier exact ties affected 24 of the 28 targets against the full higher-ranked set. Only one of all 1,846 rivals had a unique anchor when the target lacked one. No decisive comparison involved that advantage.

The scorer uses normalized lexical strength relative to the question's best raw BM25 match and raw cosine mapped onto a 0–1 axis. Twenty bins feed a fitted monotone table. Within-query lexical normalization is a monotone scale change and cannot by itself reverse the order of two BM25 matches. The selected bin and calibrated vote can change what that order means to fusion. Effective weights for a lexical-plus-semantic pair were **77.5% lexical and 22.5% semantic**. A semantic-only source received its entire semantic vote. The mean uses available signals, and even a small lexical match can help or hurt. The lexically matched floor of 0.109042 hurts a strong semantic vote. A lexical vote of 0.555009 helps the same semantic vote. Assigning all missing votes a low value created more demotions in this sample.

The exact same calibrated vote vector recurred in a different conversation among prior consumers for **27 of 28** misses. This counted 50 conversation/vector groups with 319 member occurrences. It shows how one archived score pattern can repeatedly spend capacity. Conversation membership alone conveys no judgement about which original should be removed.

### Why “I really love lungo” ranked 137th

The question “What drinks do I like?” produced exactly two lexical terms. Six history turns matched “drinks” and 65 matched “like”. The lungo turn matched neither and had no unique anchor. Its cosine **0.155437** fell in semantic bin 11, giving it the semantic-only fusion score **0.510665**. It had 25 strictly higher-fused seeds and 111 earlier-sequence seeds tied with it. The full tie contained 177 seeds.

Three turns from the same haircut conversation entered at ranks 14–16. Their only matched term was “like”, including “I don't like these haircuts :(”, “Sometimes it feels like nothing suitable exists”, and “I like the wolfcut.” The semantic scores ranged from **0.1015 to 0.1958**, but all received **0.510665**. Their normalized lexical scores were about **0.389–0.395**, giving the same lexical vote **0.555009** and fused score **0.545034**. One hair-preference statement already had higher raw cosine than the lungo preference, despite referring to another subject. Another had lower cosine, and calibration removed that distinction.

The decisive rank-20 turn was “Tell me about other trends and abbreviations like Y2K today.” Its full raw BM25 of **−3.066325** came from “like” alone. Its normalized lexical score was about **0.3770**. Its cosine **0.105279** was lower than the lungo turn's, yet both received the same semantic vote. The trends turn fused at **0.545034**. The eighth accepted direct offer moved the compact context plus the lungo unit from **5,914 to 6,024** characters. Removing “like” from lexical arithmetic moved the trends turn from 20th to 116th, and the lungo turn stayed 137th. Removing “drinks” instead moved the lungo turn to 172nd. “Like” demonstrably rewards the wrong use in this question. A single-term change could weaken that competitor while leaving the required turn too late.

This is a concrete subject-versus-preference failure, with a separate scoring effect from flattening the cosine difference. The aggregate does not establish a universal list of generic lexical terms. The ten decisive triggers with BM25 support had ten different largest contributing terms, including “like”, “about”, “any”, “call”, “time”, and “week”.

### When the signal itself points the wrong way

For Alex's current vacation, “I booked” the Rome flight had cosine **0.266436**, while the earlier request for Japan travel blogs had **0.292857**. Neither had a discriminating lexical or anchor vote. Both fused at **0.510665**, and the earlier Japan turn ranked first between them. Restoring raw cosine here would still favor Japan. The retrieval query refers to the updated decision, and the scores carry no representation of that change.

Similarly, the Cigna contract update scored **0.228974** versus **0.387380** for an earlier vendor-list answer mentioning UnitedHealthcare. Both shared the same semantic-only fusion value. The answer requires following the current coverage state. A tiebreak using existing cosine cannot supply that relationship.

A raw channel favored the target against at least one actual rival for every direct miss. For **20 of 28**, another actual rival still had no shared raw channel favoring the target. For **seven decisive comparisons**, there was no such channel. The remaining eight targets had some raw advantage against every actual direct rival. Different pairs can favor different channels. These are local comparisons and do not establish a single usable ranking that fixes eight questions.

## The five optional-only originals

All five were present as structural neighbours. None had an explicit operational reply dependency recording why it mattered. The annotation identifies the necessary content. It does not convert the neighbouring exchange into a mandatory packing unit.

| Required original | Signal and exclusion | Why the neighbouring episode matters |
| --- | --- | --- |
| Brand voice “aspirational but accessible” | Only “new” matched BM25. Normalized lexical 0.083969, cosine 0.365368. | The user sets the constraint for the ad copy. An adjacent assistant acknowledgement repeats the wording and did reach the context. |
| Impulse buying and budget pressure | Only “and” matched. Lexical 0.040229, cosine 0.190204. | A weeknight activity suggestion needs to account for the user's spending concern. Nearby replies acknowledge the concern without independently stating it. |
| LinkedIn-only professional networking | Only “and” matched. Lexical 0.044442, cosine 0.235106. | The user's decision constrains recommendations about following industry discussions. The neighbour asks a generic follow-up. |
| Enjoyed organizing nonprofit donor events | Only “and” matched. Lexical 0.057769, cosine 0.209764. | The prior success supplies the user's experience for personalized sales suggestions. The neighbour asks what they enjoyed. |
| Severe gluten intolerance | No BM25 or unique anchor. Cosine 0.086454 maps to 0.177201. | It is a dietary constraint on the lasagna recommendation. The neighbour acknowledges a dietary change. |

The first four all have lexical vote **0.109042**, semantic vote **0.510665**, no anchor and fusion **0.199383914**, just under **0.2**. Leaving out the weak lexical vote lifts those four specific sources above the cutoff. Applied to every identically eligible source in these 30 histories, the same diagnostic would add **211** pre-tail threshold crossings. Four are reviewed direct evidence and the other 207 are unreviewed. That is an admission effect, with no guarantee of delivery. Iterations 10–12 already identified the same weak-vote mechanism and documented the volume and packing consequences. The fifth optional source has no weak lexical vote to remove. Lowering its threshold to 0.177201 in that question would admit **73** additional scored sources before Compression's tail rule. None of the existing channels establishes a selective way to recover it.

## Diagnostic counterfactuals and trade-offs

All ordering comparisons held the actual direct-seed inventory fixed and used no packing variant. “Ahead of decisive rival” refers to the one candidate that caused the observed loss of fit. The order may also move other candidates into the same space. No count in the table is a recall gain.

| Diagnostic order | Target ranked earlier / later, out of 28 | Ahead of decisive rival | Other required originals moved later, of 15 | Reviewed required-vs-distractor wins gained / lost, of 30 |
| --- | ---: | ---: | ---: | ---: |
| Raw cosine within exact fused ties | 22 / 2 | 7 | 1 | 3 / 4 |
| Reverse source sequence within exact fused ties | 15 / 12 | 11 | 5 | 4 / 13 |
| Interpolate between adjacent calibration bin centres | 25 / 1 | 5 | 1 | 2 / 0 |
| Fill absent channel votes with their calibrated floor | 11 / 15 | 8 | 1 | 0 / 4 |
| Use only the calibrated semantic vote | 20 / 5 | 7 | 9 | 3 / 0 |
| Use only raw cosine | 27 / 1 | 21 | 1 | 4 / 5 |
| Use only normalized BM25 | 11 / 16 | 9 | 6 | 0 / 5 |

Among the 30 reviewed comparisons, 14 involved non-target required sources. Reversing the sequence tiebreak lost seven of those non-target wins, the floor diagnostic lost two and BM25-only lost three. The mirrored tiebreak isolates the effect of source order and demonstrates why preferring newer sources within every tie would be unsafe. Raw cosine recovered two non-target wins in that sparse subset, and lost five across all reviewed required originals. The interpolation diagnostic uses the existing calibration values at bin centres and clamps the endpoints. It smooths bin transitions while leaving flat regions flat. Its 25 improved absolute ranks led to only five decisive reversals. That gap is why the ordinal result does not support adopting it.

**The narrowest possible follow-up is a frozen, rank-only and then packed comparison of calibrated-score interpolation on a separate permitted archive.** This would isolate the effect of smoothing transitions between existing bin values while holding seed membership, fusion weights and the baseline context fixed. It differs from Iterations 14, 21 and 47's raw exact-tie variants, which reordered tied sources even on flat calibration plateaus. Require separate evidence gains and losses, support preservation and distractor outcomes before considering any retention. The small pool of reviewed negatives and the five decisive reversals leave the likely practical benefit uncertain.

The four weak-vote cases justify using the existing Iteration 12 comparison when an admission study needs a reference. They supply no case for another global threshold sweep. The old-versus-current cases, the gluten constraint and the decisively wrong raw preferences would require information about the answer-bearing premise, object or state. Iterations 17–28 already showed the limits of shallow subject matching and model scores on these distinctions. Iterations 41–44 exposed unreliable learned replacement decisions, and Iterations 46–49 exposed losses from contextual ties, joint selection, extraction and traversal. Iterations 53–55 showed that more capacity and earlier individual offers can deliver extra evidence while also delivering distractions or losing support. This diagnosis supplies evidence about which operation to measure. It does not justify reintroducing those policies or adding conversation or speaker balancing.

## Preserved attribution result

Iteration 55's **inline verified speaker** remains an experimental formatting candidate. Grounded complete answers improved **2/7 → 7/7** on the targeted panel. All five earlier failures were corrected and the two earlier successes were preserved. Median measured Qwen input decreased **175 → 167 tokens**. This addresses speaker metadata presentation, with no change to retrieval ordering. Broader answer quality remains unmeasured.

The audit used scoped Set A archives and did not open protected questions, labels or reserved families. It ran no embedding or answering inference, made no production changes and did not implement a replacement policy. The existing suite passed 178 tests. Two embedding-inference tests were deselected. Ruff and the dependency check passed.

[Full ranked scoring ledger](../outputs/iteration56/scoring-ledger.json) · [Per-original diagnosis](../outputs/iteration56/case-diagnoses.md) · [Counts and counterfactuals](../outputs/iteration56/summary.json) · [Inline attribution verification](ITERATION55_ANSWER_VERIFICATION.md)
