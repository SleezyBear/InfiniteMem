"""Classify audited extras (audit_extras.py output) by informational necessity.

Evaluation-side only; nothing here becomes supervision. Rules (mechanical evidence from the
published SGD dev annotations; the request names one dialogue by an identifying value):

other dialogue (case's other, another case's in the wave store, Topical base store):
  * literal or canonical value of the identifying field present  -> undetermined_rival
  * Topical base original stating the value nowhere               -> irrelevant
  * other domain, no value                                         -> irrelevant
  * same service/domain, no value, published text, turn states an asked field
                                                                   -> misleading_candidate
    (cannot be the identified dialogue, but offers a conflicting candidate answer)
  * same service/domain, no value, otherwise                       -> related_unnecessary
identified dialogue (gold):
  * assistant prompt immediately before a gold user reply that does not name its field
    ("Nairobi.", "How about next Tuesday")                         -> dependency_candidate
  * other assistant prompt                                         -> redundant (adds no fact)
  * assistant turn restating the user's values                     -> redundant (the request
    asks for the user's own statements)
  * assistant offer (airlines, prices, times)                      -> related_unnecessary
  * user turn stating an asked field with a value absent from gold -> misleading_candidate
    (superseded or another request's value)
  * user turn stating an asked field with a gold value             -> redundant
  * other user turn (bags, seats, intent, chit-chat)              -> related_unnecessary
Verified distractor labels win over all rules (misleading_verified).
usage: classify_extras.py EXTRAS.json CHECKPOINT
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, ".")
from research.context_development.requirement_binding_fullscale import board_cases  # noqa: E402
from llm_memory_lab.iteration8_threshold_eval import source_cost  # noqa: E402
from llm_memory_lab.store import Message  # noqa: E402

FIELDS = {"origin city": "origin_city", "destination city": "destination_city",
          "departure date": "departure_date", "return date": "return_date",
          "restaurant name": "restaurant_name", "location": "location", "time": "time",
          "date": "date"}
NAMES = {"origin_city": ("from", "leav", "depart", "origin"),
         "destination_city": ("to ", "going", "headed", "destination", "fly to", "travel"),
         "departure_date": ("leav", "depart", "fly", "travel", "on the"),
         "return_date": ("return", "back"), "time": (":", "am", "pm", "evening", "afternoon",
                                                     "morning", "noon"),
         "restaurant_name": ("restaurant", "table at", "at "), "location": ("in ",),
         "date": ("on ", "date")}


def asked(question):
    tail = question.split("request with", 1)[-1]
    tail = tail.split(",", 1)[1] if "," in tail else tail
    out = {v for k, v in FIELDS.items() if re.search(r"\b" + k + r"\b", tail)}
    if "departure date" in tail or "return date" in tail:
        out.discard("date")
    return out


extras = json.loads(Path(sys.argv[1]).read_text(encoding="utf8"))
ckpt = Path(sys.argv[2])
cases = {c["case_id"]: c for b, c in board_cases(["retained", "harder"])}
frozen = {x["case_id"]: set(x["selected"]) for x in json.loads(
    (ckpt / "frozen-routes-both-v2.json").read_text(encoding="utf8"))}
FIELDS_MSG = ("id", "conversation_id", "timestamp", "role", "text", "model", "reply_to")


def gold_values(case, best):
    own = {m["id"]: m for m in case["history"]}
    return " ".join(own[i]["text"].lower() for i in best if i in own)


classes = []
for r in extras:
    case = cases[r["case_id"]]
    s = frozen[r["case_id"]]
    options = [set(o) for o in case["accepted_selections"]]
    best = min(options, key=lambda o: (len(o - s), len(s - o)))
    fields = set(r.get("turn_fields") or ())
    want = asked(r["question"])
    if r.get("label") == "verified_distractor":
        c = "misleading_verified"
    elif r["source"] != "gold_dialogue":
        if r.get("literal_rival") or r.get("canonical_rival") or (
                r["source"] == "base_store" and r.get("literal_in_turn")):
            c = "undetermined_rival"
        elif r["source"] == "base_store" or r.get("relation") == "other_domain":
            c = "irrelevant"
        elif r.get("relation") is None:
            c = "undetermined_other"
        elif fields & want:
            c = "misleading_candidate"
        else:
            c = "related_unnecessary"
    else:
        conv, idx = r["id"].rsplit(":", 1)
        nxt = f"{conv}:{int(idx) + 1}"
        own = {m["id"]: m for m in case["history"]}
        if r["role"] == "assistant" and not fields:
            reply = (own.get(nxt) or {}).get("text", "").lower()
            named = any(any(w in reply for w in ("from", "leav", "depart", "to ", "going",
                                                  "headed", "return", "back", "fly",
                                                  "restaurant", "table", " in ", " at "))
                        for _ in [0])
            c = "dependency_candidate" if nxt in best and not named else "redundant"
        elif r["role"] == "assistant":
            c = "redundant" if r.get("literal_in_turn") or {"date", "location", "time",
                                                             "restaurant_name"} <= fields \
                else "related_unnecessary"
        elif fields & want:
            text = r["text"].lower()
            gv = gold_values(case, best)
            words = [w for w in re.findall(r"[a-z0-9:']+", text) if len(w) > 2]
            novel = [w for w in words if w not in gv]
            c = "misleading_candidate" if novel else "redundant"
        else:
            c = "related_unnecessary"
    m = r
    chars = len(json.dumps({"text": r["text"] or ""}, ensure_ascii=False))
    classes.append((r, c))

group = defaultdict(Counter)
for r, c in classes:
    key = ("exact" if r["exact"] else "complete_imperfect" if r["complete"] else "incomplete")
    group[r["board"], key][c] += 1
    group["all", key][c] += 1
    group["all", "all"][c] += 1
order = ["dependency_candidate", "redundant", "related_unnecessary", "misleading_verified",
         "misleading_candidate", "irrelevant", "undetermined_rival", "undetermined_other"]
print("class counts (originals):", order)
for k in sorted(group):
    total = sum(group[k].values())
    print(f"{k[0]:>9} {k[1]:>19} {total:5d} " + " ".join(f"{group[k][c]:5d}" for c in order))
Path(sys.argv[1]).with_suffix(".classes.json").write_text(json.dumps(
    [{**r, "class": c} for r, c in classes], indent=1), encoding="utf8")
