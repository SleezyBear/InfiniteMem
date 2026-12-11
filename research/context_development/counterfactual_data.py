"""Verify source-grounded counterfactuals for the offline necessity experiment."""

import argparse
import json
from collections import Counter, defaultdict
from hashlib import sha256

from research.context_selection.data import digest, read
from research.context_selection_phase2 import data as taskmaster

from . import preference_reasons as ccpe
from . import state_supervision as sgd
from .data import OUT

DESTINATION = OUT / "counterfactual-necessity-v2"
SOURCE_PIN = OUT / "sgd-states-expanded-verified-pin.json"
EXPOSED = OUT / "fresh-necessity-token-study-development.json"
VERSION = "counterfactual-necessity-v2"


def key(*parts):
    return sha256("\x00".join((VERSION, *parts)).encode()).hexdigest()


def source_inputs(split):
    pins = read(SOURCE_PIN)
    raw = {}
    schema = {}
    source_shas = {}
    for name, sha in pins["release_sha256"].items():
        if not name.startswith(f"{split}-"):
            continue
        file = sgd.SOURCE / name
        if digest(file) != sha:
            raise ValueError(f"Source changed: {name}")
        source_shas[name] = sha
        if name.endswith("-schema.json"):
            schema = {item["service_name"]: item for item in read(file)}
        else:
            for item in read(file):
                identity = item["dialogue_id"]
                if identity in raw:
                    raise ValueError(f"Repeated source dialogue {identity}")
                raw[identity] = item
    return raw, schema, source_shas


def pairs(raw, exposed):
    """Keep every reused conversational original within one family."""
    services = defaultdict(list)
    for item in raw.values():
        identity = item["dialogue_id"]
        if identity in exposed or len(item["services"]) != 1:
            continue
        (service,) = item["services"]
        if service.split("_")[0] in sgd.DOMAIN:
            services[service].append(item)
    for service, items in sorted(services.items()):
        ordered = sorted(items, key=lambda item: sgd.key(item["dialogue_id"]))
        for a, b in zip(ordered[::2], ordered[1::2]):
            family = key(*sorted((a["dialogue_id"], b["dialogue_id"])))
            yield family, service, a, b


def requested_slots(row):
    name = row["case_id"].rsplit(":", 1)[-1]
    if "historical" in row["tags"] or "correction" in row["tags"]:
        return (name.rsplit("-", 1)[0],)
    return tuple(name.split("-"))


def literal(text, value):
    return f" {sgd.identity(value)} " in f" {sgd.identity(text)} "


def independent_witnesses(row, primary, service, audit):
    """Check source offsets, speaker, state membership and unambiguous occurrences."""
    turns = primary["turns"]
    slots = requested_slots(row)
    quotes = row["witness_quotes"]
    if len(slots) != len(quotes):
        raise ValueError(f"Published slot alignment changed for {row['case_id']}")
    anchor = row["source_anchor"]
    anchor_index = int(anchor["id"].rsplit(":", 1)[1])
    timeline = sgd.published(primary, service)
    used = set()
    dependencies = {}
    for slot, quote in zip(slots, quotes, strict=True):
        matches = [
            i for i, turn in enumerate(turns)
            if turn["speaker"] == "USER" and literal(turn["utterance"], quote)
        ]
        source = [i for i in matches if [f"sgd:{primary['dialogue_id']}:{i}"] in row["groups"]]
        if len(matches) != 1 or source != matches:
            audit["ambiguous_user_witness"] += 1
            return None
        (index,) = source
        token = sgd.identity(quote)
        first = "historical" in row["tags"]
        if not timeline[slot] or token not in timeline[slot][0 if first else -1][1]:
            audit["state_does_not_verify_value"] += 1
            return None
        valid_span = any(
            span["slot"] == slot
            and 0 <= span["start"] < span["exclusive_end"] <= len(turns[index]["utterance"])
            and sgd.identity(turns[index]["utterance"][span["start"]:span["exclusive_end"]])
            == token
            for frame in turns[index]["frames"] if frame["service"] == service
            for span in frame["slots"]
        )
        if not valid_span:
            audit["checked_source_span_missing"] += 1
            return None
        # A bare slot value receives no semantic role from its own text.
        # The source service's typed REQUEST must corroborate the adjacent prompt.
        if sgd.identity(turns[index]["utterance"]) == token:
            supported = index and turns[index - 1]["speaker"] == "SYSTEM" and any(
                action["slot"] == slot and action["act"] == "REQUEST"
                for frame in turns[index - 1]["frames"] if frame["service"] == service
                for action in frame["actions"]
            )
            if not supported:
                audit["bare_reply_without_verified_support"] += 1
                return None
            dependencies[index] = index - 1
        used.add(index)
    if not all(
        len(group) == 1 and int(group[0].rsplit(":", 1)[1]) in used | {anchor_index}
        for group in row["groups"]
    ):
        raise ValueError("Unverified requirement in source row")
    anchor_matches = [i for i, turn in enumerate(turns)
                      if turn["speaker"] == "USER" and literal(turn["utterance"], anchor["text"])]
    if anchor_matches != [anchor_index] or any(
        literal(turn["text"], anchor["text"]) for turn in row["history"]
        if turn["conversation_id"] != f"sgd:{primary['dialogue_id']}"
    ):
        audit["ambiguous_event_anchor"] += 1
        return None
    return tuple(sorted(used)), anchor_index, dependencies


def item(row, family, service, task, prompt, history, required, anchor, supports, *, synthetic):
    canonical = sorted(set(required) | set(supports) | ({anchor} if anchor else set()))
    present = {message["id"] for message in history}
    if not set(canonical) <= present or len(present) != len(history):
        raise ValueError("Unavailable or repeated evidence")
    if not synthetic and len({m["conversation_id"] for m in history}) != 1:
        raise ValueError("Natural-history development must contain one unmodified source dialogue")
    identity = key(prompt, *[message["id"] for message in history])
    return {
        "case_id": identity,
        "question": row["question"] | {"id": identity + "-q", "text": prompt},
        "history": history,
        "accepted_selections": [canonical],
        "required_facts": sorted(required),
        "supporting_originals": sorted(set(supports) | ({anchor} if anchor else set())),
        "verified_distractors": sorted((present & set(row["distractors"])) - set(canonical)),
        "status": task,
        "family": family,
        "source_service": service,
        "source_dialogues": row["source_dialogues"] if synthetic else row["source_dialogues"][:1],
        "source_row": row["case_id"],
        "synthetic": synthetic,
        "verification": "quoted user span; published slot state; unique source scope",
    }


def add_pair(links, before, after, change, aligned=()):
    if before["case_id"] == after["case_id"]:
        return
    left, right = ([set(option) for option in row["accepted_selections"]]
                   for row in (before, after))
    lset, rset = set.intersection(*left), set.intersection(*right)
    removed = lset - set.union(*right)
    added = rset - set.union(*left)
    if not removed and not added:
        return
    shared = {m["id"] for m in before["history"]} & {m["id"] for m in after["history"]}
    pair = {
        "left": before["case_id"],
        "right": after["case_id"],
        "type": change,
        "became_necessary": sorted(added),
        "became_unnecessary": sorted(removed),
        "stable_necessary": sorted(lset & rset),
        "present_in_both": sorted((removed | added | (lset & rset)) & shared),
        "aligned": list(aligned),
    }
    if len(left) > 1 or len(right) > 1:
        sizes = [{len(choice) for choice in alternatives} for alternatives in (left, right)]
        pair["mass_delta"] = (
            next(iter(sizes[1])) - next(iter(sizes[0])) if all(len(s) == 1 for s in sizes)
            else None
        )
    links.append(pair)


def source_variants(row, primary, family, service, fit, audit, *, preserve_question=False):
    checked = independent_witnesses(row, primary, service, audit)
    if checked is None:
        return [], []
    indices, anchor, dependencies = checked
    stem = f"sgd:{primary['dialogue_id']}:"

    def message(index):
        return f"{stem}{index}"

    anchor_id = message(anchor)
    native = [m for m in row["history"] if m["id"].startswith(stem)]
    # Keep one fixed order per pair regardless of which event the question
    # targets. Always appending the positive event is a training shortcut.
    history = sorted(row["history"], key=lambda m: m["conversation_id"]) if fit else native
    require = [message(i) for i in indices]
    support = [message(i) for i in dependencies.values()]
    prompt = row["question"]["text"]
    if not preserve_question:
        prompt = "Use what I said in that conversation. " + prompt
    base = item(row, family, service, "sufficient", prompt, history, require, anchor_id, support,
                synthetic=fit)
    rows, linked = [base], []
    if not fit:
        return rows, linked

    # The collector uses different intentions on the same messages. Empty is
    # grounded in the prompt itself; a pending fact is verified against state.
    tail = (row["source_anchor"]["text"], *row["witness_quotes"])
    details = ", ".join(tail)
    choices = (
        f"Put these details in a checklist: {details}.",
        f"My details are {details}. Can you write a short note with those values?",
        f"Here are the details for the note I need, {details}. Keep them in the order I gave.",
        f"Use {details} as the entries in a concise list.",
    )
    empty_prompt = choices[int(key(primary["dialogue_id"], row["case_id"])[0], 16) % len(choices)]
    empty = item(row, family, service, "no_history_needed", empty_prompt, history, [], None, [],
                 synthetic=True)
    add_pair(linked, base, empty, "same_history_new_intent")
    rows.append(empty)
    slots = requested_slots(row)
    if len(slots) > 1:
        # Divide a two-field question into distinct one-field information needs.
        name = sgd.DOMAIN[service.split("_")[0]]
        source_label = row["question"]["text"].split(" request with ", 1)[-1].split(", what", 1)[0]
        for slot, quote in zip(slots, row["witness_quotes"], strict=True):
            index = next(i for i in indices if literal(primary["turns"][i]["utterance"], quote))
            slot_label = slot.replace("_", " ")
            one_prompt = (
                f"For the {name} request with {source_label}, which {slot_label} did I finally "
                "give? Use my own words."
            )
            parents = [message(dependencies[index])] if index in dependencies else []
            single = item(row, family, service, "sufficient", one_prompt, history,
                          [message(index)], anchor_id, parents, synthetic=True)
            rows.append(single)
            add_pair(linked, base, single, "same_history_changed_requirement")

        early, late = indices
        late_quote = next(quote for quote in row["witness_quotes"]
                          if literal(primary["turns"][late]["utterance"], quote))
        late_slot = slots[row["witness_quotes"].index(late_quote)]
        # A prefix is insufficient only if the source has not assigned even
        # an alternative value to that slot before the chosen boundary.
        prior = sgd.published(primary, service)[late_slot]
        if anchor < late and prior and prior[0][0] == late:
            early_quote = next(quote for quote in row["witness_quotes"]
                               if literal(primary["turns"][early]["utterance"], quote))
            early_slot = slots[row["witness_quotes"].index(early_quote)]
            active = [values for i, values in sgd.published(primary, service)[early_slot]
                      if i < late]
            if not active or sgd.identity(early_quote) not in active[-1]:
                audit["prefix_active_value_unverified"] += 1
                return rows, linked
            same_prompt = (
                f"In the {name} request with {source_label}, what had I stated by the end about "
                f"{slots[0].replace('_', ' ')} and {slots[1].replace('_', ' ')}? "
                "Identify any detail I had not stated yet."
            )
            prefix = [m for m in history if not m["id"].startswith(stem)
                      or int(m["id"].rsplit(":", 1)[1]) < late]
            full = item(row, family, service, "sufficient", same_prompt, history,
                        require, anchor_id, support, synthetic=True)
            partial = item(row, family, service, "insufficient", same_prompt, prefix,
                           [message(early)], anchor_id,
                           [message(dependencies[early])] if early in dependencies else [],
                           synthetic=True)
            rows.extend([full, partial])
            add_pair(linked, partial, full, "same_question_changed_history")
            if late in dependencies:
                # The exact bare reply is the first evidence of the late value.
                # End the excerpt at the reply to rule out later confirmation.
                # An otherwise unchanged assistant echo cannot be the user's statement.
                original = next(m for m in history if m["id"] == message(late))
                echo_id = "counterfactual-speaker:" + original["id"]
                echo = original | {"id": echo_id, "role": "assistant",
                                   "model": "synthetic-speaker-contrast"}
                available = {m["id"] for m in prefix} | {original["id"]}
                excerpt = [m for m in history if m["id"] in available]
                changed = [echo if m["id"] == original["id"] else m for m in excerpt]
                authored = item(row, family, service, "sufficient", same_prompt,
                                excerpt, require, anchor_id, support, synthetic=True)
                reassigned = item(row, family, service, "insufficient", same_prompt,
                                  changed, [message(early)], anchor_id,
                                  [message(dependencies[early])] if early in dependencies else [],
                                  synthetic=True)
                rows.extend([authored, reassigned])
                add_pair(linked, authored, reassigned, "same_question_changed_speaker",
                         [(original["id"], echo_id)])
    return rows, linked


def compile_split(split, *, excluded=()):
    raw, schema, shas = source_inputs(split)
    audit = Counter()
    cases = {}
    links = []
    for family, service, left, right in pairs(raw, set(excluded)):
        contrasts = defaultdict(dict)
        for primary, other in ((left, right), (right, left)):
            for row in sgd.new_rows(primary, other, schema, "fit", audit, verified=True):
                expansions, paired = source_variants(row, primary, family, service,
                                                     split == "train", audit)
                for example in expansions:
                    identity = example["case_id"]
                    old = cases.get(identity)
                    if old and old["accepted_selections"] != example["accepted_selections"]:
                        # A conflicting target may be a real ambiguity. Remove
                        # it and every associated comparison before training.
                        cases[identity] = example | {"quarantine": "conflicting_duplicate_labels"}
                        audit["conflicting_duplicate_labels"] += 1
                    else:
                        cases.setdefault(identity, example)
                if expansions and len(requested_slots(row)) == 1:
                    tag = "historical" if "historical" in row["tags"] else "correction"
                    contrasts[primary["dialogue_id"], requested_slots(row)][tag] = expansions[0]
                links.extend(paired)
        for sides in contrasts.values():
            if sides.keys() == {"historical", "correction"}:
                add_pair(links, sides["historical"], sides["correction"],
                         "same_history_changed_time")
    clean = {case_id: row for case_id, row in cases.items() if "quarantine" not in row}
    unique_links = {
        (edge["left"], edge["right"], edge["type"]): edge
        for edge in links if edge["left"] in clean and edge["right"] in clean
    }
    return list(clean.values()), list(unique_links.values()), dict(audit), shas


def report(rows, links):
    return {
        "requests": len(rows),
        "distinct_prompt_texts": len({row["question"]["text"] for row in rows}),
        "independent_families": len({row["family"] for row in rows}),
        "source_dialogues": len({d for row in rows for d in row["source_dialogues"]}),
        "services": dict(Counter(row["source_service"] for row in rows)),
        "statuses": dict(Counter(row["status"] for row in rows)),
        "counterfactual_pairs": dict(Counter(edge["type"] for edge in links)),
        "supporting_original_count": sum(len(row["supporting_originals"]) for row in rows),
    }


def source_history_hashes(rows, source):
    ids = {identity for row in rows for identity in row["source_dialogues"]}
    return {
        key(*(sgd.identity(turn["utterance"]) for turn in source[identity]["turns"]))
        for identity in ids
    }


def reused_verified_examples():
    spoken_file = OUT / "fresh-necessity-verified-spoken-fit.json"
    ccpe_file = OUT / "takeover-source-packet-supervision-paired.json"
    spoken = read(spoken_file)
    if digest(OUT / "fit.json") != spoken["fit_source_sha256"]:
        raise ValueError("The registered spoken fitting source changed")
    registered_spoken = [row for row in read(OUT / "fit.json") if row["cohort"] == "tm1-spoken"]
    if spoken["raw_source_sha256"] != taskmaster.PINS["tm1-woz.json"]:
        raise ValueError("The spoken source differs from its frozen release")
    ccpe_pin = read(OUT / "ccpe-reasons-pin.json")
    pin = ccpe_pin["splits"]["fit"]["sha256"]
    if digest(OUT / "ccpe-reasons-fit.json") != pin:
        raise ValueError("The CCPE fitting source changed")
    previously_verified = read(ccpe_file)
    if previously_verified["source_pins"]["CCPE-M"] != pin:
        raise ValueError("The CCPE target proof is not from the fitting split")
    if digest(ccpe.ARCHIVE) != ccpe_pin["source_hash"]:
        raise ValueError("The CCPE raw archive changed")
    sources = {
        message["id"]: message
        for materials in (registered_spoken, read(OUT / "ccpe-reasons-fit.json"))
        for row in materials
        for message in row["history"]
    }
    examples = []
    reason_rows = [
        row for row in previously_verified["cases"] if row["provenance"]["dataset"] == "CCPE-M"
    ]
    for dataset, rows in (
        ("Taskmaster-1 spoken", spoken["cases"]),
        ("CCPE-M", reason_rows),
    ):
        checked = []
        family_links = defaultdict(set)
        for row in rows:
            keys = {message["id"] for message in row["history"]}
            for message in row["history"]:
                actual = sources[message["id"]]
                if (message["text"], message["role"]) != (actual["text"], actual["role"]):
                    raise ValueError(f"Archived original changed: {actual['id']}")
            if not row["accepted_selections"] or any(
                not set(ids) <= keys for ids in row["accepted_selections"]
            ):
                raise ValueError("Missing archived necessary original")
            sessions = {m["conversation_id"] for m in row["history"]}
            for session in sessions:
                family_links[session].update(sessions)
            checked.append((row, sessions))
        for row, sessions in checked:
            merged = set(sessions)
            pending = list(sessions)
            while pending:
                new = family_links[pending.pop()] - merged
                merged.update(new)
                pending.extend(new)
            examples.append(row | {
                "family": key(dataset, *sorted(merged)),
                "source_dialogues": sorted(sessions),
                "source_service": dataset,
                "supporting_originals": [],
                "synthetic": True,
                "verification": "archived exact alternatives, with source text and roles rechecked",
            })
    return examples, {str(p): digest(p) for p in (spoken_file, ccpe_file)}


def write_new(path, payload):
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", action="store_true", help="Write the verified source cohort")
    args = parser.parse_args()
    old_development = read(EXPOSED)["cases"]
    exposed = {
        identity
        for row in old_development
        if row["provenance"]["dataset"] == "SGD"
        for identity in row["provenance"]["dialogues"]
    }
    training, contrasts, quarantined, pins = compile_split("train")
    development, _, review, dev_pins = compile_split("dev", excluded=exposed)
    dev_ids = {d for row in development for d in row["source_dialogues"]}
    # The source publisher restarts its conversation IDs in dev. The
    # underlying source strings, rather than bare numeric IDs, must separate.
    fit_sources = source_inputs("train")[0]
    dev_sources = source_inputs("dev")[0]
    original_fit = source_history_hashes(training, fit_sources)
    original_dev = source_history_hashes(development, dev_sources)
    if original_fit & original_dev or dev_ids & exposed:
        raise ValueError("Conversation separation failed")
    if {row["case_id"] for row in training} & {row["case_id"] for row in development}:
        raise ValueError("Request IDs crossed partitions")
    reused, verified_reuse = reused_verified_examples()
    training.extend(reused)
    if len({row["case_id"] for row in training}) != len(training):
        raise ValueError("A reused case duplicated a training request")
    confirm_families = {
        row["family"] for row in development if int(row["family"][:8], 16) % 5 == 0
    }
    confirm = [row for row in development if row["family"] in confirm_families]
    discovery = [row for row in development if row["family"] not in confirm_families]
    manifest = {
        "version": VERSION,
        "training": report(training, contrasts),
        "source_dialogue_development": report(discovery, []),
        "source_dialogue_confirmation": report(confirm, []),
        "training_rejections": quarantined,
        "development_rejections": review,
        "train_sources": pins,
        "reused_exact_inputs": verified_reuse,
        "development_sources": dev_pins,
        "exclusion_source_sha256": digest(EXPOSED),
        "answering_calls": 0,
    }
    if args.commit:
        DESTINATION.mkdir(exist_ok=True)
        write_new(DESTINATION / "fit.json", {"cases": training, "pairs": contrasts})
        discovery_file = DESTINATION / "sgd-natural-history-development.json"
        confirm_file = DESTINATION / "sgd-natural-history-confirmation.json"
        write_new(discovery_file, {"cases": discovery})
        write_new(confirm_file, {"cases": confirm})
        manifest["fit_sha256"] = digest(DESTINATION / "fit.json")
        manifest["development_sha256"] = digest(discovery_file)
        manifest["confirmation_sha256"] = digest(confirm_file)
        write_new(DESTINATION / "sgd-receipt.json", manifest)
    print(json.dumps(manifest, indent=2), flush=True)


if __name__ == "__main__":
    main()
