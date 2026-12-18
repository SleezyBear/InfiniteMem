"""Print one line per board and arm from joint evaluation logs (labels are read only for scoring)."""
import json
import sys

for path in sys.argv[1:]:
    text = open(path, encoding="utf8").read()
    data = json.loads(text[text.index("{\n"):])
    print(path)
    for board, value in data.items():
        if not isinstance(value, dict) or "characters" not in value:
            continue
        for arm in ("characters", "matched-tokens"):
            c = value[arm]
            print(f"  {board:18} {arm:14} n={c['requests']:4} exact={c['exact']:4} "
                  f"complete={c['complete']:4} missing={c['missing_originals']:4} "
                  f"surplus={c['surplus_originals']:5} false_empty={c['false_empty']:3} "
                  f"gains={c['gains']:3} losses={c['losses']:3} misleading={c['verified_misleading']}")
