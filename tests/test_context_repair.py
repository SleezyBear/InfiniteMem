from types import SimpleNamespace

import numpy as np

from llm_memory_lab.store import Message
from research.context_repair.repair import repair


def test_add_only_keeps_stock_and_packs_dependency_as_one_unit():
    frame = SimpleNamespace(
        ids={"stock": 0, "answer": 1, "support": 2, "other": 3},
        history=[Message(k, "c", "", "user", k) for k in ("stock", "answer", "support", "other")],
    )

    def actions(selected, **_):
        if 1 in selected:
            return [1.0, 5.0, 1.0, 0.0, 4.0]
        return [1.0, 5.0, 1.0, 0.0, 2.0]

    evidence = SimpleNamespace(
        frame=frame,
        actions=actions,
        units=[{0}, {1, 2}, {2}, {3}],
        model=SimpleNamespace(
            residual=True, step=SimpleNamespace(forward=lambda x: (np.asarray(x)[:, None], None))
        ),
    )
    proposals = SimpleNamespace(evidence=evidence, originals=frozenset(range(4)))
    too_small = repair(proposals, ["stock"], len, 2, contextual=False)
    enough = repair(proposals, ["stock"], len, 3, contextual=False)
    assert too_small["ids"] == ["stock"]
    assert enough["ids"] == ["stock", "answer", "support"]
    assert enough["trace"][0]["added"] == ["answer", "support"]
    assert enough["trace"][0]["marginal_cost"] == 2
