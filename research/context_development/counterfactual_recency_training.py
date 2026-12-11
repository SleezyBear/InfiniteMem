"""Train on verified earlier evidence and paired positions of unrelated originals."""

from time import perf_counter, process_time

import psutil

from research.context_selection.data import digest, read

from .counterfactual_data import key, literal, write_new
from .counterfactual_live import replay_saved_route
from .counterfactual_request_first import FIT
from .counterfactual_student import DirectNecessity, LinguisticBackbone
from .counterfactual_training import (
    Adam,
    FeatureCache,
    load_training_weights,
    material_signature,
    save_weights,
    train_epoch,
)
from .counterfactual_verified_scale import OUTPUT, audited_pairs, load_roster, reason_to_exclude

PARENT_ARM = "published_requests"
ARM = "nonadjacent_evidence"


def fitting_source(path, receipt):
    if read(receipt)["sha256"] != digest(path):
        raise ValueError(f"Verified supervision changed: {path.name}")
    return read(path)


def position_pairs(cases, open_conversations):
    # The originals come from the reviewed fitting-only social conversations.
    # These clips discuss speakers' own experiences and unrelated factual topics.
    reviewed_topics = {"nonadjacent_referent", "species_identity", "nonadjacent_original_fact",
                       "nonadjacent_optional_anchor", "implicit_person"}
    sources = [r for r in open_conversations if r["distinction"] in reviewed_topics]
    clips = []
    for source in sources:
        turns = [m for m in source["history"] if 5 <= len(m["text"].split()) <= 55
                 and "?" not in m["text"] and not any(literal(m["text"], word) for word in (
                     "reservation", "booking", "appointment", "restaurant", "venue", "phone",
                     "address", "hotel", "located", "confirm", "suggest", "dentist",
                 ))]
        clips.extend([a, b] for a, b in zip(turns, turns[1:]))
    if len(clips) < 12:
        raise ValueError("The reviewed training pool has too few unambiguous distractors")
    variants, pairs = [], []
    for row in cases:
        if row["distinction"] != "followup_to_named_offer":
            continue
        subject = row["source_check"]["subject"]
        ranked = sorted(clips, key=lambda seq: key("position-pair", row["case_id"], seq[0]["id"]))
        extra = next(clip for clip in ranked if all(not literal(m["text"], subject) for m in clip))
        before, after = (
            row | {
                "case_id": cid, "question": row["question"] | {"id": cid + "-q"},
                "history": history, "synthetic": True,
                "counterfactual_position": position,
                "counterfactual_distractors": [m["id"] for m in extra],
            }
            for position, history in (("before", extra + row["history"]),
                                      ("after", row["history"] + extra))
            for cid in (key("position-pair", row["case_id"], position),)
        )
        variants.extend((before, after))
        stable = sorted(set.intersection(*(set(ids) for ids in row["accepted_selections"])))
        pairs.append({
            "left": before["case_id"], "right": after["case_id"],
            "type": "same_question_same_evidence_with_distractor_position_change",
            "became_necessary": [], "became_unnecessary": [], "stable_necessary": stable,
            "present_in_both": stable, "aligned": [], "mass_delta": 0,
        })
    return variants, pairs, clips


def run():
    base, links, _, _, plan = load_roster(8000)
    prior = OUTPUT / "curve-8000" / "run-plan.json"
    if read(prior)["case_ids"] != plan["case_ids"]:
        raise ValueError("The repaired 8,000-task roster changed")
    paths = [FIT / f"{stem}-fit.json" for stem in (
        "published-request", "published-alternative", "reviewed-open-conversation",
    )]
    sources = [fitting_source(p, p.with_name(p.stem + "-receipt.json")) for p in paths]
    original_rows = [row for source in sources for row in source["cases"]]
    variants, edges, clips = position_pairs(sources[0]["cases"], sources[2]["cases"])
    distinct_originals = {}
    for row in base + original_rows:
        distinct_originals.setdefault(material_signature(row), row)
    original_rows = [row for row in distinct_originals.values()
                     if row.get("request_origin") == "verbatim_published_user_turn"]
    roster = [*distinct_originals.values(), *variants]
    holdout = FIT / "published-request-development.json"
    sessions = {sid for row in read(holdout)["cases"] for sid in row["source_dialogues"]}
    if any(sessions.intersection(r["source_dialogues"]) for r in roster):
        raise ValueError("A held-out conversation crossed into fitting")
    for row in roster:
        if why := reason_to_exclude(row):
            raise ValueError(f"Invalid fitting example {row['case_id']}: {why}")
    accepted, _ = audited_pairs(roster, [*links, *sources[0]["pairs"], *edges])
    if not {p["left"] for p in edges} <= {p["left"] for p in accepted}:
        raise ValueError("An unchanged-evidence comparison failed the alignment audit")
    parent = FIT / "matched-curve" / "epoch-01.json"
    output = FIT / "recency-expanded"
    output.mkdir()
    write_new(output / "run-plan.json", {
        "rehearsed_requests": len(base), "additional_verbatim_requests": len(original_rows),
        "paired_input_variants_counted_separately": len(variants),
        "fit_conversation_families": len({r["family"] for r in base + original_rows}),
        "pairs": len(accepted), "source_pins": {p.name: digest(p) for p in paths},
        "rehearsal_plan_sha256": digest(prior), "parent_checkpoint_receipt_sha256": digest(parent),
        "distractor_originals": sorted({m["id"] for clip in clips for m in clip}),
        "answering_calls": 0,
    })
    write_new(output / "position-supervision.json", {"cases": variants, "pairs": edges})
    encoder = LinguisticBackbone(threads=4)
    cache = FeatureCache(encoder, output, min(384 * 2**20, psutil.virtual_memory().available // 4),
                         use_disk=False)
    model = DirectNecessity(encoder.gain)
    load_training_weights(parent, PARENT_ARM, model)
    optimizer = Adam(model.weights)
    start, cpu = perf_counter(), process_time()
    print(f"Continuing the verbatim-request model on {len(roster)} verified inputs", flush=True)
    loss = train_epoch(cache, {ARM: model}, {ARM: optimizer}, roster, accepted, 51,
                       paired_arms=(ARM,), focus_by_arm={ARM: ("required", "optional")})
    previous = read(parent)["cumulative_updates"][PARENT_ARM]
    receipt = {
        "epoch": 1, "training_inputs": len(roster), "optimization_updates": optimizer.steps,
        "cumulative_updates": {ARM: previous + optimizer.steps}, "training_losses": loss,
        "wall_seconds": perf_counter() - start, "cpu_seconds": process_time() - cpu,
        "weights_sha256": {ARM: save_weights(output / f"{ARM}-epoch-01.npz", model)},
        "optimizer_sha256": optimizer.save(output / f"{ARM}-optimizer-01.npz"),
        "backbone_sha256": encoder.source_sha256, "answering_calls": 0,
    }
    write_new(output / "epoch-01.json", receipt)
    print(receipt, flush=True)
    boards = ("authored-development", "exposed", "development", "published-request-development")
    for board in boards:
        replay_saved_route(output / f"{board}-epoch-01.json", output, 1, 1,
                           population=board, arms=(ARM,))
    write_new(output / "completion.json", {"completed_passes": 1, "answering_calls": 0})


if __name__ == "__main__":
    run()
