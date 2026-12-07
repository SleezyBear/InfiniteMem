"""Answer-grounded evidence facets for LoCoMo QA.

The annotated evidence list mixes direct answer turns with supporting or
redundant turns.  Each answer item defines one required facet; evidence turns
are assigned to the facet they best support, and turns that support no answer
item are recorded as optional context.  The live selector never sees the answer
or these assignments.
"""

import argparse
import json
import re
from collections import defaultdict

from research.context_development.data import OUT
from research.context_development.locomo import load
from research.context_development.semantic_features import SemanticFeatures
from research.context_selection.data import write
from research.context_selection.engine import tokens

SPLIT = re.compile(r"\s*(?:,|;|\band\b)\s*", re.I)


def answer_items(answer):
    text = str(answer).strip().strip('"')
    parts = [part.strip(" .\"'") for part in SPLIT.split(text) if part.strip(" .\"'")]
    if len(parts) <= 1:
        return [text] if text else []
    return parts


def case_groups(qa, history, semantic):
    evidence = [f"locomo:{qa['_sample']}:{d}" for d in qa.get("evidence", ())]
    evidence = [e for e in evidence if e in history]
    if not evidence:
        return None, "no_evidence"
    items = answer_items(qa.get("answer", ""))
    if not items:
        return [evidence], "alternatives"
    texts = {
        e: " ".join(
            filter(None, [history[e].get("text"), history[e].get("blip_caption")])
        )
        for e in evidence
    }
    groups = []
    for item in items:
        item_tokens = tokens(item)
        scored = []
        for e in evidence:
            overlap = len(item_tokens & tokens(texts[e])) / max(1, len(item_tokens))
            semantic.ensure([item, texts[e]])
            cosine = float(semantic.vector(item) @ semantic.vector(texts[e]))
            scored.append((0.5 * overlap + 0.5 * cosine, overlap, e))
        scored.sort(reverse=True)
        if not scored:
            return None, "empty"
        best_score, overlap, best = scored[0]
        if overlap <= 0 and best_score < 0.25:
            return [evidence], "fallback"
        group = [
            e
            for score, ov, e in scored
            if (ov > 0 or score >= 0.35) and score >= best_score - 0.03
        ]
        groups.append(group or [best])
    # Collapse identical groups and require at least one facet.
    unique = []
    for group in groups:
        if set(group) not in [set(g) for g in unique]:
            unique.append(group)
    return unique, ("facets" if len(unique) > 1 else "single")


def convert(cases, semantic):
    result = []
    status = defaultdict(int)
    for case in cases:
        sample = case["family"]
        history = {m["id"]: m for m in case["history"]}
        groups, kind = case_groups({**case.get("qa_raw", {}), "_sample": sample}, history, semantic)
        if groups is None:
            status[kind] += 1
            continue
        status[kind] += 1
        result.append(case | {"groups": groups, "evidence_semantics": kind})
    return result, dict(status)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=("development", "independent"))
    args = parser.parse_args()
    source = OUT / f"locomo-{args.split}.json"
    cases = json.loads(source.read_text(encoding="utf-8"))
    semantic = SemanticFeatures(OUT / "diagnostics" / "locomo-semantic.npz")
    # Reattach the original QA object is unnecessary: answer and evidence are not
    # stored on the case.  Rebuild from the released source instead.
    data = load()
    qa_by_id = {}
    for conversation in data:
        for index, qa in enumerate(conversation.get("qa", ())):
            qa_by_id[f"locomo:{conversation['sample_id']}:q{index}"] = {
                **qa,
                "_sample": conversation["sample_id"],
            }
    enriched = []
    for case in cases:
        qa = qa_by_id.get(case["case_id"])
        if not qa:
            continue
        history = {m["id"]: m for m in case["history"]}
        groups, kind = case_groups(qa, history, semantic)
        if groups is None:
            continue
        enriched.append(case | {"groups": groups, "evidence_semantics": kind})
    semantic.save()
    write(OUT / f"locomo-{args.split}-facets.json", enriched)
    counts = defaultdict(int)
    for case in enriched:
        counts[case["evidence_semantics"]] += 1
    write(
        OUT / f"locomo-{args.split}-facets-receipt.json",
        {"cases": len(enriched), "kinds": dict(counts), "answering_calls": 0},
    )
    print(args.split, len(enriched), dict(counts), flush=True)


if __name__ == "__main__":
    main()
