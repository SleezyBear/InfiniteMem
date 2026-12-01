# Iteration 13 — Unnecessary memory retrieval

**Decision. Retain Iteration 12's frozen Compression with weak-vote rescue and Tiered fallback.** The available signals distinguish parts of the short synthetic cohort, but the observed overlap and cohort imbalance leave insufficient evidence for a recall-safe context-withholding rule. The three reference policies were checked on all 6,090 Set A cases. Internal validation is an exposed part of Set A. Production uses its original default, and Set B remains sealed.

## Why strict no-memory cases receive context

The evaluator inherited all 333 strict no-memory families from Iteration 12 and cross-checked their final outcomes against the per-case receipts. All 333 queries ran discovery and returned scored candidates. Every query had a top admitted source with both lexical and semantic signals. A unique literal anchor appeared in 300. The frozen unified vote measures topical agreement, so local history about the same terms can pass admission even when the question supplies everything needed to answer it.

| Stage | Frozen control | Compression | Corrected rescue |
| --- | ---: | ---: | ---: |
| Discovery called / nonempty | 333 / 333 | 333 / 333 | 333 / 333 |
| Sources semantically scored | 1,299 | 1,299 | 1,299 |
| Nonempty admission / direct sources | 333 / 651 | 333 / 651 | 333 / 1,298 |
| Additional structural sources | 348 | 348 | 1 |
| Additional association sources | 0 | 0 | 0 |
| Empty final historical context | 0 / 333 | 0 / 333 | 0 / 333 |
| Explicitly irrelevant sources delivered | 999 | 999 | 1,299 |
| Explicitly irrelevant evidence characters | 344,286 | 344,286 | 420,486 |
| Serialized context characters, including query shell | 587,479 | 587,479 | 663,979 |

Compression leaves this narrow cohort unchanged. Its long-history rule removes broad repeated semantic-only ties, and these short cases retain their qualifying lexical and semantic evidence. The correction adds 647 direct sources and reduces the additional structural count by 347. The result is 300 extra irrelevant sources and 76,200 extra irrelevant evidence characters in the final payload. Tiered correctly preserves provenance order under rescue, and it makes no judgment about whether memory was needed. Candidate discovery can therefore be useful even on a self-contained query. The measured defect is delivery of irrelevant context, which occurs after discovery.

## Can the current signals separate necessity from relatedness?

The grouped comparison reuses the pinned 669 three- and four-message cases from Iteration 12. They comprise all 333 strict cases and 336 cases with necessary evidence. Some required source lacked BM25 or had its lowest calibrated vote in 277 positive cases. At least one necessary group required expansion in 118. The development subset has 283 strict and 222 positive cases. Exposed internal validation has 50 and 114, respectively. No family is moved between folds. Labels define these diagnostic cohorts and measure their overlap. The signal representations use only information already available in retrieval.

### Query wording and historical context

An explicit memory cue such as “earlier” or “as discussed” appeared in zero strict queries and one positive query. Common referential terms such as “it”, “this”, or “we” appeared in 323 strict and 327 positive cases, including 117 of the 118 expansion-dependent cases. The absence of an explicit cue leaves 335 valid positives, including every expansion-dependent case. Surface reference alone is common in both groups. The matched-length closest word-set pairs shared only 0.0625 Jaccard similarity in development and 0.03125 in validation, including the closest expansion-dependent comparisons. The current corpus therefore offers poor coverage of near-identical wording with opposite history requirements. The audit did not interpret any ambiguous query on the answering model's behalf.

Iteration 12 already measured maximum fused AUC of 0.845 overall and 0.782 on expansion-dependent positives. Every weak-lexical and expansion-dependent positive had a top fused score in the strict range. BM25 coverage favored the strict cohort, and agreement on the top admitted source was universal in both cohorts. Maximum cosine showed some rank separation, and its observed ranges overlap. The strongest anchor pattern is also the most imbalanced. There were 300 strict cases and only one positive with a unique anchor. Of 368 cases without an anchor, 33 are strict and 335 require memory. This inventory cannot establish how a potential rule would behave on legitimate queries with comparable topical anchors.

### Exact collisions and development-to-validation behavior

Each comparison uses an exact diagnostic signature. Query shape uses history length, content-term count, interrogative form, and cue presence. Calibrated votes use the multiset of per-source lexical, anchor and semantic votes, with missing paths retained and source identities excluded. Admission and expansion use history length, Compression and rescue seed counts, unique expanded count, and association additions. Delivery adds the number of packed sources. The table describes comparisons of feature representations and does not apply a withholding policy.

| Available point | Distinct signatures | Mixed strict/required signatures | Strict cases in mixed signatures | Required cases in mixed signatures |
| --- | ---: | ---: | ---: | ---: |
| Before discovery, query shape | 43 | 1 | 1 | 6 |
| After scoring, calibrated vote multiset | 51 | 4 | 11 | 65 |
| After admission and expansion, source counts | 8 | 5 | 333 | 279 |
| Before delivery, counts plus packed size | 10 | 5 | 333 | 278 |

In exposed validation, six required cases had query-shape signatures that occurred only on strict cases in development. Calibrated vote signatures seen exclusively on strict development cases covered all 50 validation strict cases and zero of its 114 required cases. That is a measured correlation worth following up. Across both folds, 300 of the 322 strict cases in strict-only calibrated cells had anchors, and a single anchor-bearing positive provides almost no countercheck. Eleven of the 33 anchor-free strict cases shared calibrated signatures with legitimate positives. Unseen and mixed signatures, the small matched positive anchor sample, and the fixed synthetic data construction prevent interpreting the observed pure cells as evidence for a portable rule. A lookup fitted to those cohort labels was not used.

Before discovery, a cue check would be cheap and could save the candidate scan, with observed counterexamples among the implicit questions. After scoring, feature aggregation adds little work relative to full-history scoring, but all the discovery cost has already been paid. After expansion, a mechanism can see provenance and scope, and it has already incurred expansion cost. Immediately before delivery, withholding would only save downstream context, and all these observed short negative cases share count signatures with required cases at that point. Neither the current score correlations nor these coarse signatures justify changing the operational configuration. The grouped development decision and frozen artifact pins were recorded before processing the exposed validation and full reference inventory. No suppression mechanism, threshold, or new model was introduced.

## Four rescued groups that remain unpacked

The evaluator rebuilt only the affected frozen histories, replayed the unchanged rescue and Tiered packing, and matched their recorded outcomes. It separately computed the minimum whole-source witness for all required groups using the available expanded sources. The witness includes supporting parents and, in the stricter check, complete available reply components. The minima were identical under both checks. This is an evaluator capacity proof, with no labels supplied to packing.

| Case | Expanded sources | Groups packed, first pass → final | Smallest complete witness | Why the required group failed at 6,000 characters |
| --- | ---: | --- | ---: | --- |
| LUFY `8628871bbdacecc34ee387af2391820a` | 125 | 0/1 → 0/1 | 495 chars | Seed exchange offered the sole required turn at 5,973 occupied characters. That proposal needed 6,243. |
| RUMBA `cc6e45c51bf3c5cf7cc2b32b2db9b943` | 280 | 0/2 → 0/2 | 794 chars | Both annotated sessions had reachable turns. The first support proposal needed 7,099 characters. Later seed and structural attempts needed at least 6,122. |
| ConvoMem `0ec1b2a630a0c3381fad3afa5c3701e3` | 144 | 1/2 → 1/2 | 1,126 chars | Group 0 was accepted early. The group 1 seed exchange needed 6,261 characters when 5,829 were occupied. |
| ConvoMem `09d4a4569f06f07c50d7a2936397623f` | 120 | 1/2 → 1/2 | 968 chars | Group 0 was accepted early. The group 1 seed exchange needed 6,173 characters when 5,842 were occupied. |

These four cases have a feasible full pack under the same budget, including the stricter reply closure. Every omitted group also failed the first pass, so their cause differs from the three destructive-fallback regressions fixed in Iteration 12. The frozen ordering and budget spending exclude feasible evidence. The data establish avoidable omissions at the evaluator level, with no operational rule shown to recover them safely.

The remaining miss is RUMBA `7f6d0a3ed18c58879fc40672b4891fa9`, group 1. Its four supporting turns have no BM25 or anchor vote and remain in the 194-member fused tie at `0.1772012987`, below `0.2`. Their raw cosine ranks within that tie are 60, 95, 183, and 190. Weak-vote rescue applies to lexical interference and leaves this semantic-only tie ineligible. The replay admitted 86 seeds, expanded to 158 sources, and had no support for group 1 in that pool. Even a different pack cannot recover it from the current expansion. Iteration 10's whole-tie oracle needed 280 direct sources for complete pre-packing recall on this case. The other two groups had available evidence and were also omitted by the current pack. `losses.json` contains the separate availability and packing traces.

## Reference measurements and acceptance

No context-withholding rule qualified for a full replay. The audit verified all 6,090 pinned Iteration 12 case receipts and evaluated only the three retained configurations. Complete questions are counted among the 5,461 evidence-bearing cases. Packed changes are paired against the principal corrected candidate.

| Reference | Direct / expanded sources | Unrestricted / packed groups, of 22,447 | Complete questions before / after packing | Packed group losses / gains vs. corrected rescue | Packed sources / context chars |
| --- | ---: | ---: | ---: | ---: | ---: |
| Frozen control | 1,148,221 / 1,766,423 | 22,441 / 21,977 | 5,455 / 5,055 | 56 / 0 | 72,261 / 24,001,060 |
| Compression | 230,097 / 363,883 | 22,441 / 22,032 | 5,455 / 5,110 | 1 / 0 | 55,476 / 20,291,657 |
| Corrected rescue | 375,931 / 461,437 | 22,446 / 22,033 | 5,460 / 5,111 | 0 / 0 | 60,307 / 21,828,354 |

Corrected rescue retains all prior evidence and gains five unrestricted groups and one packed group over Compression. Both policies preserve the paired dependency gate. The control and Compression share one historical broken dependency that the correction recovers. The corrected candidate's original 25,000-message validation result remains 46 direct and 51 expanded against the control's 168,766 and 234,379. Choosing Compression alone would reduce strict irrelevant sources from 1,299 to 999 and give up the five recovered unrestricted groups and one packed group.

| Benchmark source | Cases | Required groups | Control pre / packed | Compression pre / packed | Corrected rescue pre / packed | Corrected complete pre / packed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Synthetic | 4,699 | 20,599 | 20,598 / 20,480 | 20,598 / 20,535 | 20,599 / 20,536 | 4,070 / 4,008 |
| RUMBA | 547 | 803 | 801 / 629 | 801 / 629 | 802 / 629 | 546 / 412 |
| LUFY | 344 | 360 | 359 / 324 | 359 / 324 | 360 / 324 | 344 / 316 |
| ConvoMem | 500 | 685 | 683 / 544 | 683 / 544 | 685 / 544 | 500 / 375 |

| Query type | Cases | Packed groups, Control / Compression / Corrected | Corrected direct / expanded | Corrected delivered context chars |
| --- | ---: | ---: | ---: | ---: |
| Growth | 253 | 1,107 / 1,128 / 1,128 | 1,103 / 1,213 | 427,541 |
| Crowding | 2,388 | 12,065 / 12,099 / 12,099 | 210,739 / 213,036 | 9,438,934 |
| Other evidence-required | 2,820 | 8,805 / 8,805 / 8,806 | 161,903 / 245,001 | 10,918,712 |
| Strict no-memory | 333 | 0 / 0 / 0 | 1,298 / 1,299 | 663,979 |
| Other no annotated evidence | 296 | 0 / 0 / 0 | 888 / 888 | 379,188 |

Zero external packed sources in the explicit-irrelevance counter means those sources were unlabelled for that metric. The reference report carries full counters per source, query type, and fold, including paired group and dependency deltas.

## Fresh parity and resource measurements

Five distinct original short histories from the closest matched-length wording pairs were replayed with the pinned CPU model and original stores. All 15 policy comparisons matched admissions, expanded counts, packed evidence and supporting dependencies. This sample confirms the reference implementations for the observed overlap. The inherited 15-case profile covers long growth and the three policies with 45 fresh comparisons. There is no new operational mechanism with latency or RAM costs to estimate.

| Measurement | Control | Compression | Corrected rescue |
| --- | ---: | ---: | ---: |
| Inherited complete serial latency, median / P95 / max, ms | 871.45 / 20,400.28 / 20,400.28 | 509.79 / 20,368.42 / 20,368.42 | 522.06 / 20,368.09 / 20,368.09 |
| Fresh short-history complete serial latency, median / P95 / max, ms | 335.01 / 13,608.30 / 13,608.30 | 334.85 / 13,608.00 / 13,608.00 | 335.00 / 13,608.16 / 13,608.16 |

Process-wide fresh peak working set was 151.09 MB for the short replays and 202.13 MB for the inherited growth and rescue profiles. Both meet the 250 MB engine target and 500 MB ceiling. Each sample includes one cold model load, which explains the latency tail. Iteration 12 reports size-specific preparation and scoring measurements. Neither the 6,090-case receipt audit nor the five external loss traces repeated model encoding.

## Next experiment

Build an authorized diagnostic inventory with substantially more legitimate anchor-bearing queries and matched topical overlap, including naturally worded cases with similar questions and different evidence requirements. Preserve indirect dependencies in both folds. Recheck the score correlations on those cases before considering any context gate. In a separate packing experiment, use the exact feasible-witness traces to study the four avoidable omissions without changing frozen admission or weakening the existing preservation gates.

## Reproduction

Run from the repository root with the completed frozen Iteration 12 receipts and their source artifacts. Reading the external loss cases needs the Windows profile with access to the pinned Set A datasets. The seal command hashes only the opaque Set B inventory.

```powershell
$python = '.\.venv\Scripts\python.exe'
$git = 'C:\Program Files\Git\cmd\git.exe'
& $python -m llm_memory_lab.iteration10 verify-seal
& $python -m llm_memory_lab.iteration13 diagnostic
& $python -m llm_memory_lab.iteration13 references
& $python -m llm_memory_lab.iteration13 fresh
& $python -m llm_memory_lab.iteration13_losses
& $python -m pytest --basetemp outputs/iteration13/pytest-tmp
& $python -m ruff check
& $python -m ruff format --check
& $python -m pip check
& $git diff --check
& $git diff --cached --name-only
& $git ls-files --cached --ignored --exclude-standard
& $git ls-files -- outputs/ datasets/ data/
& $git check-ignore -v -- outputs/iteration13/references.json
& $git status --short
```

The ignored `outputs/iteration13` directory contains `freeze.json`, `diagnostic.json`, `references.json`, `fresh.json`, and `losses.json`. The existing correction, assembly, and admission implementations are unchanged.

All 105 tests passed, including the original 100 and five diagnostic regression tests. Ruff lint and formatting, dependency verification, and Git hygiene checks passed. All 5,406 reconstructed Set B ciphertexts passed opaque verification without decryption. The Iteration 13 files remain unstaged.
