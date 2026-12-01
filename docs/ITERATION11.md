# Iteration 11 — Admission and prioritization decoupling

The experiment keeps the frozen Iteration 9 individual unified control and evaluates two changes separately. The first changes which fused-score blocks enter retrieval. The second changes how sources admitted by the weak-vote rescue are prioritized. Both use the original candidate paths, graph extender, and provenance-aware 6,000-character comparison assembler. The production two-seed BM25 configuration remains in effect.

## Protocol

The frozen Set A assignment contains 4,253 development cases and 1,837 internal-validation cases. It preserves family, shared-history, participant, and source assignments. Internal validation is an exposed Set A population. The evaluator authenticates the inherited population, candidate and receipt lineage. Whole-tie curves from Iteration 10 supply the evaluator-only minimum complete boundary and a pre-packing development check. Set B remains sealed.

The primary acceptance gates require zero newly lost pre-packing groups, zero newly broken dependencies, and zero losses of groups the control packed. The existing volume criterion requires at least 80% reductions in both pooled direct and expanded sources across the 25,000-message internal-validation cases. The fresh-engine limits are a 250 MB RAM target, a 500 MB maximum observed peak, and a median paired full-path time no greater than 1.20 times control. The latency estimate charges a candidate for the entire shared ablation scoring pass and uses the same measured preparation and discovery times on both sides.

### Residual admission hypothesis

Iteration 10 A examined a fused-score block with exclusively semantic votes and required its single most frequent exact cosine value to account for at least 25% of the block. That tests one repeated value even when several values repeat thousands of times. An extra distinct source or unequal copy count can move the modal share below 25% with little change in the score distribution.

The proposed score-block compression makes a decision using **all** exact cosine values in the block. If the block contains `W` sources, `D` distinct raw scores, and `H > 0` higher-scoring admitted sources, it tests `W − D ≥ H + D`. The repeated copies must therefore account for at least as much mass as the head plus all distinct representatives. This is a test of observed score repetition. The rule either retains the complete fused tie or excludes it. Raw scores do not reorder candidates in this admission-only comparison.

Grouped development compares three structural variants at the same original cutoff. The base `compression` variant can stop at the first qualifying block. `terminal` only removes the lowest already-admitted block, preserving any other eligible scores. `corroborated` additionally requires a BM25 or anchor signal somewhere in the retained head. The same full-group and dependency gate applies on every changed development case. Selection then minimizes pooled expanded volume at 25,000 messages, followed by total expanded volume. Five deterministic folds of existing development clusters assess stability without splitting matched cases. These tests replace the modal-share statistic and change the guard conditions while leaving the scoring calibration in place.

### Admission and priority comparisons

| Policy | Admitted sources | Priority |
| --- | --- | --- |
| Frozen control | Fused score at least `0.2` | Frozen unified score |
| Iteration 10 A | Frozen A modal-share rule | Frozen unified score |
| Iteration 10 B | Control plus weak-vote rescues | Prior semantic promotion |
| Iteration 10 C | Frozen joint A and B | Prior semantic promotion |
| Scalar-matched | Iteration 10 development scalar `0.19938391427015173` | Frozen unified score |
| Compress | Compression-selected prefix of control | Frozen unified score |
| Rescue-original | Same membership as B | Control prefix, then rescues by frozen score |
| Rescue-tail | Same membership as B | Control prefix, then rescues by raw cosine |
| Combined-original | Compression prefix plus all B rescues | Prefix, then rescues by frozen score |
| Combined-tail | Same membership as Combined-original | Prefix, then rescues by raw cosine |
| Combined-promote | Same membership as Combined-original | B's promoted order restricted to the combined membership |

The weak-vote rescue uses the prior calibrated condition and admits the complete eligible set. Ties in the frozen priority keep sequence order. The semantic-priority tail affects rescued sources only. The scalar reference applies its fixed development cutoff to both folds, with validation results freshly evaluated from the archived channels. Within a case the evaluator shares one structural cache and deduplicates identical ordered inputs. If the current policies have the same seed sequence and match the frozen control receipts, their evidence outcomes are reused. A and C remain pinned Iteration 10 references. Fresh checks rebuild the model-backed indexes for a sample spanning high-volume fallback, successful pruning, weak-vote rescue, and a crowding regression.

## Why Iteration 10 A fell short

Seven families accounted for **174,975 of A's 174,992 excess direct admissions** over the oracle at 25,000 messages. They accounted for **174,970 of the 174,973 excess expanded sources**. Their large `0.5106647885939252` fused block contained exclusively semantic votes, and all seven met the prior head-width condition. The modal-share test alone failed. A fell back to `0.2`, admitting all 25,000 sources per family. The oracle needed only 25 direct and 30 expanded sources across those seven families. Each family's repeated block remained above the operating cutoff, while its complete oracle boundary sat above that block.

| Grouped fold | Family prefix | Higher-ranked head | Largest raw count / full block | A direct / expanded | Oracle direct / expanded |
| --- | --- | ---: | ---: | ---: | ---: |
| Development | `0f6be2b` | 5 | 6,248 / 24,995 | 25,000 / 25,000 | 4 / 5 |
| Development | `40f9c07` | 3 | 6,248 / 24,997 | 25,000 / 25,000 | 3 / 3 |
| Development | `465b84e` | 1 | 6,248 / 24,999 | 25,000 / 25,000 | 1 / 2 |
| Development | `48bbcf5` | 2 | 6,248 / 24,998 | 25,000 / 25,000 | 2 / 3 |
| Internal validation | `191ecf8` | 12 | 6,246 / 24,988 | 25,000 / 25,000 | 12 / 12 |
| Internal validation | `22ff8ff` | 3 | 6,248 / 24,997 | 25,000 / 25,000 | 2 / 4 |
| Internal validation | `31d4230` | 1 | 6,248 / 24,999 | 25,000 / 25,000 | 1 / 1 |

The three validation fallbacks alone explain 74,985 of the 74,988 excess direct admissions and all 74,983 excess expanded sources. The same seven families reached 100% direct admission at 2,500 messages. Eight matched families did at 250 messages. These are consequences of the modal-share formula on repeated distractors. By contrast, the underlying whole-tie ranking needs broad retrieval on some other Set A cases when necessary evidence ranks low or shares a large tie. The oracle is an evaluator check for that distinction. The operational rule has access to the score structure only.

### Grouped development selection

| Development variant | Cases changed / 4,253 | Changed cases missing a group or dependency | Pooled direct / expanded | 25,000-message direct / expanded |
| --- | ---: | ---: | ---: | ---: |
| Compression | 649 | 0 | 160,820 / 251,341 | 145 / 164 |
| Terminal | 647 | 0 | 160,860 / 251,454 | 145 / 164 |
| Corroborated | 647 | 0 | 160,860 / 251,454 | 145 / 164 |

The archived-curve pass took 536 seconds. Compression won on overall volume. The five held-out development splits all had zero unsafe changed cases under the rule selected on their complement. Four selected Compression and one selected Corroborated. Large families fell in three splits with 10, nine, and 21 families. The splits are uneven because they preserve clusters, and two had no 25,000-message cases. `freeze.json` records each split and rule result. The full replay used the frozen unguarded Compression rule and all ordered ablations above.

## How priority affects expansion and packing

Structural links are generated per seed and retained with their provenance. The extender scans seeds in priority order after marking the union of all direct and structural sources. The first eligible association outside that union consumes the sole existing graph addition. Changing membership can mask an old graph target. Changing order at fixed membership can change the winning graph edge. The replay tracks both the edge owner–target pair and target identity.

Assembly first attempts each whole bundle within the budget. If sources are omitted, the unchanged provenance fallback builds reply-connected components from the entire available union, then considers seed exchanges before structural links and graph links. Appending a candidate can promote a previously structural source to the seed phase, change a reply component, or trigger the fallback itself. Preserving the old seed prefix therefore gives a useful priority guarantee without guaranteeing identical evidence at packing. The experiment records direct membership, graph effects, and packed source changes separately, with targeted whole-bundle and fallback traces.

### Development replay

| Policy | Packed groups / 15,143 | Packed gains / losses vs. control |
| --- | ---: | ---: |
| Frozen control | 14,771 | 0 / 0 |
| A | 14,807 | 36 / 0 |
| B | 14,573 | 4 / 202 |
| C | 14,609 | 40 / 202 |
| Scalar-matched | 14,769 | 1 / 3 |
| Compress | 14,812 | 41 / 0 |
| Rescue-original | 14,769 | 1 / 3 |
| Rescue-tail | 14,761 | 1 / 11 |
| Combined-original | 14,810 | 42 / 3 |
| Combined-tail | 14,802 | 42 / 11 |
| Combined-promote | 14,614 | 45 / 202 |

Both rescue orders had B's membership in all 4,253 cases. Relative to B, the frozen-priority rescue changed the graph target in 37 cases and changed the packed source set in 543. Ordering only the rescues by raw cosine changed the graph target in 44 cases and the packed source set in 710. All three orders therefore affect expansion and assembly even at fixed admission. Relative to control, the weaker effect of admission-only rescue still lost one LUFY group and two synthetic crowding groups. These losses matter individually even when a combined setting raises total packed recall.

### The six original misses

All six cases are in development. Compression alone preserves the control outcome on them. Every rescue variant, including each combined setting, recovers the same five groups before packing. The priority choice changes their final retention.

| Case | Group | Recovered before packing with rescue | Packed with original or semantic-tail priority | Packed with promotion |
| --- | ---: | --- | --- | --- |
| Synthetic `1199dd18e… / paraphrase-0` | 0 | Yes | Yes | Yes |
| RUMBA `cc6e45c51bf3c5cf7cc2b32b2db9b943` | 0 | Yes | No | No |
| LUFY `8628871bbdacecc34ee387af2391820a` | 0 | Yes | No | Yes |
| ConvoMem `0ec1b2a630a0c3381fad3afa5c3701e3` | 1 | Yes | No | No |
| ConvoMem `09d4a4569f06f07c50d7a2936397623f` | 1 | Yes | No | No |
| RUMBA `7f6d0a3ed18c58879fc40672b4891fa9` | 1 | No | No | No |

The remaining RUMBA group's four supports have no lexical or anchor signal. They occupy raw ranks 60, 95, 183, and 190 within a 194-member fused tie at `0.1772012987`. With the frozen priority, recovering that group and keeping all other evidence needs 280 direct sources instead of 86. The observed raw scores offer little support for a selective rescue. This iteration kept the existing cutoff and retrieval paths for that case.

## Complete Set A results

| Policy | Direct / expanded sources | Pre-packing groups / 22,447 | Packed groups / 22,447 | Packed gains / losses vs. control | Internal-validation packed groups / 7,304 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Frozen control | 1,148,221 / 1,766,423 | 22,441 | 21,977 | 0 / 0 | 7,206 |
| A | 447,107 / 580,331 | 22,441 | 22,027 | 50 / 0 | 7,220 |
| B | 1,294,055 / 1,863,977 | 22,446 | 21,686 | 7 / 298 | 7,113 |
| C | 592,941 / 677,885 | 22,446 | 21,736 | 57 / 298 | 7,127 |
| Scalar-matched | 1,294,055 / 1,863,977 | 22,446 | 21,975 | 1 / 3 | 7,206 |
| Compress | 230,097 / 363,883 | 22,441 | 22,032 | 55 / 0 | 7,220 |
| Rescue-original | 1,294,055 / 1,863,977 | 22,446 | 21,975 | 1 / 3 | 7,206 |
| Rescue-tail | 1,294,055 / 1,863,977 | 22,446 | 21,967 | 1 / 11 | 7,206 |
| Combined-original | 375,931 / 461,437 | 22,446 | 22,030 | 56 / 3 | 7,220 |
| Combined-tail | 375,931 / 461,437 | 22,446 | 22,022 | 56 / 11 | 7,220 |
| Combined-promote | 375,931 / 461,437 | 22,446 | 21,741 | 62 / 298 | 7,127 |

Every policy preserved all control pre-packing groups and introduced zero broken dependencies across the 6,090 cases. Compression alone gained 41 packed groups in development and 14 in internal validation. The rescue policies gained five pre-packing groups in development. Internal validation had complete pre-packing recall for all 7,304 groups under every configuration. All newly lost packed groups for Rescue-original and Rescue-tail occurred in development. Any such loss fails the acceptance gate, regardless of gains on other cases.

The held-fixed priority comparison separates the large promotion effect from the residual admission effect. Comparing the combined policies repeats the same intervention after the compression prefix has removed the repetitive suffix. Switching from Combined-promote to Combined-original leaves direct and expanded counts unchanged at the pooled level and reduces paired packed losses from 298 to three. Switching only the tail to raw cosine raises those losses to 11. `evidence-changes.json` lists each changed case, group, dependency, and the six original missing groups with archived supporting scores.

### Fixed-membership and packing traces

| Comparison with B, same membership in all 6,090 cases | Cases with changed graph edge | Cases with changed graph target | Cases with changed packed source set | Cases with changed packing and unchanged graph edge |
| --- | ---: | ---: | ---: | ---: |
| Rescue-original or scalar-matched | 82 | 55 | 864 | 817 |
| Rescue-tail | 115 | 72 | 1,101 | 1,023 |

Relative to the frozen control, Rescue-original changed graph target in 341 cases. Its three packed group losses occurred with the control graph edge unchanged. The 11 Rescue-tail losses affected ten synthetic groups and one LUFY group. Ten occurred with the control graph edge unchanged. At fixed B membership most packed-set changes therefore persisted with the full graph edge held constant.

The targeted traces isolate two specific mechanisms without changing assembly.

- **Promotion at fixed membership.** In `0a4ca7da… / similar-500`, B and Rescue-original had the same 505 seeds and no graph edge. B left four of five groups after the whole-bundle pass and three after fallback. Rescue-original retained all five at both stages. In fallback, group 0 would have raised B's occupied context from 5,771 to 6,357 characters. Keeping the frozen priority offered it at 1,202 characters and packed it at 1,788.
- **Admission with the original priority.** In `666148cd… / similar-50` and `/ similar-500`, the control and Rescue-original packed all five groups in the first pass, and the graph stayed empty. In the 500-distractor case, the control completed without fallback. Admitting more seeds triggered fallback and left its group 0, a structural source, until a 256-character addition would have raised context from 5,957 to 6,213. In the 50-distractor case, fallback retained group 0 at 5,876 characters under control. With the appended rescues, it would have reached 6,198. These losses expose an assembly limitation. A later fallback can discard evidence that the first pass successfully packed even when the original seed priority is preserved.

The third Rescue-original loss was LUFY `f337694e6eb3535a181a33466b5f7ba5`, group 0. Together the synthetic examples and this LUFY case account for every loss under both Rescue-original and Combined-original. `packing-traces.json` retains priority lists, first-pass groups and omissions, graph links, and fallback decisions for the targeted synthetic cases.

## Matched history sizes and broad retrieval

The same 51 families and 196 annotated groups appear at each size. The table reports absolute direct / expanded volumes. Rescue-original, Rescue-tail, and the scalar-matched control all share the frozen control volume in this cohort. Each combined policy shares the Compression volume.

| Messages | Frozen control and B | A and C | Compression and combined | Per-case whole-tie oracle |
| ---: | ---: | ---: | ---: | ---: |
| 250 | 7,104 / 10,639 | 2,156 / 2,177 | 191 / 215 | 172 / 212 |
| 2,500 | 70,295 / 106,075 | 17,664 / 17,685 | 191 / 215 | 172 / 212 |
| 25,000 | 702,170 / 1,060,451 | 175,164 / 175,185 | 191 / 215 | 172 / 212 |

At every size Compression and the combined policies packed 196 groups, matching A and C. The frozen control, B, the two uncombined rescue policies and the scalar control packed 191. At 25,000 messages, Compression's direct and expanded median / P95 / max were both **3 / 12 / 12**. The oracle's direct distribution was **2 / 11 / 12** and its expanded distribution was **3 / 12 / 12**. A's P95 and maximum at that size were 25,000 for both source counts. `growth-diagnosis.json` carries each family's exact frozen boundary, oracle boundary, and semantic block statistics across sizes.

Across the full evidence-bearing population, Iteration 10's oracle needed 40,502 direct and 68,535 expanded sources for all 22,447 groups. Compression used 230,097 direct and 363,883 expanded across all cases and retained the control's six pre-packing misses. With a diagnostic definition of broad as an oracle requiring at least 90% of the available history, there were **410** broad cases, 409 synthetic and one RUMBA. Compression changed none of their admission boundaries. The rule distinguishes the studied repetitive suffixes from those broad cases on Set A. Broad necessity here describes the frozen whole-tie ranking and annotations, and synthetic repeats limit transfer.

## Strict no-memory

Every policy activated retrieval on **333/333** strict no-memory families. The frozen control, A, and Compression admitted 651 direct sources and expanded and packed 999. B, C, the scalar reference, and all new rescue policies admitted 1,298 and expanded and packed 1,299. All those strict-cohort sources were explicitly irrelevant. Compression's reduced retrieval volume elsewhere left the unnecessary-activation problem intact.

## Fresh parity and resources

The archived-channel replay completed development in **536.35 s** and internal validation in **379.37 s**. The replay peaked at **150.89 MB** working set. It rebuilt 3,437 graph stores, with median / P95 / max preparation of **7.33 / 79.66 / 5,027.56 ms**. The retained case receipts total **58.87 MB**. Offline report aggregation loaded the receipts together and reached an observed **352.48 MB** working set in a process sample. A second check rebuilt the lexical, semantic and graph indexes for ten synthetic cases under the pinned CPU encoder. All **110/110** policy outcomes reproduced the corresponding frozen-channel outcomes, including seed counts, evidence identities at the group level, evidence and context sizes, and dependencies. The profile includes both folds, four 25,000-message cases, a weak-vote rescue, and a priority-induced crowding regression. Fresh comparisons are limited to synthetic cases.

| Fresh measurement | Observed result |
| --- | ---: |
| Peak working set over ten serial profiles | 245.15 MB |
| Common preparation at 25,000 messages | 8.10–11.48 s |
| Largest SQLite logical store | 124.28 MB |
| Median paired end-to-end ratio, Compress / control | 0.772× |
| Median paired end-to-end ratio, Rescue-original / control | 1.002× |
| Median paired end-to-end ratio, Rescue-tail / control | 1.002× |
| Median paired end-to-end ratio, each combined policy / control | 0.772× |

The first cold profile included 23.28 s of preparation. In the 25,000-message validation fallback `191ecf8…`, Compress selected and expanded 12 sources where the control selected and expanded 25,000. Expansion took **1.57 ms** instead of **2,803.80 ms**. The profile's latency ratios include common index preparation and discovery and charge each candidate for the full shared scoring pass. The ratios describe this selected sample. SQLite sizes use logical pages, and the memory readings are process working-set peaks across serial comparisons.

## Acceptance and next action

**Compression alone cleared the frozen Set A gates.** At 25,000 messages it reduced validation direct volume from 168,766 to 46 and expanded volume from 234,379 to 51. The reductions were **99.97%** and **99.98%**. It preserved all control evidence and dependencies, added 55 packed groups across Set A, and met the resource limits. The six original pre-packing misses remained under Compression alone.

Every combined policy cleared the large-history volume gate but lost previously packed evidence. The rescue-only policies retained the control volumes on the matched large histories and failed the packed-evidence gate. Keep the frozen experimental control as the reference and carry Compression forward as the admission-only candidate. The repeated-template result warrants a broader approved test of score distributions before any production decision. For weak-vote rescue, focus next on how the assembler treats already available evidence when a formerly structural source becomes a seed. Keep that assembly question separate from the admission result. Strict no-memory activation and the low RUMBA plateau remain distinct open cases.

All 95 tests passed, including the original 90 and five regression tests. Ruff lint and formatting, dependency checks, and Git hygiene passed. The verification rehashed all 5,406 reconstructed Set B envelopes and their inventory without decryption.

## Reproduction

Run from the repository root under a Windows profile with read access to the pinned conversational datasets. Keep the completed Iteration 10 archives and start with a fresh `outputs/iteration11` directory for development. After freezing, resume a fold with its replay command. Existing receipts must match the frozen case identity and signature.

```powershell
$python = '.\.venv\Scripts\python.exe'
$git = 'C:\Program Files\Git\cmd\git.exe'
& $python -m llm_memory_lab.iteration10 verify-seal
& $python -m llm_memory_lab.iteration11 develop
& $python -m llm_memory_lab.iteration11 dev
& $python -m llm_memory_lab.iteration11 validation
& $python -m llm_memory_lab.iteration11 profile
& $python -m llm_memory_lab.iteration11_report
& $python -m pytest --basetemp outputs/iteration11/pytest-tmp
& $python -m ruff check
& $python -m ruff format --check
& $python -m pip check
& $git diff --check
& $git diff --cached --name-only
& $git ls-files --cached --ignored --exclude-standard
& $git ls-files -- outputs/ datasets/ data/
& $git check-ignore -v -- outputs/iteration11/summary.json
& $git status --short
```
