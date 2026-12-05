"""Regression checks for the offline explicit reference experiment."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import iteration35_reference as reference  # noqa: E402

from llm_memory_lab.iteration8_runner import open_store  # noqa: E402
from llm_memory_lab.store import Message  # noqa: E402


def turn(key, episode, text, role="user", reply=None):
    return Message(key, episode, "", role, text, reply_to=reply)


def decision(tmp_path, previous, current):
    with open_store(tmp_path, None, 20) as store:
        store.ingest(previous)
        with store._write() as db:
            store._append(db, current)
            return reference.match_reference(db, len(previous) + 1, current)


def test_named_cancellation_finds_one_original_in_one_search(tmp_path, monkeypatch):
    real = reference.query_matches
    calls = []

    def query(*args, **kwargs):
        calls.append(args[1])
        return real(*args, **kwargs)

    monkeypatch.setattr(reference, "query_matches", query)
    result, status, searched, _ = decision(
        tmp_path,
        [turn("a", "x", "Book the Northgate Robotics Expo appointment for Saturday at 11 AM.")],
        turn("b", "y", "Cancel the Northgate Robotics Expo appointment at 11 AM."),
    )
    assert status == "linked" and searched
    assert (result["older"], result["newer"]) == (1, 2)
    assert len(calls) == 1


def test_recurring_similar_experiences_leave_the_reference_unconfirmed(tmp_path):
    old = [
        turn("a", "x", "Book the Northgate Robotics Expo appointment for this Saturday."),
        turn("b", "y", "Book the Northgate Robotics Expo appointment for next Friday."),
    ]
    current = turn("c", "z", "Cancel the Northgate Robotics Expo appointment.")
    result, status, searched, _ = decision(tmp_path, old, current)
    assert result is None and status == "competing_conversations" and searched


def test_existing_reply_is_already_enough_for_the_nearby_reference(tmp_path):
    old = turn("a", "x", "Book my appointment for the Northgate Robotics Expo.")
    current = turn("b", "x", "Cancel the Northgate Robotics Expo appointment.", reply="a")
    result, status, searched, _ = decision(tmp_path, [old], current)
    assert result is None and status == "existing_reply" and not searched


def test_one_connected_original_can_supply_a_work_order_identifier(tmp_path):
    old = [
        turn("a", "x", "Work order AX412 is scheduled for a server diagnostic."),
        turn("b", "y", "Ready to log the status of work order AX412.", "assistant"),
    ]
    current = turn("c", "y", "Update the work order. It is completed.")
    result, status, searched, _ = decision(tmp_path, old, current)
    assert status == "linked" and searched
    assert (result["older"], result["carrier"], result["newer"]) == (1, 2, 3)


def test_changed_value_does_not_become_a_lookup_for_future_or_different_records(tmp_path):
    old = [
        turn("a", "x", "The Pine Valley Festival appointment is at 7 AM."),
        turn("b", "y", "The work order has a diagnostic code FV742."),
    ]
    current = turn("c", "z", "Move the Pine Valley Festival appointment from 7 AM to 6 PM.")
    result, status, searched, _ = decision(tmp_path, old, current)
    assert status == "linked" and searched and result["older"] == 1
    assert "6 pm" not in result["literals"]
