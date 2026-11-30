# Iteration 10 — Unified retrieval selectivity diagnosis

## Scope and frozen inputs

This diagnostic phase examines the individual-message unified configuration from Iteration 9. The evaluator uses the frozen calibrated-weighted scoring rule and its production-independent cutoff of `0.2`. The two-seed BM25 default and whole-bundle assembly remain the production path.

The replay takes its Set A inventory, case identities and evidence labels from the frozen Checkpoint 2 protocol and original history builders. It verifies all five published population pins, the Checkpoint 2 and Iteration 9 protocol ancestry, the Iteration 9 selection and fusion-amendment pins, each archived candidate trace hash, the contextual receipt identity, and each principal receipt identity. The historical failure-analysis command is unnecessary here because these inputs independently supply its relevant evidence and score channels. Its original ciphertext verification requirement is preserved.

The original Set B ciphertext inventory digest is `3a14f665bafe6af36636f2ea87ed871d8812a3e0d6da10a6fc074e1e884ccaad`. The reconstructed inventory has its own independently verified digest `c2994f81446d93da2c8ec93f6ab861f2599f5cdcc23f9d4cecbfc7d846f271d3`. The new check reads envelope headers, opaque receipts, and ciphertext SHA-256 values. It never decrypts or evaluates Set B.

## Method

- Reuse the archived BM25 scores, literal anchors, and semantic scores for original messages. The contextual-channel receipts are checked for ancestry and scope. Their projected scores are outside this individual-message configuration.
- Rebuild each Set A history and its association graph once in a scratch store. This graph-only replay requires no embedding inference. The operational replay checks seed count and direct evidence groups, graph saturation, unique pre-packing and packed source counts, group hits, class summaries, sizes, and broken dependencies against the corresponding Iteration 9 receipt.
- Count structural additions by explicit reply and before/after adjacency. A source already present as a seed or through an earlier expansion is an overlapping path. Per-reason unique counts can overlap each other. Graph-only additions are sources outside the direct and structural union.
- The theoretical diagnostic uses every prefix ending at a whole fused-score tie, including empty admission. Within a tie, the frozen sequence tie-break determines processing order. Labels determine which thresholds satisfy the evaluator objective. They never determine candidate order or break a tie.
- A feasible prefix hits every annotated evidence group and preserves annotated child–parent dependencies for included children. A group can have alternative supporting sources. RUMBA uses annotated sessions, while LUFY and ConvoMem use original turn annotations. Unannotated external history is not a negative relevance label.
- Structural reach accumulates with each prefix. The graph adds the first eligible edge target outside the structural union, in frozen seed and edge order. When that target changes, the earlier target has entered the structural union. The single-addition rule lets the evaluator advance through the graph choices without redoing encoding or rebuilding the database for each cutoff.
- The ceiling is defined before packing. The report separately measures the existing 6,000-character assembler at the operational prefix and the first dependency-valid complete prefix, or at the earliest best feasible fallback. Large histories and unresolved crowding cases also use sampled tie-respecting volume points. Packing can change as the prefix grows. The sampled packing results do not prove an optimal packing cutoff.
- Within-query AUC gives one half credit for ties and compares annotated source alternatives with explicitly irrelevant sources. The strict no-memory comparison uses positive synthetic queries of the same observed history lengths. Matched score deltas join the same required original-message ID across variants.

### Frozen score definition

BM25 uses the negated archive rank score divided by the best negated BM25 score for the query. A unique literal-anchor match contributes 1. Cosine uses the original best span score, mapped from `[-1,1]` to `[0,1]` for binning. All channels use the frozen 20-bin calibration. Each bin starts with 0.05 positive and 0.05 negative pseudocounts, and adjacent inversions are pooled until the fitted values are monotone.

The frozen score is the sum of weight times calibrated vote divided by the sum of weights, both over the channels available for that source. The frozen reliability weight is 0.05 plus the nonnegative difference between the mean calibrated votes for labelled positive and negative development sources. The weights are **0.288684 BM25**, **0.050000 anchors**, and **0.083784 semantic**. A present low vote participates. A source missing every channel receives no fused score. The operational rule is a scalar cutoff at 0.2, ordered by descending score and ascending original sequence.

This rule has large score plateaus. The lowest two relative BM25 bins both vote 0.109042. Semantic bins 0–10 vote 0.177201 and bins 11–14 vote 0.510665. A source with the latter semantic vote alone clears the operating cutoff. With the low BM25 vote also present, its weighted mean is about **0.19938**. This is a property of the frozen rule, and whether it explains any observed miss is checked against the case receipts.
## Synthetic admission, expansion, and the large-history ceiling

All **4,699 synthetic cases** reproduced their Iteration 9 operational receipts. Of **1,969,243** eligible source occurrences, BM25 scored **219,964**, unique literal anchors signalled **303**, and cosine scored **1,969,243**. All eligible occurrences received a fused score.

The cutoff admitted **1,007,661** direct sources, of which **987,493** were explicitly irrelevant. It admitted **920,675** sources with only a semantic vote. Structural expansion added **531,716** distinct sources, **531,270** explicitly irrelevant. Association graph expansion added **zero** synthetic sources. The combined volume was **1,539,377**, of which **52,035** survived packing. There were **1,187,035** overlapping paths among **1,718,751** emitted expansion links, counting paths to already-admitted sources as well as repeated targets. Before/after adjacency accounted for almost all new-source reach. Explicit replies reached 206 nonseed sources before cross-reason deduplication.

Direct seeds hit **20,154** of **20,599** groups. Structural expansion recovered another **444**, yielding **20,598**, and packing retained **20,480**. At the earliest dependency-valid full-recall prefix per case, all **4,070** evidence-bearing cases were feasible with **20,189** seeds and **27,953** expanded sources pooled. Packing those prefixes preserved **20,588/20,599** groups, with complete packed recall and dependencies in **4,060/4,070** cases. The earliest full-recall prefix was smaller than the operational prefix on **3,398** cases, equal on **671**, and larger on **one**. Across synthetic queries generally, some short evidence-rich cases still need much of their history. **409** cases needed at least 90% direct admission under whole ties.

### All 51 matched large histories

Each row uses the same 51 families and the same 196 required groups. Per-family details for all three sizes are in `outputs/iteration10/large-history-families.json`.

| Messages per case | Eligible | Direct | Structural additions | Graph additions | Expanded | Packed | Direct / expanded / packed hits | Minimum direct / expanded |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| 250 | 12,750 | 7,104 | 3,535 | 0 | 10,639 | 1,126 | 190 / 196 / 191 | 172 / 212 |
| 2,500 | 127,500 | 70,295 | 35,780 | 0 | 106,075 | 1,126 | 190 / 196 / 191 | 172 / 212 |
| 25,000 | 1,275,000 | 702,170 | 358,281 | 0 | 1,060,451 | 1,126 | 190 / 196 / 191 | 172 / 212 |

At 25,000 messages, **29/51** histories expanded to the entire history and **8/51** directly admitted all 25,000. Operational direct counts had median/P95/max **12,506 / 25,000 / 25,000**. The exact minimum direct counts had **2 / 9.5 / 12** and the minimum expanded counts **3 / 10.5 / 12**. All **196** required groups packed successfully at the per-case minima for each history size.

Of the 702,170 direct admissions at 25,000, **701,981** were semantic-only and **701,980** were explicitly irrelevant. A higher common score threshold exists in this controlled cohort. As a post hoc diagnostic, the smallest of the 51 per-case full-recall thresholds retains **181** seeds and **212** expanded sources pooled, still recovering all 196 groups. By comparison, including the exact semantic-only plateau at **0.5106647885939252** admits **702,170** seeds. Excluding that plateau while retaining the higher scores admits **189** seeds and reaches the same 212 sources. This resolves the large-history failure in the frozen examples as an operational admission problem magnified by adjacency. It does not establish a transferable operating threshold.

### Matched score discrimination

From 250 to 25,000 messages, **all 196** matched required-source fused scores and raw cosine scores stayed identical. Relative BM25 changed for **127/174** paired required sources with a lexical signal, while the query maximum raw BM25 strength rose by a median factor of **1.97**. The calibrated bins absorbed the lexical changes in this cohort. Median within-query AUC was **1.0** at all three sizes and the median difference was **zero**. The median largest exactly equal-scored irrelevant group grew from **185** to **1,873** to **18,748** sources, with a maximum of **24,999** at 25,000. The growth failure is therefore predominantly the multiplication of eligible irrelevant sources on score plateaus.

The crowding variants do change required-source scores. With 500 similar distractors added, **261/1,523** matched required-source fused scores changed and **161** fell. Relative BM25 changed in **1,224/1,400** available pairs, and cosine changed in **737/1,523**. With 500 unrelated distractors, **173/1,517** fused scores changed and **28** fell. Both comparisons kept the median change at zero, and neither reduced pre-packing group hits for any matched case. Each had at least one case with a packing loss. Baseline AUC is noisy on the small base histories, so positive median AUC changes in these comparisons do not establish better precision in the larger candidate sets.

Among required synthetic source occurrences, **445** scored below 0.2. Every available vote was below cutoff for **348**. In the other **97**, a qualifying semantic vote was pulled below cutoff by a weak BM25 vote. Most of these source occurrences have a reachable alternative or structural support. One caused the observed group loss below.

### Recall versus candidate volume

The volume fractions in this table are evaluator-only bounds on each case's scored population. Admission rounds down to the last whole tie group. The exact score, recall and expansion row for every admissible tie boundary is retained in the case receipts.

| Fraction of scored sources | Synthetic direct | Synthetic expanded | Synthetic pre-packing hits / 20,599 | 25,000-source direct | 25,000-source expanded | 25,000-source packed hits / 196 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1% | 2,477 | 3,450 | 3,213 | 191 | 215 | 196 |
| 5% | 6,185 | 7,528 | 7,102 | 191 | 215 | 196 |
| 10% | 8,684 | 10,320 | 9,776 | 191 | 215 | 196 |
| 25% | 11,856 | 14,573 | 12,643 | 191 | 215 | 196 |
| 50% | 176,144 | 442,991 | 16,130 | 108,516 | 285,588 | 195 |
| 75% | 448,482 | 890,175 | 18,003 | 295,983 | 585,537 | 192 |
| 100% | 1,967,056 | 1,967,056 | 20,599 | 1,275,000 | 1,275,000 | 191 |

The synthetic volume curve includes only evidence-bearing queries. The 25,000-message cohort recovers **196/196** before packing at every listed point. There were zero decreasing pre-packing hit steps across synthetic prefixes. Five 25,000-message cases showed lower packed recall at a larger sampled prefix. Across all synthetic cases, **109** showed a drop between measured packing points.

### Synthetic pre-packing loss and unresolved crowding

**`1199dd18e6a2ed6714623d453840fde8 / paraphrase-0`, group 0.** The only supporting record was scored and ranked second. Its cosine was **0.269001** and calibrated semantic vote **0.510665**. A nearly zero relative BM25 value, **0.000000979**, supplied the heavily weighted vote **0.109042**, yielding **0.1993839143**. The operational cutoff admitted **1** source and expanded to **2**, without the required parent. The first whole-tie prefix to recover the group and satisfy the dependency admitted **3** and expanded to **3**. The existing assembler then packed all three groups. This is a fusion-to-admission failure.

All five original crowding cases that remained unresolved at the operational setting contained the missing group before packing. The table gives the missing group's supporting-source rank and the measured packed outcomes at the operational and earliest full-recall prefixes.

| Family in the similar-500 variant | Group | Supporting source rank | Operational seeds / expanded | Operational packed hits | Packed hits at earliest full-recall prefix |
| --- | ---: | ---: | --- | --- | --- |
| `1e005c8168835867dc719247dc90afb8` | 0 | 127 | 127 / 314 | 0/1 | 1/1 |
| `33907d4682533418e51222ed72d1eecb` | 0 | 509 | 259 / 509 | 7/8 | 8/8 |
| `pump-calibration` | 0 | 503 | 504 / 504 | 0/1 | 0/1 |
| `565e24f6e5e0c4ac5664a3977fb83680` | 1 | 137 | 137 / 324 | 11/12 | 12/12 |
| `27df5b278d10e5f574d700631f564ad1` | 0 | 506 | 255 / 443 | 4/5 | 5/5 |

The two low-score supports ranked 509 and 506 were available through structural reach at the operational cutoff. The `pump-calibration` reason shares a large admitted semantic score plateau. Its earliest complete pre-packing prefix still crowds out the sole required group in the 6,000-character assembler. The observed difficulty there is ordering within a tie and the resulting packing, even though other large histories had strong separation.

## Strict no-memory activation

All **333/333** strict families activated memory. From **1,299** eligible occurrences, **651** were directly admitted, **348** distinct sources were added by adjacency, and **999** were packed. Every selected source was labelled irrelevant. The median/P95/max direct counts were **2 / 2 / 3** and the corresponding expanded counts were **3 / 3 / 3**. The association graph added zero sources. Before-adjacency reached 320 unique extra sources and after-adjacency reached 28.

Of the direct admissions, **348** had BM25 and semantic votes, **300** also had a unique anchor, and **3** had only a semantic vote. A lexical match is therefore characteristic of most admitted sources in the strict cohort, while semantic-only admission also occurs. Anchors were never the sole signal for these admissions.

Among 336 evidence-bearing synthetic queries with the same three- or four-message history lengths, the top-score median was **0.635501**, versus **0.627954** for the strict cohort. Both had the same maximum and P95 of **0.635501**. A length-matched case-level top-score rank comparison yielded AUC **0.845** on these frozen fixtures. It indicates some separation within this particular cohort, with overlapping high-score plateaus. It does not establish a clean rejection threshold. The short histories and shared scenario families limit generalization to implicit references and longer histories.
## Five external pre-packing losses

All five lost units had eligible support in the original archive and at least one scored supporting source. None had operational structural or graph reach. The table identifies each query by its full variant ID. The Set A exception artifact carries the family and per-support sequence, rank, raw score and calibrated votes.

| Corpus and case | Group | Verified source of the miss | Operational seeds / expanded | First recovery seeds / expanded (increase) | Packed groups at recovery |
| --- | ---: | --- | --- | --- | ---: |
| RUMBA `7f6d0a3ed18c58879fc40672b4891fa9` | 1 | Four support turns had only cosine. All fused to the low **0.177201** semantic plateau. | 86 / 158 | 280 / 280 (+194 / +122) | 0/3 |
| RUMBA `cc6e45c51bf3c5cf7cc2b32b2db9b943` | 0 | Four supports scored. Three strong semantic votes were diluted by weak relative BM25, yielding **0.199384**. The fourth had both votes low and scored **0.124374**. | 112 / 214 | 189 / 280 (+77 / +66) | 0/2 |
| LUFY `8628871bbdacecc34ee387af2391820a` | 0 | The sole support had cosine **0.415859** and relative BM25 **0.052835**. The weighted fusion landed at **0.199384**. | 30 / 62 | 84 / 125 (+54 / +63) | 0/1 |
| ConvoMem `0ec1b2a630a0c3381fad3afa5c3701e3` | 1 | The sole support had cosine **0.244567** and relative BM25 **0.018345**, fusing to **0.199384**. | 76 / 126 | 107 / 144 (+31 / +18) | 1/2 |
| ConvoMem `09d4a4569f06f07c50d7a2936397623f` | 1 | The sole support had cosine **0.255996** and relative BM25 **0.027392**, fusing to **0.199384**. | 43 / 95 | 62 / 120 (+19 / +25) | 1/2 |

Four of the five external losses share the synthetic loss's weak-BM25 fusion failure. The remaining RUMBA miss is a low-semantic-calibration case without lexical or anchor support. The frozen ranking recovers all five pre-packing at the listed tie boundaries. The operational expansion path cannot compensate at the existing threshold. The 6,000-character packing stage remains a separate constraint even after the supporting sources become available.
## Full Set A coverage and selectivity ceiling

All **6,090** cases passed the operational parity checks. Across the four corpora, the operational cutoff admitted **1,148,221** sources. Structural expansion added **616,918** and the graph contributed **1,284**, for **1,766,423** expanded source occurrences. Expansion recovered **476** groups unavailable from the seeds, all through structural relationships. The added provisional graph continuations recovered no unique required group at this operating point. Suppressing structural expansion indiscriminately would sacrifice measured recall.

| Corpus | Cases | Eligible and fused scored | BM25 signals | Anchor signals | Semantic signals | Direct | Structural extras | Graph extras | Expanded | Packed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Synthetic | 4,699 | 1,969,243 | 219,964 | 303 | 1,969,243 | 1,007,661 | 531,716 | 0 | 1,539,377 | 52,035 |
| RUMBA | 547 | 256,208 | 43,766 | 33 | 256,208 | 89,474 | 58,308 | 533 | 148,315 | 4,811 |
| LUFY | 344 | 22,068 | 11,017 | 22 | 22,068 | 9,410 | 6,727 | 277 | 16,414 | 6,667 |
| ConvoMem | 500 | 77,514 | 24,239 | 31 | 77,514 | 41,676 | 20,167 | 474 | 62,317 | 8,748 |

RUMBA, LUFY and ConvoMem had **101,453**, **11,833** and **61,327** overlapping expansion paths respectively. Their operational group hits at direct / expanded / packed stages were **801 / 801 / 629**, **343 / 359 / 324**, and **667 / 683 / 544**. The negative-label analysis is confined to explicit annotations. External expanded volumes measure breadth, not false-positive counts.

| Corpus or cohort | Positives with a feasible prefix | Pooled minimum direct / expanded | Minimum direct median / P95 / max | Minimum expanded median / P95 / max | Packed groups at minimum |
| --- | ---: | --- | --- | --- | --- |
| Synthetic | 4,070/4,070 | 20,189 / 27,953 | 3 / 11 / 503 | 5 / 12 / 504 | 20,588/20,599 |
| RUMBA | 547/547 | 11,013 / 21,087 | 5 / 109.5 / 518 | 11 / 190.1 / 808 | 629/803 |
| LUFY | 344/344 | 1,674 / 3,887 | 2 / 18.85 / 84 | 6 / 40 / 125 | 338/360 |
| ConvoMem | 500/500 | 7,626 / 15,608 | 5 / 75 / 159 | 15 / 121.1 / 229 | 562/685 |
| Nested growth | 253/253 | 944 / 1,194 | 2 / 11 / 12 | 3 / 12 / 12 | 1,128/1,128 |
| Crowd variants | 2,388/2,388 | 13,225 / 19,132 | 3 / 11 / 503 | 5 / 12 / 504 | 12,151/12,160 |

Nested-growth and crowding rows are synthetic subsets. The 253 nested cases cover 101 matched families. The crowding row covers the 2,388 matched distractor variants. The paired comparisons include all 300 applicable similar-500 families and 297 unrelated-500 families, matched to their base. Their operational expanded and packed hits were **1,128 and 1,107** for growth and **12,160 and 12,065** for crowding.

Every evidence-bearing query had a feasible pre-packing prefix. The pooled per-case ceiling recovered **22,447/22,447** groups across **5,461** queries with **40,502** seeds and **68,535** expansions including seeds. Packing at those minima lost **330** groups. The common-cutoff analysis gives a different answer. The highest single scalar cutoff that preserves full pre-packing recall and dependencies across these queries is **0.1772012986956693**. At that point it needs **2,304,908** direct and **2,321,063** expanded sources, roughly the entire eligible pool for those queries. Any higher common cutoff misses at least one required group. This makes global threshold calibration alone insufficient for simultaneously attaining full recall and strong selectivity. In particular, shrinking the controlled large-history cohort's volume with its own oracle threshold does not transfer to the RUMBA semantic-only miss.

RUMBA also has an individually hard case that needs all **280** ranked sources. The largest minimum direct count across RUMBA is **518**, and across labelled crowd variants it is **503**. At the tie entering a minimum complete prefix, the P95 tie sizes are **93** for RUMBA, **15.85** for LUFY and **46.05** for ConvoMem. This tail is a real limitation of ranking resolution even with per-query oracle cutoffs. The full candidate-volume and score-cutoff curves by corpus are saved in `outputs/iteration10/summary.json`.

The targeted ConvoMem packing checks confirmed that the newly available group 1 is still omitted at both recovery prefixes. The group packed in each case remains group 0. Thus none of the five external groups recovered before packing is packed at its case's first complete prefix. These outcomes are recorded in `outputs/iteration10/exception-packing.json`.

### Context-dependent evidence and strict activation

The historical-reason stratum had **4,574/4,721** direct group hits and needed structural reach for **147**. The direct-evidence stratum had **3,351/3,359** direct hits and needed expansion for **8**. Proposals had **4,458/4,514** direct hits, **55** recoveries via expansion, and the one remaining synthetic pre-packing miss. Median annotated source AUC was **0.977** for historical reasons and **1.0** for direct and proposal strata. This shows greater structural dependence for reasons and proposals in these fixtures. It does not isolate contextual interpretation from other differences in their histories, labels or group counts.

For all **333** strict queries, at least one original BM25 vote and at least one original semantic vote individually met the operating score. All 333 had an admitted source with both signals, and 300 also had an admitted source with an anchor. Three queries admitted an additional source without BM25. This explains why the topical signal is pervasive without making it the only path to admission. Raising a global maximum-score condition to suppress the shared high plateau would also suppress evidence-bearing controls.

Across the evidence-bearing corpora, the counts of labelled supporting source occurrences with a qualifying semantic vote that fell below the fused cutoff upon adding weak BM25 were **97 synthetic**, **163 RUMBA**, **9 LUFY**, and **11 ConvoMem**. These counts are source occurrences and include RUMBA's within-session alternatives. Within synthetic cases with both relevant and irrelevant labels, median AUC was **0.999**, but P05 was **0.0625**, and score ranges intersected in **1,361/2,947** cases. The aggregate median therefore hides the ranking-discrimination tail.

## Resource measurements and reproducibility

The serial parity run produced **6,090** compact receipts. Synthetic cases took **852.80 s** summed per-case wall time. RUMBA, LUFY and ConvoMem took **121.38 s**, **26.71 s** and **91.35 s** respectively within per-case timing. The external worker took **303.81 s** including history iteration, validation, and I/O. Wall time from initial full launch to the final diagnostic receipt was about **22 minutes**, including the resume gap. The first launch completed the synthetic track and stopped on an external plan entry that lacked synthetic tags. The fix only defaulted that metadata field for external entries. The resume authenticated all 4,699 saved synthetic receipts against the compatible predecessor and ran the remaining 1,391 cases. No synthetic parity work was repeated in the resume.

| Measurement | Median / P95 / max |
| --- | --- |
| Synthetic graph preparation | 3.86 / 32.55 / 4,495.68 ms |
| Synthetic operational expansion | 1.00 / 37.71 / 3,203.83 ms |
| Graph preparation at 25,000 messages | 3,047.05 / 4,003.85 / 4,495.68 ms |
| Operational expansion at 25,000 messages | 1,495.34 / 2,946.14 / 3,203.83 ms |
| RUMBA graph preparation | 47.33 / 76.74 / 118.21 ms |
| LUFY graph preparation | 5.41 / 10.25 / 14.23 ms |
| ConvoMem graph preparation | 13.24 / 29.00 / 63.62 ms |

The pinned reconstruction's fresh full retrieval-engine profile measured **243.13 decimal MB** peak working set, below the **250 MB** target and **500 MB** ceiling. The diagnosis reused that engine measurement because it did not rerun scoring inference. Its separate measured peaks were **150.85 MB** for the resumed external harness, **151.19 MB** for a targeted fresh 25,000-source diagnostic process, and **136.86 MB** for summary aggregation. The initial synthetic process exited before its overall peak could be recorded. The targeted measurement is a representative replay rather than that missing process-wide peak. Aggregation took **15.67 s** before writing.

The diagnostic case receipts occupy **18,527,787 bytes**. Rounded with the summary and result JSON files, the retained diagnostic data are about **19.04 MB** plus logs. An observed 30-second scratch sample reached **7,271,944 bytes**. The existing **199,048,664 bytes** of compressed Checkpoint 2 traces were read in place. The scratch figures are sampled, and the pipeline needs space for one graph store and its SQLite companion files in addition to retained output.

Run from the repository root under the normal Windows profile with the reconstructed inputs in their original paths. If the checkout converted the starter fixture to CRLF, the diagnostic authenticates the canonical copy retained at `outputs/setup/source-e53d398/tests/fixtures/iteration8/scenarios.jsonl`. The run resumes by matching case identity and evaluator signatures.

```powershell
$python = '.\.venv\Scripts\python.exe'
$git = 'C:\Program Files\Git\cmd\git.exe'
& $python -m llm_memory_lab.iteration10 verify-seal
& $python -m llm_memory_lab.iteration10 run
& $python -m llm_memory_lab.iteration10_report --profile-synthetic
& $python -m llm_memory_lab.iteration10_report
& $python -m llm_memory_lab.iteration10_report --confirm-external-packing
& $python -m pytest --basetemp outputs/iteration10/verification/pytest-tmp
& $python -m ruff check
& $python -m ruff format --check
& $python -m pip check
& $git diff --check
& $git diff --cached --name-only
& $git ls-files --cached --ignored --exclude-standard
& $git ls-files -- outputs/ datasets/ data/
& $git check-ignore -v -- outputs/iteration10/summary.json
```

Four tests cover whole ties, dependencies, graph target replacement, randomized exact-prefix parity, and matches to the frozen graph extender. All **85** tests passed. Ruff lint and format, dependency verification, and Git hygiene checks passed. The non-decrypting reconstructed seal check verified **5,406** envelopes.

## Recommendation and limits

**Admit more selectively and test the weak-vote fusion failure first.** The controlled growth results make the semantic-only plateau at the operating cutoff the largest measured driver of volume. The five weak-lexical misses and the high common-cutoff volume show why a single replacement global threshold is not enough. The remaining failures combine admission calibration, ranking discrimination in specific tied or weak-signal cases, and packing. Candidate discovery recovered the necessary signal in every individually investigated lost group. Provisional associations contributed negligible volume and no unique group at the operational point.

| Candidate follow-up | Measured problem and expected cost | Recall risk and evaluation |
| --- | --- | --- |
| Admission calibration | A repeated semantic plateau directly admitted 701,981 occurrences in the 25,000-message cohort. Test whether an observable score-distribution signal generalizes as a calibration feature. It can be computed from existing scores with no extra embeddings. | Low-score legitimate cases may resemble distractor plateaus. Separate development and validation by family, compare all size strata and corpora, and require complete pre-packing group and dependency recall before accepting lower volume. Keep the per-case oracle as a reporting reference. |
| Fusion and score resolution | Five observed group losses and 280 below-cutoff labelled source occurrences show that a weak BM25 hit can suppress a qualifying semantic vote. Compare handling of weak versus missing votes and of existing raw distinctions within a calibrated plateau. This can reuse the original channels, with a linear vote pass and ranking at the existing sort scale. | Extra semantic admission can recreate the volume problem, and raw distinctions may be noise. Measure recovery of the six losses, admission of annotated distractors, matched large-history ceilings, and tail recall on unrelated validation families. |
| Expansion and packing | Adjacency added 616,918 occurrences and recovered 476 groups. Repeated structural targets and within-tie packing are major secondary issues. The association graph adds at most one unique source. Keep graph changes low priority and measure structural or packing alternatives separately from admission. | Structural neighbors often supply missing required evidence. Preserve dependencies and source provenance. Test packing with the same admitted and expanded sets first, including the five residual crowding cases and long histories. Report runtime and retention at 6,000 characters. |
| Candidate discovery | All six lost groups had scored support, and every evidence-bearing query had a feasible full-recall prefix. A wider discovery path has limited justification here and could add scoring and indexing cost. | Before any discovery change, require an independently observed group with no reachable support in the current scored inventory, then isolate that recall gap from downstream admission and packing. |

The next experiment should compare admission calibration and the weak-vote fusion ablation separately on the frozen Set A development families. Freeze the evaluation plan and decision rules before using held-out families. Report paired recall and dependency losses first, then direct and expanded volume, packing, and the 250 MB resource target. The strict no-memory cohort needs a separately designed validation question because top-score overlap prevents interpreting its measured AUC as a safe activation rule.

The measured ceiling uses evaluator labels and does not define an operational selector. Packed curves are sampled at the documented points, plus the operational and earliest complete prefix, and can be non-monotonic. External unlabelled sources remain unjudged. Repeated synthetic distractors and the three- or four-message strict histories constrain the generality of the findings. The historical failure-analysis command keeps its original digest requirement. Its missing output was not needed for this diagnosis.

## Experimental phase — adaptive admission and weak-vote fusion

The control uses the frozen individual-channel weighted calibrated score at a cutoff of `0.2`. A changes admission while keeping that score. B changes weak-vote fusion while keeping the cutoff. C combines A and B. The independent-threshold reference is the original Checkpoint 2 combined graph policy carried forward as the unfiltered Checkpoint 3 policy. Its source union and evidence groups were checked against both archives.

### Rules and freeze

The diagnostic oracle made whole-score-tie prefixes an appropriate calibration target. Its 172 direct sources across the matched large cohort imply considerable headroom, even with a strict recall gate. A global gap can occur above weak witnesses or between evidence groups. The adaptive rule therefore requires local evidence of repetition before excluding a suffix. It visits eligible fused-score blocks in descending order. The block must have a nonempty higher-scored head, contain only semantic votes, and contain repeated identical raw cosine scores. A triggers before the first block whose width relative to the head and whose modal cosine share both meet the frozen thresholds. It excludes the entire block and suffix. Without a qualifying block it falls back to `0.2`. Neither the rule nor the correction uses evaluation labels on a query.

The development grid crosses block-to-head width ratios `1`, `4`, `16`, and `64` with modal raw-cosine shares `0.25`, `0.5`, and `1.0`. The development filter rejects any setting with an incomplete evidence set or broken dependency on a triggered case. Among the eligible settings it minimizes pooled expanded volume at 25,000 messages, then pooled expanded volume across development, with ties favoring larger width ratios and repeat shares. The archived oracle is used to judge these prefixes. The selected prefix is then evaluated with the actual graph extender and 6,000-character whole-bundle assembly.

B promotes an otherwise below-cutoff candidate to its calibrated semantic vote only when the semantic vote qualifies, BM25 is on the lowest calibrated lexical plateau, and there is no anchor. In the five diagnosed cases, a lexical vote of `0.1090416092` with weight `0.2886841599` brought a semantic vote of `0.5106647886` with weight `0.0837841146` down to a fused `0.1993839143`. Missing lexical votes already leave the semantic vote intact. Stronger lexical votes, below-cutoff semantic votes, and anchor-bearing scores keep their frozen treatment. The development scalar control selects a cutoff on the unchanged fused scores to match B's total admitted volume as closely as a whole tie allows, with ties favoring proximity to `0.2`, then the higher cutoff. Comparing B with this scalar control distinguishes membership and ordering effects from score-scale changes.

The existing Set A assignments preserve family, shared history, source and participant grouping, including matched variants. Development and internal validation use the fixed assignments from the reconstruction plan. Earlier iterations already examined Set A extensively, so its internal validation provides limited evidence of generalization. The independent population remains sealed.

The preregistered large-history gate requires at least 80% pooled reductions in both direct and expanded volume, allowing a wide margin below the diagnostic oracle. Every policy must retain each pre-packing group the control supplies and introduce zero new broken dependencies. The packed gate treats each group packed by the control as feasible at the existing budget, so a loss on any case fails the gate. Fresh engine checks use a 250 MB target and a 500 MB maximum observed peak. The rules, code digests, selected values, scale control, and decision criteria are recorded in `outputs/iteration10-experiment/freeze.json` before internal validation.

| Frozen fold | Cases | Synthetic | RUMBA | LUFY | ConvoMem | Crowding variants per size | Matched large families |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Development | 4,253 | 3,213 | 413 | 199 | 428 | 196 | 40 |
| Internal validation | 1,837 | 1,486 | 134 | 145 | 72 | 104 | 11 |

The development grid checked 4,253 archived whole-tie curves in 221.3 seconds. All 12 grid points cleared the triggered-case group and dependency checks. The cells below give the number of triggered development cases. For each repeat share, the 25,000-message results were invariant across the width ratios.

| Width ratio | Modal share 0.25 | Modal share 0.5 | Modal share 1.0 |
| ---: | ---: | ---: | ---: |
| **1** | **668** | 204 | 29 |
| 4 | 548 | 157 | 15 |
| 16 | 350 | 83 | 6 |
| 64 | 171 | 36 | 6 |
| Development 25k direct sources | **100,134** | 462,573 | 520,908 |
| Development 25k expanded sources | **100,151** | 625,058 | 791,708 |

Width `1` and share `0.25` won on overall expanded volume after the large-history tie across width ratios. The volume-matched scalar cutoff was `0.19938391427015173`. It admits exactly **948,197** development sources, matching B, compared with **848,304** under the frozen control.

### Development result and scalar calibration control

| Development policy | Direct | Expanded | Pre-packing groups / 15,143 | Packed groups / 15,143 | Packed gains / losses vs. control | Complete packed queries / 3,723 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Control | 848,304 | 1,328,649 | 15,137 | 14,771 | 0 / 0 | 3,404 |
| A | 284,231 | 374,376 | 15,137 | 14,807 | 36 / 0 | 3,440 |
| B | 948,197 | 1,399,869 | 15,142 | 14,573 | 4 / 202 | 3,252 |
| C | 384,124 | 445,596 | 15,142 | 14,609 | 40 / 202 | 3,288 |
| Independent thresholds | 1,506,063 | 1,714,929 | 15,143 | 14,697 | 160 / 234 | 3,343 |
| Scalar-matched control | 948,197 | 1,399,869 | 15,142 | 14,769 | 1 / 3 | 3,402 |

B and the scalar control admitted identical seed sets in **4,253/4,253** cases. Both recovered the same five pre-packing groups. B's higher placement of promoted seeds changed which whole bundles the assembler packed, with 202 lost groups versus three from the scalar control. The additional B losses affected primarily the synthetic crowding variants and also LUFY. C recovered A's 36 additional packed groups while retaining B's 202 losses. This is a direct failure of the paired packed-evidence gate despite the improved pre-packing recall.

For example, case `0a4ca7da8775c8472794469387f9bed1 / similar-500` had all five groups before packing with every policy. The control packed all five. B moved two required direct sources from ranks 4 and 5 to ranks 379 and 380, packed 14 explicitly irrelevant sources instead of 12, and lost groups 0 and 1. C made the same changes. The scalar control admitted the same 505 sources as B and packed all five groups.

### Previously missed groups

All six belonged to development. The table records recovery of the original missing group before and after packing. A retained the control outcome on all six. B and C had identical outcomes on these cases. Exact group changes for every policy and case, including the supporting archived scores for these misses, are in `evidence-changes.json`.

| Case | Group | Control → B direct | B/C pre-packing | B/C packed | Scalar packed | Independent packed |
| --- | ---: | ---: | --- | --- | --- | --- |
| Synthetic `1199dd18e6a2ed6714623d453840fde8 / paraphrase-0` | 0 | 1 → 3 | Recovered | Recovered | Recovered | Recovered |
| RUMBA `cc6e45c51bf3c5cf7cc2b32b2db9b943` | 0 | 112 → 189 | Recovered | Missed | Missed | Missed |
| LUFY `8628871bbdacecc34ee387af2391820a` | 0 | 30 → 84 | Recovered | Recovered | Missed | Recovered |
| ConvoMem `0ec1b2a630a0c3381fad3afa5c3701e3` | 1 | 76 → 107 | Recovered | Missed | Missed | Missed |
| ConvoMem `09d4a4569f06f07c50d7a2936397623f` | 1 | 43 → 62 | Recovered | Missed | Missed | Recovered |
| RUMBA `7f6d0a3ed18c58879fc40672b4891fa9` | 1 | 86 → 86 | Missed | Missed | Missed | Missed |

The independent thresholds recovered the remaining RUMBA group before packing with 209 direct seeds. Each principal configuration still admitted 86. The four support turns occupy raw-cosine ranks 60, 95, 183, and 190 within the 194-member `0.1772012987` fused tie. Under the frozen whole-tie ranking the first complete prefix still requires 280 direct sources. The tie remains below `0.2` under both proposed mechanisms. Raw ordering within that tie puts the first direct support 60 positions down.

### Internal validation and complete Set A

| Internal validation policy | Pre-packing groups / 7,304 | Packed groups / 7,304 | Complete packed queries / 1,738 | New packed gains / losses |
| --- | ---: | ---: | ---: | ---: |
| Control | 7,304 | 7,206 | 1,651 | 0 / 0 |
| A | 7,304 | 7,220 | 1,665 | 14 / 0 |
| B | 7,304 | 7,113 | 1,579 | 3 / 96 |
| C | 7,304 | 7,127 | 1,593 | 17 / 96 |
| Independent thresholds | 7,304 | 7,177 | 1,614 | 56 / 85 |

| Full Set A policy | Pre-packing groups / 22,447 | Packed groups / 22,447 | Complete queries pre-packing / packed, of 5,461 | New pre-packing gains / losses | New packed gains / losses |
| --- | ---: | ---: | ---: | ---: | ---: |
| Control | 22,441 | 21,977 | 5,455 / 5,055 | 0 / 0 | 0 / 0 |
| A | 22,441 | 22,027 | 5,455 / 5,105 | 0 / 0 | 50 / 0 |
| B | 22,446 | 21,686 | 5,460 / 4,831 | 5 / 0 | 7 / 298 |
| C | 22,446 | 21,736 | 5,460 / 4,881 | 5 / 0 | 57 / 298 |
| Independent thresholds | 22,447 | 21,874 | 5,461 / 4,957 | 6 / 0 | 216 / 319 |

There were zero newly broken dependencies before or after packing for all policies in both folds. B, C, and the independent reference restored the one broken dependency present in the control. A's 50 packed gains were synthetic. B and C lost 275 synthetic, 22 LUFY, and one RUMBA packed groups relative to the control. Their two ConvoMem recoveries were pre-packing only. These comparisons count paired group gains and losses separately even when one case has both.

| Full Set A policy | Direct | Additional adjacency | Additional graph | Expanded | Packed sources | Explicitly irrelevant direct / expanded / packed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Control | 1,148,221 | 616,918 | 1,284 | 1,766,423 | 72,261 | 987,493 / 1,518,763 / 31,539 |
| A | 447,107 | 131,940 | 1,284 | 580,331 | 56,435 | 286,640 / 332,671 / 15,663 |
| B | 1,294,055 | 568,733 | 1,189 | 1,863,977 | 76,572 | 1,119,385 / 1,605,999 / 36,492 |
| C | 592,941 | 83,755 | 1,189 | 677,885 | 60,746 | 418,532 / 419,907 / 20,616 |
| Independent thresholds | 2,060,109 | 246,206 | 551 | 2,306,866 | 81,525 | 1,748,407 / 1,945,139 / 41,218 |

Source counts are unique within a query and summed across cases. The adjacency column counts additional structural sources reached by adjacency. The synthetic and external annotations leave the external unlabelled sources unjudged. Summed serialized context characters, including the query shell, were **514,246,559 / 24,001,060** unrestricted/packed for the control, **249,884,485 / 20,505,039** for A, **550,043,019 / 25,542,355** for B, **285,680,945 / 22,046,334** for C, and **707,881,029 / 26,597,641** for independent thresholds.

Across the 300 `similar-500` cases, the control and A packed 1,507 of 1,523 groups. B and C packed 1,409, with 103 losses and five gains. The number of missing packed groups with an explicit irrelevance witness rose from 16 for the control and A to 114 for B and C. The evaluator tracked witness presence on the same `similar-500` inventory. These are crowding counts at the existing 6,000-character budget.

### Matched history growth and the oracle

The table lists direct / expanded source totals for the same 51 families at each size. B matched the control volumes in this cohort. C matched A. At 25,000 messages all five policies had 196 groups before packing. A and C packed all 196. The control and B packed 191, and independent thresholds packed 188.

| Messages | Control and B | A and C | Independent thresholds | Whole-tie oracle |
| ---: | ---: | ---: | ---: | ---: |
| 250 | 7,104 / 10,639 | 2,156 / 2,177 | 11,316 / 12,748 | 172 / 212 |
| 2,500 | 70,295 / 106,075 | 17,664 / 17,685 | 112,941 / 127,497 | 172 / 212 |
| 25,000 | 702,170 / 1,060,451 | 175,164 / 175,185 | 1,129,191 / 1,274,997 | 172 / 212 |

Each cell below gives direct and expanded **median / P95 / max**. P95 uses the nearest-rank convention. The per-family artifact `growth-families.json` records both counts for every policy and oracle at all three sizes for all 51 families. `summary.json` also includes the larger inventories of 101 families at 250 and 2,500 messages and distributions over all 6,090 cases.

| Messages | Control and B, direct · expanded | A and C, direct · expanded | Independent, direct · expanded | Oracle, direct · expanded |
| ---: | --- | --- | --- | --- |
| 250 | 130 / 250 / 250 · 250 / 250 / 250 | 3 / 250 / 250 · 3 / 250 / 250 | 250 / 250 / 250 · 250 / 250 / 250 | 2 / 11 / 12 · 3 / 12 / 12 |
| 2,500 | 1,256 / 2,500 / 2,500 · 2,500 / 2,500 / 2,500 | 3 / 2,500 / 2,500 · 3 / 2,500 / 2,500 | 2,500 / 2,500 / 2,500 · 2,500 / 2,500 / 2,500 | 2 / 11 / 12 · 3 / 12 / 12 |
| 25,000 | 12,506 / 25,000 / 25,000 · 25,000 / 25,000 / 25,000 | 3 / 25,000 / 25,000 · 3 / 25,000 / 25,000 | 25,000 / 25,000 / 25,000 · 25,000 / 25,000 / 25,000 | 2 / 11 / 12 · 3 / 12 / 12 |

| 25,000-message scope | Control direct / expanded | A and C direct / expanded | Direct reduction | Expanded reduction |
| --- | ---: | ---: | ---: | ---: |
| Development, 40 families | 533,404 / 826,072 | 100,134 / 100,151 | 81.23% | 87.88% |
| Internal validation, 11 families | 168,766 / 234,379 | 75,030 / 75,034 | 55.54% | 67.99% |
| All 51 families | 702,170 / 1,060,451 | 175,164 / 175,185 | 75.05% | 83.48% |

The adaptive rule left **seven** matched 25,000-message histories with 25,000 direct admissions each, four in development and three in internal validation. This left the median at three and both tail statistics at 25,000. Across the full population A reduced direct admissions by **61.06%** and expanded volume by **67.15%**. The 5,461-query evaluator-only ceiling remains 68,535 expanded sources for full pre-packing recall and 22,117 packed groups at those prefixes. A used 580,331 across all cases and left the same six pre-packing groups unrecovered. The repeated synthetic distractors account for much of the measured improvement.

All seven fallbacks had the expected large semantic-only block. The largest repeated raw-cosine count was just below 25% in each block. For example, `191ecf8f01396e5bd3364abbb7b5bfd0` had 6,246 matches in a block of 24,988. The rule kept the complete block. A cutoff just below that observed fraction would be a new setting and would require a new evaluation.

### Strict no-memory activation

Every principal policy and the independent reference activated all **333/333** strict no-memory cases, including **283/283** development and **50/50** internal-validation families. The control and A admitted 651 direct sources and expanded and packed 999. B and C admitted 1,298 and expanded and packed 1,299. Independent thresholds admitted and packed 1,299. The negative cases and legitimate short implicit-memory cases remain indistinguishable to this admission rule at the activation level.

### Resource measurements and parity

The four principal policies used the archived original candidate channels and reused one rebuilt graph store per case for expansion and packing. The control matched the frozen Iteration 9 results in all **6,090** cases. A also matched the diagnostic prefix prediction for expanded volume, pre-packing group count, and dependency count in every case. The initial replay produced all 3,213 synthetic development receipts before the sandbox denied access to the local RUMBA file. Resumption with normal profile access authenticated those receipts and completed the 1,040 remaining development cases in **138.60 s**. The initial replay took approximately **10 min 34 s** through the last synthetic receipt. Internal validation completed in **329.52 s**.

| Measurement | Observed result |
| --- | ---: |
| Graph-only preparation, all cases, median / P95 / max | 5.80 / 57.41 / 6,619.77 ms |
| Graph-only preparation, 25,000 messages, median / P95 / max | 3,295.33 / 6,319.31 / 6,619.77 ms |
| Graph replay peak working set, highest observed process | 151.48 MB |
| Fresh full engine peak, high-volume profiles | 217.50 MB |
| Fresh full engine peak, triggered profiles | 209.62 MB |
| Fresh full engine preparation at 25,000 messages, observed range | 7.58–10.15 s |
| Fresh full engine SQLite logical size, largest observed store | 124.28 MB |
| Retained full-population case receipt size | 22.09 MB |

The fresh check rebuilt lexical, semantic and graph indexes for nine cases with the pinned CPU model. Six cases covered two high-admission families at the three history sizes. Three more exercised changes from the frozen rules, including the synthetic weak-vote miss and one 25,000-message case with a large adaptive reduction from each fold. All **36/36** principal-policy outcomes matched their archived-channel replay counterparts. Fresh preparation is serial and includes encoder construction. The first 250-message profile took 20.41 s on cold startup. There were no fresh samples for the external corpora. The measured RAM values are process peaks across sequential policy evaluations, and the storage figure for SQLite is its logical page size with no allowance for temporary companions.

In the triggered 25,000-message development replay, A reduced the direct and expanded counts from 25,000 to eight and expansion wall time from 3,284.11 to 1.21 ms. The triggered validation replay reduced 18,752 direct and 25,000 expanded sources to one and two, respectively. Expansion took 2,579.90 ms under the control and 0.36 ms under A. Model and index preparation remained common across the configurations.

### Acceptance decision

**Retain the frozen experimental control.** A cleared the paired evidence and dependency gates and packed 50 additional groups. Its 55.54% direct and 67.99% expanded reductions in the 25,000-message validation cohort fell below the preregistered 80% requirements. B recovered five previously missing pre-packing groups, left the large-history volumes unchanged, and lost 298 control-packed groups. C shared A's large-history result and B's 298 packed losses. Fresh profiles stayed below both memory limits. The production two-seed BM25 configuration and original assembly remain in effect.

A future authorized experiment should test whether repeated-score statistics remain predictive on more varied long histories and report sensitivity to the block classifier near its repetition threshold. Evaluate rescue admission separately from rank promotion, since the matched scalar control isolated substantial packing regressions from the latter. Treat strict no-memory activation and the remaining RUMBA plateau as separate open problems. Set A's earlier exposure limits the generalization claim even for the configurations that preserved recall.

All 90 tests passed, including the existing 85 and five new regression tests. Ruff lint and formatting, dependency verification, Git hygiene, and the opaque hash and inventory verification of all 5,406 reconstructed ciphertexts passed. The original population pins authenticated when loading the experiment.

### Reproduction

Run from the repository root with the pinned inputs in their original locations and a fresh `outputs/iteration10-experiment` directory for development selection. After the freeze is created, resume an interrupted fold with its replay command. Saved cases must match the freeze digest. The experiment writes its summaries, matched-family volumes, group-level deltas, profiles, and logs to the ignored output directory.

```powershell
$python = '.\.venv\Scripts\python.exe'
$git = 'C:\Program Files\Git\cmd\git.exe'
& $python -m llm_memory_lab.iteration10 verify-seal
& $python -m llm_memory_lab.iteration10_experiment develop
& $python -m llm_memory_lab.iteration10_experiment dev
& $python -m llm_memory_lab.iteration10_experiment validation
& $python -m llm_memory_lab.iteration10_experiment profile
& $python -m llm_memory_lab.iteration10_experiment_checks
& $python -m llm_memory_lab.iteration10_experiment_report
& $python -m pytest --basetemp outputs/iteration10-experiment/pytest-tmp
& $python -m ruff check
& $python -m ruff format --check
& $python -m pip check
& $git diff --check
& $git diff --cached --name-only
& $git ls-files --cached --ignored --exclude-standard
& $git ls-files -- outputs/ datasets/ data/
& $git check-ignore -v -- outputs/iteration10-experiment/freeze.json
& $git status --short
```
