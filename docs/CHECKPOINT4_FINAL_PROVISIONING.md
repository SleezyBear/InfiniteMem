# Checkpoint 4 final provisioning and execution

> **Historical record.** The provisioning and custody instructions below are superseded by
> [the simple local evaluator](CHECKPOINT4_EVALUATION.md). The frozen scientific protocol still applies.

The [reviewed local execution contract](CHECKPOINT4_LOCAL_EXECUTION.md) supplies the scientific
and custody requirements. This runbook uses the exact resource roster from the six pinned
opaque registrations. It needs no additional Set A experiment.

- Resource roster pin `c09344ef964e4cc7f5665b7cfb0cf1f68c4c7c33d5f4d96724d9065ab4c1df1a`
- Complete opaque schedule file SHA-256 `e27729735d2dd86a25d96b3823b380e24d13e52e7d35dee9d8f8afcca81cc39e`
- 22 profile cases and 88 **scheduled** case-policy measurements, plus the full 51-family
  25,000-message cohort. The measurements are collected only during the separately authorized run.
- The existing C: NTFS volume had about 605 GiB free during preparation. Verify available space
  under the custodian login after staging. The provisioning script stages one shared evaluator
  runtime, keeping the archive and datasets in place.


The final read-only audit reverified the frozen candidate, comparators, adapter, runtime
pins and MiniLM assets. The existing opaque verifier matched all five original population
pins, the separate NoLiMa pin, the reconstructed seal and closure, both population
lineages, and all 5,406 receipt?ciphertext pairs. Label-free source separation also passed.
The exact 6,457 eligible cases comprise 4,715 synthetic, 990 RUMBA, 136 LUFY, 500 ConvoMem,
and 116 NoLiMa, yielding 25,828 planned case-policy outcomes. No legacy payload was opened.
A disposable checkpoint lock refused a second writer and was reacquired after release.
The live offline guard rejected the current online session. Windows reported no dedicated
Checkpoint 4 accounts and no enabled administrator token for the available sessions.
The following account and network probes remain necessary.

## 1. Provision with Windows Administrator privileges

Run once in an elevated, 64-bit Windows PowerShell. Supply passwords only when Windows displays
the secure local prompts. If either account already exists, the script uses it only if enabled
and outside the local Administrators group. Use dedicated standard accounts and keep the
administrator shell out of both live evaluation sessions.

```powershell
$src = 'C:\Users\apple\Desktop\Projects\InfiniteMem'
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$src\scripts\checkpoint4_provision.ps1" -Source $src
```

Record the script's **manifest SHA-256** and run ID in custody. The setup installs under
`C:\InfiniteMem-C4`. It creates the role ACLs, copies only the runnable evaluator environment,
adds custodian read access to the original input paths, and denies retrieval access to the annotated inputs
and registered archive. It creates harmless access canaries. The frozen science files and source bytes are
preserved. Keep the workspace inactive during live evaluation. The administrator and Windows
SYSTEM remain trusted. A process with administrator privileges can override file ACLs.

Start two ordinary PowerShell windows using the local credentials. Do not use
`/netonly`. `/profile` loads the Windows profile needed for DPAPI.

```powershell
runas.exe /profile /user:".\IMC4Custodian" "powershell.exe -NoProfile -NoExit"
runas.exe /profile /user:".\IMC4Retrieval" "powershell.exe -NoProfile -NoExit"
```

## 2. Prove isolation on disposable data

Close Codex before taking the host offline. Physically disconnect Ethernet and disable Wi-Fi,
VPN and virtual adapters, or use the following in the elevated administrator shell. Do this
at the local console. Preserve the list so only the adapters you disabled are later restored.

```powershell
$active = Get-NetAdapter -IncludeHidden | Where-Object Status -eq 'Up'
$active | Select-Object -ExpandProperty Name |
    Set-Content -LiteralPath 'C:\InfiniteMem-C4\adapters-to-restore.txt'
$active | Disable-NetAdapter -Confirm:$false
```

Set these variables in **both** dedicated account shells. Paste the manifest digest from
the setup output, independent of the file being checked.

```powershell
$c4 = 'C:\InfiniteMem-C4'
$py = "$c4\runtime\.venv\Scripts\python.exe"
$runner = "$c4\runtime\scripts\checkpoint4_run.py"
$probe = "$c4\runtime\scripts\checkpoint4_provision_probe.py"
$manifest = "$c4\control\run.json"
$pin = '<recorded manifest SHA-256>'
if ((Get-FileHash -LiteralPath $manifest).Hash.ToLowerInvariant() -ne $pin) {
    throw 'Manifest SHA-256 differs from the provisioning record'
}
```

First start the custodian probe. Start the retrieval probe once the custodian prints
`Fixture listener ready`. These commands exercise the pinned relocated runtime, two real
Windows identities, the inherited ACLs, an authenticated local pipe, and the label-free JSON
schema. The retrieval probe tests the same offline guard as live execution and attempts a
disposable outbound TCP connection to the documentation address 192.0.2.1.

```powershell
# Custodian shell
& $py -sB $probe custodian $manifest

# Retrieval shell, after the fixture listener is ready
& $py -sB $probe retrieval $manifest

# Custodian shell again, in a new Python process
& $py -sB $probe resume $manifest
[IO.DriveInfo]::new('C').AvailableFreeSpace
```

After the pipe test, run this in a separate **unelevated** `apple` development PowerShell.
The command attempts to open actual disposable files under the restricted ACLs. It reads no
held-out data.

```powershell
$src = 'C:\Users\apple\Desktop\Projects\InfiniteMem'
& "$src\.venv\Scripts\python.exe" -sB "$src\scripts\checkpoint4_provision_probe.py" development
```

Proceed only after the custodian, retrieval, resume, and development probes all succeed.
A configured ACL alone does not establish effective isolation. The prior fixture tests cover
transport, checkpoint cryptography and evidence parity under test identities. The above
probes exercise the actual role accounts, offline control and staging volume. Existing
copies of annotated source releases in the development workspace remain outside this claim.

If returning online before the live run, restore from the same elevated local console.
Repeat the offline and account probes before going live.

```powershell
Get-Content -LiteralPath 'C:\InfiniteMem-C4\adapters-to-restore.txt' |
    ForEach-Object { Enable-NetAdapter -Name $_ -Confirm:$false }
```

## 3. Launch only after separate explicit authorization

Keep the same role shells, pinned manifest and offline state. In the custodian shell run

```powershell
& $py -sB $runner run $manifest $pin
```

At the prompt type `AUTHORIZE ONCE <run_id>`, substituting the recorded 32-character ID.
Wait for the respective custodian prompt before starting each worker in the retrieval shell.

```powershell
# Run when the custodian asks for the panel process.
& $py -sB $runner panel $manifest $pin

# Run later, when the custodian asks for the resource-profile process.
& $py -sB $runner profile $manifest $pin
```

In an additional **custodian** PowerShell, check progress by committed counts only. This reads
neither checkpoint contents nor the aggregate.

```powershell
$vault = 'C:\InfiniteMem-C4\vault'
[pscustomobject]@{
    CommittedBatches = @(Get-ChildItem -LiteralPath $vault -File -Filter 'batch-*.c4').Count
    TotalBatches = 5406
    CommittedProfiles = @(Get-ChildItem -LiteralPath $vault -File -Filter 'profile-*.c4').Count
    TotalProfiles = 88
    AggregateWritten = Test-Path -LiteralPath "$vault\aggregate.json"
}
```

After an interruption, verify the earlier worker has exited and run the identical command
from the custodian shell using the **original** recorded pin and run ID. Start only the phase
requested by the custodian. A terminal integrity or RAM failure requires a custodian disposition,
with no replacement claim or selective repeat.

```powershell
& $py -sB $runner run $manifest $pin
```

The final aggregate is `C:\InfiniteMem-C4\vault\aggregate.json`. The custodian releases that
file after final reconciliation. Keep the vault, DPAPI records and all private intermediate data
under the existing role ACLs.
