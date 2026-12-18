"""Author reviewed natural requests over fit-side verified phrase sources.

  show N              next N unauthored conversations with their verified sources
  add 'K[+K2]|text[|ok][|mask=ID,ID]'   content request; |ok confirms the flagged
                      overlapping originals were reviewed and are unnecessary
  self 'K|text'       self-contained transform over the history of source K
  turns K a-b         print turns a..b of source K's conversation
"""
import json
import sys
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from research.context_development.requirement_natural_requests import (  # noqa: E402
    LABELS, SOURCES, assemble, overlap)

sources = json.loads(SOURCES.read_text(encoding="utf8"))["sources"]
labels = json.loads(LABELS.read_text(encoding="utf8")) if LABELS.exists() else {}
SKIPS = LABELS.with_name("natural-request-skips.json")
skips = json.loads(SKIPS.read_text(encoding="utf8")) if SKIPS.exists() else []


def who(role):
    return "I(A)" if role == "user" else "you(B)"


def turn(mid):
    return mid.rsplit(":", 1)[1]


def save():
    LABELS.write_text(json.dumps(labels, indent=1, ensure_ascii=False), encoding="utf8")


def conversations():
    by = {}
    for k, s in sources.items():
        by.setdefault(s["conversation"], []).append(k)
    return sorted(by.items(), key=lambda kv: sha256(kv[0].encode()).hexdigest())


def show(n):
    used = {s["history_from"] for s in labels.values() if not s["sources"]}
    used |= {sources[k]["conversation"] for s in labels.values() for k in s["sources"]}
    used |= {sources[k]["conversation"] for k in used if k in sources}
    used |= {sources[k]["conversation"] for k in skips}
    shown = 0
    for conv, keys in conversations():
        if conv in used:
            continue
        print(f"### {conv}  ({len(sources[keys[0]]['history'])} turns)")
        for k in sorted(keys, key=lambda k: sources[k]["gold"]):
            s = sources[k]
            for p in s["proof"]:
                print(f"  {k} {s['distinction']:17} {who(p['speaker'])} [{','.join(turn(g) for g in s['gold'])}] "
                      f"{p['opening']} {p['completion'][:150]}")
        shown += 1
        if shown >= n:
            break


def add(spec, self_contained=False):
    parts = spec.split("|")
    keys, text = parts[0].split("+"), parts[1].strip()
    options = parts[2:]
    if self_contained:
        entry = {"sources": [], "history_from": keys[0], "text": text}
    else:
        entry = {"sources": keys, "text": text}
        rows = [sources[k] for k in keys]
        gold = set().union(*(r["gold"] for r in rows))
        masked = set()
        for option in options:
            if option.startswith("mask="):
                masked = {f"{rows[0]['conversation']}:{i}" for i in option[5:].split(",")}
        flagged = {m: w for m, w in overlap(text, rows, gold).items()
                   if m not in masked and all(m in r["certified"] for r in rows)}
        entry["masked"] = sorted(masked)
        if flagged and "ok" not in options:
            history = {m["id"]: m for m in rows[0]["history"]}
            print(f"REVIEW {keys} '{text}'")
            for m, w in flagged.items():
                print(f"   {turn(m):>3} {who(history[m]['role'])} {w} :: {history[m]['text'][:160]}")
            return
        entry["reviewed"] = sorted(flagged)
    assemble(entry, sources)
    labels[sha256(text.encode()).hexdigest()[:16]] = entry
    save()
    print(f"ok {len(labels)} {keys} {text}")


def turns(k, span):
    a, b = (int(x) for x in span.split("-"))
    for m in sources[k]["history"][a:b + 1]:
        print(f" {turn(m['id']):>3} {who(m['role'])}: {m['text'][:220]}")


if __name__ == "__main__":
    action, *args = sys.argv[1:]
    if action == "skip":
        skips.extend(args)
        SKIPS.write_text(json.dumps(skips), encoding="utf8")
    elif action == "show":
        show(int(args[0]))
    elif action == "turns":
        turns(*args)
    else:
        for spec in args:
            add(spec, self_contained=action == "self")
