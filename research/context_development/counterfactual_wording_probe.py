"""Evaluate equivalent requests against the same recorded original-message inputs."""

import sys
from collections import Counter
from pathlib import Path

import numpy as np

from llm_memory_lab.store import Message
from research.context_selection.data import digest, read
from research.context_selection_phase2.model import CAP, DIM, Frame

from .counterfactual_data import write_new
from .counterfactual_diverse_training import PARENT, PARENT_ARM
from .counterfactual_live import direct_context
from .counterfactual_scoped_supervision import OUTPUT
from .counterfactual_student import DirectNecessity, LinguisticBackbone
from .counterfactual_training import load_training_weights

TIGHT = {
    0: "Second speaker, film memory. Identify the film that frightened them on first viewing.",
    1: "Ready Player One premiere. After the sound cut out, identify the audience's response.",
    2: "Second speaker's film viewed outside Valentine’s Day. Give the title and the first "
       "speaker's stated release date.",
    3: "First speaker's recent acquisition of Netflix. State the reason they gave.",
    4: "Second speaker's Netflix account. Give the streaming start time and the writer they "
       "wanted Netflix to adapt.",
    5: "First speaker's Netflix discussion. Name the other service in their peak internet "
       "traffic account and report their postage versus bandwidth comparison.",
    6: "Dogs' color vision. State the first speaker's prior belief and the clarification "
       "that corrected it.",
    7: "First speaker's reason. Explain the stated environmental benefit of the vending "
       "machines for homeless dogs.",
    8: "First speaker's Amazon Prime usage. Give the frequency they reported.",
    9: "Jim Carrey and dramas. Give the reason stated by the first speaker for the change.",
    10: "First speaker's account of the Starship Troopers costumes. "
        "Name the show that reused them.",
    11: "Second speaker's Firefly viewing history. "
        "State whether they had seen it and their intention.",
    12: "Baker Mayfield. Identify the other career that the first speaker said he had considered.",
    13: "Football huddle. Report the first speaker's explanation and identify the person "
        "that explanation refers to.",
    14: "Second speaker's NFL preference. Identify the team they identified "
        "themselves as a fan of.",
    15: "First speaker's past dog ownership. State the breed they said they had.",
    16: "Second speaker's account of the Sun. Give its actual color and their explanation "
        "for its apparent color.",
    17: "First speaker's Sun–Earth comparisons. Report the diameter comparison "
        "and the mass comparison.",
    18: "Second speaker's childhood Miss America plans. Report the two talents and the wording "
        "they later corrected.",
    19: "Second speaker and Fox News. State whether they follow it directly "
        "and their usual source.",
    20: "Second speaker's piano discussion. Identify what Richard Nixon performed and the "
        "stated distance a steam piano could be heard.",
    21: "Baseball team preferences. Identify the first speaker's favorite "
        "and the second speaker's.",
    22: "Baseball managers' uniforms. Give the reason the second speaker stated for wearing them.",
    23: "Pink Floyd concert. Identify the recording location and how the second speaker saw it.",
    24: "Brian May. Name his band and give the first speaker's stated "
        "reason for his sixpence pick.",
    25: "First speaker's childhood telephone use. Identify the type of phone they recalled using.",
    26: "First speaker's account of old rotary phones. Name the device used with digital voice.",
    27: "Alphabetize the supplied titles: Jaws, ET, Ready Player One.",
    28: "Write a short reminder from this supplied text: Bring an empty plastic bottle on Tuesday.",
    29: "Return these supplied items separated by commas: baseball, concerts, DVDs.",
}


def run():
    sys.path.insert(0, str(Path("scripts").resolve()))
    from research.context_repair.runtime import source_map
    from research.context_repair.tools.count_only_qwen import DEFAULT, CountOnlyCapacity

    source = OUTPUT / "authored-development.json"
    baseline = read(OUTPUT / "authored-retained-live-input-diagnostic.json")
    if digest(source) != baseline["roster_sha256"]:
        raise ValueError("The natural prompts differ from their recorded live inputs")
    cases = read(source)["cases"]
    if set(TIGHT) != set(range(len(cases))):
        raise ValueError("The equivalent prompt list has not been reviewed for this roster")
    records = {(r["case_id"], r["arm"]): r for r in baseline["records"]}
    encoder = LinguisticBackbone(threads=1)
    stage = OUTPUT / "curve-8000"
    decision = OUTPUT / "curve-8000-decision-change"
    checkpoints = {
        "retained": (PARENT, PARENT_ARM),
        "scope_trained": (stage / "epoch-03.json", "counterfactual_boundary"),
        "ordinary_continuation": (decision / "epoch-01.json", "counterfactual"),
        "admission_change": (decision / "epoch-01.json", "counterfactual_decision"),
    }
    models = {name: DirectNecessity(encoder.gain) for name in checkpoints}
    for name, (checkpoint, arm) in checkpoints.items():
        load_training_weights(checkpoint, arm, models[name])
    capacity = CountOnlyCapacity(DEFAULT.with_name("qwen-count-only-mapped"))
    finished = []
    for i, case in enumerate(cases):
        original = case["question"]
        originals = {m["id"]: Message(**m) for m in case["history"]}
        requests = {
            "natural": original["text"],
            "framed": "Use the original conversation as evidence. " + original["text"],
            "structured": TIGHT[i],
        }
        choices = [set(option) for option in case["accepted_selections"]]
        memo = {}
        for allowance in ("characters", "matched-tokens"):
            saved = records[case["case_id"], allowance]
            ids = tuple(saved["routed"])
            history = [originals[mid] for mid in ids]
            for form, prompt in requests.items():
                question = Message(**(original | {"text": prompt}))
                if (form, ids) not in memo:
                    features = encoder.features(question, history)
                    memo[form, ids] = {k: model.forward(features)[0] for k, model in models.items()}
                frame = Frame(question, history, np.zeros((len(ids), DIM)), np.zeros((1, DIM)), [])
                if allowance == "characters":
                    count, limit = frame.price, CAP
                else:
                    meter = capacity.meter(question, source_map(frame))

                    def count(positions):
                        return meter.count(ids[j] for j in positions)

                    limit = capacity.limit
                for model, logits in memo[form, ids].items():
                    selected = direct_context(logits, list(range(len(ids))), frame, count, limit)
                    delivered = {ids[j] for j in selected}
                    order = [ids[j] for j in np.argsort(-logits[1:], kind="stable")]
                    if form == "natural" and model == "retained":
                        if delivered != set(saved["selections"][PARENT_ARM]):
                            raise ValueError("The probe failed to reproduce the retained baseline")
                    finished.append({
                        "case_id": case["case_id"], "form": form, "question": prompt,
                        "allowance": allowance, "model": model, "selected": sorted(delivered),
                        "exact": delivered in choices,
                        "complete": any(option <= delivered for option in choices),
                        "correct_rank_at_reference_size": any(
                            set(order[:len(option)]) == option for option in choices if option
                        ),
                        "evidence_width": min(map(len, choices)),
                        "has_supporting_dependency": bool(case["supporting_originals"]),
                        "route_can_supply_reference": any(option <= set(ids) for option in choices),
                    })
    summary = Counter()
    for row in finished:
        if row["evidence_width"]:
            for metric in ("exact", "complete", "correct_rank_at_reference_size"):
                summary[row["allowance"], row["model"], row["form"], metric] += row[metric]
    write_new(OUTPUT / "natural-controlled-wording-probe.json", {
        "scope": "Same originals and references replayed from fixed recorded routes. "
        "The framing and structured variants are diagnostics only.",
        "reference_sha256": digest(source), "answering_calls": 0, "rows": finished,
        "summary": [{"allowance": a, "model": m, "wording": q, "metric": k, "count": n}
                    for (a, m, q, k), n in sorted(summary.items())],
    })


if __name__ == "__main__":
    run()
