"""Append reviewed continuation labels: python label_tool.py <split> <session> '<turn>:<needs|alts>:<status>:<note>' ..."""
import json, sys
split, session, *entries = sys.argv[1:]
path = f"outputs/requirement-binding/natural-v1/continuation-labels-{split}.json"
try:
    data = json.load(open(path, encoding="utf8"))
except FileNotFoundError:
    data = {}
status = {"S": "sufficient", "I": "insufficient", "N": "no_history_needed"}
labels = {}
for entry in entries:
    turn, needs, code, note = entry.split(":", 3)
    record = {"status": status[code], "note": note}
    if "|" in needs:
        record["alts"] = [[int(x) for x in part.split(",") if x] for part in needs.split("|")]
    else:
        record["needs"] = [int(x) for x in needs.split(",") if x]
    labels[turn] = record
data[session] = labels
json.dump(data, open(path, "w", encoding="utf8"), indent=1)
print(session, len(labels), "labels;", sum(len(v) for v in data.values()), "total")
