import numpy as np
import pytest

from llm_memory_lab.store import Message
from research.context_interaction.model import role_signals
from research.context_selection_phase2.model import DIM, Frame


@pytest.mark.parametrize("name", ["Fixture", "Second"])
def test_named_model_uses_the_same_match_for_all_native_names(name):
    original = Message("entry", "room", "", "assistant", "The collection opens in April.",
                       model=name)
    assert role_signals(f"When did {name} say the collection opens?", "", original)[2]


def test_query_anchors_keep_the_user_supplied_task_words():
    question = Message("query", "room", "", "user", "What changed in the pizza order?")
    frame = Frame(question, [], np.empty((0, DIM), dtype="f"),
                  np.zeros((1, DIM), dtype="f"), [])
    assert frame.query_anchors == frame.words
    assert {"pizza", "order"} <= frame.query_anchors
