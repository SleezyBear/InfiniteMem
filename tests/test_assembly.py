import json
from dataclasses import asdict

import pytest

from llm_memory_lab.assembly import assemble_provenance, available_sources
from llm_memory_lab.breadth import BREADTH_CONFIGS
from llm_memory_lab.derived import DerivedIndexes
from llm_memory_lab.memory import Bundle, Expansion, Source, _serialize, assemble
from llm_memory_lab.replay import replay_fixture, retrieve_trace
from llm_memory_lab.store import MemoryBlocked, Message, MessageStore


def source(n, text, *, role="user", reply_to=None, thread="thread"):
    return Source(
        n,
        Message(
            str(n),
            thread,
            f"2030-01-01T00:{n:02}:00Z",
            role,
            text,
            "fixed" if role == "assistant" else None,
            reply_to,
        ),
    )


def bundle(seed, *expansions):
    return Bundle(seed, expansions, ())


def cost(question, *sources):
    return len(_serialize(question, {source.message.id: source for source in sources})[1])


def test_oversized_question_is_rejected_without_truncation():
    question = source(10, "question " * 1000).message
    with pytest.raises(ValueError, match="question alone"):
        assemble_provenance(question, [], 6000)


def test_independent_seed_exchanges_take_priority_over_long_neighborhood():
    question = source(10, "What happened?").message
    early = source(1, "Older statement.")
    optional = source(2, "Optional “café” \n" + "x" * 200)
    late = source(3, "Independent later detail.", thread="other")
    another = source(4, "Another independently ranked turn.")
    bundles = [bundle(early, Expansion(optional, "adjacent_after")), bundle(late), bundle(another)]
    length = cost(question, early, optional)
    original = assemble(question, bundles, length)
    assert [message.id for message in original.evidence] == ["1", "2"]
    trace = []
    alternate = assemble_provenance(question, bundles, length, decisions=trace)
    assert alternate == assemble_provenance(question, bundles, length, baseline=original)
    assert alternate == assemble_provenance(question, bundles, length)
    assert json.loads(alternate.context_json)["evidence"] == [
        asdict(early.message),
        asdict(late.message),
        asdict(another.message),
    ]
    assert alternate.characters <= length
    assert alternate.utf8_bytes == len(alternate.context_json.encode("utf-8"))
    assert alternate.omitted_ids == ["2"]
    assert trace[-1]["reason"] == "whole_group_exceeds_remaining_budget"
    assert trace[-1]["proposed_chars"] > length


@pytest.mark.parametrize(
    "text", ("Yes, exactly.", "Only if it stays indoors.", "No, I meant April.")
)
def test_reply_pair_is_atomic_and_presented_chronologically(text):
    question = source(10, "What did we decide?").message
    proposal = source(1, "Try the first plan; it has trade-offs. ☕", role="assistant")
    later = source(2, text, reply_to="1")
    overload = source(3, "unrelated " * 90)
    anchor = source(4, "Another turn.", thread="different")
    bundles = [
        bundle(later, Expansion(overload, "adjacent_after"), Expansion(proposal, "explicit_reply")),
        bundle(anchor, Expansion(proposal, "possible_continuation", {"provisional": True})),
    ]
    length = cost(question, proposal, later)
    fallback = assemble_provenance(question, bundles, length)
    assert fallback.evidence == [proposal.message, later.message]
    assert fallback.characters == length
    assert fallback.utf8_bytes > length
    assert json.loads(fallback.context_json)["evidence"][0]["role"] == "assistant"
    assert fallback.omitted_ids == ["3", "4"]
    too_small = assemble_provenance(question, bundles, length - 1)
    assert not ({message.id for message in too_small.evidence} & {"1", "2"})


def test_shared_source_is_unique_and_identical_text_stays_distinct():
    question = source(10, "What was said?").message
    a, b = source(1, "Repeated utterance."), source(2, "Repeated utterance.")
    shared, oversized = source(3, "Shared context."), source(4, "L" * 1600)
    bundles = [
        bundle(a, Expansion(shared, "adjacent_after"), Expansion(oversized, "adjacent_after")),
        bundle(b, Expansion(shared, "possible_continuation", {"provisional": True})),
    ]
    length = cost(question, a, b, shared)
    result = assemble_provenance(question, bundles, length)
    assert set(available_sources(bundles)) == {"1", "2", "3", "4"}
    assert result.evidence == [a.message, b.message, shared.message]
    assert result.characters == length
    assert assemble_provenance(question, bundles, 6000) == assemble(question, bundles, 6000)


def test_replay_labels_do_not_influence_assembly(tmp_path):
    a = source(1, "sapphire " + "z" * 4000)
    neighbor = source(2, "large distractor " * 150)
    b = source(3, "sapphire independent detail", thread="separate")
    question = source(4, "sapphire", thread="new")
    fixture = {
        "transcript": [asdict(s.message) for s in (a, neighbor, b, question)],
        "queries": [{"id": "q", "at": "4", "groups": [{"id": "first", "any_of": ["1"]}]}],
    }
    path = tmp_path / "synthetic.json"
    config = BREADTH_CONFIGS["bm25-4"]
    path.write_text(json.dumps(fixture), encoding="utf-8")
    initial = replay_fixture(path, config, paired_assembler=assemble_provenance)[0]
    fixture["queries"][0]["groups"][0]["any_of"] = ["2"]
    path.write_text(json.dumps(fixture), encoding="utf-8")
    alternate = replay_fixture(path, config, paired_assembler=assemble_provenance)[0]
    for key in ("candidate_paths", "selected_ids", "expansion_links", "context_json"):
        assert initial[key] == alternate[key]
    assert (
        initial["paired_assembly"]["context_json"] == alternate["paired_assembly"]["context_json"]
    )
    assert initial["paired_assembly"]["quality"] != alternate["paired_assembly"]["quality"]
    assert (
        initial["paired_assembly"]["limits"]["budget_omitted_ids"]
        == (initial["paired_assembly"]["omitted_ids"])
    )


def test_paired_assembly_and_retrieval_leave_graph_and_messages_intact(tmp_path):
    indexes = DerivedIndexes(graph=True)
    store = MessageStore(tmp_path / "index.sqlite3", indexes)
    store.rebuild_derived()
    records = [source(1, "sapphire"), source(2, "It was late."), source(3, "sapphire")]
    store.ingest([record.message for record in records])
    question = source(4, "sapphire", thread="new").message
    tables = ("messages", "memory_edges")
    with store.snapshot() as db:
        before = {table: db.execute(f"SELECT * FROM {table}").fetchall() for table in tables}
    captured = []
    config = BREADTH_CONFIGS["graph-4"]
    frozen, baseline = retrieve_trace(store, question, config, bundle_capture=captured)
    alternative = assemble_provenance(
        question, captured, config.max_context_chars, baseline=baseline
    )
    separate, _ = retrieve_trace(store, question, config)
    for key in ("candidate_paths", "selected_ids", "expansion_links"):
        assert frozen[key] == separate[key]
    assert question not in alternative.evidence
    with store.snapshot() as db:
        assert all(db.execute(f"SELECT * FROM {t}").fetchall() == before[t] for t in tables)
    store._start_answer(question)
    with pytest.raises(MemoryBlocked):
        retrieve_trace(store, source(5, "sapphire").message, config, bundle_capture=[])
