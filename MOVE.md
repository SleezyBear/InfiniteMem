# InfiniteMem transfer · 20 December 2026

**Training is stopped.** The December 18 instructions below are historical.
Restore files only. Do not restart a coordinator, worker, watcher, training
trial, teacher, evaluation or benchmark as part of setup. Read [HISTORY.md](HISTORY.md)
for the current state, failure analysis and limits of the evidence.

## Restore the December 20 snapshot

Use a clean checkout containing scripts/restore_move.py and
transfer/move-20261220.sha256. Keep the folder InfiniteMem-OneDrive-20261220
under Downloads. It has 28 independent tar volumes. Numbers 01 through 11
are the original gzip archives. Numbers 12 through 16 use XZ to store repeated
encoder weights efficiently. Numbers 17 through 28 use gzip. Keep the individual
names and extensions. No concatenation or outer ZIP is needed.

Run these PowerShell commands at the checkout root with Python 3.12.

~~~powershell
$data = Join-Path $HOME 'Downloads\InfiniteMem-OneDrive-20261220'
py -3.12 -B scripts\restore_move.py $data --snapshot 20261220
if ($LASTEXITCODE -ne 0) { throw 'Restore did not finish' }
py -3.12 -B scripts\restore_move.py $data --snapshot 20261220 --verify-only
if ($LASTEXITCODE -ne 0) { throw 'Verification failed' }
~~~

Expect 29,685 files without the private key. The script verifies the pinned
volume digests, refuses conflicting contents and skips identical files on retry.
The second command compares all restored files byte for byte by SHA256.
Only run Git-tracked utilities from the trusted checkout. The archive contains
historical research scripts and evidence, including a partially completed audit
under outputs/history-evidence-20261220. Use the root history as the current record.
The data folder includes research data and should stay private.

The optional InfiniteMem-Private-20261220 folder holds the original private
key tar. Keep it offline, separate from Git and the data volumes. It is
compressed, not encrypted. Routine development and verification do not need it.
Do not open the protected populations.

Recreate virtual environments on the destination if needed using the pinned
dependencies in the historical setup section. The old trial environment,
temporary benchmark weights and runtime caches are unnecessary for restoring
the research. The active one-byte cohort.lock belongs to the old session and
is omitted. The two idle lock files carry no Windows locking state.
All research lock manifests and checkpoints are included. No training or
evaluation is part of this handoff.

---

# Historical December 18 instructions

You are the agent taking over InfiniteMem. **The repository is already cloned and
the files downloaded from OneDrive are in this repository's root, beside this
file.** Start here. Locate the files, restore them, rebuild the environments,
verify the research state, assess GPU training and continue work autonomously. Do not ask the owner
to move files, edit paths or run these commands. Do not upload, commit or push.

## 1. Read the research context

Read [HANDOVER.md](HANDOVER.md) for the binding rules, then
[HANDBACK.md](outputs/requirement-binding/natural-v1/HANDBACK.md) for the current
state and [execution.md](outputs/requirement-binding/natural-v1/execution.md)
from "Finding 1: board v2" through the end. Earlier instructions about Downloads,
external drives, split archives and resuming e7 are historical. Use this file
for the December 18 move.

## 2. Restore from the repository root

Use Windows PowerShell at the root of this checkout and Windows x64 Python
3.12.10. Check for a suitable local interpreter. If the `py` launcher is missing,
invoke the installed Python 3.12 executable directly throughout. Never copy the
old machine's virtual environments.

The eleven independent archives are `InfiniteMem-01.tar.gz` through
`InfiniteMem-11.tar.gz`. Keep their names intact. Do not concatenate them.
If OneDrive supplied a ZIP wrapper instead, inspect it first and extract just
the expected archives into a clean folder under `.experiment-tmp` in the repo.
Keep every original. Use the directory containing the eleven files for
`$Data` if OneDrive added a different folder name or an extra nesting level.
Find that directory yourself. Never run a file from a download as a script.

The private key is optional for development. Keep `InfiniteMem-key.txt`,
`InfiniteMem-key.tar.gz` and `.env.protected` out of Git and logs. Never print
their contents, send them to a model or decrypt Set B. If this checkout predates
the new ignore rules, add local ignore entries for the downloaded files before
any Git staging. The owner handles all commits.

Run the following block. It checks the root first, then the named transfer
folders. An archived key goes through the checksum verifier. A standalone text
key is copied byte-for-byte without overwriting a different existing key.

```powershell
$ErrorActionPreference = 'Stop'
$Volumes = 1..11 | ForEach-Object { 'InfiniteMem-{0:D2}.tar.gz' -f $_ }
$Folders = @('.', '.\InfiniteMem-OneDrive-20261218', '.\OneDrive',
             '.\InfiniteMem-Move-20261218\OneDrive', '.\.experiment-tmp\move-data')
$Data = $null
foreach ($Folder in $Folders) {
    $Missing = @($Volumes | Where-Object {
        -not (Test-Path -LiteralPath (Join-Path $Folder $_) -PathType Leaf)
    })
    if ($Missing.Count -eq 0) { $Data = $Folder; break }
}
if (-not $Data) { throw 'Inspect the repository for a nested archive folder or OneDrive ZIP before continuing.' }

$KeyFolders = @('.', '.\InfiniteMem-Private-20261218', '.\Private',
                '.\InfiniteMem-Move-20261218\Private', $Data)
function Find-InfiniteMemKeyFile([string]$Name) {
    foreach ($Folder in $KeyFolders) {
        $Candidate = Join-Path $Folder $Name
        if (Test-Path -LiteralPath $Candidate -PathType Leaf) { return $Candidate }
    }
}
$ArchiveKey = Find-InfiniteMemKeyFile 'InfiniteMem-key.tar.gz'
$TextKey = Find-InfiniteMemKeyFile 'InfiniteMem-key.txt'
$RestoreArgs = @('-3.12', '-B', 'scripts\restore_move.py', $Data)
if ($ArchiveKey) { $RestoreArgs += @('--key', $ArchiveKey) }
py @RestoreArgs
if ($LASTEXITCODE -ne 0) { throw 'Restore failed. Diagnose the indicated file before continuing.' }

if ($TextKey) {
    $Target = Join-Path (Get-Location).Path '.env.protected'
    if (-not (Test-Path -LiteralPath $Target)) {
        [System.IO.File]::Copy((Resolve-Path -LiteralPath $TextKey).Path, $Target, $false)
    }
    if ((Get-FileHash -LiteralPath $TextKey).Hash -ne (Get-FileHash -LiteralPath $Target).Hash) {
        throw 'Private key copies differ. Preserve both and do not overwrite either.'
    }
}
```

The restore script verifies SHA256 against `transfer/move-20261218.sha256`
before extracting into `outputs`, `datasets` and `.model-cache`. Expect 19,785
data files, or 19,786 including the archived key. It skips identical files on a
retry and refuses conflicting contents. Never delete a checkpoint to silence an
error. If no key is present, continue development without it.

## 3. Rebuild and verify

Use the existing lock files and the pinned CPU-only PyTorch version in its own
environment. Run each command only after the previous one succeeds.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock -r requirements-semantic.lock
.\.venv\Scripts\python.exe -m pip install -e . --no-deps
py -3.12 -m venv outputs\setup\torch-cpu
.\outputs\setup\torch-cpu\Scripts\python.exe -m pip install torch==2.7.1 --index-url https://download.pytorch.org/whl/cpu

$D = 'outputs/requirement-binding/natural-v1'
.\.venv\Scripts\python.exe -X utf8 -B scripts\verify_move.py evaluation
.\outputs\setup\torch-cpu\Scripts\python.exe -X utf8 -B scripts\verify_move.py training
.\.venv\Scripts\python.exe -X utf8 -B "$D/compare_e8_dev.py"
.\.venv\Scripts\python.exe -X utf8 -B "$D/usefulness_smoke.py"
.\outputs\setup\torch-cpu\Scripts\python.exe -X utf8 -B "$D/run_module.py" pytest -p no:cacheprovider -q tests/test_fullscale_rival_waves.py tests/test_scale_slot_scope.py tests/test_value_swap.py
```

Look for both `OK` messages, an inherited roster of 12,695 views and 8,181 pairs,
the full comparison table, the smoke-test pass and six passing tests. The training
check loads the backbone without starting training. Verification also checks the
frozen routes, both SQLite stores, live settings, encoder inputs and seven pinned
source hashes. If any check fails, keep the checkpoints unchanged and diagnose
the mismatch before restarting work.

## 4. Try GPU training on this machine before starting joint-f1

Actively try to use the new GPU for training. Go beyond detection. If a
compatible runtime is already available, run a synthetic forward and backward
pass on the GPU and verify device placement. Then attempt a timed fitting-only
training step on the GPU against the CPU baseline wherever the existing
permissions allow. If the pinned trainer or missing dependencies prevent
that trial, identify the exact blocker and request the specific approval
needed to proceed. Once approved, perform the trial and use GPU training
if correctness, checkpoint compatibility and a real speed benefit are verified.
Keep evaluation on CPU. Record what ran and what remains blocked.

Perform this check on the new machine. Report the result to the owner and log it
in HANDBACK.md and execution.md. Keep the verified CPU environments intact.

```powershell
Get-CimInstance -ClassName Win32_VideoController |
    Select-Object Name, DriverVersion, AdapterRAM, Status
if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
    nvidia-smi --query-gpu=name,driver_version,memory.total,memory.free --format=csv
}
.\outputs\setup\torch-cpu\Scripts\python.exe -B -c "import torch as t; print(t.__version__, t.version.cuda, t.version.hip, t.cuda.is_available())"
.\.venv\Scripts\python.exe -B -c "import onnxruntime as o; print(o.get_available_providers())"
```

1. Identify each GPU, driver and available dedicated memory. If CIM is blocked,
   try `Get-PnpDevice -Class Display` and installed vendor utilities. Mark unknown
   memory as unknown. Windows AdapterRAM can be inaccurate. A CPU-only PyTorch
   build returning false does not establish hardware incompatibility.
2. Check the GPU model, driver, OS and Python version against current official
   vendor and PyTorch compatibility documentation. If an existing compatible
   environment is available, use it for a small synthetic tensor operation with
   a backward pass. Verify the tensor device and synchronize before timing.
   Do not install software or change drivers or system settings for this check.
3. Inspect the actual training path. The pinned joint trainer rejects CUDA and
   HIP builds. The frozen ONNX prefix explicitly uses CPUExecutionProvider.
   Review CPU tensor construction, NumPy conversions, gradients, optimizer state,
   checkpoint loading and export in requirement_binding_joint_training.py,
   requirement_binding_training.py and counterfactual_deep_encoder.py. Explain
   which stages could use the GPU and which costs would remain on CPU.
4. Give a clear verdict on hardware support and whether this checkout can train
   on the GPU unchanged. List any required changes, unknowns and approvals.
   Do not claim a speedup from a device listing or a synthetic operation.
   If a separate GPU experiment is warranted, request approval before changing
   dependencies or training code. Preserve all pinned files and checkpoints.
   After approval, use a separate environment and run directory. Compare the
   same fitting-only batch on CPU and GPU for loss, gradients, selection parity,
   end-to-end views per second, peak memory and CPU export/reload correctness.
   Keep the backbone, architecture, routing and CPU evaluation fixed.

Continue authorized CPU work while GPU feasibility is unresolved. Do not delay
checkpoint selection or the live evaluation for a GPU change.

## 5. Continue research immediately

After verification, run the checkpoint comparison and record the selection
rationale in both research ledgers. All e8 replays, both averages and the
candidate probes are complete. Do not repeat training or completed replays.
Follow HANDOVER.md and HANDBACK.md for the live comparison against genuine
Compression, then the joint-f1 value-swap experiment. Keep the protected sets
closed. Continue until Stage 1 succeeds, a genuine blocker requires the owner,
or an external limit is reached. Keep updates brief.
