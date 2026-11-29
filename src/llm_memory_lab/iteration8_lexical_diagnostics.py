"""Recover group identities only where frozen A lexical receipts give partial counts."""

from pathlib import Path
from tempfile import TemporaryDirectory

from .assembly import assemble_provenance
from .external import write_json
from .external_data import ExternalStore, pinned_file
from .iteration8 import read
from .iteration8_continue import PREVIOUS
from .iteration8_existing import dialogue_batches
from .iteration8_external import POLICIES
from .iteration8_threshold_eval import Labels
from .replay import retrieve_trace


def reconcile(root, plan):
    required = {}
    for key, unit in plan["assignments"].items():
        if unit["set"] != "A":
            continue
        baseline = read(PREVIOUS / "conversational/external" / unit["source"] / f"{key}.json")
        for query, strategies in baseline["questions"].items():
            for policy, record in strategies.items():
                packed = record["assembly"]["provenance-v1"]
                if 0 < packed["hit"] < packed["gold"]:
                    required.setdefault(key, {}).setdefault(query, {})[policy] = packed
    pinned = [
        pinned_file("rumba", "rumba-en.jsonl"),
        pinned_file("lufy", "turns.jsonl"),
        pinned_file("lufy", "qa.jsonl"),
    ]
    if [pin for _, pin in pinned] != plan["pins"]:
        raise ValueError("Lexical reconciliation source pins differ.")
    found = {}
    for dialogue in dialogue_batches(*(p for p, _ in pinned), required):
        expected = required[dialogue.identity]
        cases = [case for case in dialogue.queries if case.question.id in expected]
        if {case.question.id for case in cases} != expected.keys():
            raise ValueError("Expected query identities differ from the release.")
        with TemporaryDirectory(dir=root) as scratch:
            store = ExternalStore(Path(scratch) / "lexical.sqlite3")
            cursor = 0
            for case in sorted(cases, key=lambda item: item.scope):
                if cursor < case.scope:
                    store.ingest(dialogue.messages[cursor : case.scope])
                    cursor = case.scope
                labels = Labels(
                    [[s] for s in sorted(case.gold)],
                    sessions=dialogue.sessions if dialogue.dataset == "rumba" else None,
                )
                identity = case.question.id
                found[identity] = {}
                for name, archived in expected[identity].items():
                    bundles = []
                    _, whole = retrieve_trace(
                        store, case.question, POLICIES[name], bundle_capture=bundles
                    )
                    packed = assemble_provenance(case.question, bundles, 6000, baseline=whole)
                    hits = labels.hits(labels.support(packed.evidence))
                    if (len(hits), packed.characters, len(packed.evidence)) != (
                        archived["hit"],
                        archived["chars"],
                        archived["sources"],
                    ):
                        raise ValueError("Reconstructed lexical support differs from its receipt.")
                    found[identity][name] = sorted(hits)
    if len(found) != sum(len(cases) for cases in required.values()):
        raise ValueError("Some partial lexical receipts could not be reconciled.")
    write_json(root / "lexical-group-reconciliation.json", found)
    print(
        f"Reconciled {len(found)} partial A queries and {sum(map(len, found.values()))} policies."
    )
