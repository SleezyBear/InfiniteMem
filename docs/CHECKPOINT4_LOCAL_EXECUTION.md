# Checkpoint 4 local execution contract

> **Historical record.** The provisioning and custody instructions below are superseded by
> [the simple local evaluator](CHECKPOINT4_EVALUATION.md). The frozen scientific protocol still applies.

This contract implements the local custody amendment. The approved scientific protocol remains in
[the frozen manifest](checkpoint4.freeze.json), [the preparation report](CHECKPOINT4.md),
[the historical approval package](CHECKPOINT4_APPROVAL.md), and
[its machine-readable contract](checkpoint4.approval-contract.json). The Windows Python adapter
is in [the runner](../scripts/checkpoint4_run.py) and
[its custody modules](../scripts/checkpoint4_local/). This implementation and its fixture
tests confer no authority to open the independent run.

## Scope and verification

| Item | Required scope |
| --- | --- |
| Opaque reconstructed inventory | All five original population hashes, the separate NoLiMa registration, reconstructed closure, exact roster and all 5,406 receipt–ciphertext pairs |
| Panel | 6,457 cases and 25,828 deliveries, with production, unified control, Compression, and corrected rescue plus Tiered fallback |
| Cohorts | All 51 registered 25,000-message families, 326 credited strict base cases, separate NoLiMa stratum of 116 cases |
| Profile | Frozen selection of 22 cases, four cold processes each, cases in ascending opaque-key order and policy order rotated by case ordinal |
| Resource and evidence gates | Frozen reducer and thresholds, including both 80% large-history reductions, median paired latency ratio at most 1.20, 250,000,000-byte engine target and 500,000,000-byte hard ceiling |

The custodian runs the existing opaque inventory verifier. It authenticates the reconstructed
seal, exact registered cases, original population pins and closure without opening either
ciphertext lineage. The final aggregate records the historical and reconstructed digests
separately. Source builders check the pinned scenarios, generated registrations, standalone
fingerprints, conversational source releases, ConvoMem source/filler hashes and NoLiMa release
pins. The frozen source-manifest hash used on this host is
`59a7f04f24719e1eaf3a11e3ee11427ba5384c57a8f6a05e8fa0ad35d74abdeb`.

The panel builds one store per registered input batch. For multiple conversational queries,
the worker ingests only the increment up to the next registered history prefix. The
three experimental comparators share the frozen semantic candidate scan and reusable structural
work within each panel. The panel retains one encoder and uses exact-batch caches across
requests. Run the 88 cold profiles serially on the same host without concurrent benchmark workload.
Each profile starts a fresh single-policy engine. Production
profiles build a lexical-only index. The custodian verifies the resulting evidence identity
against the corresponding panel delivery before accepting a profile checkpoint. Timing starts
immediately before model and index preparation and ends on assembly. It is independent of
the shared panel timers. The adapter uses Windows process peak working set and monitors the
worker or profile process tree during computation. The hard ceiling aborts the run when
observed. Sampling can detect a ceiling violation after allocation. The final report separates
profile engine, shared panel and custodian working sets.

## Local accounts and files

Use a custodian account and a distinct standard retrieval account. Use the existing development
account only for building and fixture tests. The custodian can be the user under a dedicated
Windows login. Run the live commands manually outside Codex, with Codex closed and no elevated
development process or development credentials in either evaluation session. Use local NTFS
storage. Protect the source inputs, installed Python environment and runtime bundle against
writes by either worker or development during the run. Install the runtime and test account
access before disconnecting the host. The live runner rejects active non-loopback IP interfaces
at preflight and checks again during processing. Disable Wi-Fi, Ethernet, VPN and virtual
network interfaces at the OS level for the duration. The worker uses a local-only named pipe
whose Windows DACL allows only the two account SIDs. Both sides authenticate with a
per-run 32-byte shared capability. Pipe messages use strict JSON frames.

| Path in the manifest | Required access |
| --- | --- |
| `source` | Existing project root or immutable source snapshot. Custodian can read the approved population manifests, sources and opaque archive. Deny the retrieval account access to the annotated releases, seals and case plans. |
| `runtime` | A dedicated read-only bundle that both accounts can execute. Stage the approved adapter under `scripts`, the frozen package under `src/llm_memory_lab`, both lockfiles, the freeze and approval JSON under `docs`, the pinned Set A calibration under `outputs/iteration9/selection.json`, and the pinned MiniLM artifacts under `.model-cache/minilm`. Omit `__pycache__` and other workspace files. |
| `control` | Fresh directory with the run manifest and `pipe.key`. Custodian can write during setup. Retrieval can read. Development cannot read or write. |
| `vault` | Fresh directory outside the source, runtime, control and development workspace, owned by the custodian. Only the custodian and Windows SYSTEM can access it. |
| `scratch` | Fresh per-run directory owned by retrieval, outside the vault. Only retrieval and Windows SYSTEM need access. Contains temporary label-free SQLite stores for large histories. |

Provision new private directories with inheritance removed and no broad explicit
grants. For example, with variables set to the literal approved paths and account names,
run these from an authorized Windows administration session during setup.

```powershell
icacls $vault /inheritance:r /grant:r "${custodian}:(OI)(CI)F" "SYSTEM:(OI)(CI)F"
icacls $scratch /inheritance:r /grant:r "${retrieval}:(OI)(CI)F" "SYSTEM:(OI)(CI)F"
icacls $control /inheritance:r /grant:r "${custodian}:(OI)(CI)F" "${retrieval}:(OI)(CI)RX" "SYSTEM:(OI)(CI)F"
icacls $runtime /inheritance:r /grant:r "${custodian}:(OI)(CI)RX" "${retrieval}:(OI)(CI)RX" "SYSTEM:(OI)(CI)F"
```

Apply runtime restrictions after staging and ensure that installed dependency files outside that
directory are also protected. The runner verifies the frozen package, model, lockfiles,
interpreter and native libraries. It validates installed dependency files against the hashes in
the pinned package RECORD files. Use one shared local copy of the model and virtual environment
across all four policies and both phases. When feasible, reuse trusted model bytes on the same
NTFS volume using read-only hard links. The security descriptor and write policy must protect
all aliases of each reused file. The adapter keeps originals in place. It builds histories on
demand, streams the permitted view, and leaves no exported duplicate corpus.

Create a harmless `private.canary` in the vault and a
`datasets/checkpoint4.private.canary` in the annotated source root, on the same access path as
their protected neighbors. The retrieval preflight requires permission denied for both. Confirm
under the actual development login that it cannot open the vault canary, control capability,
or scratch files. Inspect the effective ACL on the real protected directories as well. The
canaries test representative access using actual accounts. They do not enumerate all copies
of a release.

The judge opens the pinned releases and keeps label metadata in custodian memory. The
worker receives the original history, question, storage mode and frozen calibration. Strict schema
validation rejects additional wire fields. Text in original messages or questions may naturally
contain evidence. The judge links annotations only after all four deliveries are fixed and
validated. No private case IDs, hits, losses, answers, or intermediate acceptance metrics are
printed. The only released artifact is the final aggregate. It includes predeclared cohort
facets with at least 22 observations, without individual outcomes or profile sample IDs. Keep
paired differences and checkpoints in custody.

These controls protect new records from unprivileged development and retrieval accounts if the
stated ACLs and separate identities are established. Subprocess separation provides the
data interface. The actual access boundary is Windows account and filesystem isolation. Local
administrators, SYSTEM, debugger-level access, backups and memory dumps remain trusted.
Annotated releases already exist in the development workspace. This adapter does not establish
that nobody previously inspected or reconstructed the held-out labels. Avoid model or release
changes, debugging, dumps, workspace telemetry and account sharing during the live run.

## Future commands after separate explicit authorization

Use absolute Windows paths. The commands below are for the custodian and retrieval operators
outside Codex. They require reviewed ACL setup, both Windows accounts, a loaded custodian
profile with DPAPI, and the approved pinned runtime. `$python` points to the approved
environment, readable by both accounts. Never run from a development writable runtime.
Verify the staged adapter against the [reviewed SHA-256 map](checkpoint4.local-adapter.sha256.json)
**before** invoking it, and compare the generated manifest map. Paths are case-insensitive on typical NTFS volumes, but use
consistent absolute spellings for the staged directories.

In the custodian terminal, create the shared capability, then populate the template
`checkpoint4.local-run.template.json`. Use a fresh GUID without hyphens as `run_id`.
Use the exact account names and SIDs shown by `whoami /user` for both accounts. Use
the stated dataset manifest hash. Initially use an empty string for `profile_sha256`.

```powershell
$runner = Join-Path $runtime 'scripts\checkpoint4_run.py'
$manifest = Join-Path $control 'run.json'
& $python -sB $runner pins
$rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
try {
    $capability = New-Object byte[] 32
    $rng.GetBytes($capability)
    [System.IO.File]::WriteAllBytes((Join-Path $control 'pipe.key'), $capability)
} finally {
    $rng.Dispose()
}
$pin = (Get-FileHash -LiteralPath $manifest -Algorithm SHA256).Hash.ToLowerInvariant()
& $python -sB $runner roster $manifest $pin
```

At the roster prompt, type `PREPARE PROFILE ROSTER`. This command authenticates the opaque
inventory and prints only the deterministic profile roster digest. It starts neither retrieval
nor evaluation. Enter the printed digest into `profile_sha256`, freeze `run.json`, and
recompute its SHA-256. The custodian records the final SHA-256, run ID, fixed paths, access
checks and separate user authorization together before starting any worker. Supply that
same digest separately to both accounts and use it on every resume.

```powershell
# Custodian terminal
$pin = (Get-FileHash -LiteralPath $manifest -Algorithm SHA256).Hash.ToLowerInvariant()
& $python -sB $runner run $manifest $pin
```

Type `AUTHORIZE ONCE <run_id>` using the exact approved ID when prompted. The command will
announce when the panel and the profile listeners are ready. From the restricted retrieval
login, set the same absolute `$python`, `$runner`, `$manifest` and independently recorded
`$pin`, and launch the corresponding worker only when its listener is ready.

```powershell
# Retrieval terminal, when the custodian requests the panel
& $python -sB $runner panel $manifest $pin

# Retrieval terminal, when the custodian requests the resource profile
& $python -sB $runner profile $manifest $pin
```

## Checkpoints, recovery and release

The custodian's private Windows profile holds an exclusive one-shot claim keyed by the
approved Set B roster. The claim binds the run ID and manifest hash. The vault also holds an
exclusive local lock. Each batch or policy profile is a separate Windows DPAPI user-bound
checkpoint, with the approval hash, record category and key bound as additional entropy. Only
fully written, flushed records renamed into place count as committed. A batch record binds
the original plan, scope, ordered case IDs, permitted history digests and all four judgments.
A profile record binds the case, history and matching panel evidence hash. Legacy DPAPI
envelopes never enter this decoder.

After an interruption, use the same custodian `run` command and authorization string. It
checks completed batches and profiles and asks for only the remaining worker phases. Committed
work is never selectively replayed. One unfinished batch or one uncommitted profile
measurement may require recomputation after an interruption. An encrypted temporary file
left before the rename conveys no completed scope. A corrupted or unexpected final record
blocks publication. A hard-ceiling failure is terminal for the approved run. Investigate disk,
ACL or transport failures privately. Do not replace the claim, change the manifest or run
alternative configurations. If the profile pauses across a host state change, record it in
custody and retain all completed measurements and the predetermined sample.

After exact reconciliation the runner writes an encrypted final record and one
`aggregate.json` inside the vault. Repeat invocation can re-emit identical aggregate
bytes after an interrupted publication. The custodian releases only that file and any
necessary aggregate disposition. If a frozen gate fails, report failure under the original
denominators. Set B is then an exposed validation population for subsequent research.

## Fixture verification and live dependencies

The full suite passed 121 tests in the sandbox. The DPAPI fixture was skipped there because
the sandbox token could not open the Windows profile store. It passed separately under the
Windows user profile, including checks for ciphertext tampering, wrong run identity and
write-once commits. Ruff and the installed dependency check passed. A byte audit also
matched the frozen runtime, package, model and 2,649 hashed dependency files.

Run fixture tests from the checkout. The model-backed fixtures use fabricated history and the
existing Set A calibration. The native tests exercise a local authenticated named pipe and a
disposable encrypted checkpoint. Run the DPAPI test interactively under a Windows account
with a loaded profile when the Codex sandbox cannot open the profile store.

```powershell
& .\.venv\Scripts\python.exe -B -m pytest -q
& .\.venv\Scripts\ruff.exe check .
& .\.venv\Scripts\python.exe -m pip check
$env:CHECKPOINT4_REQUIRE_DPAPI = '1'
& .\.venv\Scripts\python.exe -B -m pytest tests/test_checkpoint4_local.py -k dpapi -q
```

Live provisioning and audit of the two accounts, directory ACLs, offline controls and exact
profile roster digest remain prerequisites. No live throughput, current host peak or
completion duration is certified by the fixtures. Count on 6,457 panel scans and 88 required
cold policy preparations, with large-history cases dominating semantic and disk work.
