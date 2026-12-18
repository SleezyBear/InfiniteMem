import subprocess
from pathlib import Path
from e8_recover import D, sha
import json
import os
import sys
from ledger_updates import update

os.environ.update(PROBE_SPLIT="dev", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", OMP_NUM_THREADS="1")
for ck in map(Path,sys.argv[1:]):
    path = ck/"binding-probe-dev.log"
    if path.exists():
        assert json.loads(path.read_text(encoding='utf8').splitlines()[-1].split(" ",1)[1])["n"] == 60
        continue
    cmd = [sys.executable,"-X","utf8","-B","-u",str(D/"binding_probe.py"),str(ck)]
    temp = path.with_suffix(".log.part")
    with temp.open("wb") as f:
        p = subprocess.Popen(cmd,stdout=f,stderr=subprocess.STDOUT)
        update(f"Probe {ck.name} launched",f"- PROBE_SPLIT=dev {subprocess.list2cmdline(cmd)} > {temp} 2>&1. PID {p.pid}, 1 thread. Checkpoint hashes in preceding ledger.",f"serial probe driver {os.getpid()}, launcher {p.pid}. Check Get-Process python* and Get-Content {temp} -Tail 2.",f"Binding probe {ck}. Finish remaining probes in order, then compare checkpoints.")
        rc = p.wait()
    lines = temp.read_text(encoding='utf8').splitlines()
    if rc or len(lines)!=2 or json.loads(lines[1].split(' ',1)[1])['n'] != 60:
        update("Probe failure",f"- {ck}, rc={rc}, see {temp}","none","Investigate failure, then resume probes.")
        raise ValueError(lines)
    temp.rename(path)
    update(f"Probe {ck.name} complete",f"- {path} SHA256 {sha(path)}\n- {lines[1]}",f"serial driver {os.getpid()}, between probes","Next probe or comparison.")
    print(lines[1],flush=True)
update("Probe queue verified","- All requested open dev probes complete.","none","Choose checkpoint on raw development results, next live evaluation.")
