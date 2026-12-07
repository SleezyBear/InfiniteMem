"""Ground reason and antecedent supervision in the official CCPE-M annotations."""

import re
from collections import Counter, defaultdict

from llm_memory_lab.store import Message
from research.context_selection.data import digest, read, write
from research.context_selector.data import row, witnesses

from .data import OUT, key, split_family

ARCHIVE = OUT / "ccpe-source" / "data.json"
ATTRIBUTION = OUT / "ccpe-source" / "README.md"
DATA_PIN = "4ff051ea7ea60cf0f480c911c7e2cfed56434e2e2c9ea8965ac5e26365773f0a"
LICENSE_PIN = "334e587e68cae97d935bf8a196634571f57f563d72583771bced1d26ac2cb98f"
REVISION = "2c9cd30f33f3a154b5a27d015333679262ff36f5"
SUBJECT = {"MOVIE_OR_SERIES", "MOVIE_GENRE_OR_CATEGORY"}
REASON = re.compile(r"\bbecause\s+([^.?!\n]{12,})", re.I)
LEADING = re.compile(r"^\s*(?:well,?\s+|just\s+|mostly\s+){0,2}because\b", re.I)
WHY = re.compile(r"\bwhy\b", re.I)
ATTITUDE = re.compile(r"\b(?:like|love|enjoy|dislike|hate|fan)\w*\b", re.I)


def normal(text):
    return " ".join(re.findall(r"\w+", text.casefold()))


def spans(turn, annotation_type, audit):
    out = []
    for s in turn.get("segments", ()):
        if not any(
            q["annotationType"] == annotation_type and q["entityType"] in SUBJECT
            for q in s["annotations"]
        ):
            continue
        start, finish = s["startIndex"], s["endIndex"]
        if not 0 <= start < finish <= len(turn["text"]) or (
            turn["text"][start:finish] != s["text"]
        ):
            audit["invalid_span"] += 1
            continue
        if normal(s["text"]):
            out.append(s["text"].strip())
    return out


def names(turn, audit):
    return {normal(t): t for t in spans(turn, "ENTITY_NAME", audit)}


def examples(dialogues, audit):
    for session in dialogues:
        turns = session["utterances"]
        for i in range(2, len(turns)):
            claim, probe = turns[i - 2 : i]
            answer = turns[i]
            if not WHY.search(probe["text"]) or probe["speaker"] != "ASSISTANT":
                continue
            if answer["speaker"] != "USER" or not ATTITUDE.search(probe["text"]):
                continue
            rationale = REASON.search(answer["text"])
            if not rationale or not spans(answer, "ENTITY_PREFERENCE", audit):
                continue
            own = names(answer, audit)
            previous = names(claim, audit) if claim["speaker"] == "USER" else {}
            words = f" {normal(probe['text'])} "
            confirmed = {k: v for k, v in (own | previous).items() if f" {k} " in words}
            if len(confirmed) == 1 and not (set(own) - set(confirmed)):
                ((title, named),) = confirmed.items()
                context = [i - 1] if title not in own else []
            elif (
                not confirmed
                and not own
                and len(previous) == 1
                and LEADING.search(answer["text"])
                and re.search(r"\b(?:it|that|this|those|them|these)\b", probe["text"], re.I)
            ):
                ((title, named),) = previous.items()
                context = [i - 2, i - 1]
            else:
                audit["ambiguous_subject"] += 1
                continue
            yield {
                "session": session["conversationId"],
                "title": title,
                "named": named,
                "turn": i,
                "antecedents": context,
                "reason": rationale[1].strip(),
                "direct_reason_prefix": bool(LEADING.search(answer["text"])),
            }


def histories(dialogues):
    found = {}
    for session in dialogues:
        identity = "ccpe:" + session["conversationId"]
        found[session["conversationId"]] = [
            Message(
                f"{identity}:{i}",
                identity,
                f"2025-01-01T00:{i // 60:02}:{i % 60:02}Z",
                t["speaker"].lower(),
                t["text"],
                "ccpe-human-interviewer" if t["speaker"] == "ASSISTANT" else None,
            )
            for i, t in enumerate(session["utterances"])
            if t["text"].strip()
        ]
    return found


def prepare():
    if digest(ARCHIVE) != DATA_PIN or digest(ATTRIBUTION) != LICENSE_PIN:
        raise ValueError("CCPE release pins changed")
    dialogues = read(ARCHIVE)
    audit = Counter()
    pool = defaultdict(list)
    for e in examples(dialogues, audit):
        pool[split_family("ccpe-title:" + e["title"])].append(e)
    source = histories(dialogues)
    sk = {m.id: m for h in source.values() for m in h}
    results = defaultdict(list)
    used = set()
    for partition in ("held-out", "development", "fit"):
        inventory = sorted(pool[partition], key=lambda e: key(f"{e['session']}:{e['turn']}"))
        for e in inventory:
            session = e["session"]
            if session in used:
                continue
            pair = next(
                (
                    p
                    for p in inventory
                    if p["session"] != session
                    and p["session"] not in used
                    and p["title"] != e["title"]
                    and f" {e['title']} " not in f" {normal(p['reason'])} "
                ),
                None,
            )
            if not pair:
                continue
            related = f"ccpe:{session}"
            answer = f"{related}:{e['turn']}"
            needed = [f"{related}:{t}" for t in e["antecedents"]]
            rival = f"ccpe:{pair['session']}:{pair['turn']}"
            if not ({answer, rival, *needed} <= sk.keys()):
                continue
            if e["reason"] not in sk[answer].text or pair["reason"] not in sk[rival].text:
                raise ValueError("Annotated reasons do not match the published originals")
            history = [vars(m) for h in (pair["session"], session) for m in source[h]]
            focus = e["named"]
            question = f"What reason did I give when we talked about my opinion of {focus}?"
            annotation = row(
                answer,
                partition,
                "ccpe-title:" + e["title"],
                "ccpe-human-spoken",
                question,
                history,
                [[answer]],
                dependencies={answer: needed} if needed else {},
                distractors=[rival],
                witness_quotes=[e["reason"]],
                tags=["attribution", "reason", "separate_experience"]
                + (["implicit"] if needed else []),
                source_dialogues=[session, pair["session"]],
                reference_turns={"claim": answer, "antecedents": needed, "contrast": rival},
            )
            if not all(w <= {m["id"] for m in history} for w in witnesses(annotation)):
                raise ValueError("A reviewed original is unavailable")
            results[partition].append(annotation)
            used.update((session, pair["session"]))
    pin = {
        "source": "https://github.com/google-research-datasets/ccpe",
        "revision": REVISION,
        "license": "CC BY 4.0",
        "copyright": (
            "Filip Radlinski, Krisztian Balog, Bill Byrne and Karthik Krishnamoorthi, Google LLC"
        ),
        "source_hash": DATA_PIN,
        "license_notice_hash": LICENSE_PIN,
        "eligible_originals": sum(map(len, pool.values())),
        "checks": dict(audit),
        "splits": {},
        "answering_calls": 0,
    }
    for partition, cases in results.items():
        file = OUT / f"ccpe-reasons-{partition}.json"
        if file.exists() and read(file) != cases:
            raise ValueError("CCPE supervision cannot overwrite an existing registration")
        write(file, cases)
        pin["splits"][partition] = {
            "cases": len(cases),
            "sha256": digest(file),
            "families": len({r["family"] for r in cases}),
            "indirect": sum("implicit" in r["tags"] for r in cases),
            "conversation_ids": len({k for r in cases for k in r["source_dialogues"]}),
        }
    write(OUT / "ccpe-reasons-pin.json", pin)
    print(pin["splits"], flush=True)


if __name__ == "__main__":
    prepare()
