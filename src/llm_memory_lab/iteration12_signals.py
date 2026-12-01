"""Describe candidate signals on strict and same-history-size memory cases."""

from collections import Counter

from .external import write_json
from .iteration9_scoring import bucket
from .iteration10 import load_inputs, require
from .iteration10_experiment import diag_receipt, roster
from .iteration10_experiment_report import quantiles
from .iteration11 import diagnostic_pins, frozen, score_archive
from .iteration11_rules import original_admission
from .iteration12_trace import OUT, archived_case


def signal_values(channels, fused, admitted):
    scores = sorted(set(fused.values()), reverse=True)
    strongest = admitted[0] if admitted else None
    lexical, semantic, anchors = (channels[name] for name in ("bm25", "semantic", "anchors"))
    return {
        "top_fused": scores[0] if scores else 0.0,
        "distinct_fused_gap": scores[0] - scores[1] if len(scores) > 1 else 0.0,
        "top_raw_cosine": max(semantic.values(), default=-1),
        "bm25_coverage": len(lexical) / max(1, len(fused)),
        "any_anchor": int(bool(anchors)),
        "top_agreement": int(strongest in lexical and strongest in semantic),
    }


def summarize(positive, negative):
    result = {"positive": len(positive), "negative": len(negative), "features": {}}
    if not positive or not negative:
        return result
    for feature in positive[0]["signals"]:
        pos, neg = ([r["signals"][feature] for r in subset] for subset in (positive, negative))
        pairs = sum((a > b) + 0.5 * (a == b) for a in pos for b in neg)
        result["features"][feature] = {
            "auc_higher_means_memory": pairs / (len(pos) * len(neg)),
            "positive_median_p95_max": quantiles(pos),
            "negative_median_p95_max": quantiles(neg),
            "positive_in_negative_range": sum(min(neg) <= x <= max(neg) for x in pos),
            "negative_in_positive_range": sum(min(pos) <= x <= max(pos) for x in neg),
        }
    return result


def main():
    previous, _, _, protocol, selection = load_inputs()
    _, pin = frozen()
    pins = diagnostic_pins()
    calibration = selection["calibration"]["individual"]
    rows = []
    volumes = {n: Counter() for n in ("control", "compress", "combined-original")}
    for fold in ("dev", "validation"):
        for (key, variant), unit in roster(previous, fold, "synthetic").items():
            old = archived_case("synthetic", key, variant, pin)
            if old["history"] not in (3, 4) or not (old["groups"] or old["strict"]):
                continue
            archived = diag_receipt("synthetic", key, variant, pins)
            channels = score_archive("synthetic", key, variant, protocol)
            scores, admitted = original_admission(channels, calibration)
            if old["strict"]:
                for name, count in volumes.items():
                    item = old["results"][name]
                    count.update(
                        discovery_called=1,
                        discovery_nonempty=int(bool(scores)),
                        semantic_scored=len(channels["semantic"]),
                        admitted_nonempty=int(item["seeds"] > 0),
                        direct=item["seeds"],
                        structural_sources=item["structural"],
                        graph_sources=item["graph"],
                        packed_nonempty=int(item["packed"]["sources"] > 0),
                        packed_sources=item["packed"]["sources"],
                        packed_chars=item["packed"]["chars"],
                        irrelevant_packed=item["packed"]["classes"].get("irrelevant", [0, 0])[0],
                        irrelevant_evidence_chars=item["packed"]["classes"].get(
                            "irrelevant", [0, 0]
                        )[1],
                    )
            support = set(map(int, archived["required_ids"]))
            lexical = channels["bm25"]
            weak = any(
                seq not in lexical
                or calibration["bm25"][bucket("bm25", lexical[seq])] == calibration["bm25"][0]
                for seq in support
            )
            rows.append(
                {
                    "family": key,
                    "variant": variant,
                    "fold": fold,
                    "cluster": unit["cluster"],
                    "history": old["history"],
                    "strict": old["strict"],
                    "weak_lexical_support": weak,
                    "expansion_dependent": archived["stage"]["expansion_only_hits"] > 0,
                    "signals": signal_values(channels, scores, admitted),
                }
            )
    require(sum(r["strict"] for r in rows) == 333, "Incomplete strict no-memory cohort")
    groups = {}
    for fold in ("all", "dev", "validation"):
        subset = [r for r in rows if fold == "all" or r["fold"] == fold]
        negative = [r for r in subset if r["strict"]]
        positive = [r for r in subset if not r["strict"]]
        groups[fold] = {"positive": summarize(positive, negative)} | {
            tag: summarize([r for r in positive if r[tag]], negative)
            for tag in ("weak_lexical_support", "expansion_dependent")
        }
    write_json(
        OUT / "no-memory.json", {"volumes": volumes, "cohorts": groups, "cases": rows}, pretty=True
    )
    print("Strict no-memory diagnostic:", volumes, flush=True)


if __name__ == "__main__":
    main()
