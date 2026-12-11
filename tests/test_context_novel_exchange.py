from types import SimpleNamespace

import numpy as np

from research.context_development.novel_exchange import exchange, learned_exchange


class View:
    frame = SimpleNamespace(closure=lambda ids: frozenset(ids))

    def proposal_order(self, candidates, _):
        return sorted(candidates)

    def replacements(self, selected):
        return {i: selected - {i} for i in sorted(selected)}

    def additions(self, i, _):
        return np.asarray([{0: -4, 1: -2, 2: 1, 3: -1}[i]], dtype="f")


def test_exchange_preserves_delivered_stock_while_replacing_a_selector_addition():
    model = SimpleNamespace(forward=lambda items: (items,))
    for policy in (exchange, learned_exchange):
        selected, metadata = policy(View(), frozenset({0, 1}), {2, 3}, {0}, len, 2, model)
        assert selected == {0, 2}
        assert metadata["novel_exchanges"] == 1
