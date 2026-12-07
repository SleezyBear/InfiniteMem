"""Record exact evidence changes and earlier accepted units in the lungo replay."""

from dataclasses import asdict

from iteration29_run import save
from iteration53 import O52, historical_cases, key
from iteration53_wire import Wire
from iteration54_diagnose import materialize
from iteration58 import LUNGO, OUT, P53, P57, PLATEAU
from iteration58_packing import pack

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration10 import require


def run():
    pin58 = read(OUT / "panel-complete.json")["receipts"]
    pin57 = read(P57 / "summary.json")["receipts"]
    archived = read(P53 / "summary.json")["receipts"]
    registry = [r for r in read(O52 / "protocol.json")["case_roster"] if r["id"] in archived]
    rows = {}
    for cid, checksum in pin58.items():
        path = OUT / "cases" / f"{cid}.json"
        require(digest(path) == checksum, "Packing receipt differs")
        rows[cid] = read(path)
    lungo_row, = [r for r in rows.values() if r["combined_lungo_diagnostic"]]
    cid = lungo_row["id"]
    source = P57 / "cases" / f"{cid}.json"
    require(digest(source) == pin57[cid], "Earlier order receipt differs")
    old = read(source)
    natural, _ = historical_cases(registry)
    registro = next(r for r in registry if r["id"] == cid)
    _, q, bundles, pool = materialize(natural[key(registro)])
    wire = Wire(q, pool)
    base = set(lungo_row["baseline"]["original_ids"])
    by_seq = {b.seed.sequence: b for b in bundles}
    traces = {}
    for name in ("compact", PLATEAU, "D_combined"):
        ordered = [by_seq[i] for i in old["seed_orders"][name]]
        rank = {b.seed.message.id: i for i, b in enumerate(ordered, 1)}
        probes = {}
        selected = pack(wire, ordered, base, immediate=True, audit=probes)
        end = rank[LUNGO]
        traces[name] = {
            "rank": end,
            "target_actual_immediate_trace": probes.get(LUNGO),
            "earlier_immediate_units": [
                {
                    "rank": rank[i], "source": asdict(pool[i].message),
                    "before": data["before"], "after": data["unit"],
                }
                for i, data in probes.items()
                if rank[i] < end and data["fits"]
            ],
            "target_delivered": LUNGO in selected,
        }
    save(OUT / "lungo-diagnostic.json", {"case": cid, "traces": traces})

    details = []
    for row in rows.values():
        for pair in ("AB", "CD", "AD"):
            old, new = (row["arms"][i] for i in pair)
            fields = {}
            for field in ("groups", "direct", "support", "background", "broken", "reply_breaks"):
                past, current = (
                    {tuple(v) if isinstance(v, list) else v for v in arm[field]}
                    for arm in (old, new)
                )
                if past != current:
                    fields[field] = {
                        "gained": sorted(current - past), "lost": sorted(past - current),
                    }
            if fields:
                details.append({
                    "case": row["id"], "phase": row["phase"], "question": row["question"],
                    "pair": pair, "changes": fields,
                })
    save(OUT / "paired-evidence-changes.json", details)


if __name__ == "__main__":
    run()
