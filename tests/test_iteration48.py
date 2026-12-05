"""Check extractive offsets and packing with fabricated logits, without loading ONNX."""

import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("onnxruntime")
pytest.importorskip("tokenizers")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from iteration47_selection import reply_units  # noqa: E402
from iteration48_model import Prediction, best_span  # noqa: E402
from iteration48_select import complementary, independent, mapped_offers, passage  # noqa: E402

from llm_memory_lab.assembly import assemble_provenance  # noqa: E402
from llm_memory_lab.iteration12 import char_measure  # noqa: E402
from llm_memory_lab.memory import Bundle, Source  # noqa: E402
from llm_memory_lab.store import Message  # noqa: E402


def test_decoder_compares_context_tokens_with_null_and_ignores_question_logits():
    starts = np.array([3, 100, 1, 2, 200], dtype=float)
    ends = np.array([3, 100, 1, 5, 200], dtype=float)
    prediction = best_span(starts, ends, 2, 4, [(0, 5), (6, 14)])
    assert prediction == Prediction(6, 14, 1)
    ends[0] = 8
    assert best_span(starts, ends, 2, 4, [(0, 5), (6, 14)]).margin == -4


def test_exchange_span_maps_only_originals_intersecting_its_offsets():
    a = Message("a", "meeting", "", "user", "I said Zürich.")
    b = Message("b", "meeting", "", "assistant", "Actually, Montréal.", "mock", "a")
    source = {"a": Source(1, a), "b": Source(2, b)}
    context = passage(("a", "b"), source)
    start = context.text.index("Montréal")
    (offer,) = mapped_offers([context], [Prediction(start, start + len("Montréal"), 4)])
    assert offer.text == "Montréal"
    assert offer.ids == ("a", "b") and offer.span_ids == ("b",)


def test_complementary_abstains_on_null_and_keeps_mandatory_reply_when_promoting():
    question = Message("q", "new", "", "user", "What is the current code?")
    other = Message("x", "other", "", "user", "The old code was 20. " + "x" * 140)
    parent = Message("a", "meeting", "", "user", "Code for the north bay.")
    child = Message("b", "meeting", "", "assistant", "The new code is 32.", "mock", "a")
    pool = {m.id: Source(i, m) for i, m in enumerate((other, parent, child))}
    bundles = [Bundle(s, (), ()) for s in pool.values()]
    links = reply_units(pool)
    measure = char_measure(question, pool)
    limit = max(measure(["x"]), measure(["a", "b"]))
    baseline = assemble_provenance(question, bundles, limit, measure=measure)
    assert baseline.evidence == [other]
    stable, reason = complementary(question, bundles, pool, links, baseline, [], limit)
    assert stable is baseline and reason == "no_span"
    context = passage(("b",), pool)
    start = context.text.index("32")
    offers = mapped_offers([context], [Prediction(start, start + 2, 7)])
    single = independent(question, bundles, pool, links, offers, limit)
    selected, reason = complementary(question, bundles, pool, links, baseline, offers, limit)
    assert single.evidence == selected.evidence == [parent, child]
    assert selected.characters == measure(["a", "b"])
    assert reason == "promoted_omitted_span"
