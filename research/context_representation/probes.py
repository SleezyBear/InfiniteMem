"""Measure confusable controlled pairs and verify the adapter derivative."""

import numpy as np

from llm_memory_lab.store import Message
from research.context_selection.data import write
from research.context_selection.engine import unit

from .encoder import OUT, TappedMiniLM
from .evaluate import read_models
from .rank import Projection, SetInput, query_views


def main():
    cases = [
        (
            "speaker",
            "What did I confirm about the ferry?",
            "The ferry leaves at five.",
            "The ferry leaves at five.",
        ),
        (
            "current",
            "What pickup time was confirmed after rescheduling the violin lesson?",
            "The violin lesson was moved from 8 AM to 3 PM.",
            "The violin lesson was first booked for 8 AM.",
        ),
        (
            "attribution",
            "What did Nora say about the rehearsal location?",
            "My rehearsal is in the Cedar Room.",
            "My rehearsal is in the Cedar Room.",
        ),
        (
            "same_topic",
            "At what time do we collect the museum banquet citrus?",
            "Our museum banquet citrus pickup is at 11 AM.",
            "Our county fair citrus pickup is at 11 AM.",
        ),
        (
            "reason",
            "Why did we move the reading group outdoors?",
            "We moved the reading group outdoors because the room was being painted.",
            "We moved the reading group outdoors just before seven.",
        ),
        (
            "polarity",
            "Is the library pickup appointment still going ahead?",
            "The library pickup appointment has been cancelled.",
            "The library pickup appointment has not been cancelled.",
        ),
    ]
    encoder = TappedMiniLM()
    projection = Projection.load()
    models = read_models()
    report = []
    for i, (name, prompt, yes, no) in enumerate(cases):
        ask = Message(f"prompt-{i}", "fixture", "", "user", prompt)
        if name == "attribution":
            matching = Message("same-a", "fixture", "", "assistant", yes, "speaker:Nora")
            wrong = Message("same-b", "fixture", "", "assistant", no, "speaker:Jules")
        else:
            matching = Message("good", "fixture", "", "user", yes)
            wrong = Message("bad", "reference", "", "assistant", no, "fixture")
        history = [matching, wrong]
        cues = query_views(prompt)
        encoded = encoder.encode([yes, no, *cues])
        taped = np.stack(encoder.signals)
        pooled = np.stack([unit(v.vector for v in group) for group in encoded])
        options = SetInput.build(ask, history, [{0}, {1}])
        scores = {}
        for variant, m in models.items():
            values = m.readout(
                projection,
                np.repeat(pooled[:, None, :], 2, axis=1) if variant == "pooled" else taped,
            )
            comparison, _ = m.score(values[:2], values[2:, 0], options)
            scores[variant] = float(comparison[0] - comparison[1])
        report.append(
            {
                "category": name,
                "question": prompt,
                "preferred": yes,
                "confusable": no,
                "original_pair_cosine": float(pooled[0] @ pooled[1]),
                "frozen_query_margin": float((pooled[0] - pooled[1]) @ pooled[2]),
                "scores_preferred_minus_confusable": scores,
            }
        )
    # Check the gradient at a smooth, non-tied controlled pair.
    chosen = models["adapted"]
    history_states = taped[:2]
    question_states = taped[2:]
    _, g, _ = chosen.fit_grad(history_states, question_states, options, [(0, 1)], projection)
    peak = np.unravel_index(np.argmax(np.abs(g)), g.shape)
    eps = 0.002
    saved = float(chosen.adapter[peak])
    chosen.adapter[peak] = saved + eps
    plus = chosen.fit_grad(history_states, question_states, options, [(0, 1)], projection)[2]
    chosen.adapter[peak] = saved - eps
    minus = chosen.fit_grad(history_states, question_states, options, [(0, 1)], projection)[2]
    difference = float((plus - minus) / (2 * eps))
    if not np.isclose(difference, g[peak], atol=2e-4, rtol=0.05):
        raise ValueError("Adapter finite difference disagrees with analytic gradient")
    write(
        OUT / "controlled-probes.json",
        {
            "probes": report,
            "gradient": {"analytic": float(g[peak]), "finite_difference": difference},
            "answering_model_inference_calls": 0,
        },
    )


if __name__ == "__main__":
    main()
