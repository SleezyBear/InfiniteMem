# Iteration 12 — Evidence rescue and assembly integrity

## Frozen compression candidate

Iteration 12 uses the existing frozen unified experimental control and the exact Iteration 11 Compression policy. The production two-seed BM25 configuration keeps its original assembly path. Set B remains sealed.

Compression starts from the frozen `calibrated-weighted` fused score. With available channels `P(s)` for source `s`, the score is `Σ[p∈P(s)] w[p] c[p](s) / Σ[p∈P(s)] w[p]`. The calibrated votes `c[p]` come from the pinned 20-bin BM25, unique-anchor, and raw-cosine calibrations. Compression starts with the candidates at or above `0.2`, ordered by descending fused score and ascending sequence. It walks complete fused-score ties in that order. For a tie of width `W` with `D` distinct exact raw cosine scores and `H` higher-scoring admitted sources, it stops before the first tie that meets all of these conditions.

- `H > 0`.
- Every candidate in the tie has only a semantic vote.
- `W − D ≥ H + D`.

The selected output is the ordered prefix before the tie. Without a qualifying tie, it keeps the entire `0.2`-qualified list. There is no cardinality cap. The mechanism removes direct admission and preserves surviving seed order. Original records, scores for surviving candidates, source text, index history, and model-backed discovery remain intact. Structural or graph expansion can still reach an omitted direct candidate. This is a search admission rule with whole-record evidence.

| Frozen artifact | SHA-256 |
| --- | --- |
| Iteration 11 experiment freeze | `9600286be7beb8a23855ba75a959584fdf2856d9401e828f2b9cbed23c552a46` |
| `iteration11_rules.py` | `f54304f3de001e46260bae58e440b89725f1b0cbf19d1f275949774b7e1c98ce` |
| Iteration 11 evaluator | `fed11f138fb77c9299045eab1bfd85237c92c25a827769d243af40f549a5bc17` |
| Iteration 9 selection and calibration | `5ac0a5ec56e216e8a18c0985336820b3f499fe1296f84850dfc650098d42cc34` |

Iteration 11 packed 55 additional groups across Set A, with zero control-relative losses, and reduced the 25,000-message internal-validation cohort from 168,766 direct and 234,379 expanded sources to 46 and 51. Its 110 fresh comparisons matched with a 245.15 MB working-set peak. The same algorithm is imported directly for this iteration. The new protocol records the implementation pins and both frozen evaluation scopes.

## The three packing regressions

The archived candidate channels reproduced all three losses. In each case the rescued list begins with the original Compression seed list unchanged and appends all qualifying rescues in frozen unified order. Missing group 0 had the same reachable witness before and after rescue and was available through structural expansion at sequence 2. The witness had no reply parent or labelled supporting dependency. Neither synthetic case had a graph edge. LUFY retained the same graph edge from sequence 4 to sequence 7. The path counts below are emitted structural and graph links, including duplicate targets.

| Case | Compression → rescue seeds | Expansion links | First-pass chars, compression / rescue | Full required witness chars | Stock fallback proposal for missing group after rescue |
| --- | ---: | ---: | ---: | ---: | --- |
| `666148cd… / similar-50` | 17 → 55 | 32 → 94 | 5,888 / 5,888 | 1,768 | 5,942 → 6,198, rejected |
| `666148cd… / similar-500` | 5 → 505 | 8 → 882 | 2,036 / 5,891 | 1,768 | 5,957 → 6,213, rejected |
| LUFY `f337694e6eb3535a181a33466b5f7ba5` | 9 → 22 | 17 → 43 | 5,940 / 5,940 | 436 | 5,806 → 6,018, rejected |

The 50-distractor case already used fallback. Its original structural witness fit at 5,876 characters. The added seeds consumed space before that structural stage. The 500-distractor case originally completed without fallback. Adding 500 seeds triggered it even though the rescue first pass still packed all five groups. LUFY also already used fallback. Its 212-character witness fit at 3,121 characters under Compression and arrived too late under rescue. In both synthetic cases four of five groups survived the rescue fallback. LUFY lost its only group.

The first pass retained every needed group under rescue in all three cases. The evaluator also built a minimum witness from the same available records with observed reply parents. Every witness fit comfortably within 6,000 characters. This rules out a hard capacity limit for the required evidence in these examples. Whole-bundle construction and graph selection left the missing witnesses reachable. The stock fallback restarted from an empty pack and offered every seed before any structural source. Rescued seeds spent budget ahead of needed structural evidence from the unchanged seed prefix. `outputs/iteration12/regressions.json` records ordered seeds, expansions, parent links, first-pass and final source IDs, dropped IDs, and every fallback decision.

## Assembly ablations

The rescue criterion and original priority come from Iteration 11 Combined-original. A candidate qualifies only when its frozen score is below `0.2`, its semantic vote qualifies, its lexical vote is on the lowest calibrated BM25 plateau, and it has no anchor. Compression first selects the original prefix. Rescue appends all qualifying sources ordered by original fused score and sequence. The original candidate paths, expansion, first pass, reply-connected fallback components and 6,000-character evaluation condition are shared.

| Policy | Admission | Fallback |
| --- | --- | --- |
| Frozen Control | Original cutoff | Stock |
| Compression | Frozen Compression | Stock |
| Compression + rescue | Frozen Compression plus appended rescues | Stock |
| Compression + correction | Frozen Compression | Stock because there is no rescue suffix |
| Compression + rescue + correction | Same admitted sources as rescue | Selected by grouped development |

Two label-free corrections were compared on the 4,253 development cases. **Tiered** offers original seed exchanges and their structural links before rescue seed exchanges and their structural links. Graph-only edges remain last. **Incumbent** first offers original seed or structural sources that survived the completed compression-only pack, then applies Tiered. It neither locks an entire first pass nor protects graph-only material by default. Both rules let the original reply-aware fallback evaluate a whole connected component at each opportunity and pass through a successful first pass. Rescued evidence can still enter with its original reply component wherever it fits. The stock assembler gained an optional fallback order for the offline experiments. Existing callers use its original order.

The existing grouping keeps family, participant, and shared history together. Development chooses the rule with the fewest compression-relative pre-packing losses and broken dependencies, then the fewest packed losses and broken dependencies, then the most packed gains. Tiered wins exact ties. Both rules and the acceptance thresholds are pinned before development. The winning fallback is frozen before the 1,837 exposed internal-validation cases. The gates require zero losses and new dependencies before and after packing relative to Compression, recovery of the five previously rescuable groups before packing, at least 80% direct and expanded reductions at 25,000 messages relative to Control, a 1.20× median paired fresh latency ceiling, a 250 MB engine target, and a 500 MB maximum engine peak.

### Development selection

| Fallback | Pre-packing groups lost | Packed groups lost / gained | Newly broken dependencies |
| --- | ---: | ---: | ---: |
| Tiered | 0 | 0 / 1 | 0 |
| Incumbent | 0 | 0 / 1 | 0 |

Both variants recovered all three known packing losses. The corrected packs held all five groups at 5,876 and 5,891 characters in the two synthetic cases. LUFY's one required group survived in a 5,998-character pack. Tiered won the frozen tie-break and was the only new fallback applied in internal validation. It needs no separate incumbent assembly in the operational priority calculation.

## Full Set A evidence outcomes

| Policy | Direct / expanded sources | Unrestricted groups / 22,447 | Packed groups / 22,447 | Packed losses / gains against Compression | Validation packed / 7,304 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Frozen Control | 1,148,221 / 1,766,423 | 22,441 | 21,977 | 55 / 0 | 7,206 |
| Compression | 230,097 / 363,883 | 22,441 | 22,032 | 0 / 0 | 7,220 |
| Compression + rescue | 375,931 / 461,437 | 22,446 | 22,030 | 3 / 1 | 7,220 |
| Compression + correction | 230,097 / 363,883 | 22,441 | 22,032 | 0 / 0 | 7,220 |
| Compression + rescue + Tiered | 375,931 / 461,437 | 22,446 | 22,033 | 0 / 1 | 7,220 |

Rescue and Tiered keep identical unrestricted evidence. Using Tiered instead of stock packing restored three individual groups, while preserving the one individual gain under stock rescue. The combined candidate lost zero groups and broke zero new dependencies relative to Compression in either stage and either fold. The combined candidate adds 145,834 direct and 97,554 expanded sources across the full population. In the matched 25,000-message validation cohort the combined candidate and Compression both use **46 direct and 51 expanded** sources. Against **168,766 and 234,379** from the control, those are reductions of **99.97% and 99.98%**.

The historical comparison covers all six original misses. The synthetic paraphrase miss, the weak-vote RUMBA miss, the LUFY miss, and both ConvoMem misses return before packing. The synthetic group also survives packing. The other four are available in unrestricted context and remain omitted at the original packed condition. The sixth RUMBA case (`7f6d0a3ed18c58879fc40672b4891fa9`) remains below admission. Its four supports have no anchor or lexical vote, occupy raw ranks 60, 95, 183, and 190 in the 194-member low-score tie, and need a whole tied prefix of 280 direct sources for full pre-packing recall. The available scores provide no selective intervention established by this experiment. Per-case differences and historic recovery outcomes are retained in the report artifacts.

## Strict no-memory diagnosis

| Stage, 333 strict families | Frozen Control and Compression | Compression plus rescue, stock assembly |
| --- | ---: | ---: |
| Discovery invoked / returned candidates | 333 / 333 | 333 / 333 |
| Semantic sources scored | 1,299 | 1,299 |
| Nonempty admissions / direct sources | 333 / 651 | 333 / 1,298 |
| Additional structural / association sources | 348 / 0 | 1 / 0 |
| Nonempty historical context / packed sources | 333 / 999 | 333 / 1,299 |
| Annotated irrelevant packed evidence characters | 344,286 | 420,486 |
| Total packed context characters, including query shell | 587,479 | 663,979 |

Compression produced zero reduction on this cohort at every stage. The additional rescue increases unnecessary context. Structural neighbors account for the 348 extra control sources. Association expansion added zero.

The corrected rescue pack produced the same strict-cohort totals as stock rescue. Every one of the 1,299 packed sources was explicitly labelled irrelevant.

An evaluator-only comparison matched all strict cases with 336 genuine memory-required queries at the same three- or four-message lengths. Of the positives, 277 had a required source with absent BM25 or with a vote on the lowest lexical plateau. In 118 positives, expansion supplied at least one group that direct admission missed. The features below use only existing query-level scores and signals. An AUC below 0.5 means higher values tended to appear on strict cases.

| Feature | All 336 positives | 277 with weak lexical support | 118 requiring expansion |
| --- | ---: | ---: | ---: |
| Maximum fused score | 0.845 | 0.845 | 0.782 |
| Gap between top distinct fused scores | 0.513 | 0.608 | 0.698 |
| Maximum raw cosine | 0.834 | 0.845 | 0.805 |
| BM25 coverage | 0.260 | 0.215 | 0.320 |
| Presence of a unique literal anchor | 0.051 | 0.050 | 0.050 |
| Top admitted source has both BM25 and semantic signals | 0.500 | 0.500 | 0.500 |

All 277 weak-lexical positives and all 118 expansion-dependent positives had top fused scores within the strict-case range. Maximum fused AUC for ordinary positives changed from 0.790 in development to 0.950 on the exposed validation fold. A unique anchor appeared in 300 of the 333 strict cases and only one of 336 positives. The inverse association is strong in these fixtures, where topical distractor design frequently creates anchors. The overlap and cohort construction leave the existing signals insufficient for an operational rule. A future diagnostic needs controls matched on anchor incidence and topical overlap, with weakly worded memory dependencies represented explicitly. The experiment uses these signals descriptively.

## Fresh parity and performance

Fresh engine profiles rebuilt the pinned model-backed stores for 15 original synthetic cases. The sample includes four families at each size, two known crowding regressions, and the historical synthetic rescue. This yielded **45/45** matching policy comparisons for Control, Compression, and the corrected rescue. The comparisons checked admissions, expanded source counts, packed group IDs, packed volume, and broken dependencies. The replay of all cases also checked graph-only reconstruction and stock packing against the Iteration 11 records wherever rescue changed admission. It rebuilt 2,537 histories and reused receipts for the identical orders on the other 3,553.

Measurements are in milliseconds as **median / P95 / maximum**. Each size has four matched families, so nearest-rank P95 equals the observed maximum. Index and encoder preparation and channel discovery are shared. Discovery includes frozen channel normalization. The discovery subphase includes the query embed and full-history cosine scoring. Assembly uses the evaluator's exact character counter and the real serializer.

| History | Serial index and encoder preparation | Candidate discovery | Semantic scoring within discovery | Semantic sources scored per case |
| ---: | ---: | ---: | ---: | ---: |
| 250 | 386.84 / 20,357.41 / 20,357.41 | 9.95 / 14.39 / 14.39 | 8.91 / 13.44 / 13.44 | 250 |
| 2,500 | 490.98 / 524.17 / 524.17 | 16.88 / 17.94 / 17.94 | 15.87 / 17.05 / 17.05 | 2,500 |
| 25,000 | 12,308.43 / 13,534.71 / 13,534.71 | 207.32 / 217.69 / 217.69 | 181.75 / 184.63 / 184.63 | 25,000 |

| History | Policy | Fusion and admission | Expansion | Assembly | Complete serial path |
| ---: | --- | ---: | ---: | ---: | ---: |
| 250 | Control | 0.64 / 0.68 / 0.68 | 27.76 / 28.76 / 28.76 | 5.60 / 6.18 / 6.18 | 433.76 / 20,400.28 / 20,400.28 |
| 250 | Compression | 0.72 / 0.78 / 0.78 | 1.06 / 1.42 / 1.42 | 0.24 / 0.30 / 0.30 | 401.73 / 20,368.42 / 20,368.42 |
| 250 | Corrected rescue | 0.84 / 0.91 / 0.91 | 0.77 / 1.30 / 1.30 | 0.19 / 0.29 / 0.29 | 401.69 / 20,368.09 / 20,368.09 |
| 2,500 | Control | 5.69 / 5.82 / 5.82 | 296.08 / 308.92 / 308.92 | 65.67 / 69.85 / 69.85 | 877.76 / 904.58 / 904.58 |
| 2,500 | Compression | 6.13 / 6.26 / 6.26 | 1.08 / 1.63 / 1.63 | 0.24 / 0.32 / 0.32 | 515.73 / 549.16 / 549.16 |
| 2,500 | Corrected rescue | 6.84 / 7.04 / 7.04 | 0.86 / 1.58 / 1.58 | 0.20 / 0.32 / 0.32 | 516.23 / 549.84 / 549.84 |
| 25,000 | Control | 81.05 / 82.42 / 82.42 | 3,008.88 / 3,023.70 / 3,023.70 | 600.98 / 745.89 / 745.89 | 16,262.14 / 17,403.43 / 17,403.43 |
| 25,000 | Compression | 85.43 / 86.39 / 86.39 | 1.07 / 2.57 / 2.57 | 0.23 / 0.33 / 0.33 | 12,600.49 / 13,816.66 / 13,816.66 |
| 25,000 | Corrected rescue | 95.00 / 96.17 / 96.17 | 0.88 / 1.33 / 1.33 | 0.21 / 0.30 / 0.30 | 12,609.58 / 13,824.26 / 13,824.26 |

The compression boundary calculation alone took **0.076 / 0.105 / 0.105 ms** at 250 messages, **0.461 / 0.480 / 0.480 ms** at 2,500, and **4.395 / 4.976 / 4.976 ms** at 25,000. At 25,000 messages the median paired complete-path ratio was **0.780×** for Compression and **0.781×** for corrected rescue. The overall corrected ratio across 15 profiles was **0.794×**. Semantic scoring still examined every source and took a median **62.84%** of Compression's work after index preparation at 25,000 messages. On a cold complete path, building the model-backed store remained the largest cost. The slowest 250-message profile included first-use model startup. Large reductions in expansion and assembly therefore translate into smaller complete-path savings. The sample represents controlled growth on Set A.

| Resource | Measured result |
| --- | ---: |
| Fresh engine profile peak working set | 202.13 MB |
| Offline graph-only replay maximum process peak | 151.08 MB |
| Offline streaming report peak | 32.13 MB |
| Largest logical SQLite store during fresh profiling | 124.28 MB |
| Retained replay case receipts | 10.82 MB |

Development replay took 418.22 seconds and internal validation took 144.33 seconds. Fresh peak RAM is the process-wide working-set peak over the serial profiles. The SQLite figure is logical page storage and excludes transient companion files. Exact profile samples are in `outputs/iteration12/fresh.json`.

## Acceptance and next experiment

**Compression with the existing rescue criterion and Tiered fallback met the frozen Set A gates.** It recovered five original misses before packing, added one packed group over Compression, and preserved every Compression group and dependency at both stages. Both 25,000-message volume reductions exceeded 80%. Fresh latency and memory stayed within their gates. The full-population increase in admitted and expanded material, unchanged strict activation, and four newly available groups still left out of the packed context limit the scope of this result. Keep both frozen references and carry the corrected rescue forward as an experimental candidate.

The next approved experiment should measure the corrected rescue on more diverse long histories and anchor-matched no-memory controls, then examine whether admission can avoid the added short-history context without losing the five rescued groups. The existing history bias and the residual RUMBA tie remain unresolved. The current study uses exposed Set A only.

All 100 tests passed, including the existing 95 and five new regression tests. Ruff lint and formatting, dependency checks, and Git hygiene passed. All 5,406 reconstructed Set B ciphertexts passed opaque inventory and hash verification without decryption.

## Reproduction

Run from the repository root with the completed Iteration 9–11 artifacts and a Windows profile with read access to the pinned Set A datasets. A fresh `outputs/iteration12` directory allows development to start from scratch. An interrupted replay resumes only from matching case and protocol receipts. The first command reads only opaque Set B envelopes and their digest inventory.

```powershell
$python = '.\.venv\Scripts\python.exe'
$git = 'C:\Program Files\Git\cmd\git.exe'
& $python -m llm_memory_lab.iteration10 verify-seal
& $python -m llm_memory_lab.iteration12_trace
& $python -m llm_memory_lab.iteration12 dev
& $python -m llm_memory_lab.iteration12 validation
& $python -m llm_memory_lab.iteration12_signals
& $python -m llm_memory_lab.iteration12_profile
& $python -m llm_memory_lab.iteration12_report
& $python -m pytest --basetemp outputs/iteration12/pytest-tmp
& $python -m ruff check
& $python -m ruff format --check
& $python -m pip check
& $git diff --check
& $git diff --cached --name-only
& $git ls-files --cached --ignored --exclude-standard
& $git ls-files -- outputs/ datasets/ data/
& $git check-ignore -v -- outputs/iteration12/summary.json
& $git status --short
```

To reproduce the inherited Compression selection and its original acceptance check, use the Iteration 11 development, replay, profile, and reporting commands in `docs/ITERATION11.md`. Iteration 12 imports that implementation and authenticates its saved freeze and results.
