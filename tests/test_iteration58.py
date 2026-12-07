"""Check immediate fallback and readable representation on disposable originals."""

import sys
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import iteration53_wire  # noqa: E402
import iteration58_packing as packing  # noqa: E402
from iteration53_wire import Wire, extension  # noqa: E402
from iteration58_wire import check_refined, refined  # noqa: E402

from llm_memory_lab.memory import Bundle, Expansion, Source  # noqa: E402
from llm_memory_lab.store import Message  # noqa: E402


def test_failed_bundle_offers_intact_seed_and_reply_before_next_bundle(monkeypatch):
    def message(key, text, reply=None):
        return Message(key, "a", "2025-01-01", "user", text, reply_to=reply)

    items = [
        message("kept", "Already delivered."),
        message("parent", "The person was Ava."),
        message("seed", "I told her I liked tea. ☕", "parent"),
        message("optional", "Other topic. " * 50),
        message("later", "Another competing chat. " * 4),
    ]
    pool = {m.id: Source(i, m) for i, m in enumerate(items, 1)}
    wire = Wire(message("query", "What did I tell Ava?"), pool)
    bundles = [
        Bundle(pool["seed"], (Expansion(pool["optional"], "adjacent"),), ()),
        Bundle(pool["later"], (), ()),
    ]
    base = {"kept"}
    # Use the exact byte boundary of the later bundle to isolate the byte guard.
    byte_limit = wire.measure(base | {"later"})[1]
    monkeypatch.setattr(packing, "BYTE_CAP", byte_limit)
    monkeypatch.setattr(iteration53_wire, "BYTE_CAP", byte_limit)
    assert packing.pack(wire, bundles, base, immediate=False) == base | {"later"}
    assert packing.pack(wire, bundles, base, immediate=True) == base | {"parent", "seed"}
    assert extension(wire, bundles, base) == base | {"later"}


def test_refined_format_preserves_interleaved_conversations_and_reply_provenance():
    originals = [
        Message("opaque_a", "opaque_conversation_x", "2025-01-01", "user", "A quoted “fact”\n"),
        Message("opaque_b", "opaque_conversation_y", "2025-01-02", "user", "Separate source."),
        Message("opaque_c", "opaque_conversation_x", "2025-01-03", "assistant", "Reply.", "model",
                "opaque_a"),
        Message("opaque_d", "opaque_conversation_x", "2025-01-04", "user", "After another turn.",
                reply_to="outside"),
    ]
    originals = list(map(asdict, originals))
    speakers = {"opaque_a": "Ava"}
    doc = refined("What happened?", originals, speakers)
    check_refined(doc, originals, speakers)
    assert [x["conversation"] for x in doc["history"]] == [1, 2, 1]
    assert doc["history"][0]["messages"][0]["verified speaker"] == "Ava"
    assert doc["history"][2]["messages"][0]["reply_to"] == 1
    assert doc["history"][2]["messages"][1]["reply_to"] == "outside context"
    assert "opaque_" not in str(doc)
