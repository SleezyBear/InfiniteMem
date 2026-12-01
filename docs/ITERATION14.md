# Iteration 14 — Evidence delivery and prioritization

The experiment starts from Iteration 12's corrected rescue. Discovery, Compression, weak-vote rescue, graph and structural expansion, and the 6,000-character experimental condition are pinned. All ordering changes are confined to offline fallback assembly. The original frozen unified control and Iteration 11 Compression remain reference policies. Set A has been extensively exposed, including its internal-validation fold. Production defaults remain unchanged and Set B stays sealed.

## Where the available evidence is lost

The audit rebuilt the frozen expanded pools from the original candidate traces. For each omitted group it traced the reply component, the seed rank and calibrated and raw retrieval scores, each packing attempt, and the identities and annotations of earlier accepted sources. External sources without positive or explicit negative labels are reported as unannotated.

| Omitted group | Supporting source sequence and admitted rank | Raw semantic score | Earlier packed sources at the reported attempt | Used → proposed chars | Smallest joint complete pack |
| --- | --- | ---: | --- | ---: | ---: |
| LUFY `8628871b…`, group 0 | 2, rank 32 of 84 | 0.41586 | 25 unannotated | 5,973 → 6,243 | 495 |
| RUMBA `cc6e45c5…`, group 0 | 321, 322, 324 at ranks 176–178 of 189. Sequence 323 via structure | 0.18494, 0.27020, 0.20450, 0.09539 respectively | 4 unannotated | 5,871 → 6,122 at the least-cost attempt | 794 |
| ConvoMem `0ec1b2a6…`, group 1 | 97, rank 102 of 107 | 0.24457 | 1 necessary, 16 unannotated | 5,829 → 6,261 | 1,126 |
| ConvoMem `09d4a456…`, group 1 | 179, rank 60 of 62 | 0.25600 | 1 necessary, 16 unannotated | 5,842 → 6,173 | 968 |

All four rescued groups have a direct witness with the lowest BM25 vote, `0.1090416092`, no unique anchor, semantic vote `0.5106647886`, and original fused score `0.1993839143`. The RUMBA structural alternative scored `0.1243736512` and had a lower semantic vote. The recorded supporting turns carry no explicit reply parent or additional annotated dependency. Both RUMBA sessions and both groups in each ConvoMem case fit jointly under the atomic reply-component condition. ConvoMem had already packed its other group at the failed attempts. RUMBA failed to pack its other session as well. In that other session a direct source had rank five and fused score `0.6279536410`, but its first attempt still proposed 7,099 characters. The shortfall is caused by earlier budget commitments as well as late admission-derived priority. The earlier external records lack evidence annotations, so their irrelevance cannot be inferred from the trace.

`outputs/iteration14/audit.json` records exact occupied source sequences, attempts, and whole-component witnesses. The four minima above are from the exhaustive targeted Iteration 13 capacity check and match the feasible witnesses in this audit. They include the query shell and all required groups, measured jointly.

### Broader development audit

Corrected rescue left 350 evidence-bearing questions incomplete after packing, 277 in development and 73 in exposed validation. In development, 276 of the 277 had every required group in the expanded pool. The audit exhaustively searched the available reply-component options for joint coverage, stopping upon finding a fitting witness. **275 of the 276** had a joint complete pack at 6,000 characters. The single remaining complete expanded pool with no joint witness was synthetic. The incomplete RUMBA expanded pool is a separate admission case. The 275 feasible cases include **41 synthetic, 106 RUMBA, 20 LUFY, and 108 ConvoMem** questions. This establishes a general delivery shortfall relative to the evaluator's feasible pack. It does not establish a label-free ordering that preserves every already-packed group.

### The unresolved RUMBA admission miss

For `7f6d0a3ed18c58879fc40672b4891fa9`, discovery scored all 280 sources, including the four necessary turns at sequences 149–152. They have raw cosine `0.024835`, `−0.076726`, `0.052890`, and `−0.062451`, no BM25 or unique anchor, and all calibrate to the same `0.1772012987` semantic-only vote. That score is below the frozen `0.2` threshold. Weak-vote rescue applies to lexical interference, which is absent here. The corrected policy admits 86 seeds and expands to 158 sources. Expansion reaches none of the four turns. Discovery succeeds, score discrimination is weak, admission excludes the whole tie, and expansion does not provide substitute reach.

Even reordering the low plateau by raw cosine would put the best required turn at rank 60 within it. The other three rank 95, 183, and 190. An order-preserving raw-prefix extension therefore needs at least 60 extra direct sources in this case to get a first direct witness. A tie-preserving lower fused cutoff would admit the other 194 sources in this history. The evaluator's frozen whole-tie oracle uses 280 direct sources for complete pre-packing recall. Existing signals provide no defensible selective admission correction. The experiment leaves this case untouched by any upstream policy change.

## Packing ablations and acceptance

The evidence suggests testing whether the existing semantic signal can improve the order of complete evidence components competing for budget. The two alternatives use only frozen scores and original provenance. Both keep the original first pass. An overflow activates the existing reply-aware fallback with a different root visitation order. All available members of each reply-connected component remain atomic. There are no per-query quotas, reserved slots, labels, thresholds, or altered expansion edges.

| Rule | Fallback behavior |
| --- | --- |
| Tiered reference | Primary seed exchanges, primary structural, rescued seed exchanges, rescued structural, graph |
| Semantic ties | Keep those phases. Within each seed-exchange phase prefer higher raw cosine inside equal original fused-score bands. Exact equality preserves the existing sequence order. |
| Shared seed | Compare all direct seed exchanges before structural sources. Use the original fused score for primary seeds and the qualifying calibrated semantic vote for rescued seeds. Break equal comparison scores by raw cosine with stable order thereafter. Keep primary structural, rescued structural, and graph phases in their original relative order. |

The shared-seed comparison isolates packing priority from admission, expansion and first-pass ordering. It tests the same semantic-vote motivation as weak rescue while exposing the risk of moving weak lexical candidates ahead of older structural evidence. The protocol fixes both alternatives and acceptance before the 4,253 grouped development cases. Choose the alternative with the fewest packed group losses, then fewest new broken dependencies, then most gains. The selected rule is frozen before the 1,837 exposed internal-validation cases. Acceptance requires zero lost pre-packing or packed groups, zero newly broken dependencies, at least one new packed group, at least 80% reductions in direct and expanded volume at 25,000 messages against the original control, median serial latency at most 1.20× Tiered, and the 250 MB engine target and 500 MB maximum.

### Grouped development

| Rule | Newly packed groups | Previously packed groups lost | Newly broken dependencies | Four known omissions recovered |
| --- | ---: | ---: | ---: | --- |
| Semantic ties | 81 | 60 | 0 | None |
| Shared seed | 81 | 307 | 0 | LUFY `8628871b…` group 0 and ConvoMem `09d4a456…` group 1 |

Semantic ties was frozen for the full applicable Set A comparison as specified. Its 60 development losses already fail the recall gate. Shared seed remained a development ablation. Its two targeted successes come with wider losses, so those successes do not support using it as the primary policy. Neither changes unrestricted evidence or recovers the missing semantic-only RUMBA session.

### Complete Set A evaluation

| Policy | Direct / expanded sources | Unrestricted / packed groups, of 22,447 | Complete questions pre / packed, of 5,461 |
| --- | ---: | ---: | ---: |
| Original frozen control | 1,148,221 / 1,766,423 | 22,441 / 21,977 | 5,455 / 5,055 |
| Iteration 11 Compression | 230,097 / 363,883 | 22,441 / 22,032 | 5,455 / 5,110 |
| Iteration 12 Tiered corrected rescue | 375,931 / 461,437 | 22,446 / 22,033 | 5,460 / 5,111 |
| Semantic ties | 375,931 / 461,437 | 22,446 / 22,064 | 5,460 / 5,124 |

| Semantic ties vs. Tiered | Cases | Newly packed groups | Previously packed groups lost | Newly broken dependencies |
| --- | ---: | ---: | ---: | ---: |
| Development | 4,253 | 81 | 60 | 0 |
| Exposed internal validation | 1,837 | 26 | 16 | 0 |
| Synthetic | 4,699 | 2 | 56 | 0 |
| RUMBA | 547 | 72 | 13 | 0 |
| LUFY | 344 | 10 | 0 | 0 |
| ConvoMem | 500 | 23 | 7 | 0 |
| All | 6,090 | 107 | 76 | 0 |

The full result has a net gain of 31 packed groups. The gate counts the 76 losses individually because Tiered already demonstrated they fit under the same budget. None of the four known omissions recovered under Semantic ties. For example, synthetic `71482419… / similar-10` gained group 10 and lost group 5 in the same case. The validation crowding case `6a9b29e1… / similar-500` lost group 0 without a gain. The complete per-case group delta and dependency record is in `outputs/iteration14/evidence-changes.json`.

Among the 11 matched 25,000-message validation cases, all 47 required groups remain packed. Both Tiered and Semantic ties use 46 direct and 51 expanded sources versus 168,766 and 234,379 under the control. The **99.97%** direct and **99.98%** expanded reductions are preserved. All 333 strict no-memory cases continue to receive historical context. Tiered and Semantic ties each admit 1,298 direct sources, expand and pack 1,299 explicitly irrelevant sources, and use 663,979 serialized context characters including query shells. The original control and Compression each pack 999 such sources in 587,479 characters. No no-memory rule was evaluated.

### Resource measurements

The replay reused frozen outputs for 3,721 cases whose entire expanded pool already fit. It rebuilt 2,369 overflow histories, preserving the frozen admission and expansion counts, unrestricted group IDs, and dependency IDs in the rebuilt cases. Development took 227.23 seconds and validation took 96.68 seconds. The highest offline replay working set was 151.25 MB, and report aggregation used 33.88 MB.

Six fresh synthetic engine profiles covered 250, 2,500 and 25,000 messages plus affected crowding cases. All **12** Tiered and Semantic ties policy comparisons matched the archived-channel outcomes. The furthest-growth profile used a 124.28 MB logical SQLite store. Fresh engine peak working set was **151.08 MB**. The latency comparison charges both policies for the shared index, discovery, admission, expansion and first pass and adds the separately timed fallback per policy. The first sample includes cold model startup. The three growth samples fit after Compression, so the actual fallback work is represented by the crowding samples.

| Fresh latency in ms, median / P95 / max | Tiered | Semantic ties |
| --- | ---: | ---: |
| Complete serial path | 580.25 / 9,197.17 / 9,197.17 | 580.15 / 9,197.17 / 9,197.17 |
| Fallback phase | 0.133 / 2.699 / 2.699 | 0.134 / 3.558 / 3.558 |

The paired median full-path ratio was approximately **1.000×**. This sample provides parity and a resource check. Its observed timing differences are small relative to index preparation.

### Acceptance

**Retain Iteration 12's corrected rescue with Tiered fallback.** Semantic ties meets the observed unrestricted recall, dependency, large-history selectivity and resource conditions. Its 76 individual packed losses disqualify it under the preregistered retention gate despite the aggregate gain. Existing score ordering helps some over-budget external histories and harms crowded synthetic ones. The next packing study should isolate component cost, corroboration, and the evidence already preserved by Tiered on a fresh diagnostic inventory before testing another global reorder.

## Independent validation readiness

**Freeze the existing Tiered configuration for an independent experimental comparison.** Its Set A preservation and resource evidence support a locked test, while the ordering ablations fail the retention condition. Independent execution is pending explicit authorization and a custodian-approved evaluator for the eligible sealed inventory. Deployment readiness requires separate evidence because unnecessary short-history context, the four feasible packing omissions, and the below-cutoff RUMBA session remain unresolved. Set A itself provides no independent confirmation.

| Configuration or implementation | SHA-256 |
| --- | --- |
| Iteration 12 candidate freeze | `91ae6e30ddd928ff2bade391e8589599268bffbbd0a88fa833c7c8ea3c1cc1b6` |
| Iteration 12 replay protocol | `893f2de4a171dd8aadfc0dfd2e1e1620708012da01fedd074b550b48493852c5` |
| Iteration 9 calibration and policy selection | `5ac0a5ec56e216e8a18c0985336820b3f499fe1296f84850dfc650098d42cc34` |
| `iteration11_rules.py` | `f54304f3de001e46260bae58e440b89725f1b0cbf19d1f275949774b7e1c98ce` |
| `iteration12_profile.py` frozen admission implementation | `e0acd44bfffea19e86babb3db3c456ed9778811d578a5913aee8ff4574fbc633` |
| `iteration12_packing.py` | `98172821c9efbf5d16bfa8a8f7d538505c9550787c5fbce27a9b43dc2399853c` |
| `assembly.py` | `2686b5a02b4c402a60ad60a5b72984c9a4f8654bb0d759f0f9b783479c0457e3` |
| MiniLM artifact manifest `minilm.json` | `2307653361f7b1d279605334206337d128434433f9630fa72cf97f72e28c4806` |

The candidate manifest adds the score, indexing, expansion, serialization, source loading and runtime pins. The fixed policy uses the `0.2` calibrated weighted cutoff, Iteration 11's semantic-only duplicate-mass prefix rule, and Iteration 12's weak-vote rescue appended in original fused order. It shares the existing expansion routines, first pass and Tiered fallback. The experimental context condition is 6,000 characters.

The complete `outputs/iteration14/candidate-manifest.json` has SHA-256 `19105eea4a40ec7eef56e8bb846bd38afb684ce5fcb893cb6e794f74c42094ef`. The Iteration 14 ablation freeze SHA-256 is `569269f6848931b67a25e0a5220fd1d915316d20a7d75985f05a3dfd84cb34b2`.

### Proposed independent acceptance and execution

1. Before any evaluation, pin the exact candidate and both reference policies, the model bundle and dependency versions, the authorized eligible case roster, and the analysis protocol. Keep evaluator labels with the independent custodian. Confirm the baseline and record expected case counts and subgroup gates before the sealed results are available.
2. Verify opaque receipt and ciphertext integrity against the approved inventory and verify the population pins. This iteration verified 5,406 reconstructed ciphertexts against `c2994f81446d93da2c8ec93f6ab861f2599f5cdcc23f9d4cecbfc7d846f271d3`. The historical digest `3a14f665bafe6af36636f2ea87ed871d8812a3e0d6da10a6fc074e1e884ccaad` is different. Any evaluator that requires the historic ciphertext identity remains blocked with the reconstructed archive. A separate approved custody and ancestry decision is required for that archive. Preserve the historic gate.
3. With explicit authorization and a verified independent execution path, run a single frozen paired comparison on the approved roster. Validate the admission and evidence hashes, report case disposition and parity, and release only agreed metrics without transferring sealed case material into development. Run representative serial resource profiles with the same pinned model. No independent evaluation was executed here.
4. Require zero paired losses of labelled unrestricted or packed groups and zero newly broken dependencies against the frozen control and Compression. Require at least one packed group gain over Compression. Report complete-question recall, per-group deltas, source volumes, packed characters, strict no-memory activation and explicitly irrelevant context by cohort. Where the roster contains the preregistered matched 25,000-message cohort, require at least 80% reduction in direct and expanded volumes versus control. Treat absent cohorts as unevaluable and avoid post hoc substitutes.
5. Require median paired serial preparation latency at most 1.20× control and an engine peak within the 250 MB target, with 500 MB as the hard ceiling. Report P95 and maximum as well. Treat an integrity failure, incomplete inventory, or observed evidence regression as failure to clear independent readiness for a later production decision.

## Reproduction

Run with the frozen Iteration 12 and Iteration 13 artifacts. External Set A replay requires the Windows profile with read access to the pinned local datasets. Existing replay receipts are reused only if their protocol and identities match.

```powershell
$python = '.\.venv\Scripts\python.exe'
$git = 'C:\Program Files\Git\cmd\git.exe'
& $python -m llm_memory_lab.iteration10 verify-seal
& $python -m llm_memory_lab.iteration14_audit
& $python -m llm_memory_lab.iteration14 dev
& $python -m llm_memory_lab.iteration14 validation
& $python -m llm_memory_lab.iteration14_profile
& $python -m llm_memory_lab.iteration14_report
& $python -m pytest --basetemp outputs/iteration14/pytest-tmp
& $python -m ruff check
& $python -m ruff format --check
& $python -m pip check
& $git diff --check
& $git diff --cached --name-only
& $git ls-files --cached --ignored --exclude-standard
& $git ls-files -- outputs/ datasets/ data/
& $git check-ignore -v -- outputs/iteration14/summary.json
& $git status --short
```

All 110 tests passed, including the original 105 and five new regression tests. Ruff lint and formatting, dependency verification, and Git hygiene passed. The opaque check verified all 5,406 reconstructed ciphertexts. The Iteration 14 files remain unstaged.
