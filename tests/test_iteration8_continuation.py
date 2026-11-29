import json
import struct
from random import Random

import pytest

from llm_memory_lab import iteration8_runner
from llm_memory_lab.iteration8 import load_scenarios, materialize
from llm_memory_lab.iteration8_continue import arithmetic_representatives, check_history
from llm_memory_lab.iteration8_convomem import Candidate, annotation, verify_question_groups
from llm_memory_lab.iteration8_population import families, generated_history, variants
from llm_memory_lab.iteration8_runner import BatchEncoder, Checkpoints, evaluate, open_store
from llm_memory_lab.iteration8_standalone import allocation_problem, route_problem
from llm_memory_lab.store import Message


class TestEncoder:
    __test__ = False
    signature = "frozen-test"
    dimensions = 1

    def __init__(self):
        self.calls = []

    def encode(self, texts):
        from llm_memory_lab.derived import SpanVector

        self.calls.append(tuple(texts))
        return [[SpanVector(0, len(text), struct.pack("<f", len(text)))] for text in texts]

    def cosine(self, _, vectors):
        return [1.0] * len(vectors)


def test_expansion_is_reproducible_and_keeps_family_units():
    a, b = families("A"), families("B")
    assert a == families("A")
    assert len({row["id"] for row in a}) == len(a)
    assert {row["id"] for row in a}.isdisjoint(row["id"] for row in b)
    assert {row["archetype"] for row in a}.isdisjoint(row["archetype"] for row in b)
    original = load_scenarios()
    assert all(
        sum("crowding" in row["tags"] and row["p"] == population for row in rows + original) >= 300
        for population, rows in (("A", a), ("B", b))
    )
    assert 6 <= len(arithmetic_representatives(a)) < 324
    assert sum("large-growth" in row["tags"] for row in b) == 50
    first = next(row for row in a if "crowding" in row["tags"])
    assert len([name for name in variants(first) if name.startswith("similar-")]) == 4


def test_nested_variants_preserve_annotations_and_keep_filler_ids_separate():
    row = next(row for row in families("B") if "large-growth" in row["tags"])
    base = materialize(row, "base")
    short = generated_history(row, "growth-250")
    long = generated_history(row, "growth-2500")
    check_history(base, short)
    check_history(base, long)
    assert short[0] == long[0][:250]
    other = next(row for row in families("A") if "crowding" in row["tags"])
    small = generated_history(other, "similar-10")
    large = generated_history(other, "similar-50")
    unrelated = generated_history(other, "unrelated-10")
    assert small[0] == large[0][: len(small[0])]
    assert set(small[3]).isdisjoint(set(unrelated[3]) - set(materialize(other, "base")[3]))


def test_exact_embedding_cache_accounts_for_batch_order_and_returns_fresh_lists():
    real = TestEncoder()
    cache = BatchEncoder(real, capacity=1)
    original = cache.encode(["a", "bbb"])
    mutated = cache.encode(["a", "bbb"])
    mutated[0].clear()
    assert cache.encode(["a", "bbb"]) == original
    assert real.calls == [("a", "bbb")]
    cache.encode(["bbb", "a"])
    cache.encode(["a", "bbb"])
    assert real.calls == [("a", "bbb"), ("bbb", "a"), ("a", "bbb")]


def test_conversation_annotation_requires_identity_and_flag_agreement():
    target = {"speaker": "User", "text": "Exact original\n"}
    row = {
        "conversations": [{"containsEvidence": True, "messages": [target]}],
        "message_evidences": [target],
        "question": "What was recorded?",
    }
    assert annotation(row) == ("eligible", [(0, 0)], {0})
    row["conversations"][0]["messages"].append(target)
    assert annotation(row)[0] == "ambiguous_exact_annotation"
    row["conversations"][0]["messages"].pop()
    row["conversations"][0]["containsEvidence"] = False
    assert annotation(row)[0] == "message_conversation_disagreement"
    row["message_evidences"] = [{"speaker": "User", "text": "Exact original"}]
    assert annotation(row)[0] == "unmatched_exact_annotation"


def test_convomem_selected_families_cannot_share_a_transitive_source_group():
    first = Candidate("first", 0, "p", "user", "q1", "same", ("c1",))
    middle = Candidate("middle", 0, "p", "user", "q2", "same", ("c2",))
    last = Candidate("last", 0, "p", "user", "q3", "different", ("c2",))
    candidates = [first, middle, last]
    verify_question_groups(candidates, {"A": [{"key": first.key}], "B": []})
    with pytest.raises(ValueError, match="transitive"):
        verify_question_groups(candidates, {"A": [{"key": first.key}], "B": [{"key": last.key}]})


def test_sealed_receipt_never_carries_results_and_detects_corruption(tmp_path, monkeypatch):
    monkeypatch.setattr(iteration8_runner, "windows_seal", lambda data: b"encrypted-test")
    result = {"case": {"sensitive-outcome": 1}}
    sealed = Checkpoints(tmp_path, "B", "track", "plan")
    assert not sealed.completed("batch", ["case"])
    sealed.save("batch", ["case"], result)
    receipt = (sealed.directory / "batch.json").read_text()
    assert set(json.loads(receipt)) == {"plan", "cases", "sha256"}
    assert "sensitive-outcome" not in receipt
    assert sealed.completed("batch", ["case"])
    with pytest.raises(ValueError, match="case inventory"):
        sealed.completed("batch", ["other"])
    (sealed.directory / "batch.dpapi").write_bytes(b"damaged")
    with pytest.raises(ValueError, match="hash mismatch"):
        sealed.completed("batch", ["case"])
    discovery = Checkpoints(tmp_path, "A", "track", "plan")
    assert not discovery.completed("batch", ["case"])
    assert not list(discovery.directory.glob("*.dpapi"))


def test_offline_memory_store_matches_disk_and_guards_inference(tmp_path):
    turns = [
        Message.new("reading", "user", "The old harbour has a jetty."),
        Message.new("reading", "user", "The harbour office stays open."),
    ]
    query = Message.new("query", "user", "Which harbour has a jetty?")
    results = []
    for size in (len(turns), 3001):
        with open_store(tmp_path, TestEncoder(), size) as store:
            store.ingest(turns)
            snapshot = evaluate(store, query, [[turns[0].id]])
            for row in snapshot["policies"].values():
                row.pop("timings_ms")
            results.append(snapshot)
            assert store.messages("reading") == turns
            with pytest.raises(ValueError, match="retrieval-only"):
                store._start_answer(query)
    assert results[0] == results[1]


@pytest.mark.parametrize("constructor", [route_problem, allocation_problem])
def test_relational_standalone_decisions_are_deterministically_solvable(constructor):
    rng = Random(773)
    structures = set()
    for _ in range(120):
        result = constructor(rng)
        if result is not None:
            structure, question, originals, solved = result
            structures.add(structure)
            assert question.endswith("?") and all(originals) and solved > 0
    assert len(structures) > 1
