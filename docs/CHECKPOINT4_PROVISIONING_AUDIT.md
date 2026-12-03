# Checkpoint 4 Windows provisioning audit

This was a read-only host audit. The provisioning scripts were retired from the repository.
No Windows settings, accounts, staged files, or permissions were changed during the audit.

| Area | What the retired implementation did or prescribed | What the audit found |
| --- | --- | --- |
| Local accounts and groups | The script created two local users if absent, prompted with `Read-Host -AsSecureString`, checked their Administrators membership, and disposed of each password value. It wrote no group memberships. The runbook prescribed `runas /profile`. | `IMC4Custodian` and `IMC4Retrieval` exist and are enabled, both with the script's `InfiniteMem Checkpoint 4` comment. Windows reported `Last logon Never` for both. Administrators contained only `Administrator` and `apple`. |
| Staging and permissions | The script created `C:\InfiniteMem-C4`, used `icacls` to protect the runtime, control, scratch and vault directories, copied the existing Python runtime, virtual environment, adapter, model and config, and rewrote the copied `pyvenv.cfg`. It was designed to grant custodian read access and deny retrieval access on registered inputs. It also created disposable canaries and a local 32-byte pipe key. | The staging root exists and was created December 1, 2026 at 04:02:39 local time. The normal session could not inspect protected child paths. Exact staged contents and child ACLs require elevated inspection. The seven readable targeted source ACLs contained no matching IMC4 entries. The source canary was absent. |
| Checkpoints and persistent files | The former runner could create a claim in the custodian's local app data and save user-scoped DPAPI checkpoints inside the vault. The fixture probe could create disposable label, lock and checkpoint files. | Neither role account had logged on and no role profile directory was visible. Protected stage contents were not opened. Earlier development fixture data was written within ignored project outputs. |
| Network and firewall | The provisioning script never changed adapters, routes, or firewall rules. The runbook separately instructed the operator to save and disable active adapters after closing Codex. The runner checked interface state and used a local-only authenticated named pipe. The probe attempted one TCP connection to the documentation address `192.0.2.1:443` after the offline check. | Wi-Fi was up and Ethernet disconnected. The proposed adapter restore list was absent. No network setting change is attributable from the available evidence. The firewall cmdlet was denied. The read-only netsh rule query succeeded and found no Checkpoint 4 or InfiniteMem rule names. |
| Remote access | The scripts contained no RDP, OpenSSH, WinRM, remote credential or remote-management installation. The named pipe explicitly rejected remote clients and authenticated local peers with the generated key. | RDP was disabled by `fDenyTSConnections=1` and `TermService` was stopped. The OpenSSH server service key and server configuration file were both absent. |
| Tasks, services, startup, certificates and background processes | No script installed services, tasks, startup entries, certificates or persistent workers. The early approval draft proposed CMS and certificates, which were never implemented. Only existing local Python/venv executable files were copied by the staging code. | The visible service, startup, certificate and process checks found no matching Checkpoint 4 entries. Task Scheduler enumeration succeeded and found no matching names. These are current-state checks and there is no full pre-provisioning system snapshot. |

The two role accounts and staging root are corroborated persistent host changes. The audit
did not display passwords, inspect held-out labels or outcomes, open the vault, or decrypt
historical payloads. No evidence supports reversing unrelated system settings.

## Proposed reversal for explicit approval

Use elevated Windows PowerShell to confirm the account descriptions and inspect the staged
tree before authorizing removal. These commands have not been run.

```powershell
$names = 'IMC4Custodian', 'IMC4Retrieval'
$names | ForEach-Object { Get-LocalUser -Name $_ } |
    Select-Object Name, SID, Description, Enabled, LastLogon
Get-ChildItem -LiteralPath 'C:\InfiniteMem-C4' -Force
icacls.exe 'C:\InfiniteMem-C4'
```

If approved and confirmed disposable, remove only the staging directory and dedicated
accounts. Keep the project, datasets, original virtual environment and historical artifacts.

```powershell
$root = 'C:\InfiniteMem-C4'
$item = Get-Item -LiteralPath $root -Force -ErrorAction Stop
if ($item.FullName -ne $root -or !$item.PSIsContainer -or
    ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
    throw 'Unexpected staging path'
}
$redirects = @(Get-ChildItem -LiteralPath $root -Force -Recurse -Attributes ReparsePoint -ErrorAction Stop)
if ($redirects.Count) { throw 'Inspect staging reparse points before any removal' }
$names = 'IMC4Custodian', 'IMC4Retrieval'
foreach ($name in $names) {
    $account = Get-LocalUser -Name $name -ErrorAction Stop
    if ($account.Description -ne 'InfiniteMem Checkpoint 4' -or $account.LastLogon) {
        throw "Unexpected account state for $name"
    }
}
Remove-Item -LiteralPath $root -Recurse -Force -ErrorAction Stop
$names | ForEach-Object { Remove-LocalUser -Name $_ -ErrorAction Stop }
```

If elevated inspection still gets access denied, stop and inspect the staging owner and ACL.
No workspace ACL cleanup is indicated by the observed ACLs.
