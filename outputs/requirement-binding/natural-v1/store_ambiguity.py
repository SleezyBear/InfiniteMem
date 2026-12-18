"""Store-scale scope check for slot-dialogue requests (retained, harder).

Each request names a flight request by one stated value ("with departure date Thursday next
week"). Its labels were verified for uniqueness inside the case's own history only. In a
full-scale wave store, other cases' SGD dialogues are present too. A request is ambiguous in
its store when a USER turn of another dialogue in that store states the same value (the same
literal test the case builder used). Evaluator-side only: reads labels and store contents,
never touches routing or selection.
usage: store_ambiguity.py ROUTES.jsonl
"""
import json
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, ".")
from research.context_development.requirement_binding_fullscale import board_cases  # noqa: E402
from research.context_development.state_supervision import identity  # noqa: E402

BOARDS = ["natural", "new-natural", "harder", "retained", "convomem-dev", "continuation-dev",
          "continuation-dev2"]
PATTERN = re.compile(r"(?:For|In) the [a-z ]+? request with (?:departure date|destination city|"
                     r"origin city|return date|restaurant name|location|date|time) (.+?), what")


def literal(text, value):
    return f" {identity(value)} " in f" {identity(text)} "


records = [json.loads(x) for x in open(sys.argv[1], encoding="utf8") if x.strip()]
wave_of = {r["case_id"]: r["wave"] for r in records if r["arm"] == "characters"}
cases = board_cases(BOARDS)
members = defaultdict(list)
for b, c in cases:
    if c["case_id"] in wave_of:
        members[wave_of[c["case_id"]]].append((b, c))
table = defaultdict(Counter)
detail = []
for b, c in cases:
    if b not in ("retained", "harder") or c["case_id"] not in wave_of:
        continue
    m = PATTERN.search(c["question"]["text"])
    table[b]["n"] += 1
    if not m:
        table[b]["unparsed"] += 1
        continue
    value = m.group(1)
    gold = set().union(*map(set, c["accepted_selections"]))
    gold_dialogues = {i.rsplit(":", 1)[0] for i in gold}
    seen = {}
    for _, other in members[wave_of[c["case_id"]]]:
        for t in other["history"]:
            seen.setdefault(t["id"], t)
    rivals = sorted({t["conversation_id"] for t in seen.values()
                     if t["role"] == "user" and t["conversation_id"] not in gold_dialogues
                     and literal(t["text"], value)})
    table[b]["ambiguous"] += bool(rivals)
    table[b]["rival_dialogues"] += len(rivals)
    detail.append({"case_id": c["case_id"], "board": b, "value": value, "rivals": rivals})
for b, t in table.items():
    print(b, dict(t))
out = sys.argv[1].replace(".jsonl", "-ambiguity.json")
json.dump(detail, open(out, "w", encoding="utf8"), indent=1)
print(out)

# Slot-aware refinement: a rival must state the same value for the same slot, per the
# published SGD user-turn spans. Dialogues are matched to the pinned source by their texts.
SLOT = {"departure date": "departure_date", "destination city": "destination_city",
        "origin city": "origin_city", "return date": "return_date",
        "restaurant name": "restaurant_name", "location": "location", "date": "date",
        "time": "time"}
SLOTWORDS = re.compile(r"request with (departure date|destination city|origin city|return date|"
                       r"restaurant name|location|date|time) ")
from pathlib import Path  # noqa: E402

source = Path("outputs/context-selection-development/sgd-source")
dialogues = {}
for f in sorted(source.glob("*-0*.json")):
    for d in json.loads(f.read_text(encoding="utf8")):
        dialogues.setdefault(d["dialogue_id"], []).append(d)
texts = {}
for b, c in cases:
    for t in c["history"]:
        if t["conversation_id"].startswith("sgd:"):
            texts.setdefault(t["conversation_id"], {})[int(t["id"].rsplit(":", 1)[1])] = t["text"]


def resolve(conversation):
    known = texts[conversation]
    for d in dialogues.get(conversation[4:], []):
        if all(i < len(d["turns"]) and d["turns"][i]["utterance"] == x for i, x in known.items()):
            return d
    return None


def stated(d, slot, domain):
    values = set()
    if not any(s.split("_")[0] == domain for s in d["services"]):
        return values  # another service: not a request of the named kind
    for t in d["turns"]:
        if t["speaker"] != "USER":
            continue
        for fr in t["frames"]:
            for sp in fr["slots"]:
                if fr["service"].split("_")[0] == domain and (sp["slot"] == slot or (
                        slot == "location" and sp["slot"] == "city")):
                    values.add(identity(t["utterance"][sp["start"]:sp["exclusive_end"]]))
    return values


strict = defaultdict(Counter)
unresolved = Counter()
for row in detail:
    case = next(c for b, c in cases if c["case_id"] == row["case_id"])
    slot = SLOT[SLOTWORDS.search(case["question"]["text"]).group(1)]
    domain = "Flights" if "flight request" in case["question"]["text"] else "Restaurants"
    assert domain == "Flights" or "restaurant request" in case["question"]["text"]
    keep = []
    for conv in row["rivals"]:
        if not conv.startswith("sgd:"):
            continue  # not a slot dialogue: states no request of this service
        d = resolve(conv)
        if d is None:
            unresolved[conv] += 1
            keep.append(conv)  # cannot clear it: stays a rival
        elif identity(row["value"]) in stated(d, slot, domain):
            keep.append(conv)
    row["slot"] = slot
    row["slot_rivals"] = keep
    strict[row["board"]]["n_parsed"] += 1
    strict[row["board"]]["ambiguous"] += bool(keep)
    strict[row["board"]]["rival_dialogues"] += len(keep)
for b, t in strict.items():
    print("slot-aware", b, dict(t))
print("unresolved dialogues", len(unresolved))
json.dump(detail, open(out, "w", encoding="utf8"), indent=1)
