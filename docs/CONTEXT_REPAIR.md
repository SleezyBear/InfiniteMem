# Non-destructive evidence repair

The add-only prototype preserved every original delivered by Compression. With actual input headroom, it recovered **one of 12 known omissions** and **none of three independent omissions**. All 15 repairs fit with the reviewed supporting originals. The preservation change solves the earlier displacement problem. It leaves the harder problem of identifying which missing information is worth adding.

## What changed

The experiment starts with the original ordered Compression context. It examines originals offered by the frozen Phase 2 constructor and the previous direct selector. Each decision runs the frozen next-evidence predictor against the context already assembled. Candidate additions need both a positive action over the learned stop action and corroboration from improved question-clause alignment, a source-grounded complement or update, or an explicit reply relationship. The typed relationship predictions are tentative. Exact duplicates with the same provenance are skipped. A selected original and its available native reply ancestors enter as one unit. The next decision sees all accepted additions. The routine never expels a stock original and never adds material to meet a target size.

The action-only comparator uses the frozen learned action and stop decision with the same add-only rule, preserving a direct comparison for the contribution checks. The evaluator-only ceiling checks the cheapest source-verified alternative that fits with Compression, including native reply closure and reviewed dependencies. It never exposes those witness identities to either selector.

The 6,000-character arm uses the original historical serialization. The two token arms use 8,064 verified Qwen request tokens, including instructions, framing and the question, with 128 tokens reserved for output. The headroom arm starts with character-budget Compression. The matched arm starts with Compression using the same 8,064-token input limit. Each final request count is checked with a full local re-encode. The answering model was never called.

Iteration 64’s capacity expansion recovered six of 12 reconstructable omissions but added hundreds of other originals. Iteration 65’s ordinary additive extension delivered no gains at the original character allowance, while its narrow correction offer helped yoga. This experiment keeps the existing constructor and tests whether a frozen model can choose context-dependent additions under real headroom while retaining every original. It does not repeat a general reorder or the earlier correction matcher.

## Context-only outcomes

The test covered 109 questions. All panels except the final 18 source-verified human–human conversations are exposed regressions. The fresh families and source sessions are disjoint from the earlier training, validation and test releases used by the frozen selector. Read the source-review ledger for the criteria behind the fresh questions. Evidence completeness is a source-based context outcome.

| Panel | Questions | Historical Compression complete | Primary headroom complete | Headroom-only ceiling gains | Matched token Compression complete | Primary matched complete |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Known archive | 46 | 34 | 35 | 12 | 40 | 40 |
| Previously unused natural repairs and controls | 18 | 14 | 14 | 4 | 18 | 18 |
| Previously observed wrong-conversation failures | 8 | 8 | 8 | 0 | 8 | 8 |
| Earlier direct-selector natural test | 19 | 18 | 18 | 1 | 19 | 19 |
| Fresh crowded natural conversations | 18 | 15 | 15 | 3 | 18 | 18 |

At the historical character allowance the primary repair made no additions anywhere. No missing complete witness could be inserted within that allowance while retaining every original. In the matched token comparison it added 15 originals, recovered no additional complete witness and lost none against the matched token baseline. Its six remaining archive omissions could no longer fit alongside the full token-budget stock context. The matched baseline already completed all four previously unused repairs and the three fresh omissions. Compression’s own repacking at the token budget omitted three character-stock originals across the full panel, with no loss of a complete verified witness. The repair itself kept every original of the baseline it was given.

With real headroom, all 34 previously sufficient archive contexts were preserved and all eight known wrong-conversation omissions were prevented. Four of those eight still received extra material. Nine of the 12 additions came from different conversations on the same article. No new explicit reply dependency broke. There were zero complete recoveries across the four previously unused repairs in the primary arm.

The primary repair added 195 originals across 29 archive questions, including one verified missing original. That additional source explains that logged LinkedIn leads count twice under the Q3 incentive. The archived context needed that exact rule as evidence for prioritizing the platform. The primary repair added no verified essential support on the panels.

## Why the other omissions survived

Every known missing witness was available in a constructor proposal. The cheapest annotated add-only contexts took **2,020–2,851 tokens** from historical stock. The entire union of candidate proposals would have taken **8,928–102,557 tokens**, depending on the question. After the primary selector ran, each of the 11 outstanding repairs would still fit, with its reviewed support, at **2,319–5,814 input tokens**.

Of the 13 missing reviewed originals in the 12 archive questions, seven scored above the frozen stop action at the initial state and six scored below it. Only two passed both the stop and contribution checks initially. The case ledger and the paired score probes identify different failure causes.

- **Yoga.** The firsthand statement that the studio moved the registration from 7 AM to 6 PM qualified as a grounded update. The learned action scored 0.69 logit points below stop even before anything was added. The model had a relationship signal and still declined the information.
- **Dev’s hairstyle.** The firsthand perm statement was above stop and had been selected by the preceding direct model. This contribution check did not recognize that the original supplies a distinct fact even alongside topical discussion of hair. The stock plus that original needed 2,709 tokens.
- **Birthday dish.** The needed original was initially eligible, ranked 196th among absent routed sources, and ended below stop after other additions. A pickled-zucchini recipe was among those additions. The reviewed dish original could still fit and the result would have needed 3,303 tokens.
- **Fresh Netflix example.** One speaker says they used Blockbuster. The other says “Me too” and describes excessive fees before subscribing to Netflix. Both originals were above stop. The contribution check declined both, and the missing antecedent and reason would have fit at 2,867 tokens. The registered supporting original matters even though both messages appear relevant in isolation.

The demonstrated deficiency is judging what a source adds relative to a crowded, partly sufficient context. Topical or clause alignment can be covered already while the answer-bearing fact, correction or antecedent is still absent. Lowering the stop requirement alone would leave the contribution errors and the many competing high-scoring originals. The trained weights were left intact.

## Added material and the action-only control

All **22** primary additions on the fresh panel were individually reviewed against the original conversation and question. None supplied relevant answer information or useful support for these questions. Eighteen came from other conversations. There were no direct factual contradictions in those 22, and the effect on answers is unknown. Examples include an ESPN broadcast graphic added to a question about somebody’s former sport and current viewing habits, Amazon shopping preferences added to a question about the speaker’s parents’ Alexa, and Wonder Woman history added to a question about dogs.

The action-only control recovered three archive questions, two of the four unused prior natural repairs, and all three fresh omissions. It added **4,028 originals** overall, including **736** in the 18 fresh questions. Those fresh additions included three verified support originals and two pre-registered competing experiences. One such addition supplied the first speaker’s basketball and football preferences for a question about the second speaker’s volleyball and baseball history. The final context still contained the correct originals, alongside a plausible attribution error. The median fresh input rose from **2,591 to 8,022 tokens** in this control. These recoveries establish that the scores sometimes surface needed information, alongside substantial off-target material. Safe selective repair remains unproven.

The complete review of primary fresh additions is in `source-review.json`. Other unjudged additions are kept as unjudged. Different-conversation provenance is recorded separately from source-reviewed irrelevance or contradiction.

## CPU and update measurements

Each resource row used seven requests without answering-model inference. The nearest-rank P95 equals the maximum at this sample size. The measured retrieval includes stock Compression, constructor proposals, frozen token interactions, add-only decisions and exact input counting. RAM is whole-process Windows peak working set in decimal MB.

| Initial history | Compression median | Complete median / P95 / max | Add decision median | Index | Append one | Peak |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 25,000 mixed | 240 ms | 407 / 652 / 652 ms | 4.1 ms | 27.3 s | 484 ms | 233.2 MB |
| 25,000 dense | 311 ms | 430 / 534 / 534 ms | 2.7 ms | 27.2 s | 398 ms | 233.2 MB |
| 2,500 unique mixed | 361 ms | 531 / 576 / 576 ms | 20.1 ms | 20.4 s | 453 ms | 232.2 MB |
| 2,500 unique dense | 35 ms | 158 / 497 / 497 ms | 3.4 ms | 24.4 s | 434 ms | 232.2 MB |

At 25,000 messages, the median paired increase over stock was 168 ms mixed and 120 ms dense. Tokenizer initialization caused the original loader to peak at up to 258.6 MB. Direct loading from a serialized tokenizer peaked higher, at 272.7 MB. The final profiled loader releases temporary vocabulary arrays earlier and exactly reproduced all 385 distinct checked input counts. Its worst complete process peak of 233.2 MB meets the 250 MB target and stays below the 500 MB ceiling.

The CPU provider exposed the newly appended correction in 28/28 requests without retraining. All 28 measured contexts contained it, already as stock evidence. It was retained in every repair. This demonstrates immediate availability and preservation on the update probe. It does not establish that this mechanism reliably recovers a correction that Compression missed, as the yoga case shows. All four scenarios passed the conversational-inference exclusion check. The 25,000-message synthetic histories reuse text across separate events. The largest unique-text profile used 2,500 originals.

## Verdict and verification

The implemented mechanism guarantees preservation of the supplied baseline when that baseline fits the actual capacity. It eliminates the prior selector’s destructive substitutions on this panel. The frozen evidence model and contribution checks fail the recovery and fresh-improvement gates. The gated headroom arm recovered one known omission while still introducing unrelated information. The action-only control’s gains came with thousands of additions and observed attribution risks.

Reproduction commands and the serving-shaped entry point are documented in `research/context_repair/README.md`. The frozen specification, per-case results, source review, score probes and resource measurements are under `outputs/context-selection-repair`. The 91 exposed baseline contexts exactly matched their previous original-ID receipts. All 39 preceding artifact pins and the four frozen selector weight files still verify. Twenty focused tests, Ruff and dependency checks passed. No answering-model requests or training runs occurred.
