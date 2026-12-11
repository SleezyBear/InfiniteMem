"""Carry verified earlier reply and referent contrasts into binding supervision."""

from collections import Counter
from pathlib import Path

from research.context_interaction.data import original
from research.context_selection.data import digest, read

from .counterfactual_data import write_new
from .counterfactual_recency_training import fitting_source
from .counterfactual_topical import inputs
from .counterfactual_verified_scale import OUTPUT as VERIFIED

DESTINATION = Path("outputs/requirement-binding")
EARLIER = Path("outputs/deep-encoder")
SOURCES = (
    "followup-rehearsal", "reply-binding", "verbatim-referents", "grounded-reply-pairs-reviewed",
)


def run():
    raw, authorized, excluded, raw_sha, registration = inputs()
    closed_articles = {
        raw[s]["article_url"] for row in read(DESTINATION / "natural-development.json")["cases"]
        for s in row["source_dialogues"]
    }
    fitting = VERIFIED / "fit.json"
    if digest(fitting) != read(VERIFIED / "source-receipt.json")["fit_sha256"]:
        raise ValueError("Fitting sources differ from the approved roster")
    fitting_ids = {s for row in read(fitting)["cases"] for s in row["source_dialogues"]}
    cases, pairs, pins = [], [], {}
    counts = Counter()
    origins = {}
    for stem in SOURCES:
        path = EARLIER / f"{stem}-fit.json"
        receipt_paths = (
            path.with_name(path.stem + "-receipt.json"), path.with_name(stem + "-receipt.json"),
        )
        receipt_path = next(p for p in receipt_paths if p.exists())
        data = fitting_source(path, receipt_path)
        pins[str(path)] = digest(path)
        for row in data["cases"]:
            sessions = set(row["source_dialogues"])
            if not sessions <= fitting_ids & authorized:
                raise ValueError("A reused row is outside the approved fitting sources")
            if any(raw[s]["article_url"] in closed_articles | excluded for s in sessions):
                raise ValueError("A reused source crossed a held article boundary")
            for session in sessions:
                if session not in origins:
                    origins[session] = {m["id"]: m for m in original(raw, session)}
            original_messages = {key: value for session in sessions
                                 for key, value in origins[session].items()}
            for m in row["history"]:
                matched = original_messages.get(m["id"])
                fields = ("text", "role", "timestamp")
                if matched is None or any(m[k] != matched[k] for k in fields):
                    raise ValueError("An earlier counterfactual changed a stored original")
            options = []
            for selection in row["accepted_selections"]:
                if row["status"] == "no_history_needed":
                    options.append([])
                    continue
                support = sorted(set(selection) & set(row.get("supporting_originals") or ()))
                facts = sorted(set(selection) - set(support))
                if not facts and row["status"] == "sufficient":
                    options = []
                    break
                name = ("actual historical reply" if stem in {
                    "reply-binding", "grounded-reply-pairs-reviewed",
                } else "requested historical information")
                options.append([{
                    "requirement": name, "facts": facts, "support": support,
                    "availability": ("available" if row["status"] == "sufficient" else
                                     "partial" if selection else "unavailable"),
                    "dependencies": [[s, f] for s in support for f in facts],
                }])
            result = row.copy()
            if options:
                result["requirement_bindings"] = options
            if row.get("request_origin") == "source_reviewed_verbatim":
                result["original_request_verified"] = True
            counts[stem] += 1
            cases.append(result)
        pairs.extend(data["pairs"])
    path = DESTINATION / "reviewed-reply-fitting.json"
    write_new(path, {"cases": cases, "pairs": pairs, "answering_calls": 0})
    write_new(path.with_name(path.stem + "-receipt.json"), {
        "sha256": digest(path), "reused_source_hashes": pins,
        "raw_source_sha256": raw_sha, "source_registration_sha256": registration,
        "per_source": counts, "recorded_intervention_pairs": len(pairs),
        "verbatim_requests": sum(r.get("original_request_verified", False) for r in cases),
        "fitting_only": True, "answering_calls": 0,
    })


if __name__ == "__main__":
    run()
