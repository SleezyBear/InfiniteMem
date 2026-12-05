"""Protect prefix-only search, text corroboration and abstention."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from iteration33_links import ConnectionReplay  # noqa: E402

from llm_memory_lab.derived import SpanVector  # noqa: E402
from llm_memory_lab.iteration8_runner import open_store  # noqa: E402
from llm_memory_lab.store import Message  # noqa: E402


class ConstantEncoder:
    signature = "constant-fixture"
    dimensions = 1

    def __init__(self):
        self.encoded = []

    def encode(self, texts):
        self.encoded.extend(texts)
        return [[SpanVector(0, len(text), bytes(4))] for text in texts]

    def cosine(self, query, vectors):
        return [1.0] * len(vectors)


def replay(tmp_path, records):
    encoder = ConstantEncoder()
    runner = ConnectionReplay(encoder)
    results = []
    with open_store(tmp_path, encoder, len(records)) as store:
        for i, (episode, text) in enumerate(records, 1):
            with store._write() as db:
                message = Message(str(i), episode, "", "user", text)
                store._append(db, message)
                results.append(runner.update(db, i, message))
    assert encoder.encoded == [text for _, text in records]
    return results


def test_two_distinct_source_details_are_required(tmp_path):
    results = replay(
        tmp_path,
        [
            ("a", "The committee picked the Northgate Robotics Expo for our display."),
            ("a", "The display opens at 11:30 am."),
            ("b", "We are getting ready for the Northgate Robotics Expo."),
            ("b", "The display still opens at 11:30 am."),
            ("b", "The new banners are ready."),
        ],
    )
    assert [r[0] is not None for r in results] == [False, False, False, True, False]
    edge, _, work, _ = results[3]
    assert edge["evidence"] == [2, 4, 1, 3]
    assert work["bm25_searches"] == work["semantic_searches"] == work["reused_probes"] == 1


def test_repeated_name_does_not_count_twice_or_see_later_turn(tmp_path):
    results = replay(
        tmp_path,
        [
            ("a", "I am planning a display for the Northgate Robotics Expo."),
            ("a", "The Northgate Robotics Expo will accept our display."),
            ("b", "I have another idea for the Northgate Robotics Expo."),
            ("b", "The Northgate Robotics Expo is coming up."),
            ("b", "Our new display will open at 11:30 am."),
        ],
    )
    assert all(result[0] is None for result in results)


def test_tied_competing_experiences_are_left_unconfirmed(tmp_path):
    results = replay(
        tmp_path,
        [
            ("a", "The Northgate Robotics Expo opens this afternoon."),
            ("a", "The afternoon session starts at 11:30 am."),
            ("b", "The science museum opens this afternoon."),
            ("c", "What should we bring for the Northgate Robotics Expo?"),
            ("c", "The afternoon session starts at 11:30 am, I think."),
        ],
    )
    assert all(result[0] is None for result in results)
    assert results[-1][1] == "search_did_not_converge"
