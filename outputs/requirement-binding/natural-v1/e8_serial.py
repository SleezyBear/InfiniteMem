"""Run remaining e8 evaluations serially. Run e8_recover.py after any power loss first."""
import datetime
import os
import subprocess
import sys
from e8_recover import D, Path, read, sha

RUN = r".\.venv\Scripts\python.exe -X utf8 -B -u outputs/requirement-binding/natural-v1/e8_serial.py"
ROUTES = D / "fullscale/routes-both-v2.jsonl"
CK = D / "joint-e8"
BOARDS = ["new-natural", "natural", "continuation-dev", "convomem-dev", "retained"]
for key in ("FROZEN_THREADS", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"


def note(title, detail, active="none", step="Continue e8 serial queue"):
    now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    hb = D / "HANDBACK.md"
    text = hb.read_text(encoding="utf8")
    paths = []
    for suffix in ("028711", "030759", "032812", "034862", "final", "avg-028711-034862"):
        ck = CK / (suffix if suffix.startswith("avg-") else "e01" if suffix == "final" else "e01-" + suffix)
        for pat in ["frozen-routes-both-v2.*"] + ([] if suffix == "028711" else
                                                 ["margins-*.json", "xdev-selection.json"]):
            paths.extend(ck.glob(pat))
        paths.extend(D.glob("*-joint-e8-" + suffix + ".log*") if suffix != "028711"
                     else D.glob("frozenv2-joint-e8-028711.log*"))
    state = f"""- Updated: {now} by Codex. Times Dubai UTC+04. D = outputs/requirement-binding/natural-v1.
- Running jobs: {active}. Check Get-Process python* | Select-Object Id,StartTime,CPU. Venv launchers can have a Python child. Count completed requests in the active checkpoint with (Get-Content -Raw PATH_TO_RESUME | ConvertFrom-Json).rows.Count out of 364.
- Step in progress: {step}. Individual replays and probes done. Next finish avg-028711-034862, probe and decide. No live evaluation or f1 until then.
- Selected checkpoint: pending. Never use protected populations or train on dev. One CPU-heavy job, 1 replay thread, max 3 threads for curves or training. Two prior abrupt power losses at 4 threads.
- Resume from repo root only if worker absent. After a crash run .\\.venv\\Scripts\\python.exe -X utf8 -B {D.as_posix()}/e8_recover.py first. Check for incomplete outputs, discard only interrupted logs or invalid temporary writes. Keep valid .resume prefixes. Run {RUN} only after mean receipt verified. Complete logs and caches checked on restart. No concurrent queue.
- Files since baseline relative to D: modified HANDBACK.md, execution.md, fullscale_frozen.py. Created e8_recover.py, e8_serial.py. Transient .resume and atomic .tmp files are retired on successful publication. No baseline deletions.
- Queue files present at update: {', '.join(sorted(p.relative_to(D).as_posix() for p in paths)) or 'none'}. Active replay creates frozen-routes-both-v2.resume in its checkpoint after the first case. Active curve creates margins-BOARD.json for new-natural, natural, continuation-dev, convomem-dev, retained and xdev-selection.json there.
"""
    entry = f"\n### {now} - {title}\n{detail}\n"
    temp = hb.with_suffix(".md.tmp")
    temp.write_text(text[:text.index("- Updated:")] + state + "\n" + text[text.index("## Log"):] + entry,
                    encoding="utf8")
    os.replace(temp, hb)
    with (D / "execution.md").open("a", encoding="utf8") as f:
        f.write(entry)
    print(now, title, detail, flush=True)


def run():
    pid = os.getpid()
    worker = f"e8_serial.py PID {pid}, Codex foreground shell, serial"
    note("Serial queue started", f"- {RUN} (PID {pid}). FROZEN_THREADS=1 and OMP, OpenBLAS, MKL thread limits 1. Curve uses existing 3-thread ONNX settings. No inference or route changes. Replay scratch script now commits a validated per-request prefix and publishes the complete cache atomically. Prefixed input hashes include routes, model, head, base, cases and code. Successful publication removes the temporary prefix. Logs published only after validation.\n- SHA256 " + ", ".join(f"{x} {sha(D/x)}" for x in ["fullscale_frozen.py","e8_serial.py","e8_recover.py"]), worker)
    if sha(ROUTES) != "8dbc9ade425c22c0447dc8c0a7a145d141fc2b9c749eb188ce3122f123c68c16":
        raise ValueError("routes changed")
    for suffix in ("028711", "030759", "032812", "034862", "final", "avg-028711-034862"):
        ck = CK / (suffix if suffix.startswith("avg-") else "e01" if suffix == "final" else "e01-" + suffix)
        for kind in ("curve", "frozenv2"):
            log = D / f"{kind}-joint-e8-{suffix}.log"
            curve = kind == "curve"
            files = ([ck / f"margins-{b}.json" for b in BOARDS] + [ck / "xdev-selection.json"]
                     if curve else [ck / "frozen-routes-both-v2.json"])
            cmd = ([sys.executable, "-X", "utf8", "-B", str(D/"e8_serial.py"), "--curve", str(ck)]
                   if curve else [sys.executable,"-X","utf8","-B",str(D/"fullscale_frozen.py"),str(ROUTES),str(ck)])
            label = f"{kind} e8 {suffix}"
            exists = log.exists()
            if not exists:
                with log.with_suffix(".log.part").open("wb") as f:
                    proc = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT)
                    note(label+" launched", f"- {subprocess.list2cmdline(cmd)} > {log}.part 2>&1. PID {proc.pid}, ONNX threads {3 if curve else 1}. On success rename to {log.name}.", worker+f", {kind} launcher PID {proc.pid}", label+f" at {ck}. Next: "+("replay this snapshot" if curve else "next snapshot or candidate comparison"))
                    rc = proc.wait()
                    if rc:
                        raise RuntimeError(f"{label} rc={rc}, inspect {log}.part")
            candidate = log if exists else log.with_suffix(".log.part")
            lines = candidate.read_text(encoding="utf8").splitlines()
            if curve:
                counts = [len(read(x)["records"]) for x in files]
                if counts != [31,51,224,282,162,227] or len([l for l in lines if l.startswith("xdev_")]) != 4:
                    raise ValueError((label,counts))
            else:
                rows = read(files[0])
                if len({x["case_id"] for x in rows}) != 364 or len(rows)!=364 or lines[-1].split()[:3]!=["TOTAL","364","359"]:
                    raise ValueError(label)
            if not exists:
                candidate.rename(log)
                note(label+" complete", f"- {log.name} SHA256 {sha(log)}. Raw development measurements only.\n" +
                     "\n".join(f"- {p.relative_to(D)} SHA256 {sha(p)}" for p in files) +
                     "\n\n```\n"+"\n".join(lines)+"\n```",worker)
    note("Remaining e8 replay queue verified","- Complete caches and logs through final. No checkpoint selected.",
         step="Probe and compare candidates, including late mean, then select checkpoint for live-v2")


def run_curve(ck):
    # Same calls and columns as curve_point.sh, without an MSYS pipe.
    def command(script, *args):
        return [sys.executable, "-X", "utf8", "-B", str(D / script), ck, *args]

    subprocess.run(command("capture_margins.py", *BOARDS), stdout=subprocess.DEVNULL, check=True)
    sweep = subprocess.check_output(command("margin_sweep.py", *BOARDS), encoding="utf8")
    for line in sweep.splitlines():
        fields = line.split()
        print(fields[0], fields[1], fields[8], fields[-2], flush=True)
    subprocess.run(command("xdev_selection.py"), check=True)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--curve"]:
        run_curve(sys.argv[2])
        sys.exit(0)
    try:
        run()
    except Exception as exc:
        note("Queue halted",f"- {exc!r}. Inspect last launch and any .part log before retrying.",step="Investigate queue error")
        raise
