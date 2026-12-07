"""Create the read-only InfiniteMem transfer catalog from the project root."""

import argparse
import csv
import gzip
import hashlib
import json
import os
import re
import stat
import subprocess
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "transfer"
DOC = re.compile(r"^ITERATION(\d+)(?:_.*)?\.md$", re.I)
ITERATION = re.compile(r"^iteration(\d+)(?!\d)", re.I)
REGRESSIONS = {
    "outputs/iteration36": ("results.json", "case-ledger.json"),
    "outputs/iteration45": ("case-results.json", "analysis-source-evidence.json"),
    "outputs/iteration59": ("case-diagnostics.json",),
    "outputs/iteration60": ("trace-ledger.json",),
    "outputs/iteration61": ("packing-results.json", "relationship-audit.json"),
    "outputs/iteration62": ("interference-audit.json", "tentative-replay.json"),
    "outputs/iteration63": ("capacity-ledger.json",),
    "outputs/iteration64": ("analysis.json", "answer-receipt-ledger.json", "replay-plan.json"),
    "outputs/iteration65": ("results.json",),
    "outputs/context-selection-phase2": ("full-regression.json",),
    "outputs/context-selection-selector": ("phase2-diagnosis.json",),
    "outputs/context-selection-evidence-set": (
        "delivery-diagnostics.json",
        "predecessor-audit.json",
        "archive-results.json",
    ),
    "outputs/context-selection-repair": (
        "archive-results.json",
        "previous-results.json",
        "crowded-results.json",
        "fresh-results.json",
        "source-review.json",
    ),
}
AUDIT_RUNS = {
    "archive",
    "previous",
    "crowded",
    "fresh-omissions",
    "other-fresh",
    "structured",
}
READOUT = re.compile(
    r"^#{1,4} .*?(result|conclu|decision|findings|evidence|verdict|"
    r"production|resourc|limitations|recommend|failur|execut|integr|verify|"
    r"comparison|architec|supervision|evaluat|ablation|populat|measure)",
    re.I,
)


def relative(path):
    return path.relative_to(ROOT).as_posix()


def git(*args):
    p = subprocess.run(
        ["git", "--no-optional-locks", *args], cwd=ROOT, check=True, capture_output=True
    )
    return p.stdout.decode("utf-8", errors="replace")


def write_json(path, payload):
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def classified(path):
    low = path.lower()
    name = low.rsplit("/", 1)[-1]
    if name.startswith(".env") and name != ".env.example":
        return "credential-path-metadata-only"
    if (
        low.startswith(("datasets/", "outputs/checkpoint4"))
        or re.search(
            r"(^|[/_.-])(set[-_ ]?b|held[-_]?out|reserved|private|ciphertext|sealed|opaque)"
            r"($|[/_.-])",
            low,
        )
        or name.endswith((".enc", ".ciphertext"))
    ):
        return "source-or-protected-metadata-only"
    if low.startswith((".git/", ".venv/", ".pytest_cache/", ".ruff_cache/", "outputs/setup/")):
        return "git-internal-or-reproducible-environment"
    if low.startswith(".model-cache/") or name.endswith((".onnx", ".npz", ".gguf", ".safetensors")):
        return "weights-cache-or-checkpoint"
    if name.endswith((".tmp", ".part", ".download", ".next.npz", ".pending")):
        return "staged-review-before-resume"
    return "working-tree-or-artifact"


def catalogue(tracked, untracked):
    misses, entries, areas = [], [], defaultdict(Counter)
    records, fingerprints = [], []
    now = datetime.now(UTC).isoformat()

    def onerror(exc):
        misses.append({"path": relative(Path(exc.filename)), "error": str(exc)})

    for dirname, folders, files in os.walk(ROOT, onerror=onerror, followlinks=False):
        directory = Path(dirname)
        for name in sorted([*folders, *files]):
            path = directory / name
            rel = relative(path)
            if rel == "transfer" or rel.startswith("transfer/") or rel == "TRANSFER.md":
                continue
            try:
                s = path.lstat()
            except OSError as exc:
                onerror(exc)
                continue
            symlink = stat.S_ISLNK(s.st_mode) or bool(
                getattr(s, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            )
            kind = "reparse-point" if symlink else "directory" if name in folders else "file"
            if symlink and name in folders:
                folders.remove(name)
            if (
                rel.startswith("outputs/")
                or rel.startswith("datasets/")
                or rel.startswith("research/")
                or rel.startswith(".model-cache/")
            ):
                area = "/".join(rel.split("/")[:2])
            else:
                area = rel.split("/")[0]
            category = classified(rel)
            git_kind = (
                "tracked"
                if rel in tracked
                else "untracked-visible"
                if rel in untracked
                else "ignored-or-internal"
                if kind == "file"
                else ""
            )
            size = s.st_size if kind == "file" else 0
            entries.append((rel, kind, size, s.st_mtime_ns, git_kind, category))
            areas[area][kind] += 1
            areas[area]["bytes"] += size
            if kind == "file":
                records.append(rel)
                top_research_artifact = (
                    rel.startswith("outputs/context-selection")
                    and rel.count("/") == 2
                    and path.suffix == ".npz"
                    and category == "weights-cache-or-checkpoint"
                )
                if git_kind in {"tracked", "untracked-visible"} and path.suffix in {".py", ".md"}:
                    top_research_artifact = True
                if top_research_artifact and category not in {
                    "source-or-protected-metadata-only",
                    "credential-path-metadata-only",
                }:
                    try:
                        digest = hashlib.file_digest(path.open("rb"), "sha256").hexdigest()
                    except OSError as exc:
                        onerror(exc)
                    else:
                        fingerprints.append({"path": rel, "sha256": digest, "bytes": size})
    entries.sort()
    with gzip.open(OUT / "artifacts.csv.gz", "wt", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("path", "kind", "bytes", "modified_unix_ns", "git", "scope"))
        writer.writerows(entries)
    totals = Counter(r[1] for r in entries)
    write_json(
        OUT / "inventory-summary.json",
        {
            "captured_utc": now,
            "root": str(ROOT),
            "totals": dict(totals),
            "logical_bytes": sum(r[2] for r in entries),
            "areas": {k: dict(v) for k, v in sorted(areas.items())},
            "inaccessible": misses,
            "excluded_generated": ["TRANSFER.md", "transfer/"],
            "untracked_and_ignored_are_included": True,
            "protected_payloads_opened": 0,
        },
    )
    write_json(OUT / "verified-file-hashes.json", sorted(fingerprints, key=lambda f: f["path"]))
    return records, totals, misses


def loc(p, label=None):
    return f"[{label or p}](../{quote(p, safe='/')})"


def report_signposts(path):
    selected, heading = [], None
    for line in (ROOT / path).read_text(encoding="utf-8-sig").splitlines():
        if READOUT.match(line):
            heading = line.lstrip("# ").strip()
            selected.append(heading)
        elif line.startswith("#"):
            heading = None
    return selected


def history(records):
    report_path = defaultdict(list)
    implementations = defaultdict(list)
    output_roots = defaultdict(set)
    for p in records:
        package, *parts = p.split("/")
        name = parts[-1] if parts else package
        report = DOC.match(name)
        code = ITERATION.match(name)
        parent = ITERATION.match(parts[0]) if parts else None
        if package == "docs" and report:
            report_path[int(report[1])].append(p)
        if package in {"scripts", "src", "tests"} and code and name.endswith(".py"):
            implementations[int(code[1])].append(p)
        if package == "outputs" and parent and len(parts) > 1:
            output_roots[int(parent[1])].add(f"outputs/{parts[0]}")
    early = {
        1: "README.md",
        2: "README.md",
        3: "README.md",
        4: "docs/EXTERNAL_EVALUATION.md",
        15: "docs/CONTEXT_SELECTION_FEASIBILITY.md",
        16: "docs/CONTEXT_SELECTION_FEASIBILITY.md",
        25: "docs/ITERATION24.md",
        26: "docs/ITERATION27.md",
    }
    doc = [
        "# Iterations 1–65 navigation",
        "",
        "Reports contain the full protocol, tables, units, adverse results and conclusions. "
        "The catalog lists every locally enumerated input, receipt, log and checkpoint path.",
        "",
    ]
    mapping = []
    for i in range(1, 66):
        primary_reports = sorted(report_path[i])
        references = primary_reports or ([early[i]] if i in early else [])
        code = sorted(implementations[i])
        dirs = sorted(output_roots[i])
        doc.extend([f"## Iteration {i}", ""])
        if primary_reports:
            for p in primary_reports:
                headings = ", ".join(report_signposts(p))
                doc.append(f"- {loc(p)}" + (f" covers {headings}." if headings else "."))
        else:
            doc.append("- A standalone numbered report is unavailable in this checkout.")
            doc.extend(f"- Surviving cross-reference {loc(p)}." for p in references)
        if i == 45 and "outputs/iteration45/final-analysis.md" in records:
            doc.append(
                f"- Completed 258-question analysis {loc('outputs/iteration45/final-analysis.md')}."
            )
        if code:
            doc.append("- Implementations and tests " + " · ".join(loc(p) for p in code) + ".")
        if dirs:
            doc.append("- Receipt and artifact roots " + " · ".join(loc(p) for p in dirs) + ".")
        doc.append("")
        mapping.append(
            {
                "iteration": i,
                "reports": primary_reports,
                "references": references,
                "code": code,
                "local_artifact_roots": dirs,
            }
        )
    (OUT / "iterations.md").write_text("\n".join(doc), encoding="utf-8")
    write_json(OUT / "iterations.json", mapping)


def id_rows(value, pointer=""):
    if isinstance(value, list):
        for i, item in enumerate(value):
            yield from id_rows(item, f"{pointer}/{i}")
    elif isinstance(value, dict):
        field = next(
            (k for k in ("case_id", "question_id", "id") if isinstance(value.get(k), str)), None
        )
        if field and (pointer or field != "id"):
            flags = {
                k: value[k]
                for k in (
                    "classification",
                    "category",
                    "review",
                    "ordinal",
                    "disposition",
                    "status",
                )
                if isinstance(value.get(k), (str, int, bool)) and len(str(value[k])) <= 180
            }
            yield {"id": value[field], "locator": pointer or "/", "index_fields": flags}
            return
        for k, item in value.items():
            if isinstance(item, (list, dict)):
                safe = k.replace("~", "~0").replace("/", "~1")
                yield from id_rows(item, f"{pointer}/{safe}")


def case_navigation(records):
    paths = set(records)
    allowed = {f"{d}/{name}" for d, files in REGRESSIONS.items() for name in files}
    for p in records:
        if p.startswith("outputs/context-selection-development/") and p.endswith(
            ("-results.json", "-progress.json")
        ):
            name = p.rsplit("/", 1)[-1]
            if any(name.startswith(run + "-") for run in AUDIT_RUNS):
                allowed.add(p)
    reports, failed = {}, {}
    with gzip.open(OUT / "case-index.jsonl.gz", "wt", encoding="utf-8") as index:
        for p in sorted(allowed & paths):
            try:
                raw = json.loads((ROOT / p).read_text(encoding="utf-8-sig"))
                count = 0
                for row in id_rows(raw):
                    index.write(json.dumps({"file": p, **row}, ensure_ascii=False) + "\n")
                    count += 1
                reports[p] = count
            except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
                failed[p] = str(exc)
    write_json(
        OUT / "case-index-manifest.json",
        {
            "files": reports,
            "unavailable_named_legacy_files": sorted(allowed - paths),
            "read_errors": failed,
            "rows": sum(reports.values()),
            "scope": "documented permitted historical ledgers and exposed regressions only",
            "protected_case_rows_indexed": 0,
        },
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metadata-only", action="store_true")
    args = parser.parse_args()
    tracked = set(git("ls-files", "-z").split("\x00"))
    visible = set(git("ls-files", "-z", "--others", "--exclude-standard").split("\x00"))
    records, counts, unavailable = catalogue(tracked, visible)
    print(dict(counts), "directory or access errors", len(unavailable), flush=True)
    if args.metadata_only:
        return
    history(records)
    case_navigation(records)
    # The workspace can contain unreachable helper refs outside the project
    # history; enumerate commits reachable from HEAD so a broken ref cannot
    # abort the transfer snapshot.
    for name, args in {
        "git-history.txt": ("log", "HEAD", "--date=iso-strict", "--format=%H %ad %s"),
        "git-status.txt": ("status", "--short", "--untracked-files=all"),
        "git-working-tree-diff.txt": ("diff", "--stat"),
        "git-index-diff.txt": ("diff", "--cached", "--stat"),
    }.items():
        (OUT / name).write_text(git(*args), encoding="utf-8")


if __name__ == "__main__":
    main()
