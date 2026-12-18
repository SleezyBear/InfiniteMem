# Move InfiniteMem to Windows

This is the December 18, 2026 transfer. The old joined archive and the old split-file
instructions are obsolete. The new archives are independent. Extract all eleven
into the same fresh checkout. Do not concatenate them.

## On this machine

The owner handles Git. Review the changes, including the untracked files, from the
repository root. The archive folder, downloaded data, checkpoints and credentials
are ignored. The research utilities and handover ledgers must be included.

```powershell
git status --short --untracked-files=all
git add -- .gitattributes .gitignore HANDOVER.md MOVE.md research/context_development tests scripts/restore_move.py scripts/verify_move.py outputs/requirement-binding/natural-v1 outputs/setup/acquire.py transfer/move-20261218.sha256 transfer/move-20261218-removed.tsv.gz
git diff --cached --stat
git commit -m "Preserve e8 research, add value-swap supervision and verify portable restores"
git push origin main
```

Review the staged paths before committing. Do not force-add ignored files.

- Upload only the **OneDrive** subfolder of `InfiniteMem-Move-20261218` to a private
  location. It contains `InfiniteMem-01.tar.gz` through `InfiniteMem-11.tar.gz`.
  Each file is smaller than 1,000,000,000 bytes. Keep the filenames intact.
- Carry `Private\InfiniteMem-key.tar.gz` separately using secure offline storage.
  It contains the original `.env.protected` key. **gzip does not encrypt it.**
  Do not put it in Git or the shared data folder. Leave the protected bundle sealed.
  Research and verification can run without this key.
- Keep the originals on this machine until the new machine passes verification.
  Do not copy either virtual environment or the local Python runtime.

## On the new machine

Clone the pushed branch into a short path such as `C:\src\InfiniteMem`. Use
Windows x64 Python 3.12.10. In PowerShell, change to the repository root and
adjust the two external paths below. Use the downloaded folder containing the
eleven archives, not a OneDrive preview or a ZIP wrapper.

```powershell
$Data = 'C:\Downloads\OneDrive'
$Key = 'E:\Private\InfiniteMem-key.tar.gz'
py -3.12 -B scripts\restore_move.py $Data --key $Key
```

Omit `--key $Key` if the private key is still offline. The restore script verifies
each archive against `transfer/move-20261218.sha256` before extraction. It skips
identical files on a retry and stops if a destination file differs. A later repeat
with the key is safe. If a checksum fails, download the indicated archive again.
Do not rerun an old pruning script.

## Rebuild and verify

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

Read [HANDOVER.md](HANDOVER.md) and the
[research handback](outputs/requirement-binding/natural-v1/HANDBACK.md).
Next is checkpoint selection. No training or evaluation job needs to be resumed
from an interrupted write.
