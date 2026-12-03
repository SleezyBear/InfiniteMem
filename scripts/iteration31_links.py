"""Offline test of ingest-time cross-conversation links for Compression."""

import re
from collections import Counter, defaultdict
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from statistics import median
from time import perf_counter

from iteration22_perf import compression, parity

from llm_memory_lab.assembly import assemble_provenance, available_sources
from llm_memory_lab.external import write_json
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration9 import fixed, read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration10_experiment import peak
from llm_memory_lab.iteration12 import char_measure, judge_pack, paired
from llm_memory_lab.iteration13 import archive, pins
from llm_memory_lab.memory import STOP_WORDS, Expansion, Source

OUT = Path("outputs/iteration31")
REVIEW = Path("tests/fixtures/iteration20_links.json")
REVIEW19 = Path("tests/fixtures/iteration19_set_a_links.json")
CAP = 6000
MODES = ("overlap", "guarded")
RULES = {
    "update": r"\b(?:update|changed my mind|change of plans|instead|from now on|"
    r"cancelled|canceled|rescheduled|postponed|new (?:date|time|plan)|switched)\b",
    "reason": r"\b(?:because|due to|the reason)\b",
    "consequence": r"\b(?:as a result|consequently|which led to|that caused)\b",
    "clarification": r"\b(?:to clarify|I meant|to be clear|what I meant|correction)\b",
    "background": r"\b(?:for context|as background|previously mentioned|as we discussed)\b",
}
CUES = re.compile("|".join(f"(?P<{k}>{v})" for k, v in RULES.items()), re.I)
TOKEN = re.compile(r"[a-z][a-z0-9]{2,}", re.I)
STOP = STOP_WORDS | set(
    "about actually also after another before been being because change changed could does "
    "done doing earlier from going good great just like make made much need new now old "
    "only plan plans please really same should some something still take thanks that then "
    "think thing things time today tomorrow update want week well what which work yesterday".split()
)


def rank(key):
    return sha256(f"iteration31/{key}".encode()).hexdigest()


def terms(text):
    return [x for x in TOKEN.findall(text.lower()) if x not in STOP]


def connect(messages):
    """Use only the prefix already available at the time of each message."""
    index = defaultdict(list)
    seen = {}
    edges = defaultdict(list)
    for seq, msg in enumerate(messages, 1):
        words = terms(msg.text)
        pairs = set(zip(words, words[1:]))
        match = CUES.search(msg.text)
        if match and msg.role == "user":
            scores = Counter()
            shared = defaultdict(set)
            for word in set(words):
                # Common words carry little weight and never defeat rare referents.
                for prior in index[word]:
                    old, _ = seen[prior]
                    if old.conversation_id != msg.conversation_id and old.role == msg.role:
                        shared[prior].add(word)
                        scores[prior] += 1 / len(index[word])
            ordered = sorted(
                (p for p, terms in shared.items() if len(terms) >= 2), key=lambda p: (-scores[p], p)
            )
            if ordered:
                best = ordered[0]
                edge = (best, seq, match.lastgroup, sorted(shared[best]))
                edges["overlap"].append(edge)
                runner_up = scores[ordered[1]] if len(ordered) > 1 else 0
                if (
                    pairs & seen[best][1]
                    and scores[best] > runner_up
                    and scores[best] >= 1.5 * runner_up
                ):
                    edges["guarded"].append(edge)
        seen[seq] = msg, pairs
        for word in set(words):
            index[word].append(seq)
    return edges


def enhanced(bundles, pool, messages, edges):
    candidates = {s.sequence: s for s in pool.values()}
    owners = defaultdict(list)
    for b in bundles:
        for seq in (b.seed.sequence, *(x.source.sequence for x in b.expansions)):
            owners[seq].append(b.seed.sequence)
    additions = defaultdict(dict)
    partners = defaultdict(list)
    applied = []
    for older, newer, kind, terms in edges:
        if not (older in owners or newer in owners):
            continue
        applied.append((older, newer, kind, terms))
        for src, dst in ((older, newer), (newer, older)):
            if not owners.get(src):
                continue
            target = candidates.get(dst) or Source(dst, messages[dst - 1])
            anchor = owners[src][0]
            additions[anchor][dst] = Expansion(target, "cross_episode_candidate", {"kind": kind})
            partners[anchor].append(target.message.id)
    output = [
        replace(b, expansions=(*b.expansions, *additions[b.seed.sequence].values()))
        if additions[b.seed.sequence]
        else b
        for b in bundles
    ]
    order = []
    for b in bundles:
        order.append(("seed_exchange", b.seed.message.id))
        order.extend(("linked_context", k) for k in partners[b.seed.sequence])
    for phase, graph in (("structural", False), ("graph", True)):
        order.extend(
            (phase, e.source.message.id)
            for b in bundles
            for e in b.expansions
            if bool(e.evidence) == graph
        )
    return output, order, applied


def assess(messages, question, labels, base, channels, calibration, published, known):
    with open_store(OUT, None, len(messages)) as store:
        store.ingest(messages)
        with store.snapshot() as db:
            bundles, pool, _ = compression(db, question, channels, calibration)
    baseline = parity(bundles, pool, base, question, labels)
    baseline_eval = judge_pack(baseline, labels)
    before = {m.id for m in baseline.evidence}
    labelled_support = {
        messages[a - 1].id
        for a, b, kind, _ in known
        if kind in ("support", "antecedent", "explains", "reason")
    }
    negative_pairs = {frozenset((a, b)) for a, b, kind, _ in known if kind == "distinct"}
    positive_pairs = {frozenset((a, b)) for a, b, kind, _ in known if kind != "distinct"}
    gold = published.get("update") if published else None
    true_pair = (
        frozenset(g["seq"] for g in gold["gold"]) if gold and len(gold["gold"]) == 2 else None
    )
    exact = {m.id for m in messages if labels.sessions is None and labels.hits({m.id})}
    old_new = [g["id"] for g in gold["gold"]] if true_pair else []
    before_both = bool(old_new) and all(k in before for k in old_new)
    start = perf_counter()
    links = connect(messages)
    link_ms = (perf_counter() - start) * 1000
    results = {}
    for mode in MODES:
        start = perf_counter()
        new, priorities, applied = enhanced(bundles, pool, messages, links[mode])
        expanded = available_sources(new)
        after = (
            assemble_provenance(
                question,
                new,
                CAP,
                measure=char_measure(question, expanded),
                fallback_priority=priorities,
            )
            if applied
            else baseline
        )
        after_ids = {m.id for m in after.evidence}
        feasible = labels.hits(labels.support(s.message for s in expanded.values()))
        delta = paired(baseline_eval, judge_pack(after, labels))
        comparable = {frozenset((a, b)) for a, b, _, _ in links[mode]}
        results[mode] = delta | {
            "new_found": sorted(feasible - set(base["preparing"]["compress"]["pre"]["hits"])),
            "gain_already_found": sorted(
                set(delta["gained"])
                - set(feasible - set(base["preparing"]["compress"]["pre"]["hits"]))
            ),
            "known_positive_link": len(comparable & positive_pairs),
            "known_distinct_link": len(comparable & negative_pairs),
            "registered_change_link": bool(true_pair and true_pair in comparable),
            "both_delivered": bool(old_new) and all(k in after_ids for k in old_new),
            "later_delivered": bool(old_new) and old_new[-1] in after_ids,
            "support_gains": len((after_ids - before) & labelled_support),
            "support_losses": len((before - after_ids) & labelled_support),
            "explicit_irrelevant_added": len((after_ids - before) & labels.irrelevant),
            "unjudged_added": len(after_ids - before - exact - labelled_support - labels.irrelevant)
            if labels.sessions is None
            else None,
            "context_chars": after.characters,
            "links": len(links[mode]),
            "applied": [
                {
                    "older": a,
                    "newer": b,
                    "kind": kind,
                    "shared": words,
                    "old_text": messages[a - 1].text,
                    "new_text": messages[b - 1].text,
                    "reference_pair": bool(true_pair and true_pair == frozenset((a, b))),
                }
                for a, b, kind, words in applied
            ],
            "added_ms": (perf_counter() - start) * 1000,
        }
    return {k: base[k] for k in ("fold", "corpus", "family", "variant", "history")} | {
        "category": "change" if true_pair else "broader",
        "question": question.text,
        "before_both": before_both,
        "before_chars": baseline.characters,
        "links_ms": link_ms,
        "results": results,
    }


def main():
    OUT.mkdir(exist_ok=True)
    source = Path("outputs/iteration30/convomem.json")
    old = read(source)["rows"]
    changes = {r["family"]: r for r in old if r["category"] == "changing_evidence"}
    require(len(changes) == 111, "Expected all 111 existing change cases")
    manual = defaultdict(list)
    plan = defaultdict(set)
    for fixture in (REVIEW, REVIEW19):
        for row in read(fixture):
            key = row["family"], row["variant"]
            manual[key].extend(row["links"])
            plan[row["track"]].add(key)
    plan["convomem"].update((k, k) for k in changes)
    for fold in ("dev", "validation"):
        for topic in (
            "implicit_connection_evidence",
            "preference_evidence",
            "assistant_facts_evidence",
            "user_evidence",
        ):
            choices = sorted(
                (r["family"] for r in old if r["fold"] == fold and r["category"] == topic), key=rank
            )
            plan["convomem"].update((k, k) for k in choices[:4])
    protocol = {
        "code_sha256": digest(Path(__file__)),
        "source_sha256": digest(source),
        "evaluation_review_pins": {p.as_posix(): digest(p) for p in (REVIEW, REVIEW19)},
        "roster": {k: sorted(v) for k, v in plan.items()},
        "cap": CAP,
        "modes": MODES,
        "success": "Any arm needs at least five paired validation group gains, zero group, "
        "reviewed support or dependency losses, and a reviewed sample of at least "
        "ten proposed cross-episode links of which at least eight are correct. "
        "Manually reviewed links are evaluator-only.",
    }
    fixed(OUT / "links-protocol.json", protocol)
    _, data, catalogue, original, selection = load_inputs()
    frozen, _ = pins()
    output = []
    for track, keys in plan.items():
        for family, variant, messages, question, labels in histories(track, keys, data, catalogue):
            _, trace = read_control(track, family, variant, original["prior_criteria"])
            row = archive(track, family, variant, frozen)
            output.append(
                assess(
                    messages,
                    question,
                    labels,
                    row,
                    original_channels(trace),
                    selection["calibration"]["individual"],
                    changes.get(family),
                    manual[family, variant],
                )
            )
        print(track, len(output), flush=True)
    actual = {(r["family"], r["variant"]) for r in output}
    expected = set().union(*plan.values())
    require(actual == expected and len(output) == len(expected), "Incomplete relationship panel")
    write_json(
        OUT / "links-results.json",
        {
            "protocol_sha256": digest(OUT / "links-protocol.json"),
            "peak_bytes": peak(),
            "median_ingest_link_ms": median(r["links_ms"] for r in output),
            "rows": output,
        },
    )


if __name__ == "__main__":
    main()
