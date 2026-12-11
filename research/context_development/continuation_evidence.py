"""Learn which immediate conversation continuations supply omitted evidence."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from llm_memory_lab.store import Message
from research.context_interaction.model import Network
from research.context_repair.tools.token_cache import CachedCapacity
from research.context_selection.data import digest, read, write
from research.context_selection_phase2.model import Frame, facets
from research.context_selector.audit import archive_cases
from research.context_selector.data import witnesses

from .attribution import competing_accounts
from .claim_preservation import retains_claims
from .data import OUT
from .episode_evidence import (
    ANAPHOR,
    ELLIPTICAL,
    FIRSTHAND,
    REPLY_ELLIPSIS,
    episode_units,
    fit_episode,
)
from .evaluate_evidence_state import compare, input_paths, summarize
from .experienced_activity import activity_units, requested_activities
from .explicit_fact_evidence import fact_units
from .fixture_eval import arm_meter
from .location_evidence import location_units
from .retention import AttributedRetentionView, RetentionView
from .selector import Model
from .semantic_completion import complete as complete_semantic
from .semantic_evidence import evidence_speakers, explicit_support, incorporate
from .semantic_features import SemanticFeatures
from .semantic_reconciliation import bind_ordinal, reconcile


def adjacent_turns(history, selected):
    session_last = {}
    arcs = []
    for message in history:
        prior = session_last.get(message.conversation_id)
        session_last[message.conversation_id] = message
        if prior is None or prior.role == message.role:
            continue
        if prior.id in selected and message.id not in selected:
            arcs.append((prior.id, message.id, 1))
        elif message.id in selected and prior.id not in selected:
            arcs.append((message.id, prior.id, -1))
    return arcs


def comparison(view, selected, anchor, candidate, direction):
    messages = view.frame.history
    prior, new = messages[anchor], messages[candidate]
    stated = view.frame.source_words[candidate] & view.question_words
    anchor_words = view.frame.source_words[anchor] & view.question_words
    both = view.frame.source_words[anchor] & view.frame.source_words[candidate]
    neighbor = view.frame.vec[anchor] @ view.frame.vec[candidate]
    isolated = view.row(candidate, selected | {candidate}, selected)
    interaction = np.asarray([
        direction, view.similarity[anchor], neighbor,
        len(stated - anchor_words), len(anchor_words - stated), len(stated & anchor_words),
        np.log1p(len(both)), bool(ANAPHOR.search(prior.text)), bool(ANAPHOR.search(new.text)),
        bool(ELLIPTICAL.search(prior.text)), bool(ELLIPTICAL.search(new.text)),
        "?" in prior.text, "?" in new.text, bool(FIRSTHAND.search(new.text)),
        view.frame.question.text.casefold().startswith(("why ", "where ", "when ", "how ")),
    ], dtype="f")
    return np.concatenate((isolated, interaction))


def frames(paths, records, capacity, *, include_scopes=False):
    case_path, semantic_path = paths
    entries = archive_cases() if case_path is None else read(case_path)
    cases = {r["case_id"]: r for r in entries}
    semantic = SemanticFeatures(semantic_path)
    for row in records:
        if row["policy"] not in {"personal-repack", "episode-repairs"}:
            continue
        case = cases[row["id"]]
        originals = tuple(Message(**m) for m in case["history"])
        delivered = set(row["selected"])
        offered = adjacent_turns(originals, delivered)
        question = Message(**case["question"])
        scopes = (location_units(question.text, originals, delivered)
                  + fact_units(question.text, originals, delivered)) if include_scopes else []
        activity = []
        if include_scopes and requested_activities(question.text):
            routed_ids = set(row["pool"])
            routed = [m for m in originals if m.id in routed_ids]
            activity = activity_units(question.text, routed, delivered)
        region = set(row["pool"]) | {j for _, j, _ in offered}
        region.update(i for _, unit in scopes for i in unit)
        source_by_id = {m.id: m for m in originals}
        pending = list(region)
        while pending:
            parent = source_by_id[pending.pop()].reply_to
            if parent in source_by_id and parent not in region:
                region.add(parent)
                pending.append(parent)
        history = [m for m in originals if m.id in region]
        phrases = facets(question.text)
        frame = Frame(question, history, semantic.matrix([m.text for m in history]),
                      semantic.matrix([question.text, *phrases]), phrases)
        view = RetentionView(frame, semantic)
        selected = frozenset(frame.ids[i] for i in row["selected"])
        count, limit = arm_meter(frame, capacity, row["arm"])
        choices = [(frame.ids[i], frame.ids[j], direction) for i, j, direction in offered]
        groups = [frozenset(frame.ids[i] for i in w) for w in witnesses(case) if w <= region]
        yield (case, row, view, selected, choices, groups, count, limit, scopes, activity,
               originals, semantic)


def training(records):
    for case, row, view, selected, candidates, groups, *_ in records:
        if not groups:
            continue
        before = max(len(g & selected) / len(g) for g in groups)
        known = frozenset.union(*groups)
        allowed_negatives = set(case.get("distractors", ()))
        for anchor, candidate, direction in candidates:
            original = view.frame.history[candidate].id
            after = max(len(g & (selected | {candidate})) / len(g) for g in groups)
            gain = after > before
            observed = row["complete"] or original in allowed_negatives or candidate in known
            if observed or gain:
                yield row["id"], comparison(view, selected, anchor, candidate, direction), gain


def fit(rows):
    items = defaultdict(list)
    for identity, value, label in rows:
        items[identity].append((value, label))
    x, y, weights, comparisons = [], [], [], []
    for examples in items.values():
        start = len(x)
        classes = Counter(flag for _, flag in examples)
        positives = [start + i for i, (_, label) in enumerate(examples) if label]
        negatives = [start + i for i, (_, label) in enumerate(examples) if not label]
        comparisons.extend((i, j) for i in positives for j in negatives[:18])
        for features, flag in examples:
            x.append(features)
            y.append(flag)
            weights.append(1 / classes[flag])
    data = np.asarray(x, dtype="f")
    model = Network.create(data, 1, 916, hidden=20)
    model.fit(data, np.asarray(y, dtype="f")[:, None], 150, np.asarray(weights, dtype="f"),
              match=comparisons)
    return Model(model), {"rows": len(x), "positive": sum(y), "pairs": len(comparisons)}


def preserve(view, incumbent, packed, removal):
    removed = incumbent - packed
    if removal is not None and removed:
        rows = np.stack([view.row(i, incumbent, packed) for i in sorted(removed)])
        loss = removal.network.forward(rows)[0][:, 0]
        # A second-stage expansion uses a conservative retention decision. Require
        # odds of preserving the incumbent evidence of at least two to one.
        if np.any(loss > -np.log(2.0)):
            return incumbent
    return packed


def select(view, incumbent, choices, count, limit, model, removal=None, *, scopes=(),
           protected=frozenset()):
    frame = view.frame
    if scopes:
        _, ids = max(scopes, key=lambda proposal: proposal[0])
        group = protected | frame.closure(frame.ids[i] for i in ids)
        scoped = preserve(view, incumbent, fit_episode(view, incumbent, group, count, limit),
                          removal)
        if scoped != incumbent:
            return scoped
    if not choices:
        return incumbent
    inputs = np.stack([comparison(view, incumbent, *option) for option in choices])
    predictions = model.network.forward(inputs)[0][:, 0]
    candidate = int(np.argmax(predictions))
    if predictions[candidate] <= 0:
        return incumbent
    anchor, adjunct, _ = choices[candidate]
    group = protected | frame.closure((anchor, adjunct))
    packed = fit_episode(view, incumbent, group, count, limit)
    # The learned adjacent-turn score measures a relation. Replacing an original
    # also requires that the added source independently support the question.
    if any(view.similarity[i] > view.similarity[adjunct] for i in incumbent - packed):
        return incumbent
    return preserve(view, incumbent, packed, removal)


def preserve_activity(view, incumbent, protected, activity, count, limit, removal, attributed,
                      originals, semantic):
    frame = view.frame
    _, ids = activity[0]
    required = protected | frame.closure(frame.ids[i] for i in ids)
    trial = fit_episode(view, incumbent, required, count, limit)
    retained = preserve(view, incumbent, trial, removal)
    if retained != incumbent or attributed is None:
        return retained
    sessions = defaultdict(list)
    for message in originals:
        sessions[message.conversation_id].append(message.id)
    owned = AttributedRetentionView(frame, semantic, sessions, originals, first_person=True)
    owned.actor = np.asarray([1 if m.role == "user" else -1 for m in frame.history], dtype="f")
    required |= frame.closure(i for i in incumbent if owned.actor[i] > 0)
    for _ in range(3):
        trial = fit_episode(owned, incumbent, required, count, limit)
        if trial == incumbent:
            break
        removed = sorted(incumbent - trial)
        if not removed:
            return trial
        rows = np.stack([owned.row(i, incumbent, trial) for i in removed])
        risk = attributed.network.forward(rows)[0][:, 0]
        blocked = {i for i, value in zip(removed, risk, strict=True) if value >= 0}
        if not blocked:
            return trial
        required |= frame.closure(blocked)
    return incumbent


def select_with_semantic(view, incumbent, choices, count, limit, model, removal, alternative,
                         originals, stock, *, scopes=(), activity=(), attributed=None,
                         semantic=None, routed_semantic=None, routed_semantic_mode="residual",
                         fitted=None, heads=None, direct_inputs_only=False):
    binding = evidence_speakers(view.frame, originals)
    explicit = explicit_support(view.frame, incumbent, binding)
    frame = view.frame
    reconcile_fitted = (
        routed_semantic is not None and routed_semantic_mode == "fitted-reconciliation"
    )
    replies = frozenset()
    if reconcile_fitted:
        replies = frame.closure(
            i for unit, features, _, _ in episode_units(
                frame, originals, semantic, reply_ellipsis=REPLY_ELLIPSIS,
            )
            if features["antecedent"] and unit <= incumbent
            for i in unit
        )
    recovered = incumbent - stock
    repaired_ids = {frame.history[i].id for i in recovered}
    retained_ids = {frame.history[i].id for i in incumbent}
    neighbors = (frame.ids[nearby] for _, nearby, _ in adjacent_turns(originals, repaired_ids)
                 if nearby in retained_ids)
    protected = explicit | recovered | frame.closure(neighbors) | replies
    selected = incumbent
    if activity:
        selected = preserve_activity(view, incumbent, protected, activity, count, limit, removal,
                                     attributed, originals, semantic)
    if selected == incumbent:
        selected = select(view, incumbent, choices, count, limit, model, removal, scopes=scopes,
                          protected=protected)
    # An alternate scorer may fill another gap while retaining the originals that
    # previous evidence checks deliberately recovered from outside the stock context.
    protected |= selected - stock
    for _, ids in (*scopes, *activity):
        group = frozenset(view.frame.ids[i] for i in ids)
        if group <= selected and group & protected:
            protected |= group
    if direct_inputs_only and reconcile_fitted:
        # The remaining operations can only add routed candidates, the existing
        # alternative context and reply ancestors. If all are already routed,
        # changing the fitted context cannot change the direct model's inputs.
        possible = frame.closure(incumbent | selected | protected | alternative | stock
                                 | routed_semantic)
        if possible <= routed_semantic:
            return selected, None
    revised = incorporate(view, selected, alternative, count, limit, removal, protected, binding)
    if routed_semantic is not None:
        proposal_mode = "fitted-retention" if reconcile_fitted else routed_semantic_mode
        trial = complete_semantic(
            view, selected, revised, routed_semantic, count, limit, removal, protected, binding,
            proposal_mode=proposal_mode, originals=originals, fitted=fitted,
        )
        if reconcile_fitted:
            semantic_additions = frame.closure(trial - selected)
            reconciled = reconcile(
                view, trial, routed_semantic, count, limit, removal, protected,
                bind_ordinal(frame, originals, binding), fitted, heads,
            )
            # Decline a conflicting exchange without redirecting it to another cut.
            if semantic_additions <= reconciled:
                trial = reconciled
        if retains_claims(frame, incumbent, trial):
            revised = trial
    competitors = competing_accounts(frame.question.text, frame.history, revised, revised - stock,
                                     originals)
    if competitors:
        filtered = frozenset(i for i in revised if frame.closure((i,)).isdisjoint(competitors))
        revised = filtered if count(filtered) <= limit else incumbent
    if not replies <= revised or not retains_claims(frame, incumbent, revised):
        return incumbent, incumbent
    return selected, revised


def input_records(board, receipt):
    if board == "realtalk-exposed":
        doc = read(receipt)
        if doc.get("passed") is not False:
            raise ValueError("REALTALK must be exposed before replay")
        paths = receipt.with_suffix(".cases.json"), receipt.with_suffix(".semantic.npz")
        return paths, doc["records"]
    if board == "realtalk-episode-exposed":
        original = OUT / "takeover-realtalk-independent.json"
        doc = read(receipt)
        if read(original).get("passed") is not False or digest(original) != doc["reference_sha256"]:
            raise ValueError("Expected a replay of the registered exposed REALTALK result")
        paths = original.with_suffix(".cases.json"), original.with_suffix(".semantic.npz")
        return paths, doc["boards"]["realtalk-exposed"]["records"]
    if board == "archive":
        paths = None, OUT / "diagnostics/semantic-test.npz"
        return paths, read(receipt)["boards"][board]["records"]
    cases, _, semantic, *_ = input_paths(OUT, board)
    return (cases, semantic), read(receipt)["boards"][board]["records"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", nargs=2, action="append", metavar=("BOARD", "RECEIPT"),
                        required=True)
    parser.add_argument("--model", type=Path)
    parser.add_argument("--removal-model", type=Path)
    parser.add_argument("--attributed", type=Path)
    parser.add_argument("--case", nargs="+")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output path")
    capacity = CachedCapacity()
    inputs = {board: input_records(board, Path(f)) for board, f in args.input}
    if args.case:
        wanted = set(args.case)
        inputs = {board: (paths, [r for r in records if r["id"] in wanted])
                  for board, (paths, records) in inputs.items()}
        if {r["id"] for _, records in inputs.values() for r in records} != wanted:
            parser.error("A requested case could not be found in the registered inputs")
    paths = [Path(file) for _, file in args.input]
    paths.extend(p for resolved, _ in inputs.values() for p in resolved
                 if p is not None and p.exists())
    if args.removal_model is not None:
        paths.append(args.removal_model)
    if args.attributed is not None:
        paths.append(args.attributed)
    paths.append(Path(__file__))
    pins = {str(p): digest(p) for p in paths}
    if args.model is None:
        model, stats = fit(item for paths, rows in inputs.values()
                           for item in training(frames(paths, rows, capacity)))
        weights = args.output.with_suffix(".npz")
        model.save(weights)
        write(args.output, {"fit": stats, "weight_sha256": digest(weights), "inputs": pins,
                            "answering_calls": 0})
        print(stats, flush=True)
        return
    model = Model.load(args.model)
    removal = Model.load(args.removal_model) if args.removal_model is not None else None
    attributed = Model.load(args.attributed) if args.attributed is not None else None
    boards = {}
    for board, (paths, records) in inputs.items():
        outcome = [r for r in records if r["policy"] not in {"personal-repack", "episode-repairs"}]
        alternatives = {(r["id"], r["arm"]): r["selected"] for r in outcome
                        if r["policy"] == "semantic"}
        prepared = frames(paths, records, capacity, include_scopes=True)
        for (case, row, view, incumbent, offers, _, count, limit, scopes, activity,
             originals, semantic) in prepared:
            if removal is not None:
                ids = alternatives[row["id"], row["arm"]]
                candidate = frozenset(view.frame.ids[i] for i in ids)
                stock = frozenset(view.frame.ids[i] for i in row["stock"])
                _, selected = select_with_semantic(
                    view, incumbent, offers, count, limit, model, removal, candidate, originals,
                    stock, scopes=scopes, activity=activity, attributed=attributed,
                    semantic=semantic,
                )
            else:
                selected = select(view, incumbent, offers, count, limit, model, scopes=scopes)
            scored = compare(case, row["arm"], "continuation", view.frame, selected,
                             row["stock"], count, limit, capacity)
            outcome.append(scored | {
                "incumbent_complete": row["complete"],
                "outside_routed_originals": sorted(set(scored["selected"]) - set(row["pool"])),
            })
        summary = summarize(outcome)
        boards[board] = {"summary": summary, "records": outcome}
        print(board, json.dumps({k: v for k, v in summary.items() if k.endswith(":continuation")}),
              flush=True)
    write(args.output, {"boards": boards, "inputs": pins, "answering_calls": 0,
                        "model_sha256": digest(args.model)})


if __name__ == "__main__":
    main()
