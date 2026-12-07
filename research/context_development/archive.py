"""Reuse verified matched-capacity stock receipts and read-only indexed wordpieces."""

import json
from contextlib import closing
from importlib.resources import files
from pathlib import Path
from types import SimpleNamespace

from tokenizers import Tokenizer

from research.context_evidence_set.data import PRIOR
from research.context_interaction.audit import ArchivedVectors, readonly
from research.context_interaction.model import cards
from research.context_interaction.tokens import key, unpack
from research.context_repair.data import OUT as REPAIR
from research.context_selection.data import digest, read
from research.context_selection_phase2.train import frame_for
from research.context_selector.audit import archive_cases


class SourceTokens:
    def __init__(self, connection):
        expected = json.loads(files("llm_memory_lab").joinpath("minilm.json").read_text())
        path = Path(".model-cache/minilm/tokenizer.json")
        if digest(path) != expected["artifacts"]["tokenizer.json"]:
            raise ValueError("Archived tokenizer vocabulary changed")
        self.encoder = SimpleNamespace(tokenizer=Tokenizer.from_file(str(path)))
        self.connection = connection

    def packets(self, texts):
        keys = [key(t) for t in texts]
        objects = {}
        for i in range(0, len(keys), 400):
            group = keys[i : i + 400]
            bind = ",".join("?" for _ in group)
            objects.update(
                self.connection.execute(
                    f"SELECT id,packet FROM token_packets WHERE id IN ({bind})", group
                )
            )
        if not set(keys) <= objects.keys():
            raise ValueError("Frozen token packet inventory incomplete")
        return [unpack(objects[k]) for k in keys]


def replay(completed, *, include_tokens=True):
    cases = read(REPAIR / "archive-results.json")["cases"]
    expected = {r["id"]: r["stock_comparison"] for r in cases}
    with (
        closing(readonly(PRIOR / "regression-pooled.sqlite3")) as pooling,
        closing(readonly(PRIOR / "tokens.sqlite3")) as tokens,
    ):
        packets = SourceTokens(tokens) if include_tokens else None
        for c in archive_cases():
            if c["case_id"] in completed:
                continue
            f = frame_for(c, ArchivedVectors(pooling))
            stock = expected[c["case_id"]]
            if (
                c["stock"] != stock["character_stock"]
                or not set(stock["token_stock"]) <= f.ids.keys()
            ):
                raise ValueError("Archived comparison stock differs")
            bank = cards(packets, f.question, f.history, ("token",))["token"] if packets else None
            yield c, f, bank, c["stock"], stock["token_stock"]
