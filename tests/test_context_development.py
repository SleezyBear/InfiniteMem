import json
from pathlib import Path

import numpy as np
import pytest

from llm_memory_lab.assembly import assemble_provenance, available_sources
from llm_memory_lab.iteration8_thresholds import expand
from llm_memory_lab.iteration12 import char_measure
from llm_memory_lab.memory import Bundle, Expansion, Source
from llm_memory_lab.store import Message
from research.context_development.compact import Scope, check_prepared, read_parts
from research.context_development.data import key
from research.context_development.engine import (
    Runtime,
    batched_structure,
    character_stock,
    expand_ordered,
)
from research.context_development.evaluate import resume_progress, save_progress
from research.context_development.selector import Edits
from research.context_development.state_supervision import published
from research.context_development.token_grounding import (
    check_prepared as check_token_prepared,
)
from research.context_development.token_grounding import unambiguous_range
from research.context_selection.data import digest
from research.context_selection_phase2.model import DIM, Frame


def test_optimized_stock_uses_same_structural_and_graph_bundle_members(tmp_path: Path):
    with Runtime(tmp_path / "memory.sqlite3") as engine:
        engine.extend(
            [
                Message(
                    "a", "museum", "2025-01-01", "user", "The museum pickup is booked for 6 PM."
                ),
                Message(
                    "r", "festival", "2025-01-02", "user", "The festival pickup starts at 6 PM."
                ),
                Message(
                    "b",
                    "museum",
                    "2025-01-03",
                    "user",
                    "Actually it was moved from 6 PM to 11 AM.",
                    reply_to="a",
                ),
                Message(
                    "c",
                    "museum",
                    "2025-01-04",
                    "assistant",
                    "I recorded the new pickup time.",
                    model="fixture",
                    reply_to="b",
                ),
            ]
        )
        with engine.store.snapshot() as db:
            for ordered in ([1, 2, 3], [2, 1], [3, 1]):
                expected, _ = expand(db, ordered, True, {})
                assert expand_ordered(db, ordered) == expected
                expected_without_graph, _ = expand(db, ordered, False, {})
                assert batched_structure(db, ordered) == expected_without_graph


def test_context_view_sees_explicit_replies_and_individual_removal_state():
    q = Message("q", "new", "", "user", "What is the current delivery time?")
    source = [
        Message("old", "one", "2025-01-01", "user", "It used to be at 7 AM."),
        Message("new", "one", "2025-01-02", "user", "It moved to 6 PM.", reply_to="old"),
        Message("other", "two", "2025-01-01", "user", "The other slot opens at 7 AM."),
    ]
    vectors = np.zeros((3, DIM), dtype="f")
    view = Frame(q, source, vectors, np.zeros((2, DIM), "f"), ["delivery time"])
    generator = np.random.default_rng(92)
    edits = Edits(view, generator.random((3, 2, 84), dtype="f"))
    assert edits.units[1] == frozenset({0, 1})
    mean = edits.view(frozenset({0}))
    revised = edits.view(frozenset({0, 1}))
    assert mean.shape == revised.shape
    assert np.isfinite(revised).all()
    assert not np.array_equal(mean[1], revised[1])
    scope = Scope(edits)
    correction = frozenset({1})
    alone = scope.view(frozenset(), correction)
    explained = scope.view(frozenset({0}), correction)
    retained = scope.view(frozenset({0, 1}), correction)
    assert np.isfinite(retained).all()
    assert not np.array_equal(alone, explained)
    # The verified antecedent still supplies context for a removal check.
    assert np.array_equal(explained[:-1], retained[:-1])
    assert explained[-1] == 0
    assert retained[-1] == 1


def test_cached_packets_preserve_existing_and_new_originals(tmp_path):
    raw = "The rehearsal begins at half past ten."
    fresh = "The conductor moved the rehearsal to noon."
    path = tmp_path / "profile.sqlite3"
    with Runtime(path) as original:
        original.extend([Message("first", "rehearsal", "2025-01-01", "user", raw)])
        expected = original.encoder.packets([raw])[0]
    with Runtime(path, packet_cache_bytes=1024 * 1024) as runtime:
        assert len(runtime.encoder.indexed_packets) == 1
        cached = runtime.encoder.packets([raw])[0]
        assert all(np.array_equal(a, b) for a, b in zip(cached, expected, strict=True))
        runtime.extend([Message("next", "rehearsal", "2025-01-02", "user", fresh)])
        first = runtime.encoder.packets([fresh])[0]
        second = runtime.encoder.packets([fresh])[0]
        assert len(runtime.encoder.indexed_packets) == 2
        assert all(np.array_equal(a, b) for a, b in zip(first, second, strict=True))


def test_evaluation_resumes_a_complete_staged_append(tmp_path):
    path = tmp_path / "results.json"
    first = [{"id": "first", "context": ["a", "b"]}]
    save_progress(path, first)
    staged = [*first, {"id": "second", "context": ["c"]}]
    save_progress(path.with_suffix(".staging"), staged)
    path.with_suffix(".staging").replace(path.with_suffix(".tmp"))
    assert resume_progress(path) == staged
    assert resume_progress(path) == staged


def test_always_omitted_prefix_can_go_directly_to_the_same_provenance_fallback():
    question = Message("q", "new", "", "user", "What changed?")
    messages = [
        Message(
            f"m{i}",
            "Museum",
            f"2025-01-{i + 1:02d}",
            "user",
            "The original pickup is at 6 PM. " * 42,
            reply_to=f"m{i - 1}" if i % 2 else None,
        )
        for i in range(8)
    ]
    keyed = [Source(i, m) for i, m in enumerate(messages)]
    bundles = [
        Bundle(m, (Expansion(keyed[(j + 1) % len(keyed)], "adjacency_after"),), ())
        for j, m in enumerate(keyed)
    ]
    for selected in (bundles[:1], bundles):
        source = available_sources(selected)
        expected = assemble_provenance(
            question, selected, 6000, measure=char_measure(question, source)
        )
        assert character_stock(question, selected, source) == expected


def test_source_state_aliases_keep_a_later_update_and_ignore_system_mentions():
    release = {
        "turns": [
            {
                "speaker": "USER",
                "frames": [
                    {"service": "Event", "state": {"slot_values": {"time": ["7 pm", "19:00"]}}}
                ],
            },
            {
                "speaker": "SYSTEM",
                "frames": [
                    {"service": "Event", "state": {"slot_values": {"time": ["9 pm", "21:00"]}}}
                ],
            },
            {
                "speaker": "USER",
                "frames": [
                    {"service": "Event", "state": {"slot_values": {"time": ["6 pm", "18:00"]}}}
                ],
            },
        ]
    }
    assert published(release, "Event") == {"time": [(0, {"7 pm", "19 00"}), (2, {"6 pm", "18 00"})]}


def test_answer_span_supervision_requires_an_exact_unique_location():
    assert unambiguous_range(np.asarray([9, 8, 1]), np.asarray([8, 1])) == (1, 3)
    assert unambiguous_range(np.asarray([8, 1, 8, 1]), np.asarray([8, 1])) is None
    assert unambiguous_range(np.asarray([8, 1]), np.asarray([8, 2])) is None


def _prepared_fixture(tmp_path: Path, *, token: bool = False):
    parts = []
    for name in ("fit-0001.npz", "development-0001.npz"):
        path = tmp_path / name
        np.savez_compressed(path, x=np.ones((1, 2), dtype="f"))
        parts.append(path)
    manifest = tmp_path / "prepared.json"
    manifest.write_text(
        json.dumps(
            {
                "written": [path.name for path in parts],
                "digest": key("".join(digest(path) for path in parts)).hex(),
            }
        ),
        encoding="utf-8",
    )
    return manifest, parts


def test_prepared_feature_manifest_accepts_exact_population(tmp_path: Path):
    manifest, parts = _prepared_fixture(tmp_path)
    assert check_prepared(manifest, parts)["written"] == ["fit-0001.npz", "development-0001.npz"]


def test_prepared_feature_manifest_rejects_missing_part(tmp_path: Path):
    manifest, parts = _prepared_fixture(tmp_path)
    with pytest.raises(ValueError, match="missing"):
        check_prepared(manifest, parts[:1])


def test_prepared_feature_manifest_rejects_changed_bytes(tmp_path: Path):
    manifest, parts = _prepared_fixture(tmp_path)
    np.savez_compressed(parts[0], x=np.zeros((1, 2), dtype="f"))
    with pytest.raises(ValueError, match="bytes changed"):
        check_prepared(manifest, parts)


def test_token_prepared_manifest_rejects_staged_file(tmp_path: Path):
    manifest, parts = _prepared_fixture(tmp_path, token=True)
    staged = tmp_path / "fit-0002.next.npz"
    np.savez_compressed(staged, x=np.ones((1, 2), dtype="f"))
    with pytest.raises(ValueError, match="population mismatch|staged"):
        check_token_prepared(manifest, [*parts, staged])


def test_read_parts_pads_legacy_six_column_labels(tmp_path: Path):
    path = tmp_path / "fit-0001.npz"
    np.savez_compressed(
        path,
        x=np.ones((2, 3), dtype="f"),
        y=np.asarray([[1, -1, 0, 0.9, 0.8, 0.1], [-1, 1, 0, 0.2, 0.7, 0.3]], dtype="f"),
        pairs=np.asarray([[0, 1]], dtype="i4"),
    )
    _, labels, pairs, mass = read_parts([path])
    assert labels.shape == (2, 7)
    assert np.all(labels[:, 3] == -1)
    assert np.allclose(labels[:, 4:], np.asarray([[0.9, 0.8, 0.1], [0.2, 0.7, 0.3]]))
    assert pairs.tolist() == [[0, 1]]
    assert mass.shape == (2,)
