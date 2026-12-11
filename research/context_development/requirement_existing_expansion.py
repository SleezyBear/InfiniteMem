"""Audit unused distinct requests in the previously verified fitting pool."""

import argparse
from collections import Counter
from pathlib import Path

from research.context_selection.data import digest, read

from .counterfactual_data import key, write_new
from .counterfactual_deep_training import roster
from .counterfactual_training import material_signature
from .counterfactual_verified_scale import audited_pairs, load_roster

OUTPUT = Path("outputs/requirement-binding")
PRIORITY = {
    "reply_dependency": 0, "direct_reason": 1, "chronology": 2, "joint_facts": 3,
}


def need_identity(row):
    proofs = row.get("source_proof") or ()
    if not proofs or row["status"] != "sufficient":
        return None
    distinctions = sorted({(r["mode"], r["speaker"], r["opening"]) for r in proofs})
    originals = sorted({tuple(sorted(ids)) for ids in row["accepted_selections"]})
    return tuple(sorted(row["source_dialogues"])), tuple(distinctions), tuple(originals)


def run(*, additional_needs=False):
    inherited, _, _, _, original = roster()
    *_, pool_summary = load_roster(8200)
    pool, pairs, _, _, manifest = load_roster(pool_summary["available_distinct_tasks"])
    seed_path = OUTPUT / "earlier-verified-diverse-fit.json"
    seed_pin = None
    if additional_needs:
        seed_pin = digest(seed_path)
        if seed_pin != read(seed_path.with_name(seed_path.stem + "-receipt.json"))["sha256"]:
            raise ValueError("The already reviewed diverse supplement changed")
        inherited.extend(read(seed_path)["cases"])
    previously = {material_signature(r) for r in inherited}
    known_needs = {need_identity(r) for r in inherited}
    counts = Counter()
    new, families = [], set()
    for row in sorted(pool, key=lambda r: (PRIORITY.get(r.get("distinction"), 4),
                                           key(r["case_id"]))):
        if material_signature(row) in previously:
            continue
        identity = need_identity(row)
        if not identity or row["synthetic"]:
            counts["no_independently_verified_new_requirement"] += 1
            continue
        if identity in known_needs:
            counts["same_sources_and_requirement"] += 1
            continue
        if not additional_needs and row["family"] in families:
            counts["additional_views_from_selected_family"] += 1
            continue
        # The source compiler already rechecked the exact text, participant and
        # source scope. Rephrased requests on unchanged evidence stay excluded.
        known_needs.add(identity)
        families.add(row["family"])
        new.append(row)
    if not new:
        raise ValueError("The earlier pool contains no eligible diverse fitting expansion")
    links, _ = audited_pairs([*inherited, *new], pairs)
    new_ids = {r["case_id"] for r in new}
    links = [edge for edge in links if edge["left"] in new_ids or edge["right"] in new_ids]
    path = OUTPUT / ("earlier-verified-distinct-fit.json" if additional_needs else seed_path.name)
    write_new(path, {"cases": new, "pairs": links, "answering_calls": 0})
    write_new(path.with_name(path.stem + "-receipt.json"), {
        "sha256": digest(path), "earlier_roster_sha256": original["fit_case_ids_sha256"],
        "pool_source_pin": manifest["source_verification_pin"],
        "pool_reported_available_tasks": pool_summary["available_distinct_tasks"],
        "added_verified_requirements": len(new), "selected_families": len(families),
        "distinctions": Counter(r["distinction"] for r in new),
        "additional_pairs": len(links), "not_counted": counts,
        "verbatim_requests": 0, "answering_calls": 0,
    } | ({"earlier_diverse_supplement_sha256": seed_pin} if additional_needs else {}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--additional-needs", action="store_true")
    run(additional_needs=parser.parse_args().additional_needs)
