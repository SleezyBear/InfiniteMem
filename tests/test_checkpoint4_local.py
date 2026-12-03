"""Local benchmark tests using disposable histories and Set A calibration."""

import sys
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from checkpoint4_local.engine import request, verified_evidence, wire  # noqa: E402
from checkpoint4_local.evaluate import delivery_hash, panels, processed_batches  # noqa: E402
from checkpoint4_local.localio import Channel, Checkpoints, encode, hash_value, loads  # noqa: E402
from checkpoint4_local.population import Case, conversation_cases, profile_keys  # noqa: E402
from checkpoint4_run import cold_process, panel  # noqa: E402

from llm_memory_lab.checkpoint4_eval import POLICIES, Evidence  # noqa: E402
from llm_memory_lab.iteration8_threshold_eval import Labels  # noqa: E402
from llm_memory_lab.memory import Source, _serialize  # noqa: E402
from llm_memory_lab.store import Message  # noqa: E402


@pytest.fixture
def cal():
    path = Path("outputs/iteration9/selection.json")
    if not path.exists() or not Path(".model-cache/minilm/onnx/model_quint8_avx2.onnx").exists():
        pytest.skip("The pinned Set A calibration and local model are required for parity")
    return loads(path.read_bytes())["calibration"]["individual"]


def test_duplicate_and_nonfinite_wire_fields_are_rejected():
    for raw in (b'{"question":"x","question":"y"}', b'{"time":NaN}'):
        with pytest.raises(ValueError):
            loads(raw)


def test_profile_rules_select_ordered_components_and_growth():
    meta = {}
    for i in range(6):
        for length in (250, 2500, 25000):
            key = f"g{i}-{length}"
            meta[key] = ("synthetic", f"fam{i}", f"growth-{length}", False)
        meta[f"s{i}"] = ("synthetic", f"strict{i}", "base", True)
        meta[f"n{i}"] = ("nolima", f"doc{i}", "", False)
    for source in ("rumba", "lufy", "convomem"):
        for i, component in enumerate(("x", "x", "y", "z")):
            meta[f"{source}{i}"] = (source, component, "", False)
    roster = profile_keys(meta)
    assert len(roster) == 22 and roster == sorted(roster)
    assert {"g3-25000", "s1", "lufy0", "lufy2", "n1"} <= set(roster)
    assert not {"g4-25000", "s2", "lufy1", "lufy3", "n2"} & set(roster)


def test_conversation_scope_and_session_join_are_separate():
    messages = [
        Message("t0", "s0", "", "user", "early"),
        Message("t1", "s1", "", "user", "later"),
    ]
    queries = [
        SimpleNamespace(
            question=Message("q1", "query", "", "user", "what was later?"),
            scope=2,
            status="eligible",
            gold=["s1"],
        ),
        SimpleNamespace(
            question=Message("q0", "query", "", "user", "what was first?"),
            scope=1,
            status="eligible",
            gold=["s0"],
        ),
    ]
    dialogue = SimpleNamespace(
        dataset="rumba", messages=messages, sessions={"t0": "s0", "t1": "s1"}, queries=queries
    )
    early, late = conversation_cases(dialogue, ["q1", "q0"])
    assert early.messages == messages[:1] and late.messages == messages
    assert early.metadata()["groups"] == 1
    assert set(wire(early.messages, early.question)) == {"messages", "question"}
    assert b"later" not in encode(wire(early.messages, early.question))
    assert b"gold" not in encode(wire(early.messages, early.question))


@pytest.mark.parametrize("document", [False, True])
def test_real_panel_and_all_cold_policy_deliveries_match_on_disposable_cases(
    tmp_path, cal, document, monkeypatch
):
    role = "document" if document else "user"
    messages = [
        Message("first", "conv", "", role, "Our approved caf\u00e9 cabinet code is 45."),
        Message("second", "conv", "", role, "Use bay 4 for the spare key.", reply_to="first"),
        Message("third", "other", "", role, "A blue bicycle arrived on Tuesday."),
    ]
    question = Message("q", "query", "", "user", "Where is the caf\u00e9 cabinet's spare key?")
    source = "nolima" if document else "synthetic"
    case = Case(
        "opaque",
        source,
        messages,
        question,
        Labels([["second"]], dependencies=(("second", "first"),)),
    )
    scope = (source, "batch")
    population = SimpleNamespace(
        expected={scope: ("fixture-plan", ["opaque"])},
        meta={"opaque": (source, "component", "base", False)},
        batches=lambda pending: ((scope, (case,)) for _ in pending),
    )
    vault = Checkpoints(tmp_path, "example")
    send = Channel.send

    def label_free(channel, body):
        if "messages" in body:
            assert body.keys() == {"messages", "question"}
            request(body)
        return send(channel, body)

    monkeypatch.setattr(Channel, "send", label_free)
    with panel(tmp_path) as channel:
        panels(channel, vault, population, processed_batches(vault, population))
    assert not processed_batches(vault, population)
    stored = vault.load("batch", scope)["cases"]["opaque"]
    assert set(stored["judged"]) == set(POLICIES)
    for policy in POLICIES:
        profile = cold_process(
            {
                "document": document,
                "request": wire(messages, question),
                "policy": policy,
                "ingest_ends": [len(messages)],
                "store_size": len(messages),
            },
            tmp_path,
        )
        actual = verified_evidence(loads(encode(profile["evidence"])), case)
        assert delivery_hash(actual) == stored["evidence"][policy]
        bad = loads(encode(asdict(actual)))
        bad["packed"] = ["outside"]
        with pytest.raises(ValueError, match="scope"):
            verified_evidence(bad, case)


def test_labels_are_rejected_by_retrieval_schema():
    question = Message("q", "query", "", "user", "Question?")
    projection = wire([], question)
    with pytest.raises(ValueError, match="retrieval request"):
        request(projection | {"labels": {"expected": "answer"}})
    projection["question"]["expected"] = "answer"
    with pytest.raises(ValueError, match="message schema"):
        request(projection)


def test_atomic_checkpoint_is_write_once_and_detects_mismatch(tmp_path):
    checkpoint = Checkpoints(tmp_path, "fixture-run")
    key = ("example", "batch")
    record = {"outcomes": ["disposable"]}
    checkpoint.save("batch", key, record)
    assert Checkpoints(tmp_path, "fixture-run").load("batch", key) == record
    assert checkpoint.load("batch", "missing") is None
    with pytest.raises(ValueError, match="different run"):
        Checkpoints(tmp_path, "wrong-run").load("batch", key)
    with pytest.raises(FileExistsError):
        checkpoint.save("batch", key, {})
    assert checkpoint.load("batch", key) == record
    path = checkpoint.path("batch", key)
    path.write_bytes(path.read_bytes().replace(b"disposable", b"unexpected"))
    with pytest.raises(ValueError, match="corrupt"):
        checkpoint.load("batch", key)


def test_interrupted_local_run_resumes_only_missing_profiles(tmp_path, monkeypatch):
    from checkpoint4_local import evaluate as workflow

    question = Message("q", "query", "", "user", "Which bay?")
    msg = Message("one", "c", "", "user", "Bay 4.")
    case = Case("one", "synthetic", [msg], question, Labels([["one"]]))
    scope = ("synthetic", "batch")
    seen = []
    _, prompt = _serialize(question, {"one": Source(1, msg)})
    evidence = Evidence(("one",), ("one",), ("one",), len(prompt), len(prompt.encode()), 0, 1.0)
    payload = loads(encode(asdict(evidence)))
    baseline = {
        "meta": case.metadata(),
        "history": hash_value(wire(case.messages, question)),
        "evidence": dict.fromkeys(POLICIES, delivery_hash(evidence)),
        "judged": {
            n: {
                "seeds": 1,
                "pre": {"hits": [0], "sources": 1, "broken_dependencies": []},
                "packed": {
                    "hits": [0],
                    "sources": 1,
                    "chars": 25,
                    "broken_dependencies": [],
                    "irrelevant": 0,
                    "irrelevant_chars": 0,
                },
            }
            for n in POLICIES
        },
    }
    population = SimpleNamespace(
        expected={scope: ("fixture-plan", ["one"])},
        meta={"one": ("synthetic", "component", "base", False)},
        builds={"one": lambda: case},
        profile=["one"],
        profile_cases=lambda _keys: (),
    )

    from contextlib import nullcontext

    def panel_fixture(_channel, checkpoints, _population, _pending):
        seen.append("panel")
        checkpoints.save(
            "batch",
            scope,
            {
                "scope": scope,
                "plan": "fixture-plan",
                "order": ["one"],
                "cases": {"one": baseline},
                "peak_bytes": 1000000,
            },
        )

    run_profiles = workflow.profiles

    def measure(values, _scratch):
        assert values["request"] == wire(case.messages, question)
        if seen == ["panel", "production"]:
            raise EOFError("disposable interruption")
        seen.append(values["policy"])
        return {"evidence": payload.copy(), "milliseconds": 1.0, "peak_bytes": 1000000}

    def profiles_fixture(checkpoints, population, scratch):
        run_profiles(checkpoints, population, scratch, measure)

    rules = dict(
        historical_seal_sha256="original",
        reconstructed_seal_sha256="new",
        closure_sha256="closure",
        case_roster_sha256="cases",
    )
    monkeypatch.setattr(workflow, "preflight", lambda: ({}, rules))
    monkeypatch.setattr(workflow, "Population", lambda *_: population)
    monkeypatch.setattr(workflow, "PROFILE", hash_value(population.profile))
    monkeypatch.setattr(workflow, "adapter_pins", lambda: {})
    monkeypatch.setattr(workflow, "panel", lambda _: nullcontext())
    monkeypatch.setattr(workflow, "panels", panel_fixture)
    monkeypatch.setattr(workflow, "profiles", profiles_fixture)
    output = tmp_path / "aggregate.json"
    (tmp_path / ".pending-fixture").write_bytes(b"uncommitted")
    with pytest.raises(EOFError, match="disposable"):
        workflow.evaluate(tmp_path, "run")
    assert not output.exists()
    with pytest.raises(ValueError, match="already exists"):
        workflow.evaluate(tmp_path, "run")

    seen.append("resumed")
    workflow.evaluate(tmp_path, "resume")
    actual = loads(output.read_bytes())
    assert seen == ["panel", "production", "resumed", *POLICIES[1:]]
    assert actual["result"]["scope"] == {"cases": 1, "batches": 1, "outcomes": 4, "profile": 4}
    assert actual["result"]["totals"]["all"]["corrected"]["packed_hits"] == 1
    original = output.read_bytes()
    workflow.evaluate(tmp_path, "resume")
    assert original == output.read_bytes()


def test_cold_profile_replays_disposable_multi_question_ingestion(tmp_path, cal):
    from checkpoint4_local.engine import single, store_for

    from llm_memory_lab.checkpoint4_eval import retrieve_panel
    from llm_memory_lab.experimental import semantic_source_scores
    from llm_memory_lab.iteration8_runner import BatchEncoder, CachedModelBatches

    sentences = [
        "The blue bicycle arrived Tuesday. The spare is in cabinet four.",
        "The second brass key is in bay six behind the caf\u00e9.",
        "Our cabinet's spare key is taped behind the labelled drawer.",
        "The reserved key will move after the Wednesday maintenance check.",
        "A lawyer considered a new interpretation of a historical contract." * 5,
        "Last year's knitting circle used a wooden cabinet under the stairs.",
        "A truck brought twenty cases of peaches and apples to the orchard." * 2,
        "Where did I leave the spare key to the cabinet? It is near bay eleven.",
        "The fire drill starts when the large clock strikes twelve." * 3,
        "Dinner, repairs, potluck, exchange, storefront, and budget.",
    ]
    messages = [
        Message(str(i), "fixture", "", "user", sentences[i % len(sentences)] + f" Note number {i}.")
        for i in range(48)
    ]
    early = Message("q0", "q", "", "user", "When is the fire drill?")
    question = Message("q1", "q", "", "user", "Where is the cabinet spare key?")
    case = Case("fixture", "synthetic", messages, question, Labels([]))

    encoder = BatchEncoder(CachedModelBatches(), capacity=96)
    with store_for(tmp_path, False, encoder, 48) as store:
        store.ingest(messages[:19])
        retrieve_panel(store, early, cal)
        store.ingest(messages[19:])
        panel, _ = retrieve_panel(store, question, cal)
        with store.snapshot() as db:
            split_scores = list(semantic_source_scores(db, question.text, encoder))

    encoder = BatchEncoder(CachedModelBatches(), capacity=96)
    with store_for(tmp_path, False, encoder, 48) as store:
        store.ingest(messages)
        with store.snapshot() as db:
            whole_scores = list(semantic_source_scores(db, question.text, encoder))
        whole = single(store, question, cal, "corrected")
    assert whole_scores != split_scores
    assert delivery_hash(whole) != delivery_hash(panel["corrected"])

    projection = wire(messages, question)
    for policy in POLICIES:
        result = cold_process(
            {
                "document": False,
                "request": projection,
                "policy": policy,
                "ingest_ends": [19, 48],
                "store_size": 48,
            },
            tmp_path,
        )
        assert delivery_hash(verified_evidence(result["evidence"], case)) == delivery_hash(
            panel[policy]
        )


def test_profile_correction_only_accepts_exact_original_and_corrected_adapters(
    tmp_path, monkeypatch
):
    from checkpoint4_local import evaluate as workflow

    old = dict.fromkeys(workflow.PROFILE_FILES, "old") | {"unchanged.py": "stable"}
    new = dict.fromkeys(workflow.PROFILE_FILES, "new") | {"unchanged.py": "stable"}
    original = {"adapter": old, "freeze": "original"}
    proposed = {"adapter": new, "freeze": "original"}
    pin = hash_value(original)
    path = tmp_path / "correction.json"
    path.write_bytes(
        encode(
            {
                "original_run_sha256": pin,
                "original_adapter": old,
                "corrected_adapter": new,
            }
        )
    )
    monkeypatch.setattr(workflow, "CORRECTION", path)
    monkeypatch.setattr(workflow, "ORIGINAL_RUN", pin)
    assert workflow.resume_provenance(encode(original), proposed) == original
    with pytest.raises(ValueError, match="provenance"):
        workflow.resume_provenance(encode(original), proposed | {"freeze": "different"})
    with pytest.raises(ValueError, match="provenance"):
        workflow.resume_provenance(
            encode(original), proposed | {"adapter": new | {"unchanged.py": "modified"}}
        )
