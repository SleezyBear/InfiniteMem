"""Convert checked source evidence into scoped requirement supervision."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import product

from .requirement_binding import AVAILABLE, PARTIAL, UNAVAILABLE


@dataclass(frozen=True)
class Requirement:
    name: tuple
    status: int
    facts: frozenset
    support: frozenset
    dependencies: frozenset


@dataclass(frozen=True)
class Annotation:
    selections: tuple
    bindings: tuple
    excluded: frozenset
    complete: bool
    no_history: bool
    provenance: str


def proof_bindings(row, expected=()):
    """Use source-verified proof locations, including equivalent originals."""
    sources = {m["id"]: m for m in row["history"]}
    grouped = defaultdict(list)
    wanted = defaultdict(set)
    for proof in expected:
        name = proof["mode"], proof["speaker"], proof["opening"]
        wanted[name].add(proof["completion"])
    for proof in row.get("source_proof") or ():
        mode, speaker, opening = name = proof["mode"], proof["speaker"], proof["opening"]
        options = []
        for alternative in proof["original_sets"]:
            if not set(alternative) <= sources.keys():
                raise ValueError("Proof original is missing from the recorded history")
            facts = frozenset(i for i in alternative if sources[i]["role"] == speaker)
            support = frozenset(alternative) - facts
            if not facts or (support and mode != "exchange"):
                raise ValueError("Proof roles disagree with the source annotations")
            dependencies = frozenset((i, j) for i in support for j in facts)
            options.append((facts, support, dependencies))
        grouped[name].append((proof["completion"], options))
    groups = []
    for name in dict.fromkeys((*grouped, *wanted)):
        present = grouped[name]
        missing = wanted[name] - {value for value, _ in present}
        availability = (PARTIAL if present else UNAVAILABLE) if missing else AVAILABLE
        # This cartesian product is over the checked fitting annotations only.
        # It never constructs candidate contexts from runtime messages.
        variants = []
        for combination in product(*(options for _, options in present)):
            facts, support, dependencies = (
                frozenset().union(*(choice[index] for choice in combination)) for index in range(3)
            )
            variants.append(Requirement(name, availability, facts, support - facts, dependencies))
        groups.append(tuple(dict.fromkeys(variants)))
    return tuple(product(*groups))


def references(row):
    return tuple(dict.fromkeys(frozenset(ids) for ids in row["accepted_selections"]))


def retained_selection(binding):
    return frozenset().union(*(req.facts | req.support for req in binding))


def explicit_bindings(row, selections):
    """Read reviewed requirements assembled from the original source records."""
    original_ids = {message["id"] for message in row["history"]}
    options = []
    for alternative in row["requirement_bindings"]:
        needs, labels = [], set()
        for target in alternative:
            name = ("reviewed", target["requirement"])
            facts, support = (frozenset(target.get(k, ())) for k in ("facts", "support"))
            status = {"available": AVAILABLE, "partial": PARTIAL, "unavailable": UNAVAILABLE}[
                target["availability"]
            ]
            if name in labels or facts & support or not (facts | support) <= original_ids:
                raise ValueError("A reviewed requirement has ambiguous labels or unknown originals")
            if ((status == AVAILABLE and not facts)
                    or (status == PARTIAL and not (facts or support))
                    or (status == UNAVAILABLE and (facts or support))):
                raise ValueError("A reviewed requirement has inconsistent availability")
            links = frozenset(tuple(link) for link in target.get("dependencies", ()))
            if any(a not in support or b not in facts | support or a == b for a, b in links):
                raise ValueError("An annotated support relationship does not have both originals")
            labels.add(name)
            needs.append(Requirement(name, status, facts, support, links))
        options.append(tuple(needs))
    if {retained_selection(option) for option in options} != set(selections):
        raise ValueError("Reviewed requirements disagree with the accepted evidence selections")
    return tuple(options)


def published_request_bindings(row, selections):
    """Transfer typed fields from the verified request-first source compiler."""
    detail = row.get("source_check")
    kind = row.get("distinction")
    if len(selections) != 1 or not isinstance(detail, dict):
        return ()
    facts = frozenset(row.get("required_facts") or ())
    support = frozenset(row.get("supporting_originals") or ()) - facts
    if selections[0] != facts | support:
        return ()
    if kind == "followup_to_named_offer" and not facts and support:
        needs = tuple(Requirement(
            ("offer", field), PARTIAL, frozenset(), support, frozenset(),
        ) for field in detail["unanswered_slots"])
    elif kind == "accept_offer" and detail.get("subject") and len(facts) == 1 and not support:
        needs = (Requirement(("offer", "identity"), AVAILABLE, facts, support, frozenset()),)
    elif kind in {"confirmation", "confirmation_with_prior_fields"} and len(facts) == 1:
        fields = detail.get("confirmation_fields", detail)
        prior = detail.get("prior_fields", {})
        if not fields or not all(isinstance(values, list) and values for values in fields.values()):
            return ()
        by_turn = {int(mid.rsplit(":", 1)[-1]): mid for mid in support}
        if set(prior.values()) != set(by_turn):
            return ()
        needs = tuple(Requirement(
            ("confirmation", field), AVAILABLE, facts, frozenset(), frozenset(),
        ) for field in fields)
        needs += tuple(Requirement(
            ("confirmation", field), AVAILABLE, frozenset((by_turn[at],)), facts,
            frozenset((anchor, by_turn[at]) for anchor in facts),
        ) for field, at in prior.items())
    else:
        return ()
    return (needs,) if needs and retained_selection(needs) == selections[0] else ()


def verified_single(row, selections):
    """Use existing original-grounded, individually reviewed single-need requests."""
    kind = row.get("distinction")
    supported = {
        "short_reply_dependency", "reason_dependency", "historical_reply_dependency",
        "human_reviewed_topic_reason_or_dependency", "explicit_reason_and_antecedent",
    }
    proof = row.get("literal_witnesses") or ()
    if kind not in supported and (len(proof) != 1 or kind == "joint_facts"):
        return ()
    facts = frozenset(row.get("required_facts") or ())
    support = frozenset(row.get("supporting_originals") or ()) - facts
    if kind == "historical_reply_dependency" and row["source_row"] in selections[0]:
        facts = frozenset((row["source_row"],))
    if (len(facts) != 1 or len(selections) != 1 or selections[0] != facts | support
            or row["status"] != "sufficient"):
        return ()
    return ((Requirement(
        ("reviewed", kind or "literal"),
        AVAILABLE, facts, support, frozenset((i, j) for i in support for j in facts),
    ),),)


def prepare_annotations(rows, pairs):
    by_id = {r["case_id"]: r for r in rows}
    complete_pairs = defaultdict(list)
    for edge in pairs:
        a, b = (by_id[edge[side]] for side in ("left", "right"))
        if a["status"] == b["status"] or a["question"]["text"] != b["question"]["text"]:
            continue
        if a["status"] == "sufficient":
            a, b = b, a
        if a["status"] == "insufficient" and b["status"] == "sufficient":
            complete_pairs[a["case_id"]].append(b)
    annotations = {}
    counts = Counter()
    maximum = 0
    for row in rows:
        selections = references(row)
        no_history = row["status"] == "no_history_needed"
        needs = ()
        provenance = "verified_whole_selection"
        if no_history:
            needs = ((),)
            provenance = "self_contained"
        elif "requirement_bindings" in row:
            needs = explicit_bindings(row, selections)
            provenance = "reviewed_requirement_bindings"
        elif row.get("source_proof"):
            expected = ()
            partners = complete_pairs[row["case_id"]]
            if row["status"] == "insufficient":
                partners = [other for other in partners if other.get("source_proof")]
                if len(partners) == 1:
                    expected = partners[0]["source_proof"]
            if row["status"] == "sufficient" or expected:
                options = proof_bindings(row, expected)
                needs = tuple(b for b in options if retained_selection(b) in selections)
                if {retained_selection(b) for b in needs} != set(selections):
                    needs = ()
                if needs:
                    provenance = "source_proof"
        else:
            needs = published_request_bindings(row, selections)
            if needs:
                provenance = "verified_published_request_fields"
            else:
                needs = verified_single(row, selections)
                if needs:
                    provenance = "reviewed_single_requirement"
        if needs:
            maximum = max(maximum, max(map(len, needs)))
        history_ids = {m["id"] for m in row["history"]}
        excluded = frozenset(
            history_ids if no_history else row.get("verified_distractors") or (),
        ) & history_ids
        unnecessary = frozenset(row.get("verified_unnecessary") or ())
        if not unnecessary <= history_ids:
            raise ValueError("A verified excluded original is absent from the recorded history")
        excluded |= unnecessary
        if excluded & frozenset().union(*selections):
            raise ValueError("An accepted original is also a verified exclusion")
        annotations[row["case_id"]] = Annotation(
            selections, needs, excluded, row["status"] == "sufficient", no_history, provenance,
        )
        counts[provenance] += 1
    return annotations, maximum, counts
