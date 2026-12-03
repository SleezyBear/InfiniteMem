"""Custodian-only projection of pinned original sources into disposable case objects."""

from collections import defaultdict
from dataclasses import dataclass
from functools import partial
from pathlib import Path

from llm_memory_lab.checkpoint4_inventory import DOCUMENT, ROOT, expected_receipts, inventory
from llm_memory_lab.external_data import opaque, pinned_file
from llm_memory_lab.iteration8 import digest, materialize, read
from llm_memory_lab.iteration8_checkpoint2 import adapt_synthetic
from llm_memory_lab.iteration8_continue import (
    SEED,
    arithmetic_representatives,
    generated_history,
    serial_hash,
    workload,
)
from llm_memory_lab.iteration8_convomem import build
from llm_memory_lab.iteration8_existing import dialogue_batches
from llm_memory_lab.iteration8_nolima import Specification, load_sources
from llm_memory_lab.iteration8_nolima import materialize as document_history
from llm_memory_lab.iteration8_population import families
from llm_memory_lab.iteration8_standalone import generate
from llm_memory_lab.iteration8_threshold_eval import Labels
from llm_memory_lab.iteration10 import PINS


@dataclass(frozen=True)
class Case:
    key: str
    source: str
    messages: list
    question: object
    labels: Labels
    strict: bool = False
    growth: bool = False

    def metadata(self):
        ids = {m.id for m in self.messages}
        supports = ids
        if self.labels.sessions is not None:
            supports = {self.labels.sessions[key] for key in ids}
        check(
            len(ids) == len(self.messages)
            and all(g and set(g) <= supports for g in self.labels.groups)
            and (self.labels.irrelevant | self.labels.optional) <= ids
            and all(set(p) <= ids for p in self.labels.dependencies)
            and (not self.strict or not self.labels.groups)
            and (not self.growth or len(ids) == 25000)
        )
        return dict(
            source=self.source,
            strict=self.strict,
            growth25000=self.growth,
            groups=len(self.labels.groups),
        )


def check(condition):
    if not condition:
        raise ValueError("Registered case projection differs")


def synthetic(row, variant, builder, strict):
    messages, question, labels = adapt_synthetic(row, variant, builder)
    return Case(
        opaque(SEED, row["id"], variant),
        "synthetic",
        messages,
        question,
        labels,
        strict,
        variant == "growth-25000",
    )


def conversation_cases(dialogue, eligible):
    found = {c.question.id: c for c in dialogue.queries if c.status == "eligible"}
    check(found.keys() == set(eligible))
    for key in sorted(eligible, key=lambda key: (found[key].scope, key)):
        item = found[key]
        check(0 < item.scope <= len(dialogue.messages))
        messages = dialogue.messages[: item.scope]
        sessions = dialogue.sessions if dialogue.dataset == "rumba" else None
        labels = Labels([[gold] for gold in sorted(item.gold)], sessions=sessions)
        yield Case(key, dialogue.dataset, messages, item.question, labels)


def profile_keys(meta):
    """Select the registered profile without consulting retrieval or evaluation results."""
    growth, strict, external = defaultdict(dict), {}, defaultdict(dict)
    docs = []
    for key, (source, family, variant, credited) in meta.items():
        if source == "synthetic":
            if variant.startswith("growth-"):
                growth[family][variant] = key
            if credited and variant == "base":
                strict[family] = key
        elif source == "nolima":
            docs.append(key)
        else:
            existing = external[source].get(family, key)
            external[source][family] = min(key, existing)
    variants = ("growth-250", "growth-2500", "growth-25000")
    selected = [
        growth[family][v]
        for family in sorted(k for k, group in growth.items() if set(variants) <= group.keys())[:4]
        for v in variants
    ]
    selected.extend(strict[key] for key in sorted(strict)[:2])
    for source in ("rumba", "lufy", "convomem"):
        selected.extend(sorted(external[source].values())[:2])
    selected.extend(sorted(docs)[:2])
    check(len(selected) == len(set(selected)) == 22)
    return sorted(selected)


class Population:
    def __init__(self, approval, freeze):
        actual = inventory()
        check(
            actual["plans"] == freeze["population_pins"]
            and actual["cases"]["B"] == freeze["eligible_cases"]
            and actual["sealed_roster_sha256"] == approval["case_roster_sha256"]
            and actual["closure_sha256"] == approval["closure_sha256"]
            and actual["regenerated_seal"] == approval["reconstructed_seal_sha256"]
            and sum(actual["sealed_pairs"].values()) == 5406
        )
        paths = [ROOT / name for name in (*PINS, DOCUMENT)]
        hashes = [digest(path) for path in paths]
        check(dict(zip((*PINS, DOCUMENT), hashes, strict=True)) == actual["plans"])
        plans = [read(path) for path in paths]
        self.expected, _, _, _ = expected_receipts(plans, hashes)
        self.starter, self.generated, self.standalone, self.dialogue, self.convo, self.doc = plans
        self.meta, self.builds = {}, {}
        self.register_synthetic()
        self.register_external()
        joined = [key for _, keys in self.expected.values() for key in keys]
        check(
            len(self.expected) == 5406
            and len(joined) == len(set(joined)) == 6457
            and self.meta.keys() == set(joined)
            and sum(m[3] for m in self.meta.values()) == 326
            and sum(m[2] == "growth-25000" for m in self.meta.values()) == 51
        )
        self.profile = profile_keys(self.meta)

    def register_synthetic(self):
        from llm_memory_lab import iteration8

        canonical = Path("outputs/setup/source-e53d398/tests/fixtures/iteration8/scenarios.jsonl")
        scenario = iteration8.SCENARIOS
        if digest(scenario) != self.starter["scenario_sha256"]:
            check(digest(canonical) == self.starter["scenario_sha256"])
            iteration8.SCENARIOS = canonical
        try:
            generated = {"B": families("B")}
            strict = arithmetic_representatives(generated["B"])
            for row, variants, composed in workload("B", generated, self.starter):
                family = row["id"]
                registered = (
                    self.generated["append"][family]
                    if composed
                    else self.starter["families"][family]
                )
                check(registered["set"] == "B" and variants == list(registered["instances"]))
                if composed:
                    check(serial_hash(row) == registered["spec_sha256"])
                builder = generated_history if composed else materialize
                credit = family in strict if composed else not row["groups"]
                for variant in variants:
                    key = opaque(SEED, family, variant)
                    strict_base = credit and variant == "base"
                    self.meta[key] = ("synthetic", family, variant, strict_base)
                    self.builds[key] = partial(synthetic, row, variant, builder, strict_base)
        finally:
            iteration8.SCENARIOS = scenario

        rows = generate("B")
        check({row["id"]: serial_hash(row) for row in rows} == self.standalone["families"]["B"])
        for row in rows:
            key = row["id"]
            self.meta[key] = ("synthetic", key, "base", True)
            self.builds[key] = partial(self.standalone_case, row)

    @staticmethod
    def standalone_case(row):
        messages, question, labels = adapt_synthetic(row, "base", materialize)
        return Case(row["id"], "synthetic", messages, question, labels, True)

    def register_external(self):
        for (track, group), (_, keys) in self.expected.items():
            if track == "conversational":
                row = self.dialogue["assignments"][group]
                for key in keys:
                    self.meta[key] = (row["source"], row["component"], "", False)
        for row in self.convo["assignments"]["B"]:
            self.meta[row["key"]] = ("convomem", row["component"], "", False)
        self.releases, self.backgrounds, pins = load_sources()
        check(pins == self.doc["pins"])
        for key, row in self.doc["instances"].items():
            specification = Specification(**{k: v for k, v in row.items() if k != "family"})
            check(specification.identity == key and specification.family == row["family"])
            self.meta[key] = ("nolima", row["family"], "", False)
            self.builds[key] = partial(self.document_case, specification)

    def document_case(self, specification):
        messages, question, gold = document_history(specification, self.releases, self.backgrounds)
        return Case(specification.identity, "nolima", messages, question, Labels([[gold]]))

    def batches(self, pending):
        for scope in sorted(pending):
            track, key = scope
            if track not in ("conversational", "convomem"):
                yield scope, (self.builds[key](),)
        yield from self.dialogues({k for track, k in pending if track == "conversational"})
        yield from self.conversations({k for track, k in pending if track == "convomem"})

    def dialogues(self, pending):
        if not pending:
            return
        sources = [
            pinned_file(d, f)
            for d, f in (("rumba", "rumba-en.jsonl"), ("lufy", "turns.jsonl"), ("lufy", "qa.jsonl"))
        ]
        check([pin for _, pin in sources] == self.dialogue["pins"])
        found = set()
        for dialogue in dialogue_batches(*(path for path, _ in sources), pending):
            scope = ("conversational", dialogue.identity)
            check(dialogue.dataset == self.dialogue["assignments"][dialogue.identity]["source"])
            check(dialogue.identity not in found)
            found.add(dialogue.identity)
            yield scope, conversation_cases(dialogue, self.expected[scope][1])
        check(found == pending)

    def conversations(self, pending):
        grouped = defaultdict(list)
        for case in self.convo["assignments"]["B"]:
            if case["key"] in pending:
                grouped[case["persona"], case["source"]].append(case)
        for (persona, source), cases in sorted(grouped.items()):
            filler = self.convo["filler"][persona]
            for name in (filler, source):
                check(digest(Path(name)) == self.convo["files"][name])
            pool = read(Path(filler))["evidence_items"][:8]
            fillers = [c for row in pool for c in row["conversations"] if c["messages"]]
            rows = read(Path(source))["evidence_items"]
            for case in cases:
                messages, question, groups = build(case, rows[case["row"]], fillers)
                key = case["key"]
                yield (
                    ("convomem", key),
                    (Case(key, "convomem", messages, question, Labels(groups)),),
                )

    def profile_cases(self, keys):
        for scope, cases in self.batches(
            {scope for scope, (_, members) in self.expected.items() if keys.intersection(members)}
        ):
            cases = list(cases)
            ends = []
            for case in cases:
                count = len(case.messages)
                if count and (not ends or count != ends[-1]):
                    ends.append(count)
                if case.key in keys:
                    yield case, tuple(ends), len(cases[-1].messages)
