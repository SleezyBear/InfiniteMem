"""Persona-separated ConvoMem supervision with exhaustive, mechanically certified labels.

ConvoMem (CC BY-NC 4.0, local research use) names every evidence message of each question
by speaker and verbatim text. This module maps that evidence onto intact original messages
and certifies a non-evidence message as unnecessary only when it shares no salient content
with the evidence or the reference answer. Anything that might restate evidence is left
unlabelled (masked), never assumed unnecessary.

Development rows come from held-out personas and are restricted to items whose labels are
exhaustive: every non-evidence message in the history is certified. Training rows come from
the remaining personas. No answering model, teacher or external service is used.
"""

import argparse
import glob
import json
import re
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

import numpy as np

ROOT = Path("datasets/convomem/core_benchmark")
OUT = Path("outputs/requirement-binding/natural-v1")
DEV_PERSONAS = 15
CATEGORIES = {
    "user_evidence": "sufficient",
    "assistant_facts_evidence": "sufficient",
    "preference_evidence": "sufficient",
    "implicit_connection_evidence": "sufficient",
    "changing_evidence": "sufficient",
    "abstention_evidence": "insufficient",
}
# Answers in these categories describe a good response rather than state a value.
DESCRIPTIVE = {"preference_evidence", "implicit_connection_evidence", "abstention_evidence"}
STOP = frozenset("""
a about above after again against all also am an and any are aren as at be because been before
being below between both but by can could did do does doing don down during each few for from
further had has have having he her here hers herself him himself his how i if in into is it its
itself just let like me more most my myself no nor not now of off on once only or other our ours
ourselves out over own same she should so some such than that the their theirs them themselves
then there these they this those through to too under until up very was we were what when where
which while who whom why will with would you your yours yourself yourselves yes yeah okay ok
really thanks thank great good sure well get got know think want need make going also one two
just much many even still back here there today tomorrow week next last time something anything
""".split())
BACK_REFERENCE = re.compile(
    r"\b(earlier|before|previous|previously|last time|again|as i (said|mentioned|told)|you (said|"
    r"mentioned|suggested|told|recommended)|remember|follow(ing)? up|we (discussed|talked)|that "
    r"(one|thing|issue)|those|the same|still|update on|yesterday)\b", re.IGNORECASE,
)
WORD = re.compile(r"[A-Za-z0-9][A-Za-z0-9#$%@&'./:-]*")


def stable(*parts):
    return sha256("\x1f".join(map(str, parts)).encode()).hexdigest()


def words(text):
    return [w.strip(".:/'-").lower() for w in WORD.findall(text)]


def normalized(text):
    return " ".join(text.split())


def proper_nouns(text):
    """Capitalized words that do not begin a sentence, e.g. product, person or place names."""
    found = set()
    for sentence in re.split(r"(?<=[.!?])\s+|\n", text):
        tokens = WORD.findall(sentence)
        for token in tokens[1:]:
            if token[:1].isupper() and token.lower().strip(".:/'-") not in STOP:
                found.add(token.lower().strip(".:/'-"))
    return found


def salient_vocabulary(texts, history_texts):
    """Rare content words, digit tokens and proper nouns from the evidence texts."""
    frequency = Counter(w for text in history_texts for w in set(words(text)))
    rare, strong = set(), set()
    for text in texts:
        strong |= proper_nouns(text)
        for w in words(text):
            if not w or w in STOP:
                continue
            if any(c.isdigit() for c in w):
                strong.add(w)
            elif len(w) >= 4 and frequency[w] <= 2:
                rare.add(w)
    return rare, strong


def might_restate(text, vocabulary):
    rare, strong = vocabulary
    present = set(words(text))
    return bool(strong & present) or len(rare & present) >= 2


def persona_split(personas):
    ordered = sorted(personas, key=lambda p: stable("convomem-persona-split-v1", p))
    return set(ordered[:DEV_PERSONAS]), set(ordered[DEV_PERSONAS:])


def load_items():
    items = []
    for category in CATEGORIES:
        for path in sorted(glob.glob(str(ROOT / "evidence_questions" / category / "*" / "*.json"))):
            with open(path, encoding="utf8") as handle:
                data = json.load(handle)
            for index, item in enumerate(data["evidence_items"]):
                item = dict(item)
                item["_category"] = category
                item["_locator"] = f"{Path(path).relative_to(ROOT).as_posix()}#{index}"
                items.append(item)
    return items


def load_fillers(person):
    paths = glob.glob(str(ROOT / "filler_conversations" / f"{person}_*.json"))
    if len(paths) != 1:
        return []
    with open(paths[0], encoding="utf8") as handle:
        data = json.load(handle)
    return [conversation["messages"] for entry in data["evidence_items"]
            for conversation in entry["conversations"] if conversation["messages"]]


def as_message(conversation, index, raw):
    role = {"user": "user", "assistant": "assistant"}.get(raw["speaker"].lower())
    if role is None:
        raise ValueError(f"Unknown ConvoMem speaker {raw['speaker']!r}")
    return {
        "id": f"{conversation}:{index}", "conversation_id": conversation, "timestamp": "",
        "role": role, "text": raw["text"],
        "model": "speaker:assistant" if role == "assistant" else None, "reply_to": None,
    }


def evidence_positions(item):
    """Locate each evidence message verbatim (whitespace-normalized) and uniquely."""
    found = []
    for evidence in item["message_evidences"]:
        target = (evidence["speaker"].lower(), normalized(evidence["text"]))
        hits = [(c, i) for c, conv in enumerate(item["conversations"])
                for i, m in enumerate(conv["messages"])
                if (m["speaker"].lower(), normalized(m["text"])) == target]
        if len(hits) != 1:
            return None
        found.append(hits[0])
    return found if len(set(found)) == len(found) else None


def build_history(item, positions, rng, fillers, span):
    """Keep a contiguous window of each evidence conversation and one same-persona filler."""
    blocks = []
    for c, conversation in enumerate(item["conversations"]):
        marks = [i for cc, i in positions if cc == c]
        messages = conversation["messages"]
        if marks:
            start = max(0, min(marks) - int(rng.integers(2, span + 1)))
            stop = min(len(messages), max(marks) + int(rng.integers(2, span + 1)) + 1)
        else:
            width = min(len(messages), int(rng.integers(6, 2 * span + 1)))
            start = int(rng.integers(0, len(messages) - width + 1))
            stop = start + width
        identity = "cm_" + stable(item["_locator"], c)[:16]
        blocks.append((identity, [(i, messages[i]) for i in range(start, stop)], c))
    filler_block = None
    if fillers:
        choice = int(rng.integers(len(fillers)))
        messages = fillers[choice]
        width = min(len(messages), int(rng.integers(6, 2 * span + 1)))
        start = int(rng.integers(0, max(1, len(messages) - width + 1)))
        identity = "cm_f_" + stable(item["personId"], choice)[:16]
        filler_block = (identity, [(i, messages[i]) for i in range(start, start + width)], None)
        # The filler conversation is placed at a random chronological position.
        blocks.insert(int(rng.integers(len(blocks) + 1)), filler_block)
    history, lookup = [], {}
    for identity, messages, c in blocks:
        for i, raw in messages:
            message = as_message(identity, i, raw)
            history.append(message)
            if c is not None:
                lookup[(c, i)] = message["id"]
    return history, lookup, filler_block


def opener_requests(fillers):
    """First user turns of conversations: self-contained by construction."""
    found = []
    for index, messages in enumerate(fillers):
        if messages and messages[0]["speaker"].lower() == "user":
            text = messages[0]["text"]
            if not BACK_REFERENCE.search(text) and 20 <= len(text) <= 600:
                found.append((index, text))
    return found


def make_row(item, rng, fillers, *, span):
    positions = evidence_positions(item)
    if positions is None:
        return None, "evidence_not_uniquely_verbatim"
    history, lookup, _ = build_history(item, positions, rng, fillers, span)
    evidence = [lookup[p] for p in positions]
    category = item["_category"]
    texts = [m["text"] for m in history]
    anchor = [e["text"] for e in item["message_evidences"]]
    if category not in DESCRIPTIVE:
        anchor.append(item["answer"])
    vocabulary = salient_vocabulary(anchor, texts)
    certified, masked = [], []
    for message in history:
        if message["id"] in evidence:
            continue
        (masked if might_restate(message["text"], vocabulary) else certified).append(message["id"])
    status = CATEGORIES[category]
    family = stable("convomem", item["personId"], item["_locator"])
    question = {
        "id": family + "-q", "conversation_id": "cm_q_" + family[:16], "timestamp": "",
        "role": "user", "text": item["question"], "model": None, "reply_to": None,
    }
    row = {
        "case_id": stable("convomem-row-v1", family), "family": family,
        "source_dialogues": sorted({m["conversation_id"] for m in history}),
        "source_service": "ConvoMem " + category, "source_row": item["_locator"],
        "persona": item["personId"], "question": question, "history": history,
        "required_facts": list(evidence), "supporting_originals": [],
        "verified_distractors": [], "verified_unnecessary": certified,
        "masked_possible_restatements": masked,
        "accepted_selections": [sorted(evidence)], "status": status,
        "distinction": "convomem_" + category, "synthetic": True,
        "original_request_verified": False,
    }
    if category in {"user_evidence", "assistant_facts_evidence", "preference_evidence",
                    "implicit_connection_evidence"}:
        row["requirement_bindings"] = [[
            {"requirement": f"evidence_{n}", "availability": "available", "facts": [mid]}
            for n, mid in enumerate(evidence)
        ]]
    elif category == "abstention_evidence":
        row["requirement_bindings"] = [[
            {"requirement": "asked_value", "availability": "unavailable"},
            {"requirement": "related_context", "availability": "partial", "facts": list(evidence)},
        ]]
    return row, None


def no_memory_row(base, opener, person, index):
    family = stable("convomem-opener", person, index)
    return {
        "case_id": stable("convomem-row-v1", family), "family": family,
        "source_dialogues": base["source_dialogues"], "source_service": "ConvoMem opener",
        "source_row": f"filler:{person}#{index}", "persona": person,
        "question": {
            "id": family + "-q", "conversation_id": "cm_q_" + family[:16], "timestamp": "",
            "role": "user", "text": opener, "model": None, "reply_to": None,
        },
        "history": base["history"], "required_facts": [], "supporting_originals": [],
        "verified_distractors": [], "verified_unnecessary": [m["id"] for m in base["history"]],
        "masked_possible_restatements": [], "accepted_selections": [[]],
        "status": "no_history_needed", "distinction": "convomem_conversation_opener",
        "synthetic": True, "original_request_verified": False,
    }


def build(train_limit, dev_per_group, dev_openers, span):
    items = load_items()
    personas = sorted({item["personId"] for item in items})
    dev_people, train_people = persona_split(personas)
    by_person = defaultdict(list)
    for item in items:
        by_person[item["personId"]].append(item)
    train, dev, rejected = [], defaultdict(list), Counter()
    openers_dev = []
    for person in personas:
        fillers = load_fillers(person)
        openers = opener_requests(fillers)
        rng = np.random.default_rng(int(stable("convomem-build-v1", person)[:12], 16))
        rows = []
        for item in sorted(by_person[person], key=lambda it: stable(it["_locator"])):
            row, reason = make_row(item, rng, fillers, span=span)
            if row is None:
                rejected[reason] += 1
                continue
            rows.append(row)
        # Openers come from filler conversations that are not present in that row's history.
        used = []
        for k, (index, text) in enumerate(openers):
            if not rows:
                break
            base = rows[k % len(rows)]
            if any(f"cm_f_{stable(person, index)[:16]}" == cid for cid in base["source_dialogues"]):
                continue
            used.append(no_memory_row(base, text, person, index))
        if person in dev_people:
            for row in rows:
                if not row["masked_possible_restatements"]:
                    dev[row["distinction"]].append(row)
            openers_dev.extend(used)
        else:
            train.extend(rows)
            train.extend(used[: max(1, len(rows) // 4)])
    order = np.random.default_rng(20261211)
    board = []
    for group in sorted(dev):
        pool = sorted(dev[group], key=lambda r: stable("dev", r["case_id"]))
        board.extend(pool[:dev_per_group])
    board.extend(sorted(openers_dev, key=lambda r: stable("dev", r["case_id"]))[:dev_openers])
    train = sorted(train, key=lambda r: stable("train", r["case_id"]))
    if train_limit:
        train = train[:train_limit]
    order.shuffle(board)
    return train, board, dev_people, rejected


def summary(rows):
    counts = Counter((r["distinction"], r["status"]) for r in rows)
    certified = sum(len(r["verified_unnecessary"]) for r in rows if r["status"] != "no_history_needed")
    masked = sum(len(r["masked_possible_restatements"]) for r in rows)
    return {"rows": len(rows), "by_kind": {f"{a}|{b}": n for (a, b), n in sorted(counts.items())},
            "certified_unnecessary": certified, "masked_possible_restatements": masked,
            "history_messages": sum(len(r["history"]) for r in rows)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train-limit", type=int, default=0)
    parser.add_argument("--dev-per-group", type=int, default=40)
    parser.add_argument("--dev-openers", type=int, default=60)
    parser.add_argument("--span", type=int, default=6)
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    train, board, dev_people, rejected = build(args.train_limit, args.dev_per_group,
                                               args.dev_openers, args.span)
    overlap = {r["persona"] for r in train} & {r["persona"] for r in board}
    if overlap:
        raise ValueError("A development persona entered fitting")
    for name, rows in (("convomem-train", train), ("convomem-dev", board)):
        path = OUT / f"{name}.json"
        if path.exists():
            raise FileExistsError(path)
        path.write_text(json.dumps({"cases": rows, "answering_calls": 0}), encoding="utf8")
        digest = sha256(path.read_bytes()).hexdigest()
        (OUT / f"{name}-receipt.json").write_text(json.dumps({
            "sha256": digest, **summary(rows),
            "development_personas": sorted(dev_people) if name == "convomem-dev" else None,
            "rejected_items": dict(rejected), "span": args.span,
            "protocol": __doc__.strip().splitlines()[0], "answering_calls": 0,
        }, indent=1), encoding="utf8")
        print(name, json.dumps(summary(rows)))
    print("rejected", dict(rejected))


if __name__ == "__main__":
    main()
