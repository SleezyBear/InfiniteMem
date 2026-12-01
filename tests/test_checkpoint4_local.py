"""Checkpoint 4 local custody tests. Inputs are disposable or Set A calibration only."""

import os
import sys
from dataclasses import asdict
from multiprocessing.connection import Client, Pipe
from pathlib import Path
from queue import Queue
from threading import Thread
from types import SimpleNamespace
from uuid import uuid4

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from checkpoint4_local.custodian import delivery_hash, panels, processed_batches  # noqa: E402
from checkpoint4_local.engine import cold, panel_stream, verified_evidence, wire  # noqa: E402
from checkpoint4_local.localio import (  # noqa: E402
    Channel,
    Vault,
    accept_pipe,
    encode,
    identity,
    loads,
)
from checkpoint4_local.population import Case, conversation_cases, profile_keys  # noqa: E402

from llm_memory_lab.checkpoint4_eval import POLICIES  # noqa: E402
from llm_memory_lab.iteration8_threshold_eval import Labels  # noqa: E402
from llm_memory_lab.store import Message  # noqa: E402


class MemoryVault:
    """Use only in fixture tests where Windows does not expose a user DPAPI profile."""

    def __init__(self):
        self.rows = {}

    def save(self, kind, key, value):
        index = kind, encode(key)
        assert index not in self.rows
        self.rows[index] = encode(value)

    def load(self, kind, key):
        raw = self.rows.get((kind, encode(key)))
        return None if raw is None else loads(raw)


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
    tmp_path, cal, document
):
    role = "document" if document else "user"
    messages = [
        Message("first", "conv", "", role, "Our approved café cabinet code is 45."),
        Message("second", "conv", "", role, "Use bay 4 for the spare key.", reply_to="first"),
        Message("third", "other", "", role, "A blue bicycle arrived on Tuesday."),
    ]
    question = Message("q", "query", "", "user", "Where is the café cabinet's spare key?")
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
    vault = MemoryVault()
    left, right = Pipe()
    errors = Queue()

    def retrieval():
        try:
            panel_stream(Channel(right), cal, tmp_path)
        except BaseException as error:
            errors.put(error)
            right.close()

    worker = Thread(target=retrieval, daemon=True)
    worker.start()
    try:
        panels(Channel(left), vault, population, processed_batches(vault, population))
    finally:
        left.close()
        worker.join(10)
    assert errors.empty() and not worker.is_alive()
    assert not processed_batches(vault, population)
    stored = vault.load("batch", scope)["cases"]["opaque"]
    assert set(stored["judged"]) == set(POLICIES)
    for policy in POLICIES:
        profile = cold(
            {"document": document, "request": wire(messages, question), "policy": policy},
            cal,
            tmp_path,
        )
        actual = verified_evidence(loads(encode(profile["evidence"])), case)
        assert delivery_hash(actual) == stored["evidence"][policy]
        bad = loads(encode(asdict(actual)))
        bad["packed"] = ["outside"]
        with pytest.raises(ValueError, match="scope"):
            verified_evidence(bad, case)


@pytest.mark.skipif(os.name != "nt", reason="Windows local-safeguard fixtures")
def test_named_pipe_authenticated_round_trip():
    name = r"\\.\pipe\InfiniteMem-C4-fixture-" + uuid4().hex
    sids = [identity()[1], "S-1-5-18"]
    secret = os.urandom(32)
    errors = Queue()

    def server():
        try:
            with accept_pipe(name, sids, secret) as conn:
                channel = Channel(conn)
                assert channel.receive() == {"fixture": True}
                channel.send({"ok": True})
        except BaseException as error:
            errors.put(error)

    worker = Thread(target=server, daemon=True)
    worker.start()
    # The pipe creation and the client are on different threads. Wait for the local pipe.
    import _winapi
    from time import sleep

    for _ in range(100):
        try:
            _winapi.WaitNamedPipe(name, 100)
            break
        except FileNotFoundError:
            if not errors.empty():
                raise errors.get()
            sleep(0.01)
    with Client(name, "AF_PIPE", authkey=secret) as conn:
        channel = Channel(conn)
        channel.send({"fixture": True})
        assert channel.receive() == {"ok": True}
    worker.join(5)
    assert not worker.is_alive() and errors.empty()


@pytest.mark.skipif(os.name != "nt", reason="Windows DPAPI fixture")
def test_dpapi_atomic_checkpoint_authenticates_context_and_tampering(tmp_path):
    vault = Vault(tmp_path, "approved-fixture")
    record = {"private": "disposable evidence", "batch": ["fixture"]}
    try:
        vault.save("batch", "one", record)
    except FileNotFoundError:
        if os.environ.get("CHECKPOINT4_REQUIRE_DPAPI") == "1":
            raise
        pytest.skip("the sandboxed Windows token has no accessible DPAPI user-profile store")
    path = vault.path("batch", "one")
    raw = path.read_bytes()
    assert record["private"].encode() not in raw
    assert vault.load("batch", "one") == record
    with pytest.raises(OSError):
        Vault(tmp_path, "different-run").load("batch", "one")
    with pytest.raises(FileExistsError):
        vault.save("batch", "one", {"replacement": True})
    path.write_bytes(raw[:-12] + bytes([raw[-12] ^ 128]) + raw[-11:])
    with pytest.raises(OSError):
        vault.load("batch", "one")
