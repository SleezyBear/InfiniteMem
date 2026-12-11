"""Verify exclusions from distinct original histories in single-scope fitting tasks."""

from collections import Counter

from research.context_selection.data import digest, read

from .counterfactual_data import write_new
from .counterfactual_deep_training import roster
from .requirement_binding_training import OUTPUT
from .requirement_verified_slots import SOURCE, VERIFICATION


def certify_outside_scope():
    rows, _, _, _, inherited = roster()
    source = read(SOURCE)
    if source["fitting_case_ids_sha256"] != inherited["fit_case_ids_sha256"]:
        raise ValueError("The paired source certification belongs to another fitting roster")
    records, counts = {}, Counter()
    for row in rows:
        case = row["case_id"]
        if case not in source["bindings"]:
            continue
        primary, comparison = (f"sgd:{label}" for label in row["source_dialogues"])
        if primary == comparison or row["verification"] != VERIFICATION:
            raise ValueError("The archived original source is ambiguous")
        scopes = {m["id"]: m["conversation_id"] for m in row["history"]}
        if not set(scopes.values()) <= {primary, comparison}:
            raise ValueError("The original history contains an uncertified scope")
        if any(scopes[identity] != primary for option in row["accepted_selections"]
               for identity in option):
            raise ValueError("A certified selection crosses the single-conversation scope")
        excluded = sorted(mid for mid, scope in scopes.items() if scope == comparison)
        if excluded:
            records[case] = excluded
            counts[row["status"]] += len(excluded)
    write_new(OUTPUT / "verified-outside-scope-exclusions.json", {
        "typed_binding_sha256": digest(SOURCE),
        "fitting_case_ids_sha256": inherited["fit_case_ids_sha256"],
        "exclusions": records, "counts": dict(counts), "answering_calls": 0,
    })


if __name__ == "__main__":
    certify_outside_scope()
