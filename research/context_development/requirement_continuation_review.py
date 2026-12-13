"""Reviewed verbatim continuation requests from human Topical-Chat conversations.

Every first-speaker turn after the opening becomes a request in its own conversation. The
reviewer (the development agent, reading the complete conversation prefix) records which
earlier turns the request needs, or that it needs none. Because the whole prefix is
reviewed, every other prefix turn is a reviewed negative. A second conversation from a
different article is added as an out-of-scope distractor block. Conversations and articles
that appear in any development board are excluded; development and fitting review queues
use disjoint articles.
"""

import argparse
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

from research.context_interaction.data import original
from research.context_selection.data import digest, read

from .counterfactual_topical import inputs

OUT = Path("outputs/requirement-binding/natural-v1")
BOARDS = (
    Path("outputs/requirement-binding/natural-development.json"),
    Path("outputs/context-selection-development/counterfactual-necessity-v2/diverse-scale-v3/"
         "source-verified-v4/request-first/request-scope/independent-natural-development.json"),
)


def stable(*parts):
    return sha256("\x1f".join(map(str, parts)).encode()).hexdigest()


def board_sessions():
    from .counterfactual_data import DESTINATION, EXPOSED
    from .counterfactual_request_scope_data import OUT as SCOPE

    paths = [*BOARDS, EXPOSED, DESTINATION / "sgd-natural-history-development.json",
             SCOPE / "independent-natural-development.json",
             SCOPE / "historical-reply-development.json"]
    sessions = set()
    for path in paths:
        if path.exists():
            for row in read(path)["cases"]:
                sessions.update(m["conversation_id"] for m in row["history"])
                sessions.add(row["question"]["conversation_id"])
    return sessions


def protected_articles(raw):
    """Article families of the closed held-out-mixed panel, derived from its registration code
    (the protected file itself is never opened)."""
    from .heldouts import REVIEWED

    families = set()
    for prefix, *_ in REVIEWED:
        (session,) = [k for k in raw if k.startswith(f"t_{prefix}")]
        families.add(raw[session]["article_url"])
    return families


EXPOSURE = OUT / "training-topical-exposure.json"
_EXPOSED = []


def side_of(article):
    """Development articles are a hash fifth never present in the inherited training roster."""
    if not _EXPOSED:
        _EXPOSED.append(set(read(EXPOSURE)["articles"]))
    if article in _EXPOSED[0]:
        return "fit"
    return "dev" if int(stable("continuation-split", article)[:8], 16) % 5 == 0 else "fit"


def queue(split, count, length, per_article=1):
    raw, allowed, excluded_articles, _, _ = inputs()
    held = board_sessions()
    held_articles = (excluded_articles | {raw[s]["article_url"] for s in held if s in raw}
                     | protected_articles(raw))
    eligible = sorted(
        (s for s in allowed if s not in held and raw[s]["article_url"] not in held_articles
         and 12 <= len(raw[s]["content"]) <= 24),
        key=lambda s: stable("continuation-review-v1", raw[s]["article_url"], s),
    )
    articles, chosen = {}, []
    for session in eligible:
        article = raw[session]["article_url"]
        if side_of(article) != split or articles.get(article, 0) >= per_article:
            continue
        articles[article] = articles.get(article, 0) + 1
        chosen.append(session)
        if len(chosen) >= count:
            break
    return raw, chosen


def show(raw, sessions, width):
    for session in sessions:
        print(f"### {session}")
        for i, turn in enumerate(raw[session]["content"]):
            speaker = "A" if turn["agent"] == "agent_1" else "B"
            text = " ".join(turn["message"].split())
            print(f"{i:>2} {speaker}: {text[:width]}")


def build(split, labels_path, distractor_seed="continuation-distractor-v1", name=None):
    raw, allowed, excluded_articles, source_sha, _ = inputs()
    labels = read(labels_path)
    held = board_sessions()
    rows, counts = [], Counter()
    blocked = (excluded_articles | {raw[s]["article_url"] for s in held if s in raw}
               | protected_articles(raw))
    pool = sorted((s for s in allowed if s not in held and raw[s]["article_url"] not in blocked
                   and side_of(raw[s]["article_url"]) == split),
                  key=lambda s: stable(distractor_seed, s))
    for session, turns in sorted(labels.items()):
        if session in held:
            raise ValueError(f"A reviewed conversation is in a development board: {session}")
        messages = original(raw, session)
        article = raw[session]["article_url"]
        start = int(stable(session)[:6], 16) % min(500, len(pool))
        distractor = next(s for s in pool[start:] + pool[:start]
                          if raw[s]["article_url"] != article and s != session)
        other = original(raw, distractor)[: 6 + int(stable(session, "n")[:2], 16) % 8]
        for index, label in sorted(turns.items(), key=lambda kv: int(kv[0])):
            t = int(index)
            request = messages[t]
            if request["role"] != "user" or t < 1:
                raise ValueError(f"Only first-speaker continuation turns are requests: {session}:{t}")
            prefix = messages[:t]
            options = label.get("alts") or [label.get("needs", [])]
            if any(int(i) >= t for option in options for i in option):
                raise ValueError(f"A label refers to a later turn: {session}:{t}")
            accepted = [sorted(f"{session}:{i}" for i in option) for option in options]
            needs = sorted(set.intersection(*(set(a) for a in accepted)))
            mentioned = set().union(*(set(a) for a in accepted))
            status = label["status"]
            if (status == "no_history_needed") != (accepted == [[]]):
                raise ValueError(f"Status and needed turns disagree: {session}:{t}")
            history = [*other, *prefix]
            family = stable("continuation", session, t)
            question = {
                "id": f"{session}:{t}-q", "conversation_id": session, "timestamp": "",
                "role": "user", "text": request["text"], "model": None, "reply_to": None,
            }
            row = {
                "case_id": stable("continuation-row-v1", family), "family": family,
                "source_dialogues": [session, distractor],
                "source_service": "Topical-Chat reviewed continuation", "source_row": request["id"],
                "question": question, "history": history,
                "required_facts": needs if status == "sufficient" else [],
                "supporting_originals": [] if status == "sufficient" else needs,
                "verified_distractors": [],
                "verified_unnecessary": [m["id"] for m in history if m["id"] not in mentioned],
                "masked_possible_restatements": [],
                "accepted_selections": accepted, "status": status,
                "distinction": "reviewed_continuation", "synthetic": False,
                "original_request_verified": True, "review_note": label.get("note", ""),
            }
            rows.append(row)
            counts[status] += 1
    path = OUT / f"continuation-{name or split}.json"
    if path.exists():
        raise FileExistsError(path)
    path.write_text(json.dumps({"cases": rows, "answering_calls": 0}), encoding="utf8")
    receipt = {"sha256": digest(path), "rows": len(rows), "by_status": dict(counts),
               "conversations": len(labels), "labels_sha256": digest(labels_path),
               "topical_source_sha256": source_sha, "protocol": __doc__.strip().splitlines()[0],
               "answering_calls": 0}
    (OUT / f"continuation-{name or split}-receipt.json").write_text(json.dumps(receipt, indent=1),
                                                             encoding="utf8")
    print(json.dumps(receipt))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["show", "build"])
    parser.add_argument("--split", choices=["fit", "dev"], default="fit")
    parser.add_argument("--count", type=int, default=10)
    parser.add_argument("--skip", type=int, default=0)
    parser.add_argument("--width", type=int, default=400)
    parser.add_argument("--labels", type=Path)
    parser.add_argument("--name", help="output board name (default: the split)")
    parser.add_argument("--per-article", type=int, default=1)
    args = parser.parse_args()
    if args.action == "show":
        labeled = set()
        for name in ("dev", "fit", "dev2"):
            path = OUT / f"continuation-labels-{name}.json"
            if path.exists():
                labeled.update(read(path))
        raw, chosen = queue(args.split, args.skip + args.count + len(labeled), None,
                            args.per_article)
        chosen = [s for s in chosen if s not in labeled]
        show(raw, chosen[args.skip:args.skip + args.count], args.width)
    else:
        build(args.split, args.labels, name=args.name)


if __name__ == "__main__":
    main()
