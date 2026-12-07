"""Mine new source-verified paired experiences from licensed spoken dialogue."""

from collections import Counter, defaultdict

from research.context_selection.data import digest, read, write
from research.context_selection_phase2.data import FIELDS, extract, load, source_messages
from research.context_selector.data import row, witnesses

from .data import OUT, key


def prepared():
    previous = read(OUT / "fit.json")
    held = read(OUT / "development.json") + read(OUT / "held-out.json")
    used = {m["conversation_id"] for r in [*previous, *held] for m in r["history"]}
    locked_families = {c["family"] for c in held}
    natural_fit = {c["family"] for c in previous if c["cohort"] == "tm1-spoken"}
    candidates = {
        t["conversation_id"]: t
        for t in load("tm1-woz.json")
        if t["conversation_id"] not in used
        and t["instruction_id"] in natural_fit
        and t["instruction_id"] not in locked_families
    }
    scope = defaultdict(list)
    for cid, c in candidates.items():
        checked = extract(c, Counter())
        grouped = defaultdict(dict)
        for (domain, field), value in checked.items():
            grouped[domain][field] = value
        for domain, fields in grouped.items():
            if len(fields) >= 3:
                scope[domain].append((cid, fields))
    return candidates, scope


def convert():
    candidates, scope = prepared()
    output = []
    used = set()
    for domain, pool in scope.items():
        category, names = FIELDS[domain]
        cases = sorted(pool, key=lambda x: key(x[0]))
        for identity, requested in cases:
            if identity in used:
                continue
            for rival, rival_values in cases:
                if rival == identity or rival in used:
                    continue
                d = sorted(
                    k
                    for k in requested.keys() & rival_values.keys()
                    if requested[k][2].casefold() != rival_values[k][2].casefold()
                )
                if len(d) < 3:
                    continue
                anchor, *options = d
                first = options[0]
                second = next(
                    (k for k in options[1:] if requested[first][0] != requested[k][0]), None
                )
                if second is None:
                    continue
                strong = source_messages(candidates[identity])
                misleading = source_messages(candidates[rival])
                ordered = sorted((first, second), key=lambda k: key(identity + k))
                required = [[strong[j].id for j in requested[k][0]] for k in ordered]
                bad = [misleading[j].id for k in ordered for j in rival_values[k][0]]
                before = [strong[j].id for k in ordered for j in requested[k][1]]
                dependencies = {}
                for k in ordered:
                    for j in requested[k][0]:
                        if j and len(strong[j].text.split()) <= 3 and "?" in strong[j - 1].text:
                            dependencies[strong[j].id] = [strong[j - 1].id]
                anchor_text = requested[anchor][2]
                q = (
                    f"For the {category} where the {names[anchor]} was {anchor_text}, "
                    f"what were the {names[ordered[0]]} and {names[ordered[1]]}?"
                )
                history = [vars(m) for m in [*misleading, *strong]]
                output.append(
                    row(
                        f"spoken-contrast:{identity}",
                        "fit",
                        candidates[identity]["instruction_id"],
                        "novel-spoken-counterpart",
                        q,
                        history,
                        required,
                        distractors=sorted(
                            (set(bad) | set(before)) - set().union(*map(set, required))
                        ),
                        dependencies=dependencies,
                        scope_ids=[identity, rival],
                        tags=["attribution", "complementary", "separate_experience"]
                        + (["rejected_alternative"] if before else []),
                        witness_quotes=[requested[k][2] for k in ordered],
                    )
                )
                used.update((identity, rival))
                break
    for c in output:
        ids = {m["id"] for m in c["history"]}
        if not all(w <= ids for w in witnesses(c)):
            raise ValueError("Source-checked spoken case lost its originals")
    return output


def main():
    output = convert()
    path = OUT / "spoken-fit-supplement.json"
    if path.exists() and read(path) != output:
        raise ValueError("Spoken supervision already registered with different records")
    if not output:
        raise ValueError("No new authorized spoken transcripts matched the source criteria")
    write(path, output)
    write(
        OUT / "spoken-fit-supplement-pin.json",
        {
            "weights_inputs": digest(path),
            "cases": len(output),
            "source_sessions": len({m["conversation_id"] for c in output for m in c["history"]}),
            "categories": dict(Counter(t for r in output for t in r["tags"])),
        },
    )
    print("Source-verified spoken training counterfactuals", len(output), flush=True)


if __name__ == "__main__":
    main()
