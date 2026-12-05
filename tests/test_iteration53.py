"""Verify the experimental serializer and exact capacity accounting."""

import sys
from pathlib import Path

from llm_memory_lab.memory import Bundle, Source
from llm_memory_lab.store import Message

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from iteration53_wire import Wire, compact, extension, rehydrate  # noqa: E402


def message(identity, conversation, text, timestamp="", role="user", model=None, reply_to=None):
    return Message(identity, conversation, timestamp, role, text, model, reply_to)


def test_lossless_shared_fields_and_guard():
    question = message("question", "q", "Quel jour?")
    records = [
        message("full-user-id", "first-source", 'こんにちは \nquote: " café', "2024-02-29"),
        message(
            "full-assistant-id",
            "first-source",
            "yes",
            "2024-02-29",
            "assistant",
            "original-model",
            "full-user-id",
        ),
        message("another-user-id", "different-source", "hello", reply_to="not-discovered"),
    ]
    pool = {m.id: Source(i, m) for i, m in enumerate(records, 1)}
    wire = Wire(question, pool, {"full-user-id": "Álice"})
    document, private = wire.render(pool, True)
    assert rehydrate(document, private) == records
    assert document["verified_speakers_by_turn"] == {"Álice": [1]}
    assert len(document["timestamps"]) == 2
    assert document["messages"][1][-1] == 1
    assert document["messages"][2][-1] == "outside pool"
    encoded = compact(document)
    assert wire.measure(pool, True) == (len(encoded), len(encoded.encode()))
    assert "original-model" not in encoded


def test_reclaimed_space_protects_existing_sources_and_requires_reply_parent():
    q = message("q", "q", "What happened?")
    first = Source(1, message("keep", "a", "I retained this."))
    missing_parent = Source(2, message("reply", "a", "At 6 pm.", reply_to="missing"))
    short = Source(3, message("additional", "b", "I also moved it."))
    too_long = Source(4, message("large", "a", "A" * 6000))
    pool = {s.message.id: s for s in [first, missing_parent, short, too_long]}
    bundles = [Bundle(s, (), ()) for s in (missing_parent, short, first, too_long)]
    assert extension(Wire(q, pool), bundles, {"keep"}) == {"keep", "additional"}
