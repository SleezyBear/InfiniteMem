"""Exact selection versus a global decision bias, plus a per-request separability bound."""
import json
import sys

checkpoint, boards = sys.argv[1], sys.argv[2:]
biases = [-3, -2, -1.5, -1, -0.5, -0.25, 0, 0.25, 0.5, 1, 1.5, 2, 3]
print("board".ljust(18), "n".rjust(4), " ".join(f"{b:>6}" for b in biases), " separable  gold_empty_ok")
for board in boards:
    records = json.load(open(f"{checkpoint}/margins-{board}.json", encoding="utf8"))["records"]
    row = []
    for b in biases:
        exact = 0
        for r in records:
            sel = {i for i, m in zip(r["ids"], r["margins"]) if m > b}
            exact += any(sel == set(o) for o in r["accepted"])
        row.append(exact)
    separable = 0
    for r in records:
        ok = False
        for o in map(set, r["accepted"]):
            inside = [m for i, m in zip(r["ids"], r["margins"]) if i in o]
            outside = [m for i, m in zip(r["ids"], r["margins"]) if i not in o]
            # Some threshold yields exactly this option iff every member outranks every
            # non-member (an empty option is reachable with a high enough threshold).
            ok |= not inside or not outside or min(inside) > max(outside)
        separable += ok
    print(board.ljust(18), str(len(records)).rjust(4), " ".join(f"{x:>6}" for x in row),
          f" {separable:>9}")
