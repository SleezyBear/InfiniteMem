# InfiniteMem Checkpoint 4 — Independent validation preparation

> **Historical record.** The provisioning and custody instructions below are superseded by
> [the simple local evaluator](CHECKPOINT4_EVALUATION.md). The frozen scientific protocol still applies.

**Preparation complete. Independent execution is blocked pending explicit authorization and approval of a custodian-controlled Set B adapter.** The frozen candidate is Iteration 12 Compression with weak-vote rescue and Tiered fallback. This checkpoint adds a four-policy comparison kernel and a separate complete-inventory reducer. Set B stayed sealed. The existing retrieval and assembly implementations are unchanged.

The [machine-readable freeze](checkpoint4.freeze.json) has SHA-256 `855c3851ce7249b73f56c1faeab432c607360adb4173baf6a41f1df4b40712db`. The gates carry forward the [Iteration 14 plan](ITERATION14.md). [Iteration 8](ITERATION8.md), [Iteration 9](ITERATION9.md), [Iteration 10](ITERATION10.md), [Iteration 11](ITERATION11.md), [Iteration 12](ITERATION12.md), and [Iteration 13](ITERATION13.md) document registration, calibration, and candidate lineage.

## Frozen candidate and comparators

All four policies use the same historical prefix, query, and 6,000-character condition. Production uses `RetrievalConfig()` with original whole-bundle assembly. Its lexical candidate allowance is 12, the seed limit is two, the adjacency radius is one, and the reply limit is two. The experimental policies share the uncensored individual-message FTS5, literal-anchor, and semantic discovery routines. MiniLM uses the pinned quantized CPU model, two intra-op threads, 256-token WordPiece, masked mean pooling and L2 normalization.

For each original source, BM25 uses the negated raw result divided by the best negated result, with the frozen unit fallback for a zero best result. Only unique literal matches provide anchor votes at raw value one. Semantic cosine maps from `[-1,1]` to `[0,1]` for the bin lookup. The 20-bin calibration clamps the bucket to `0…19`. Fusion is the weighted mean over present votes. The approximate weights are `0.288684`, `0.050000`, and `0.083784` for BM25, anchor, and semantic respectively. Exact weights and vote tables are bound by the Iteration 9 selection hash. The unified list admits scores at least `0.2`, ordered by descending fused score and ascending original sequence.

| Policy | Admission | Expansion and assembly |
| --- | --- | --- |
| `production` | Two-seed BM25 | Original dialogue expansion and whole-bundle assembly |
| `control` | Full frozen `0.2`-qualified list | Experimental structural and graph expansion, then stock provenance fallback |
| `compress` | Frozen Compression prefix | Same experimental expansion and stock provenance fallback |
| `corrected` | Compression prefix, then the whole eligible rescue suffix in original fused and sequence order | Same experimental expansion and Tiered fallback |

Compression stops before the first complete semantic-only fused-score tie that has a nonempty higher head and satisfies `W − D ≥ H + D`, where `W` is tie width, `D` the count of distinct exact cosine values and `H` the higher head size. If the test never fires, it keeps the entire qualifying list. Rescue adds each below-cutoff source with a present BM25 vote on the lowest calibrated plateau, no unique anchor, and a calibrated semantic vote at least `0.2`. Rescues keep their original frozen ranking within the suffix. All policies preserve original records.

Experimental expansion uses the frozen structural rules and original seed order. The graph adds at most one new source outside the union of seeds and structural reach. The source map deduplicates original message IDs. Assembly first tries whole bundles. If there are omissions, Tiered visits primary seed exchanges, primary structural links, rescued seed exchanges, rescued structural links, then graph. Reply-connected components stay atomic. With no rescue suffix Tiered uses stock provenance fallback. When all sources fit, the first pass supplies the result.

| Frozen prerequisite | SHA-256 |
| --- | --- |
| Iteration 14 candidate manifest | `19105eea4a40ec7eef56e8bb846bd38afb684ce5fcb893cb6e794f74c42094ef` |
| Iteration 12 candidate freeze | `91ae6e30ddd928ff2bade391e8589599268bffbbd0a88fa833c7c8ea3c1cc1b6` |
| Iteration 12 protocol | `893f2de4a171dd8aadfc0dfd2e1e1620708012da01fedd074b550b48493852c5` |
| Iteration 9 calibration and selection | `5ac0a5ec56e216e8a18c0985336820b3f499fe1296f84850dfc650098d42cc34` |
| `requirements.lock` | `b5615e96e82b39f9c8fe1525d2ecb675a7d06c003d9307eaf59b275a9e182c4b` |
| `requirements-semantic.lock` | `47ec373066362c4c9b726eac0e78a49797be3cb1d39c04e7b1df184ac4efa028` |

The manifest records package source hashes, Python executable and SQLite library identity, four verified MiniLM artifacts, locked dependency versions and installed distribution `RECORD` hashes, and the app-local native ONNX DLL hashes. The installed `RECORD` hashes are metadata fingerprints. Approved runtime provisioning must authenticate its wheels or binaries. The measured environment uses Windows Python 3.12.10, SQLite 3.49.1, ONNX Runtime 1.32.0, NumPy 2.5.5, and tokenizers 0.23.3.

## Opaque population audit

The audit checked every expected receipt name, ordered case list, and plan link; every ciphertext hash and envelope; and exact agreement with reconstruction closure. It verified the five original plan hashes and pinned the separate NoLiMa plan.

| Plan | Verified SHA-256 |
| --- | --- |
| Starter | `289023e36445dadb750465a896c7d1790cdc1d4fca89bb4fa1e5b7e742f578c4` |
| Synthetic continuation | `bde6c2b94337b6192398a6d7d87306cdbf353fda2e30085abd787768b811bfad` |
| Standalone | `4df9a915d40568ee8e2c5a1d731a1030142f8f1920bde3f15165ee44b4c01970` |
| RUMBA/LUFY | `24d8d997e4c41f1fc75b91d5a8fe99867a34fa25237850c70ec3d95849204f78` |
| ConvoMem | `ce391b870ea5df8ff22464757aad20967ba11a523055375726ce91e1eef338d1` |
| Separate reconstructed NoLiMa plan | `6b79c7448ff6d0b1eebaa070d468c6cd1ae55809a2524e1843ba4a8c35681f42` |

| Track | A eligible execution cases | B eligible execution cases | B opaque pairs |
| --- | ---: | ---: | ---: |
| Synthetic starter and generated | 4,399 | 4,415 | 4,415 |
| Standalone | 300 | 300 | 300 |
| RUMBA and LUFY | 547 + 344 | 990 + 136 | 75 |
| ConvoMem | 500 | 500 | 500 |
| NoLiMa document stratum | 0 | 116 | 116 |
| Total | 6,090 | 6,457 | 5,406 |

The 75 conversational pairs group 1,126 B cases by dialogue. Before exclusions, A had 902 registered RUMBA/LUFY questions and B had 1,138. Eleven A and six B LUFY questions lacked unambiguous evidence, and six B RUMBA questions were repeats. Each set has 1,818 registered synthetic base families. Arithmetic equivalence removes 296 A and 304 B families from eligibility credit, leaving 1,522 and 1,514, while retaining their planned execution instances. B's credited strict cohort has 326 families and its planned 25,000-message cohort has 51. The 116 document cases must be reported separately because Set A has no corresponding stratum. The pinned ConvoMem registration audit records 5,009 abstentions, 5,536 items without exact annotation maps, 24 correlated variant exclusions, and 11,318 eligible families outside the selected total of 1,000. Those dispositions create no missing execution receipts.

The audit verified disjoint synthetic family and conversational question identities and rebuilt the RUMBA/LUFY split for 153 dialogues from history text alone. It matched the original participant and connected-component assignments, rehashed all 329 pinned ConvoMem files, and verified disjoint ConvoMem case, person, source and component identities. The selected and filler ConvoMem fingerprints have zero cross-set overlaps. Across RUMBA/LUFY histories and selected ConvoMem histories and fillers, the audit counted 923 A and 909 B normalized history fingerprints with zero cross-set overlap. These checks establish registered and exact-source separation. NoLiMa's shared book component is wholly B and semantic similarity between corpora remains possible.

| Identity | SHA-256 |
| --- | --- |
| Original historical ciphertext inventory | `3a14f665bafe6af36636f2ea87ed871d8812a3e0d6da10a6fc074e1e884ccaad` |
| Reconstructed DPAPI inventory | `c2994f81446d93da2c8ec93f6ab861f2599f5cdcc23f9d4cecbfc7d846f271d3` |
| Reconstructed closure | `49f4b58ef97b9dec8146ca4436f6a2a2409dc5d892199f23a5d77a63256bc3a2` |
| Opaque roster with plan links | `a871f4b2668c285c8fe817384d9ae0eb43ec51b5a7d1af81662441e5a3a699d9` |
| Checkpoint 4 inventory receipt | `0d6a76e95910469e8ad61e32da640e3c0f1735f2e27d15fcc9baac77bb5ed5c4` |

The identities coexist without changes to the historical records. `outputs/checkpoint4/inventory.json` contains aggregate verification only.

## Reference availability and evaluator readiness

| Policy | Evidence in the existing inventory | Checkpoint 4 action |
| --- | --- | --- |
| Production | The Checkpoint 1 seven-policy writer and frozen plans record `bm25-2` under both assemblers. The original whole-bundle results are expected in the verified sealed receipts. Individual contents remain unexamined. | Fresh paired run for equivalent unrestricted metrics and current resource measurements. |
| Unified control | Its principal receipts are Set A only. | Fresh paired run. |
| Compression | Its principal receipts are Set A only. | Fresh paired run. |
| Corrected rescue | Its principal receipts are Set A only. | Fresh paired run. |

`iteration9.verify_seal()` and the historical failure-analysis script hard-code the original ciphertext digest. They reject the reconstructed digest by design. Iteration 10's opaque verifier supports the reconstructed ancestry. Checkpoint 1 can create and authenticate sealed baseline receipts. The existing tools lack a final independent four-policy evaluator. The smallest integration is a separate custodian-only driver that uses the reconstructed opaque preflight, the frozen scope, and the prepared comparison and metric functions. Fresh comparison against the registered source annotations needs no historical baseline decryption. Reading archived outcomes for a separate parity check would require separate approval of scope. This checkpoint has no archive decryption or Set B execution entry point.

| Prepared interface | Contract |
| --- | --- |
| `checkpoint4_eval.retrieve_panel(store, question, calibration)` | Label-free history and question. Computes all four policies with a shared scan and structural cache for the experimental policies. Graph decisions remain per policy. |
| `checkpoint4_eval.judge_delivery(outcome, messages, labels)` | Joins labels inside custody after evidence delivery is fixed. Uses RUMBA's session map, exact LUFY and ConvoMem turn mappings, and the registered synthetic and NoLiMa evidence identities. |
| `checkpoint4_eval.aggregate_panel(roster, cases, profile_roster, profiles)` | Checks complete case and resource inventories and returns final aggregates and private per-case deltas. Keep per-case data in custody. |

The approved driver must mount only immutable code, model artifacts, and label-free historical views for retrieval. The development workspace contains raw releases with annotations, so its filesystem is unsuitable as the custody boundary. Bind the private label snapshot and roster to the approved execution digest. Keep private outputs encrypted, suppress intermediate metric publication, and release only agreed aggregates after closure. The adapter, isolation, and custody approval are remaining blockers. The preparation kernel and reducer were verified on Set A and disposable fixtures only.

### Set A parity and resources

The prep command recomputed totals from all 6,090 pinned Set A receipts, then rebuilt 15 frozen model-backed histories and matched **60** fresh policy outcomes. The production comparator matched the original Checkpoint 1 `bm25-2` whole-bundle routine on the same prepared histories. The three experimental comparators matched archived admissions, unique expanded volume, unrestricted group IDs and dependency pairs, and packed group IDs, volume and dependency pairs.

| Frozen Set A reference | Direct / expanded sources | Unrestricted / packed groups |
| --- | ---: | ---: |
| Unified control | 1,148,221 / 1,766,423 | 22,441 / 21,977 |
| Compression | 230,097 / 363,883 | 22,441 / 22,032 |
| Corrected rescue | 375,931 / 461,437 | 22,446 / 22,033 |

Fresh preparation process peak was **229.52 MB**. Index and model preparation at 250, 2,500, and 25,000 messages took median **398 ms**, **528 ms**, and **7.60 s** respectively. Each size had four cases with nearest-rank P95 and maximum **6.27 s**, **717 ms**, and **8.69 s**. The smaller history maximum includes cold model startup. Shared timers describe preparation throughput. The historical accepted Set A experiment measured **0.794×** median paired serial latency against unified control and **202.13 MB** peak working set. The prep smoke receipt is `outputs/checkpoint4/set-a.json`. These are Set A measurements.

## Preregistered independent acceptance

Integrity, exact pins, a complete paired case inventory, and the frozen resource sample are prerequisites. All four policies must receive identical allowable history, evidence definitions, and context budget for every applicable case. Report NoLiMa as its own stratum. Compute private case and group deltas and publish aggregated results by source and applicable cohort.

| Gate or measurement | Frozen rule |
| --- | --- |
| Evidence and dependencies | Zero paired losses of labelled groups and zero newly broken supporting pairs against **each** of unified control and Compression, both unrestricted and packed. Production is a reported comparator. |
| Positive delivery improvement | At least one new packed group over Compression. Aggregate net gains cannot offset paired losses. |
| Complete-question recall | Count evidence-bearing questions with every group present, separately before and after packing. Paired group retention also preserves prior complete questions. |
| Selectivity | At least 80% pooled reduction in **both** direct and unique expanded sources versus unified control in the matched 25,000-message cohort. Absent cohort coverage or a zero denominator is unevaluable and cannot yield an unconditional pass. Report absolute counts by source and size. |
| Strict no-memory and unnecessary context | Report final nonempty context, direct and expanded sources, packed sources, explicitly irrelevant sources and characters, and total context size. Treat this as a limitation measure under the frozen Iteration 14 gates. |
| Resources | Median paired end-to-end latency at most 1.20× unified control. Report P95 and max alongside median. Require the 250 MB engine target to clear readiness and fail above 500 MB. Report offline evaluator RAM separately. |

Known limitations are four rescued but avoidably unpacked groups, the semantic-only RUMBA session still below admission, and universal strict no-memory activation in the studied Set A cohort. Corrected rescue there packed 1,299 explicitly irrelevant sources versus 999 for Compression. Full-history semantic scoring remains. NoLiMa has no Set A counterpart and the B plan lacks a gold-only 6,000-character overflow case. These limitations are separate from mandatory acceptance gates.

## Commands and controlled execution sequence

Run the following preparation commands from the repository root under the Windows profile with access to the pinned source releases. The inventory command uses only plan metadata, source history text, and opaque B envelopes. `freeze` validates the saved Set A parity and pins before creating or checking the machine-readable manifest.

```powershell
$python = '.\.venv\Scripts\python.exe'
$git = 'C:\Program Files\Git\cmd\git.exe'
& $python -m llm_memory_lab.checkpoint4 inventory
& $python -m llm_memory_lab.checkpoint4 set-a
& $python -m llm_memory_lab.checkpoint4 freeze
Get-FileHash docs/checkpoint4.freeze.json -Algorithm SHA256
& $python -m pytest --basetemp outputs/checkpoint4/pytest-tmp
& $python -m ruff check
& $python -m ruff format --check
& $python -m pip check
& $git diff --check
& $git diff --cached --name-only
& $git ls-files --cached --ignored --exclude-standard
& $git ls-files -- outputs/ datasets/ data/
& $git check-ignore -v -- outputs/checkpoint4/inventory.json
& $git status --short
```

**Stop at preparation.** A live command requires the approved custody adapter and explicit authorization. The following is the execution contract for that driver. The repository does not yet contain a corresponding live command.

1. Bind the user authorization, approved evaluator executable hash, custodian, runtime, exact case and resource inventories, and annotation schema to one execution digest. Re-run `checkpoint4 inventory` in custody and compare the opaque inventory and roster hashes to the freeze. Confirm the reconstructed lineage explicitly. Leave the historical verifier intact. Authenticate the runtime and confirm label-free worker mounts before opening any held-out input.
2. Materialize each registered historical scope once in the label-free worker. Keep RUMBA/LUFY queries in increasing scope order so the worker can extend a dialogue store safely, with no future turns present. Preserve the frozen NoLiMa document buffer and store type. Use the prepared `retrieve_panel` entry point and one encoder with exact input batch caches. This is **6,457** fresh shared case scans, **25,828** case-policy outcomes, and **5,406** original checkpoint batch scopes. Production uses its lexical path. The three experimental policies share semantic discovery and reusable encoding inside the authorized run.
3. In custody, join labels via `judge_delivery` after each panel's evidence is fixed. Use a new encrypted checkpoint root with the existing atomic receipt/payload write pattern. Bind approval, policy pins, case identities, model and annotation versions, and the adapter to every checkpoint run. Verify a batch only when it contains all four outcomes for all expected cases with the recorded ciphertext hash and scope. After interruption, resume only missing or uncommitted batches under the original execution digest. Reconcile orphan payloads or hash mismatches in custody. Keep every verified unfavorable outcome.
4. Freeze the serial resource sample before outcomes. Use the first four sorted opaque family keys having the full matched 250/2,500/25,000 series. Freeze additional representatives by opaque key for strict, conversational and document scopes before the run. Use the same cases and equal warm/cold conditions for all policies. Measure production lexical preparation separately from model-backed indexing. Shared throughput counters do not decide the resource gate. Stop safely at the hard RAM ceiling without changing policies or denominators.
5. Reconcile the complete private run inventory, then call `aggregate_panel`. Release agreed aggregates with the execution digest, roster and freeze hashes, disposition and discrepancy counts, resource report and gate results. Retain individual outcomes privately. Report a failed or unevaluable gate directly. The protocol allows no threshold or configuration adjustment and no selective rerun after seeing metrics. Any future optimization must treat observed Set B outcomes as exposed.

The 51 largest histories alone imply several minutes of serial preparation at the measured Set A rate. Prior seven-policy B baseline phases for conversational and document cases took thousands of seconds. Reserve a multi-hour serial window and checkpoint storage. These observations do not establish a precise independent-run ETA.

## Verification status

All 115 tests passed, including 110 existing tests and five new evaluator-contract tests. The additions cover private dependency joining, incomplete and duplicate inventory rejection, the exact 80% gate, an individual regression despite other gains, and the absent-growth outcome. All 60 fresh Set A comparisons matched. Ruff lint and formatting, dependency checks and Git hygiene passed. All 5,406 reconstructed pairs passed opaque verification. No independent evaluation was run and nothing was staged, committed or pushed.
