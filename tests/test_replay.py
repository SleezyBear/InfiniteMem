import json
from dataclasses import asdict, replace

import httpx
import pytest

from llm_memory_lab.__main__ import main
from llm_memory_lab.lifecycle import CompletionUnknown, answer
from llm_memory_lab.lm_studio import Completion
from llm_memory_lab.memory import (
    ANCHOR_VERSION,
    VERSION,
    RetrievalConfig,
    assemble,
    generate_candidates,
    retrieve,
)
from llm_memory_lab.replay import replay_fixture
from llm_memory_lab.store import MemoryBlocked, Message, MessageStore


def source(source_id, text, *, role="user", reply_to=None):
    return Message(
        source_id,
        "thread",
        "2030-01-01T12:00:00Z",
        role,
        text,
        "test-model" if role == "assistant" else None,
        reply_to,
    )


def write_fixture(path, records, queries):
    path.write_text(
        json.dumps({"transcript": [asdict(record) for record in records], "queries": queries}),
        encoding="utf-8",
    )
    return path


def test_anchor_reserves_a_seed_and_requires_the_complete_phrase(tmp_path):
    store = MessageStore(tmp_path / "anchors.sqlite3")
    unrelated = [
        replace(
            source("partial", "Another offer at the East Harbor Hall?"),
            conversation_id="other-hall",
        ),
        replace(
            source("noncontiguous", "Another offer at West Pier near Harbor Hall?"),
            conversation_id="pier",
        ),
    ]
    exact = [
        replace(
            source(f"exact-{i}", "The rehearsal at West Harbor Hall continued after dusk."),
            conversation_id=f"older-{i}",
        )
        for i in range(6)
    ]
    store.ingest([*unrelated, *exact])
    question = replace(source("query", "Another offer at West Harbor Hall?"), conversation_id="new")
    with store.snapshot() as db:
        before = retrieve(db, question, RetrievalConfig())
        after = retrieve(db, question, RetrievalConfig(policy=ANCHOR_VERSION))
        many = retrieve(
            db,
            source("many", "Compare West Harbor Hall, East Pier, and Juniper Studio."),
            RetrievalConfig(policy=ANCHOR_VERSION),
        )
    assert [bundle.seed.message.id for bundle in before.bundles] == ["partial", "noncontiguous"]
    assert [bundle.seed.message.id for bundle in after.bundles] == ["partial", "exact-0"]
    assert after.anchor_seed_id == "exact-0"
    assert before.candidates == after.candidates
    assert after.anchor_paths[0].expression == '"west harbor hall"'
    assert [item.source.message.id for item in after.anchor_paths[0].candidates] == [
        "exact-0",
        "exact-1",
        "exact-2",
        "exact-3",
    ]
    assert after.anchor_paths[0].saturated
    assert many.anchor_limit_saturated
    assert len(many.anchor_paths) == 2


@pytest.mark.parametrize(
    ("text", "state"),
    [
        ("What did the rehearsal cost?", "no_surface_anchor"),
        ("What did the rehearsal at Quartz Pavilion cost?", "no_anchor_matches"),
    ],
)
def test_no_usable_anchor_retains_baseline_expansion(tmp_path, text, state):
    store = MessageStore(tmp_path / "fallback.sqlite3")
    store.ingest([source("history", "The rehearsal cost was twenty dollars.")])
    question = source("question", text)
    with store.snapshot() as db:
        baseline = retrieve(db, question, RetrievalConfig())
        experiment = retrieve(db, question, RetrievalConfig(policy=ANCHOR_VERSION))
    assert experiment.bundles == baseline.bundles
    assert experiment.anchor_state == state
    assert experiment.anchor_seed_id is None


@pytest.mark.parametrize("policy", [VERSION, ANCHOR_VERSION])
def test_gold_diagnostics_cannot_change_retrieval_and_traces_the_cap(tmp_path, policy):
    recorded = source("recorded", "The concern was Alder Hall parking.")
    reason = source("reason", "The bus connection ends at five.", reply_to=recorded.id)
    noisier = replace(source("noise", "Another offer at Alder Hall?"), conversation_id="other")
    question = source("question", "Another offer at Alder Hall?")
    query = {
        "id": "query",
        "at": question.id,
        "groups": [{"id": "why", "any_of": [reason.id]}],
    }
    path = write_fixture(tmp_path / "paths.json", [recorded, reason, noisier, question], [query])
    config = RetrievalConfig(candidate_cap=1, top_k=1, policy=policy)
    plain = replay_fixture(path, config)[0]
    traced = replay_fixture(path, config, diagnostics=True)[0]
    support = traced.pop("gold_diagnostics")[0]["supporting_sources"][0]
    plain.pop("timings_ms")
    traced.pop("timings_ms")
    assert traced == plain
    assert support["indexed"]
    assert not support["direct_matches"]
    broad = [item for item in support["structural_paths"] if item["path"] == "broad"]
    assert any(item["rank"] == 2 and not item["within_cap"] for item in broad)
    assert support["stage"] == ("candidate_limit" if policy == VERSION else "included")


def test_replay_prevents_future_statistics_and_excludes_current_question(tmp_path):
    old = source("old", "Quince lemonade was unavailable.")
    first = source("first", "Where was the quince lemonade?")
    correction = source("correction", "Quince lemonade is back.", reply_to=old.id)
    second = source("second", "Is there quince lemonade now?")
    future = [source(f"future-{i}", "Quince lemonade quince lemonade.") for i in range(22)]
    query1 = {"id": "first", "at": "first", "groups": [{"id": "initial", "any_of": ["old"]}]}
    query2 = {
        "id": "second",
        "at": "second",
        "groups": [{"id": "corrected", "any_of": ["correction"]}],
    }
    fixture = tmp_path / "chronology.json"
    config = RetrievalConfig()
    prefix = replay_fixture(write_fixture(fixture, [old, first], [query1]), config)[0]
    rows = replay_fixture(
        write_fixture(fixture, [old, first, correction, second, *future], [query2, query1]), config
    )
    assert rows[0]["candidates"] == prefix["candidates"]
    assert rows[0]["context_json"] == prefix["context_json"]
    assert rows[0]["included_ids"] == ["old"]
    assert rows[0]["records_available"] == 1
    assert rows[1]["records_available"] == 3
    assert rows[1]["quality"]["missing_groups"] == []
    assert all(item["id"] != "second" for item in rows[1]["candidates"])
    assert any(item["id"] == "first" for item in rows[1]["candidates"])


def test_evaluation_labels_do_not_change_retrieval_or_assembly(tmp_path):
    records = [
        source("match", "Pear soda is available."),
        source("nearby", "The citrus supply has been delayed."),
        source("query", "Where is the pear soda?"),
    ]
    fixture = tmp_path / "labels.json"
    query = {"id": "query", "at": "query", "groups": [{"id": "group", "any_of": ["match"]}]}
    original = replay_fixture(write_fixture(fixture, records, [query]), RetrievalConfig())[0]
    changed_query = {
        **query,
        "groups": [{"id": "group", "any_of": ["nearby"]}],
        "irrelevant": ["match"],
    }
    changed = replay_fixture(write_fixture(fixture, records, [changed_query]), RetrievalConfig())[0]
    for key in original.keys() - {"quality", "timings_ms"}:
        assert original[key] == changed[key]
    assert original["quality"]["unlabelled_included"] == ["nearby"]
    assert original["quality"]["precision_on_included_labels"] is None
    assert changed["quality"]["explicitly_irrelevant_included"] == ["match"]
    assert changed["quality"]["precision_on_included_labels"] == 0.5


def test_immutable_ingestion_and_rebuild(tmp_path):
    store = MessageStore(tmp_path / "sources.sqlite3")
    saved = source("saved", "Original kumquat detail.", role="assistant")
    store.ingest([saved, saved])
    candidate = source("candidate", "New zucchini detail.")
    with pytest.raises(ValueError, match="Conflicting immutable source ID"):
        store.ingest([candidate, replace(saved, model="different-model")])
    with pytest.raises(ValueError, match="Conflicting immutable source ID"):
        store.ingest([replace(saved, text="Changed kumquat detail.")])
    assert store.messages(saved.conversation_id) == [saved]
    with store.snapshot() as db:
        before = generate_candidates(db, ("kumquat", "zucchini"), 5)[0]
    assert [row.source.message for row in before] == [saved]
    store.rebuild_index()
    with store.snapshot() as db:
        assert generate_candidates(db, ("kumquat", "zucchini"), 5)[0] == before


def test_exact_context_and_budget_scoring(tmp_path):
    proposal = source("proposal", "  A café shuttle pilot?\r\n\tMaybe. ☕ ", role="assistant")
    endorsement = source("endorsement", "Let's try it.", reply_to=proposal.id)
    question = source("question", "What shuttle option did I accept?")
    query = {
        "id": "bundle",
        "at": question.id,
        "groups": [
            {"id": "option", "any_of": [proposal.id]},
            {"id": "response", "any_of": [endorsement.id]},
        ],
    }
    fixture = write_fixture(tmp_path / "bundle.json", [proposal, endorsement, question], [query])
    config = RetrievalConfig(adjacency_radius=0)
    good = replay_fixture(fixture, config)[0]
    payload = good["context_json"]
    assert json.loads(payload) == {
        "question": asdict(question),
        "evidence": [asdict(proposal), asdict(endorsement)],
    }
    assert good["size"] == {
        "characters": len(payload),
        "utf8_bytes": len(payload.encode("utf-8")),
        "model_tokens": None,
    }
    assert good["expansion_links"] == [
        {"from": proposal.id, "to": endorsement.id, "reason": "explicit_reply"}
    ]
    assert good["quality"]["missing_groups"] == []
    limited = replay_fixture(fixture, replace(config, max_context_chars=len(payload) - 1))[0]
    assert limited["selected_ids"] == [proposal.id]
    assert limited["limits"]["budget_overflow"]
    assert limited["limits"]["budget_omitted_ids"] == [proposal.id, endorsement.id]
    assert limited["included_ids"] == []
    assert limited["quality"]["missing_groups"] == query["groups"]
    assert assemble(question, [], 1).over_budget


def test_fts_treats_operators_as_words_and_uses_stable_ties(tmp_path):
    store = MessageStore(tmp_path / "fts.sqlite3")
    store.ingest(
        [
            source("first", "AND OR NOT quoted"),
            source("second", "AND OR NOT quoted"),
            source("other", "This unrelated passage contains none of those."),
        ]
    )
    config = RetrievalConfig(candidate_cap=1, top_k=1)
    with store.snapshot() as db:
        result = retrieve(db, source("query", '"AND" OR NOT (quoted*): !!!'), config)
        assert result.terms == ("and", "or", "not", "quoted")
        assert result.candidate_cap_reached
        assert result.candidates[0].source.message.id == "first"
        assert (
            retrieve(db, source("punctuation", '... "!"'), config).empty_reason == "no_search_terms"
        )
        assert generate_candidates(db, ('literal" OR "*',), 2) == ([], False)
        with pytest.raises(ValueError, match="outside the retrieval index"):
            retrieve(db, source("first", "AND"), config)


@pytest.mark.parametrize("fails", [False, True])
def test_index_and_ingestion_obey_the_inference_guard(tmp_path, fails):
    store = MessageStore(tmp_path / "guard.sqlite3")
    question = source("live", "Evaluate this question.")
    extra = source("extra", "Searchable zucchini.")

    class FakeBackend:
        def complete(self, _messages):
            with pytest.raises(MemoryBlocked):
                store.ingest([extra])
            with pytest.raises(MemoryBlocked):
                store.rebuild_index()
            if fails:
                raise TimeoutError
            return Completion("fake-model", "stop", "Finished with kiwi.")

    if fails:
        with pytest.raises(CompletionUnknown):
            answer(store, FakeBackend(), question, [])
        reopened = MessageStore(store.path)
        with pytest.raises(MemoryBlocked):
            reopened.ingest([extra])
        with pytest.raises(MemoryBlocked):
            reopened.rebuild_index()
        with reopened.snapshot() as db:
            assert generate_candidates(db, ("zucchini", "kiwi"), 5)[0] == []
    else:
        answer(store, FakeBackend(), question, [])
        store.ingest([extra])
        with store.snapshot() as db:
            matches = generate_candidates(db, ("zucchini", "kiwi"), 5)[0]
        assert {match.source.message.text for match in matches} == {
            "Searchable zucchini.",
            "Finished with kiwi.",
        }


def test_cli_reports_a_miss_without_network_and_rejects_invalid_labels(
    tmp_path, monkeypatch, capsys
):
    fixtures = tmp_path / "fixtures"
    fixtures.mkdir()
    output = tmp_path / "reports"
    records = [source("history", "Mulberry"), source("query", "pistachio")]
    fixture = fixtures / "miss.json"
    query = {"id": "check", "at": "query", "groups": [{"id": "history", "any_of": ["history"]}]}
    write_fixture(fixture, records, [query])
    monkeypatch.setattr(
        "sys.argv",
        ["llm_memory_lab", "replay", "--fixtures", str(fixtures), "--output", str(output)],
    )

    def unexpected_client(*_args, **_kwargs):
        pytest.fail("Replay opened an HTTP client.")

    monkeypatch.setattr(httpx, "Client", unexpected_client)
    assert main() == 0
    assert "MISS miss/check: history" in capsys.readouterr().out
    assert json.loads((output / "replay.json").read_text(encoding="utf-8"))["aggregate"]["misses"]
    assert "Exact proposed context" in (output / "replay.md").read_text(encoding="utf-8")
    query["groups"][0]["any_of"] = ["query"]
    write_fixture(fixture, records, [query])
    assert main() == 1
    assert "non-historical labels" in capsys.readouterr().err
