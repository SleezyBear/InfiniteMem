# Checkpoint 4 independent validation — approval package

> **Historical record.** The provisioning and custody instructions below are superseded by
> [the simple local evaluator](CHECKPOINT4_EVALUATION.md). The frozen scientific protocol still applies.

**Disposition: ready for design review. Live execution remains blocked.** The four-policy retrieval kernel, label join, roster reducer and reconstructed opaque verifier already exist. The custodian launcher, sanitized exports, signed approvals, isolated worker and private checkpoint transport described below are proposed. The command lines in the live runbook specify their interface. They cannot run from the current checkout. This package authorizes no execution.

- [Frozen Checkpoint 4 manifest](checkpoint4.freeze.json)
- [Machine-readable proposed custody contract](checkpoint4.approval-contract.json)
- [Prior readiness report and Set A measurements](CHECKPOINT4.md)
- [Proposed adapter call flow for code review](#proposed-adapter-diff-for-review)

## 1. Custodian adapter design

Package the adapter as a separate, signed `Checkpoint4Custodian.exe`. Import the existing frozen Python kernel into an isolated worker and its evaluator-only functions into a separate custody process. The adapter must add no policy override flags, alternate scoring paths, or live access for the development agent. The proposed changes are confined to the separate custody package. The existing source files, lockfiles, freeze, historic verifier, and archive remain byte-for-byte intact.

| Boundary | Input | Output and access |
| --- | --- | --- |
| Custody preflight | Signed approvals, trusted runtime and build manifest, original plans, reconstructed closure, opaque receipt/ciphertext tree | Signed run descriptor. Checks metadata and ciphertext integrity without opening payloads. |
| Custodian projection | Approved pinned releases and frozen case registrations | Two independently committed exports. The history view has opaque case and source IDs, original question, permitted original history prefix, scope and store type. The private evaluator view has gold groups, session mapping, dependency pairs, explicit irrelevance and cohort membership. |
| Label-free retrieval worker | Immutable kernel and model, frozen calibration, history-only export, exact case scope | A private authenticated panel of four `Evidence` records per case. The worker never receives an annotation bundle, ciphertext archive, decryption key, raw annotated releases, evaluator output or network access. |
| Private judge and reducer | Verified evidence panels and private label export | Encrypted joined results and per-case changes in custody. One aggregate report and signed run attestation after closure. |

The projection retains original message text, IDs, order, timestamps, reply relationships and query scope. It excludes gold, expected answers, relevance flags, session-to-gold associations, and answer metadata from the worker. Original questions and histories can naturally contain answer information. The projection preserves that content. RUMBA joins against the frozen session mapping and uses the registered historical prefix for each query. LUFY and ConvoMem use exact annotated turn IDs. NoLiMa uses the frozen document buffer and `DocumentStore`. Synthetic cases use their registered whole records. A missing source ID, duplicate message ID, inconsistent prefix, or annotation reference outside the registered scope fails validation of that export. Both exports bind the same case keys and history/question digest across all four policies. The worker rejects extra or absent case fields instead of silently accepting smuggled label data.

Run the label-free worker with a separate OS account or isolated VM, restrictive ACLs, read-only code/model/input mounts, a per-run scratch volume, and a write-only evidence channel back to custody. Block development-agent access to that host or run directory. Suppress per-case stdout, exceptions containing payloads, traces, dumps, and unencrypted temporary files. Use sanitized failure codes and opaque batch IDs in operator logs. No intermediate scores, acceptance summaries or joined outcomes go to the worker, development, or policy selectors. Operational retrieval calls only `retrieve_panel(store, question, frozen_calibration)`. `judge_delivery` runs in the private evaluator process only after the complete four-policy panel has been authenticated. Unlabelled sources remain unjudged.

### Authenticated inputs and exact roster

- Verify detached CMS signatures on exact file bytes against a separately provisioned, pinned approval signer. Reject any signer supplied only by the run request. The custodian additionally verifies the adapter publisher signature and exact executable and dependency hashes; those values must match the signed approval. Trust roots live in custody and outside the run bundle. Separate explicit user authorization for this run must be recorded in the signed approval. A preparation or fixture approval conveys no live access.
- The signed run approval binds `run_id`, freeze and design contract hashes, reconstructed seal, historical digest reference, reconstructed closure, exact opaque roster, private label export digest, history export digest, approved profiling roster, adapter and kernel hashes, runtime image and model artifacts, annotation schema version, permitted operation, expiry and reporting recipients. Neither authorized scope nor calibration comes from an untrusted command argument. Use a single durable custodian run registry entry keyed by approval ID, dataset roster and freeze. A second run ID for the same one-shot approval or any resume with altered pins fails before input access.
- Recompute file, directory and manifest hashes from immutable mounted snapshots, with canonical paths and filesystem-redirect and link rejection. For signed exports, use one signed ordered manifest of exact byte hashes and lengths, validate every linked file, and bind each case to its signed batch, history scope and private annotation schema. A hash and count assertion alone does not replace verifying the files that will actually be used. Validate prospective dependency wheels and binaries rather than relying on package `RECORD` metadata alone.

### Reconstructed and historical seal identities

The adapter invokes the existing opaque `checkpoint4_inventory.inventory()` on the verified source mount. It independently compares its returned closure, exact roster and reconstructed seal against the signed approval and tracked freeze. This invokes the existing reconstructed verifier, verifies the five original plan hashes plus the separate NoLiMa registration pin, recomputes registered and eligible scope, and checks exact receipt names, ordered case IDs, plan links, one JSON/DPAPI pair per stem, envelope header and per-ciphertext SHA-256. It recomputes the sorted inventory digest and checks closure and source separation. No digest supplied by the user replaces the verifier's pinned expected value. The audit covers **5,406 pairs and 6,457 eligible cases**. The 75 conversational batches contain 1,126 RUMBA/LUFY cases. NoLiMa's 116 cases form a separate reporting stratum.

| Identity | SHA-256 |
| --- | --- |
| Preparation freeze | `855c3851ce7249b73f56c1faeab432c607360adb4173baf6a41f1df4b40712db` |
| Historical ciphertext inventory | `3a14f665bafe6af36636f2ea87ed871d8812a3e0d6da10a6fc074e1e884ccaad` |
| Reconstructed ciphertext inventory | `c2994f81446d93da2c8ec93f6ab861f2599f5cdcc23f9d4cecbfc7d846f271d3` |
| Reconstructed closure | `49f4b58ef97b9dec8146ca4436f6a2a2409dc5d892199f23a5d77a63256bc3a2` |
| Opaque roster with batch and plan links | `a871f4b2668c285c8fe817384d9ae0eb43ec51b5a7d1af81662441e5a3a699d9` |
| Preparation inventory receipt | `0d6a76e95910469e8ad61e32da640e3c0f1735f2e27d15fcc9baac77bb5ed5c4` |

The historical verifier continues to require the historical digest. The proposed command verifies the reconstructed inventory in its own lineage. Baseline envelopes serve as population and checkpoint provenance. The paired run freshly executes all four policies and never decrypts legacy baseline ciphertext. Only the private judge and finalizer may open **new** run checkpoints, and only after matching a verified execution descriptor to an authorized run. Use an authenticated, encrypted checkpoint scheme approved by custody. The existing atomic receipt/payload pattern can be reused with a custody-owned protection implementation. A hash-only unsigned receipt is insufficient.

### Checkpointing, restart and publication

Use an exclusive durable run lock plus immutable state transitions `preflight → planned → running → profiled → reconciled → finalized`. Store run files in a new private root, away from the historical archive. For each batch, bind the run digest, batch ID, ordered case IDs, history digests and exact four-policy roster into the authenticated checkpoint. Flush and atomically commit the encrypted payload, then commit its authenticated receipt. Accept only complete and verified pairs. A completed pair can never be overwritten. An orphan payload or receipt mismatch stops the run for custody reconciliation. Resume uncommitted work under the same signed descriptor after reconciliation. A committed batch is never rerun. A resumed conversational batch rebuilds only the required original prefix and never indexes into a later query's history for an earlier query. Checkpoints contain complete four-policy joined records, with no individual outcomes in status events.

Finalize only after all 6,457 cases and the exact agreed resource profile complete and every batch, profile receipt, case/policy schema and digest passes. A failed integrity gate, lost scope or RAM abort is a recorded failure or unevaluable run. No dropped cases, alternate denominators or selected reruns follow an unfavorable outcome. The finalizer publishes one signed aggregate and restricted disposition with the execution pins and gate flags. It retains individual losses, gains and dependency differences in custody. Predeclare which aggregate cells may be released, including a small-cell rule that prevents reconstructing individual labels or outcomes from overlapping aggregates. Do not publish IDs, texts, group lists, dependency IDs, per-case scores, or ciphertext payloads to development. Treat observed Set B outcomes as exposed in any later development.

## 2. Frozen comparisons and acceptance

All policies receive the identical question, original permissible history, evaluator label definitions and 6,000-character condition. Run them in the frozen order on the same historical snapshot. Preserve model, scoring, thresholds, expansion, source deduplication and assembler pins. The three experimental policies can share one semantic scan per case and reuse exact structural work. Evaluate graph expansion per policy. Production uses its original lexical path. The Checkpoint 1 sealed production result is expected from the frozen writer and verified roster, and was never inspected. Fresh production is needed for paired unrestricted and resource metrics. The three experimental policies' prior results are Set A only.

| Frozen name | Configuration |
| --- | --- |
| `production` | `fts5-bm25-dialogue-v1`, candidate cap 12, two seeds, radius-one adjacency, two-reply limit, original whole-bundle assembly |
| `control` | Frozen individual-message calibrated weighted fusion, cutoff `0.2`, stock structural and graph expansion, and stock provenance fallback |
| `compress` | Iteration 11 whole-tie duplicate-mass Compression on that frozen list, same expansion and stock provenance fallback |
| `corrected` | Iteration 12 Compression plus all eligible below-cutoff weak-BM25 rescues in original fused and sequence order, same expansion and Tiered fallback |

Exact model artifacts, calibration tables, implementation hashes and dependency pins remain those in `checkpoint4.freeze.json`. The calibration selection SHA-256 is `5ac0a5ec56e216e8a18c0985336820b3f499fe1296f84850dfc650098d42cc34`. No decision relies on changing a tolerance, rounding before comparison, or counting a net aggregate gain in place of paired retention.

| Gate | Frozen criterion |
| --- | --- |
| Integrity and coverage | Approved exact case, policy, and profile inventories; authenticated complete and paired outcomes |
| Group retention | Zero newly lost groups vs. **each** of unified control and Compression, separately unrestricted and packed |
| Dependency retention | Zero newly broken dependency pairs vs. each of those two references at both stages |
| Delivery improvement | At least one newly packed group vs. Compression |
| Large-history selectivity | Both direct and unique expanded pooled source reductions at least **80%** vs. unified control on the registered matched 25,000-message stratum. Missing coverage or a zero control denominator is unevaluable and cannot yield a pass. |
| Latency | Median of the paired per-case end-to-end corrected/control ratios **≤1.20** on the preapproved profile |
| RAM | **≤250,000,000 bytes** peak working set to pass readiness; **500,000,000 bytes** hard ceiling. Abort safely above the hard ceiling and retain the failure disposition. |

Report complete-question recall, unrestricted and packed recalls, summed direct and expanded counts and sizes, and packed context volume for all four policies. Production is a reported comparator. Report the 326 historically credited strict no-memory families separately, including final empty/nonempty context, source counts and explicit irrelevant source characters. Keep credited family denominators apart from the already planned execution cases. Keep 116 NoLiMa cases separate by stratum. Strict activation is a reportable limitation under the existing gates.

### Exact proposed profile roster and measurement

Use ascending opaque keys in ordinal byte order. Select the first four eligible families with the entire frozen 250/2,500/25,000 series, all three cases per family. Add the base case of the first two credited strict families. For each of RUMBA, LUFY and ConvoMem, take the lowest eligible case key per component and then select the lowest two of those representative keys. Add the first two NoLiMa case keys. A count or scope discrepancy stops approval of the roster. Freeze those **22 case IDs** in custody before outcomes exist, with the full 51-family 25,000-message metric census separately. The signed profile hash is required even though no live profile IDs are materialized here.

Collect one isolated cold process per policy per profile case, **88 policy processes**. Use fixed case order and rotate the beginning of the four-policy order by zero-based case ordinal modulo four. Run cases serially on the same approved host with equal conditions and no concurrent workload. Time from immediately before index/model preparation through delivery. Time production's lexical-only preparation independently. Count successful ordinary preparations as observed and retain failures. The shared evaluation timers are throughput diagnostics only. Record peak process working set and median/P95/max latency per policy using the frozen reducer's quantiles. Label-free profile conditions and maximum working set must be measured prospectively by the adapter, including worker process descendants if it launches them; record offline aggregator RAM separately. A system interruption is recorded and resumed only under the same signed descriptor. No outcome-based repeat or sample substitution is permitted.

The profile wrapper needs a reviewed single-policy invocation of the same frozen production, discovery, scoring, expansion and assembly functions. Verify on Set A that each single-policy delivery matches its panel result before approving the wrapper. Bind the wrapper hash to the signed authorization. Use the custodian's monotonic wall clock and OS peak-working-set measurements. If the adapter uses a process tree, log the maximum simultaneous working set of the engine tree. Apply the hard ceiling during the live comparison as well as during profiling.

## 3. Proposed adapter diff for review

The following is review pseudocode for **new custody-package files**. Functions describing signature verification, snapshot protection, OS isolation, encrypted writes and durable transitions are implementation requirements, not claims about existing code. The existing frozen module interfaces are shown verbatim at the call sites.

```diff
*** New custody package: controller (design)
+ preflight(request):
+     approval = verify_detached_signature_against_pinned_root(request)
+     enforce_purpose_expiry_executable_and_runtime_pins(approval)
+     verify_exact_read_only_mounts_and_files(approval)
+     opaque = checkpoint4_inventory.inventory()  # actual existing API
+     verify_exact_approved_freeze_closure_roster_and_lineage(opaque, approval)
+     return attest_preflight(approval, opaque)  # never opens old plaintext
+
+ plan(attestation):
+     reserve_one_shot_run_id_locked(attestation.approval_id)
+     views = verify_separate_signed_exports_and_case_projections(attestation)
+     profile_roster = select_22_by_frozen_rules(views.label_free_metadata)
+     assert_exact_signed_scope(views.manifests, profile_roster)
+     return persist_write_once_signed_descriptor(attestation, views, profile_roster)
+
+ worker_case(label_free_case, authenticated_calibration):
+     validate_exact_history_only_schema_and_scope(label_free_case)
+     with label_free_store_at_exact_prefix(label_free_case) as store:
+         evidence, counters = checkpoint4_eval.retrieve_panel(
+             store, label_free_case.question, authenticated_calibration)
+     return authenticate_panel_exact_scope_and_four_policies(evidence, counters)
+
+ custody_batch(batch, signed_descriptor):
+     enforce_same_approval_run_and_hashes(signed_descriptor)
+     if complete_authenticated_checkpoint_exists(batch):
+         return  # preserve committed outcomes
+     outcomes = {}
+     for case in validate_and_dispatch_in_increasing_scope(batch):
+         panel = check_panel_against_committed_history_prefix(case)
+         labels = lookup_only_in_private_label_export(case.key)
+         outcomes[case.key] = {
+             name: checkpoint4_eval.judge_delivery(evidence, case.history, labels)
+             for name, evidence in panel.items()
+         }
+     atomic_commit_encrypted_complete_batch_and_authenticated_receipt(outcomes)
+
+ run(signed_descriptor):
+     verify_run_state_and_private_storage(signed_descriptor)
+     for batch in approved_batch_order(signed_descriptor):
+         custody_batch(batch, signed_descriptor)
+     close_case_phase_without_publishing_metrics()
+
+ profile(signed_descriptor):
+     assert_closed_case_phase_and_exact_signed_profile_roster()
+     measure_isolated_label_free_processes_in_frozen_order()
+     close_profile_phase_with_authenticated_measurements()
+
+ reconcile(signed_descriptor):
+     verify_full_case_and_profile_receipt_closure_and_binding()
+     commit_reconciled_state_without_publishing_metrics()
+
+ finalize(signed_descriptor):
+     assert_authenticated_closed_case_and_profile_inventories(signed_descriptor)
+     validate_private_records_and_resource_ranges()
+     aggregates, private_deltas = checkpoint4_eval.aggregate_panel(
+         roster, complete_cases, profile_roster, complete_profiles)
+     publish_once_signed_approved_aggregates_only(aggregates)
+     retain_private_deltas_under_custody(private_deltas)
```

The adapter must enforce strict input and output validation in addition to the reducer's current checks. It must reject duplicate record keys, unknown fields, negative or invalid counts, missing required stage fields, crafted IDs, non-finite or nonpositive timing, non-integral or nonpositive peak bytes, and forged profiles. Verify that seeds and packed IDs are within the authenticated expanded scope; verify bytes, characters, omission counts and group/dependency indices against the registered snapshot before aggregation. Bind cohort flags and component identities to the approved eligibility metadata rather than accepting them from a worker. The current reducer checks exact case and resource inventory and group-index scope. It is not a standalone trust-boundary validator. Leave the pinned reducer unchanged and add these guards in the independent adapter.

## 4. Exact proposed execution commands

The commands below specify the **future CLI contract**, for a custodian only after explicit authorization, signed artifacts, and fixture verification. No `Checkpoint4Custodian.exe`, signed approval, live descriptor, or private input export is present or approved in this workspace. Do not run these commands during preparation. The approved package must implement these exact subcommands and enforce the state and identity checks above.

| Path in the command block | Required provisioning |
| --- | --- |
| `C:\CP4\bin\Checkpoint4Custodian.exe` | Signed and independently reviewed custody executable and frozen runtime bundle |
| `C:\CP4\approved\run.json`, `run.p7s` | Exact signed one-shot user and custodian authorization and bindings |
| `C:\CP4\approved\checkpoint4.freeze.json` | Exact existing tracked freeze |
| `C:\CP4\approved\checkpoint4.approval-contract.json` | Exact reviewed contract accompanying this report |
| `C:\CP4\source` | Read-only approved reconstructed archive, closure, plans and source history view needed by opaque preflight |
| `C:\CP4\approved\history-manifest.json`, `labels-manifest.json` | Independently authenticated exports, provisioned separately. Only the judge can reach the second export and its data. |
| `C:\CP4\private\run` | Custodian-only fixed output root, whose run ID must match authorization |

```powershell
$exe = 'C:\CP4\bin\Checkpoint4Custodian.exe'
$approved = 'C:\CP4\approved'
$run = 'C:\CP4\private\run'

& $exe preflight --approval "$approved\run.json" --signature "$approved\run.p7s" `
  --freeze "$approved\checkpoint4.freeze.json" `
  --contract "$approved\checkpoint4.approval-contract.json" `
  --source-root 'C:\CP4\source' --run-root $run
if ($LASTEXITCODE -ne 0) { throw 'Checkpoint 4 preflight failed' }

& $exe plan --run-root $run --history-manifest "$approved\history-manifest.json" `
  --label-manifest "$approved\labels-manifest.json"
if ($LASTEXITCODE -ne 0) { throw 'Checkpoint 4 planning failed' }

& $exe run --run-root $run
if ($LASTEXITCODE -ne 0) { throw 'Checkpoint 4 execution stopped; reconcile in custody' }

& $exe profile --run-root $run
if ($LASTEXITCODE -ne 0) { throw 'Checkpoint 4 profiling stopped; reconcile in custody' }

& $exe reconcile --run-root $run
if ($LASTEXITCODE -ne 0) { throw 'Checkpoint 4 inventory failed closure' }

& $exe finalize --run-root $run
if ($LASTEXITCODE -ne 0) { throw 'Checkpoint 4 finalization failed' }
```

After a verified interruption, the conditional restart command is `& $exe resume --run-root $run`. It verifies the original authorization, descriptor, state and complete checkpoints, then resumes the interrupted `run` or `profile` stage only. A reconciled run goes to `finalize`. A finalized run can return its existing signed aggregate; it cannot reopen execution or produce alternate aggregates. No command supports alternate thresholds, policies, corpus filters or outcome-dependent reruns. The only currently available preparation commands are those in [CHECKPOINT4.md](CHECKPOINT4.md), and its historical Git hygiene examples are outside this package's scope.

## 5. Validation evidence and approval blockers

For this review, the five existing evaluator tests passed using disposable fixtures. The new contract was checked against the tracked freeze, the saved opaque audit, the four policy constants, and the reducer's gate constants. The contract SHA-256 is `4b1f0034cf402a972a714a292989d28bb9b6c8ac7c547e2461d81c1834eb1c47`. Earlier preparation verified 6,090 Set A receipts and matched 60 fresh policy comparisons at 229.52 MB peak working set. These are evidence for the frozen comparison kernel. The proposed launcher, custody ACLs, locks, signatures and live profile procedure have no implementation test result yet.

The custodian must approve these dependencies before issuing a live authorization.

| Unresolved item | Evidence required before approval |
| --- | --- |
| No built or approved launcher | Review a concrete separate-package diff against this contract. Build, hash and sign it. Prove it calls the frozen kernel without runtime policy overrides. |
| No trusted custody authority or process boundary provisioned | Install pinned signer trust and access policy independently of the run request. Demonstrate worker denial for private labels, legacy ciphertext, arbitrary paths and the network. Demonstrate no development access to private records or intermediate metrics. |
| No signed live exports or profile | Validate projections with Set A or fabricated fixtures, including exact scope/case IDs, RUMBA session mapping, NoLiMa source rules and dependency coverage. Bind the approved live export and profile digests to a future approval. This package contains the selection rule only. |
| Checkpoint and finalizer transport untested | Exercise the full proposed launcher on disposable encrypted fixtures. Test swapped seals, invalid signatures, extra or missing pairs, orphaned writes, duplicate restart, attempted overwrite, label field injection, scope mismatch, forged timing and memory, rejection without a complete roster, and a deliberately unfavorable outcome. Verify private deltas cannot appear in sanitized logs or released aggregates. |
| Runtime and resource representativeness | Authenticate actual wheels/native binaries and approved identical model files. Verify measurement fairness and hard-ceiling handling on Set A. Preparation measurements do not predict the Set B runtime or establish a Set B pass. |
| Reconstructed custody lineage | The original digest still fails against the new DPAPI inventory. Approve the specific reconstructed trust path through opaque checks and preserve the historical entry point and records. A fresh run needs no legacy ciphertext decryption. |
| Separate authorization | Require an explicit user authorization for the exact built adapter, one-shot execution, reconstructed inventory and reporting contract. This review package grants none. |

Candidate limitations remain four avoidably unpacked rescued groups, the remaining semantic-only RUMBA admission miss, universal strict no-memory delivery in the studied Set A cohort, and the lack of a gold-only 6,000-character overflow case in the registered B plan. They are not grounds to alter the frozen criteria, exclude cases, or tune against the held-out set. No live adapter, policy change, Set B decryption, independent evaluation or Git operation was performed in preparing this package.
