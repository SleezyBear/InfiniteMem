"""Offline direct-evidence ordering within the frozen reply-aware fallback."""

from .assembly import assemble_provenance
from .iteration9_scoring import bucket
from .iteration12_packing import grounded_priority

RULES = ("semantic-ties", "shared-seed")


def packing_priority(bundles, primary_count, channels, scores, calibration, rule):
    primary, rescue = bundles[:primary_count], bundles[primary_count:]
    cosine = channels["semantic"]

    def ranked(part, rescued):
        phase = "rescued_seed" if rescued else "primary_seed"
        ranked_roots = []
        for bundle in part:
            seq = bundle.seed.sequence
            raw = cosine.get(seq, -2.0)
            value = (
                calibration["semantic"][bucket("semantic", raw)]
                if rescued and rule == "shared-seed"
                else scores[seq]
            )
            ranked_roots.append(((value, raw), (phase, bundle.seed.message.id)))
        return ranked_roots

    def roots(entries):
        return [root for _, root in sorted(entries, key=lambda item: item[0], reverse=True)]

    first, later = ranked(primary, False), ranked(rescue, True)
    primary_links = grounded_priority(primary)[len(primary) :]
    rescue_links = grounded_priority(rescue)[len(rescue) :]
    if rule == "shared-seed":
        priority = roots(first + later) + primary_links + rescue_links
    else:
        priority = roots(first) + primary_links + roots(later) + rescue_links
    return priority + [
        ("graph", e.source.message.id) for b in bundles for e in b.expansions if e.evidence
    ]


def pack_ranked(
    question,
    bundles,
    budget,
    primary_count,
    channels,
    scores,
    calibration,
    rule,
    *,
    baseline,
    measure,
):
    if not baseline.omitted_ids:
        return baseline
    priority = packing_priority(bundles, primary_count, channels, scores, calibration, rule)
    return assemble_provenance(
        question, bundles, budget, baseline=baseline, measure=measure, fallback_priority=priority
    )
