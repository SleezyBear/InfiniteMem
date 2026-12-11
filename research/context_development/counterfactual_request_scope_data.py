"""Register source-grounded request metadata interventions and ordinary rehearsal."""

from collections import defaultdict
from itertools import combinations

from research.context_selection.data import digest, read

from .counterfactual_data import add_pair, key, literal, write_new
from .counterfactual_request_first import FIT
from .counterfactual_verified_scale import audited_pairs, reason_to_exclude

OUT = FIT / "request-scope"


def intent(row):
    kind = row.get("distinction")
    if kind == "followup_to_named_offer":
        return kind, tuple(row["source_check"]["unanswered_slots"])
    if kind in {"confirmation", "accept_offer", "confirmation_with_prior_fields"}:
        return kind, row["status"]
    return None


def usable(row):
    refs = row["accepted_selections"]
    if len(refs) != 1 or not refs[0] or intent(row) is None:
        return False
    anchor = row["history"][-1]["id"]
    # A coupled reply needs an actual relevant target, even if the original
    # source request was an ordinary next turn without a reply link.
    return anchor in refs[0]


def compatible(left, right):
    if set(left["source_dialogues"]) & set(right["source_dialogues"]):
        return False
    if left["source_check"] == right["source_check"]:
        return False
    a = left["source_check"].get("subject")
    b = right["source_check"].get("subject")
    return not a or not b or not (literal(a, b) or literal(b, a))


def joined(left, right, *, same_chat):
    sources = sorted((left, right), key=lambda row: key("request-order", row["case_id"]))
    history = [m for row in sources for m in row["history"]]
    if not same_chat:
        return sorted(history, key=lambda message: message["timestamp"])
    identity = key("shared-reply-conversation", left["case_id"], right["case_id"])
    return [m | {"conversation_id": identity, "timestamp": f"2025-01-01T00:00:{i:02d}Z"}
            for i, m in enumerate(history)]


def native_pair(left, right, field):
    same_chat = field == "reply"
    history = joined(left, right, same_chat=same_chat)
    text_source = min((left, right), key=lambda row: key("wording", row["case_id"]))
    pair_id = key("scope-pair", field, left["case_id"], right["case_id"])
    merged_sources = sorted(set(left["source_dialogues"]) | set(right["source_dialogues"]))
    endpoints = []
    for row, competing in ((left, right), (right, left)):
        cid = key(pair_id, row["case_id"])
        question = text_source["question"] | {
            "id": cid + "-q", "timestamp": "2025-01-01T00:01:00Z",
            "conversation_id": (history[0]["conversation_id"] if same_chat
                                else row["question"]["conversation_id"]),
            "reply_to": row["history"][-1]["id"] if same_chat else None,
        }
        endpoints.append(row | {
            "case_id": cid, "family": pair_id, "history": history, "question": question,
            "source_dialogues": merged_sources, "synthetic": True,
            "verified_distractors": competing["accepted_selections"][0],
            "distinction": f"request_{field}", "native_prompt_source": text_source["source_row"],
        })
    return endpoints


def pairs_from_native(rows):
    groups = defaultdict(list)
    for row in rows:
        if usable(row):
            group = intent(row), row["source_service"]
            groups[group].append(row)
    cases, links = [], []
    for group in groups.values():
        candidates = sorted(group, key=lambda r: key("native-scope-roster", r["case_id"]))
        used = set()
        for left, right in combinations(candidates, 2):
            endpoint_ids = left["case_id"], right["case_id"]
            if used.intersection(endpoint_ids) or not compatible(left, right):
                continue
            for field in ("conversation", "reply"):
                a, b = native_pair(left, right, field)
                cases.extend((a, b))
                add_pair(links, a, b, f"same_question_changed_{field}")
            used.update(endpoint_ids)
    return cases, links


def write_roster(name, rows, edges):
    approved, rejected = audited_pairs(rows, edges)
    if rejected or any(reason_to_exclude(r) for r in rows):
        raise ValueError(f"Unverified request metadata labels: {rejected}")
    file = OUT / f"{name}.json"
    write_new(file, {"cases": rows, "pairs": approved, "answering_calls": 0})
    return digest(file)


def prepare():
    fit_file = FIT / "published-request-fit.json"
    dev_file = FIT / "published-request-development.json"
    receipt = read(FIT / "published-request-fit-receipt.json")
    if (digest(fit_file), digest(dev_file)) != (receipt["sha256"], receipt["development_sha256"]):
        raise ValueError("The frozen native training and development sources changed")
    fit, dev = [read(file)["cases"] for file in (fit_file, dev_file)]
    ids = [{s for row in cases for s in row["source_dialogues"]} for cases in (fit, dev)]
    if ids[0] & ids[1]:
        raise ValueError("A source conversation crossed the fitting boundary")
    fitting, edges = pairs_from_native(fit)
    development, comparisons = pairs_from_native(dev)
    if min(len(edges), len(comparisons)) == 0:
        raise ValueError("There are no real-dialogue pairs on one side of the split")
    OUT.mkdir(exist_ok=True)
    pins = {
        "fit_sha256": write_roster("native-scope-fit", fitting, edges),
        "development_sha256": write_roster("native-scope-development", development, comparisons),
    }
    write_new(OUT / "native-scope-source.json", pins | {
        "fit_interventions": len(fitting), "fit_pairs": len(edges),
        "development_interventions": len(development), "development_pairs": len(comparisons),
        "count_scope": "Metadata interventions, counted separately from distinct native requests.",
        "answering_calls": 0,
    })


if __name__ == "__main__":
    prepare()
