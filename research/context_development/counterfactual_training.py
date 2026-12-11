"""Run the matched direct-selection learning curve without production integration."""

import argparse
from collections import Counter, OrderedDict, defaultdict
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import perf_counter, process_time

import numpy as np
import psutil

from llm_memory_lab.store import Message
from research.context_selection.data import digest, read

from .counterfactual_data import DESTINATION, key, write_new
from .counterfactual_student import (
    FLOAT_SHA256,
    DirectNecessity,
    LinguisticBackbone,
    change_loss,
    set_loss,
    sigmoid,
)

ARMS = ("conventional", "counterfactual")
STAGES = (1000, 2000, 4000)
PAIR_WEIGHT = 0.4
SEED = 27961


def planned_cases(cases, comparisons):
    """Interleave families and preserve real pairs in the smaller data stages."""
    grouped = defaultdict(list)
    edges = defaultdict(list)
    by_id = {row["case_id"]: row for row in cases}
    for row in cases:
        grouped[row["family"]].append(row)
    for edge in comparisons:
        left, right = (by_id[edge[part]] for part in ("left", "right"))
        if left["family"] != right["family"]:
            raise ValueError("A comparison crossed source families")
        edges[left["family"]].append(edge)
    groups = sorted(grouped, key=key)
    families = []
    for family in groups:
        remaining = {row["case_id"] for row in grouped[family]}
        units = []
        for edge in sorted(edges[family], key=lambda p: key(p["type"], p["left"], p["right"])):
            left, right = edge["left"], edge["right"]
            if left in remaining and right in remaining:
                units.append((left, right))
                remaining.difference_update((left, right))
        units.extend((identity,) for identity in sorted(remaining, key=key))
        families.append(units)
    return [
        by_id[identity]
        for depth in range(max(map(len, families)))
        for group in families if depth < len(group)
        for identity in group[depth]
    ]


def extend_with_support(core, data, supplement):
    """Keep the 2,000-request stage intact and extend with verified dependencies."""
    registered = core[:2000]
    present = {row["case_id"] for row in registered}
    support_cases = {row["case_id"]: row for row in supplement["cases"]}
    added = []
    paired = sorted(supplement["pairs"], key=lambda edge: key(edge["left"], edge["right"]))
    for edge in paired:
        missing = [identity for identity in (edge["left"], edge["right"])
                   if identity not in present]
        if len(added) + len(missing) > 1000:
            continue
        added.extend(support_cases[identity] for identity in missing)
        present.update(missing)
    tail = [row for row in core[2000:] if row["case_id"] not in present]
    selected = [*registered, *added, *tail][:4000]
    all_edges = [*data["pairs"], *supplement["pairs"]]
    if len(selected) != 4000 or len({r["case_id"] for r in selected}) != 4000:
        raise ValueError("The support-enriched stage must contain 4,000 unique requests")
    return selected, all_edges


def material_signature(row):
    """Collapse rewordings of the same information need on the same originals."""
    history = tuple(m["id"] for m in row["history"])
    choices = tuple(sorted(tuple(sorted(ids)) for ids in row["accepted_selections"]))
    if row["status"] == "no_history_needed":
        current = " ".join(row["question"]["text"].casefold().split())
    else:
        current = ""
    return history, choices, current


def distinct_schedule(core, comparisons, prefix_ids=(), supplement=None):
    """Use materially distinct tasks and preserve valid aligned comparisons."""
    additions = supplement["cases"] if supplement else []
    extras = supplement["pairs"] if supplement else []
    rows = {row["case_id"]: row for row in [*core, *additions]}
    order = [*(rows[identity] for identity in prefix_ids), *additions, *core]
    representative = {}
    aliases = {}
    for row in order:
        signature = material_signature(row)
        canonical = representative.setdefault(signature, row)
        aliases[row["case_id"]] = canonical
    edge_map = {}
    for edge in [*comparisons, *extras]:
        left, right = aliases[edge["left"]], aliases[edge["right"]]
        if left["case_id"] == right["case_id"]:
            continue
        if edge["type"].startswith("same_question") and (
            left["question"]["text"] != right["question"]["text"]
        ):
            # Preserve the exact intervention rather than silently treating
            # a rephrased endpoint as a same-question history contrast.
            continue
        pair_key = left["case_id"], right["case_id"], edge["type"]
        edge_map[pair_key] = edge | {"left": pair_key[0], "right": pair_key[1]}
    return list(representative.values()), list(edge_map.values())


def batches(rows, edges, epoch):
    """Use the same examples, pairs and batches for both training arms."""
    rng = np.random.default_rng(SEED + epoch)
    remaining = {row["case_id"] for row in rows}
    paired = []
    for where in rng.permutation(len(edges)):
        edge = edges[where]
        left, right = edge["left"], edge["right"]
        if left in remaining and right in remaining:
            remaining.difference_update((left, right))
            paired.append((left, right, edge))
    items = paired + [(identity, None, None) for identity in sorted(remaining)]
    return [items[i] for i in rng.permutation(len(items))]


class Adam:
    def __init__(self, weights):
        self.first = {name: np.zeros_like(value) for name, value in weights.items()}
        self.second = {name: np.zeros_like(value) for name, value in weights.items()}
        self.steps = 0

    def step(self, weights, gradients, count):
        self.steps += 1
        norm = np.sqrt(sum(np.square(item / count).sum() for item in gradients.values()))
        scale = min(1, 5 / max(norm, 1e-8)) / count
        for name, parameter in weights.items():
            delta = gradients[name] * scale
            first, second = self.first[name], self.second[name]
            first *= 0.9
            first += 0.1 * delta
            second *= 0.999
            second += 0.001 * delta**2
            rate = 0.001 if name.startswith("native_") else 0.002
            parameter -= (
                rate * first / (1 - 0.9**self.steps)
                / (np.sqrt(second / (1 - 0.999**self.steps)) + 1e-8)
            )
            if not np.isfinite(parameter).all():
                raise FloatingPointError(f"The optimizer made a nonfinite weight in {name}")

    def save(self, path):
        with path.open("xb") as handle:
            np.savez(
                handle,
                updates=np.asarray(self.steps),
                **{f"first_{name}": value for name, value in self.first.items()},
                **{f"second_{name}": value for name, value in self.second.items()},
            )
        return digest(path)

    def restore(self, path, expected):
        if digest(path) != expected:
            raise ValueError("The saved optimizer state changed")
        with np.load(path, allow_pickle=False) as snapshot:
            self.steps = int(snapshot["updates"].item())
            for slot in ("first", "second"):
                for name, value in getattr(self, slot).items():
                    stored = snapshot[f"{slot}_{name}"]
                    if stored.shape != value.shape or not np.isfinite(stored).all():
                        raise ValueError("Unexpected optimizer state")
                    value[...] = stored


class FeatureCache:
    """Persist exact frozen activations without caching labels or predictions."""

    def __init__(self, encoder, directory, memory_limit=0, *, use_disk=True):
        self.encoder = encoder
        self.directory = directory
        self.memory_limit = memory_limit
        self.use_disk = use_disk
        self.memory = OrderedDict()
        self.cached_bytes = 0
        if use_disk:
            directory.mkdir(exist_ok=True)

    def features(self, question, history):
        identity = key(FLOAT_SHA256, str(self.encoder.window), question.id)
        if getattr(self.encoder, "request_metadata", False):
            identity = key(identity, str(self.encoder.request_metadata), question.conversation_id,
                           question.reply_to or "")
        if identity in self.memory:
            result = self.memory[identity]
            self.memory.move_to_end(identity)
            return result
        place = self.directory / (identity + ".npz")
        if self.use_disk and place.exists():
            with np.load(place, allow_pickle=False) as data:
                result = data["ff"], data["residual"], data["owners"]
        else:
            result = self.encoder.features(question, history)
            if self.use_disk:
                with NamedTemporaryFile(dir=self.directory, delete=False) as handle:
                    np.savez(handle, ff=result[0], residual=result[1], owners=result[2])
                    temp = Path(handle.name)
                temp.replace(place)
        size = sum(x.nbytes for x in result)
        if size <= self.memory_limit:
            while self.cached_bytes + size > self.memory_limit:
                _, oldest = self.memory.popitem(last=False)
                self.cached_bytes -= sum(value.nbytes for value in oldest)
            self.memory[identity] = result
            self.cached_bytes += size
        return result


def prepare(encoder, row):
    history = [Message(**m) for m in row["history"]]
    ids = {m.id: i for i, m in enumerate(history, 1)}
    if len(ids) != len(history):
        raise ValueError("Repeated original in a training context")
    alternatives = np.zeros((len(row["accepted_selections"]), len(ids) + 1), dtype="f")
    for vector, options in zip(alternatives, row["accepted_selections"], strict=True):
        if options:
            vector[[ids[mid] for mid in options]] = 1
        else:
            vector[0] = 1
    misleading = np.zeros(len(ids), dtype=bool)
    for mid in row.get("verified_distractors", []):
        if mid in ids:
            misleading[ids[mid] - 1] = True
    features = encoder.features(Message(**row["question"]), history)
    if set(np.unique(features[2])) != set(range(len(ids) + 1)):
        raise ValueError("An original or the current question has no input tokens")
    return features, alternatives, misleading, ids


def aligned_comparisons(edge, left, right):
    lset, rset = set(edge["became_unnecessary"]), set(edge["became_necessary"])
    common = [(mid, mid) for mid in edge["present_in_both"]]
    aligned = [*common, *edge.get("aligned", [])]
    comparison = [
        (left[mid], right[other], int(other in rset) - int(mid in lset))
        for mid, other in aligned if mid in left and other in right
    ]
    left_ids, right_ids, direction = zip(*comparison) if comparison else ((), (), ())
    return (
        np.asarray(left_ids, dtype="i"),
        np.asarray(right_ids, dtype="i"),
        np.asarray(direction, dtype="f"),
    )


def changed_membership_loss(before, after, comparisons):
    """Require a verified label change to cross the actual admission boundary."""
    left, right, direction = comparisons
    swapped = direction != 0
    left, right, direction = left[swapped], right[swapped], direction[swapped]
    da, db = np.zeros_like(before), np.zeros_like(after)
    if not direction.size:
        return 0.0, da, db
    left_error = 0.35 + direction * before[left]
    right_error = 0.35 - direction * after[right]
    scale = 1 / (2 * len(direction))
    np.add.at(da, left, scale * direction * sigmoid(left_error))
    np.add.at(db, right, -scale * direction * sigmoid(right_error))
    return float((np.logaddexp(0, left_error) + np.logaddexp(0, right_error)).sum() * scale), da, db


def paired_gradients(
    model, left, right, edge, paired, *, focused_groups=(), selection_boundary=False,
    changed_membership=False, complete_context=False, exact_selection=False, source_loss=None,
):
    loss_settings = {"focused_groups": focused_groups, "selection_boundary": selection_boundary,
                     "complete_context": complete_context, "exact_selection": exact_selection}

    def forward(prepared):
        out, state = model.forward(prepared[0])
        if source_loss is None:
            loss, gradient = set_loss(out, prepared[1], prepared[2], **loss_settings)
        else:
            loss, gradient = source_loss(out, prepared, loss_settings)
        return out, state, loss, gradient

    lout, lstate, base, lg = forward(left)
    if right is None:
        return base, 0.0, model.backward(lstate, lg)
    rout, rstate, other, rg = forward(right)
    contrast = 0.0
    if paired:
        indices = aligned_comparisons(edge, left[3], right[3])
        contrast, a, b = change_loss(lout, rout, indices)
        if changed_membership:
            decision, da, db = changed_membership_loss(lout, rout, indices)
            contrast += decision
            a += da
            b += db
        # A removed turn has no corresponding logit on one side. Compare
        # selection mass across the paired requests as well as shared turns.
        p, q = sigmoid(lout[1:]), sigmoid(rout[1:])
        expected = edge.get(
            "mass_delta", len(edge["became_necessary"]) - len(edge["became_unnecessary"]),
        )
        if expected is not None:
            scale = max(len(p), len(q), 1)
            error = (float(q.sum() - p.sum()) - expected) / scale
            contrast += error**2
            a[1:] -= 2 * error / scale * p * (1 - p)
            b[1:] += 2 * error / scale * q * (1 - q)
        lg += PAIR_WEIGHT * a
        rg += PAIR_WEIGHT * b
    first = model.backward(lstate, lg)
    second = model.backward(rstate, rg)
    return base + other, contrast, {name: first[name] + second[name] for name in first}


def empty_gradient(weights):
    return {name: np.zeros_like(value) for name, value in weights.items()}


def train_epoch(
    encoder, models, optimizers, rows, edges, epoch, *,
    paired_arms=("counterfactual",), focus_by_arm=None, boundary_arms=(), changed_arms=(),
    complete_context_arms=(), excluded_pair_types=None,
    start_examples=0, earlier_losses=None, on_checkpoint=None, source_loss=None,
):
    if not 0 <= start_examples <= len(rows):
        raise ValueError("Saved training cursor is outside its roster")
    focus_by_arm = focus_by_arm or {}
    excluded_pair_types = excluded_pair_types or {}
    pending = {arm: empty_gradient(model.weights) for arm, model in models.items()}
    lookup = {row["case_id"]: row for row in rows}
    losses = {arm: Counter((earlier_losses or {}).get(arm, {})) for arm in models}
    seen, count = 0, 0
    for a, b, edge in batches(rows, edges, epoch):
        width = 2 if b is not None else 1
        if seen < start_examples:
            seen += width
            if seen > start_examples:
                raise ValueError("Saved training cursor splits a comparison pair")
            continue
        left = prepare(encoder, lookup[a])
        right = prepare(encoder, lookup[b]) if b is not None else None
        for arm, model in models.items():
            paired = arm in paired_arms and (
                edge is None or edge["type"] not in excluded_pair_types.get(arm, ())
            )
            loss, contrast, grad = paired_gradients(
                model, left, right, edge, paired,
                focused_groups=focus_by_arm.get(arm, ()),
                selection_boundary=arm in boundary_arms,
                changed_membership=arm in changed_arms,
                complete_context=arm in complete_context_arms,
                source_loss=source_loss,
            )
            losses[arm]["source_loss_sum"] += loss
            losses[arm]["pair_loss_sum"] += contrast
            losses[arm]["paired_examples"] += width if right is not None else 0
            for name, change in grad.items():
                pending[arm][name] += change
        count += width
        seen += width
        if count >= 8 or seen == len(rows):
            for arm, model in models.items():
                optimizers[arm].step(model.weights, pending[arm], count)
                pending[arm] = empty_gradient(model.weights)
            count = 0
            if on_checkpoint is not None:
                on_checkpoint(seen, losses)
        if seen % 250 <= 1:
            print(f"Epoch {epoch}: processed {seen}/{len(rows)} verified requests", flush=True)
    if seen != len(rows):
        raise ValueError("The matched training epoch skipped examples")
    return {arm: dict(result) | {"mean_source_loss": result["source_loss_sum"] / seen}
            for arm, result in losses.items()}


def direct_pick(logits):
    if logits[0] >= 0:
        return set()
    return {int(index) for index in np.flatnonzero(logits[1:] >= 0) + 1}


def diagnostic(encoder, models, rows):
    """Measure learning given the supplied history, without live retrieval or packing."""
    counts = {arm: Counter() for arm in models}
    results = []
    for row in rows:
        features, truth, misleading, ids = prepare(encoder, row)
        references = [set(map(int, np.flatnonzero(ref[1:]) + 1)) for ref in truth]
        saved = {"case_id": row["case_id"], "status": row["status"], "selected": {}}
        for arm, model in models.items():
            logits, _ = model.forward(features)
            chosen = direct_pick(logits)
            state = counts[arm]
            state["total"] += 1
            state["exact"] += chosen in references
            state["complete"] += any(ref <= chosen for ref in references)
            state["correct_empty"] += not chosen and set() in references
            state["false_empty"] += not chosen and set() not in references
            state["missed_originals"] += min(len(ref - chosen) for ref in references)
            state["surplus_originals"] += min(len(chosen - ref) for ref in references)
            state["verified_misleading"] += sum(bool(misleading[i - 1]) for i in chosen)
            support = set(row.get("supporting_originals", []))
            state["omitted_support"] += sum(ids[mid] not in chosen for mid in support)
            saved["selected"][arm] = [mid for mid, idx in ids.items() if idx in chosen]
        results.append(saved)
    return {arm: dict(results) for arm, results in counts.items()}, results


def load_checked():
    evidence = read(DESTINATION / "sgd-receipt.json")
    paths = {
        "fit": DESTINATION / "fit.json",
        "development": DESTINATION / "sgd-natural-history-development.json",
    }
    for name, path in paths.items():
        if digest(path) != evidence[f"{name}_sha256"]:
            raise ValueError(f"The frozen {name} data changed")
    # Confirmation and protected boards are outside development-loop input.
    return read(paths["fit"]), read(paths["development"])["cases"], evidence


def save_weights(path, model):
    with path.open("xb") as file:
        np.savez(file, **model.weights)
    return digest(path)


def load_training_weights(receipt, arm, model):
    path = receipt.parent / f"{arm}-epoch-{read(receipt)['epoch']:02}.npz"
    if digest(path) != read(receipt)["weights_sha256"][arm]:
        raise ValueError("The continuation checkpoint changed")
    with np.load(path, allow_pickle=False) as saved:
        if saved.files != list(model.weights) or any(
            saved[key].shape != value.shape for key, value in model.weights.items()
        ):
            raise ValueError("The continuation architecture differs")
        model.weights = {key: saved[key] for key in saved.files}


def run(
    destination, stages, max_epochs, threads, smoke=False, cache_mib=0, use_disk=True,
    support_supplement=False, material_unique=False, prefix_roster=None, continue_from=None,
):
    workspace = Path(destination)
    workspace.mkdir()
    started = perf_counter()
    owner = psutil.Process()
    dataset, development, evidence = load_checked()
    rows = planned_cases(dataset["cases"], dataset["pairs"])
    edges_for_run = dataset["pairs"]
    supplement_sha = None
    supplemental = None
    if support_supplement:
        path = DESTINATION / "support-counterfactual-supplement.json"
        supplement = read(DESTINATION / "support-counterfactual-supplement-receipt.json")
        supplement_sha = digest(path)
        if supplement_sha != supplement["sha256"]:
            raise ValueError("The source-verified support supplement changed")
        supplemental = read(path)
        if not material_unique:
            rows, edges_for_run = extend_with_support(rows, dataset, supplemental)
    if material_unique:
        prefix = read(prefix_roster)["ids"] if prefix_roster else ()
        rows, edges_for_run = distinct_schedule(rows, edges_for_run, prefix, supplemental)
    backbone = LinguisticBackbone(threads=threads)
    max_cache = min(cache_mib * 2**20, psutil.virtual_memory().available // 2)
    encoder = FeatureCache(
        backbone, DESTINATION / "float32-native-feature-cache", max_cache, use_disk=use_disk
    )
    models = {arm: DirectNecessity(backbone.gain, seed=SEED) for arm in ARMS}
    previous = read(continue_from) if continue_from else None
    write_new(workspace / "run-plan.json", {
        "backbone_sha256": FLOAT_SHA256,
        "tokenizer_sha256": digest(Path(".model-cache/mxbai-edge-colbert-17m/tokenizer.json")),
        "fit_sha256": evidence["fit_sha256"],
        "support_supplement_sha256": supplement_sha,
        "materially_distinct_schedule": material_unique,
        "prefix_roster_sha256": digest(prefix_roster) if prefix_roster else None,
        "weight_only_continuation": digest(continue_from) if continue_from else None,
        "development_sha256": evidence["development_sha256"],
        "stages": stages,
        "maximum_epochs_per_stage": max_epochs,
        "counterfactual_loss_weight": PAIR_WEIGHT,
        "threads": threads,
        "training_activation_cache_limit_bytes": max_cache,
        "training_activation_disk_cache": use_disk,
        "scoring_scope": "Debug only" if smoke else "Full-history learning diagnostic",
        "seed": SEED,
        "answering_calls": 0,
    })
    for scale in stages:
        selected = rows[:scale]
        if len(selected) != scale:
            raise ValueError("Insufficient verified requests for the registered scale")
        chosen = {row["case_id"] for row in selected}
        edges = [edge for edge in edges_for_run
                 if edge["left"] in chosen and edge["right"] in chosen]
        stage = workspace / f"requests-{scale:04}"
        stage.mkdir()
        for arm in models:
            # At each data scale, start both ablations from the same backbone
            # and head initialization. Larger stages do not inherit updates.
            models[arm] = DirectNecessity(backbone.gain, seed=SEED)
            if continue_from:
                load_training_weights(continue_from, arm, models[arm])
        optimizer = {arm: Adam(model.weights) for arm, model in models.items()}
        ordered_ids = [row["case_id"] for row in selected]
        if support_supplement and material_unique:
            frozen = read(DESTINATION / "planned-material-4000.json")
            if frozen["ids"] != ordered_ids:
                raise ValueError("The 4,000-task roster differs from its frozen plan")
        previous_passes = 0
        prior_updates = {arm: 0 for arm in ARMS}
        starting_steps = {arm: 0 for arm in ARMS}
        if continue_from:
            prior_updates = previous.get("cumulative_updates") or {
                arm: previous["optimization_updates"][arm] + previous.get(
                    "prior_updates", {}
                ).get(arm, 0) for arm in ARMS
            }
            parent_ids = read(continue_from.parent / "frozen-fit-roster.json")["ids"]
            if parent_ids == ordered_ids and "optimizer_sha256" in previous:
                restored_pass = previous["epoch"]
                previous_passes = previous.get("training_pass", restored_pass)
                for arm, item in optimizer.items():
                    path = continue_from.parent / f"{arm}-optimizer-{restored_pass:02}.npz"
                    item.restore(path, previous["optimizer_sha256"][arm])
                    starting_steps[arm] = item.steps
        write_new(stage / "frozen-fit-roster.json", {
            "ids": ordered_ids,
            "distinct_questions": len({row["question"]["text"] for row in selected}),
            "materially_distinct_tasks": len({material_signature(r) for r in selected}),
            "independent_families": len({row["family"] for row in selected}),
            "statuses": dict(Counter(row["status"] for row in selected)),
            "eligible_pairs": dict(Counter(edge["type"] for edge in edges)),
        })
        source_mean = []
        for epoch in range(1, max_epochs + 1):
            before, cpu = perf_counter(), process_time()
            training_pass = previous_passes + epoch
            loss = train_epoch(encoder, models, optimizer, selected, edges, training_pass)
            memory = owner.memory_info()
            signal = {
                "epoch": epoch,
                "training_pass": training_pass,
                "distinct_trained_requests": len(selected),
                "optimization_updates": {arm: item.steps for arm, item in optimizer.items()},
                "prior_updates": prior_updates,
                "cumulative_updates": {
                    arm: prior_updates[arm] + item.steps - starting_steps[arm]
                    for arm, item in optimizer.items()
                },
                "restored_optimizer": bool(previous_passes),
                "training_losses": loss,
                "wall_seconds": perf_counter() - before,
                "cpu_seconds": process_time() - cpu,
                "training_peak_working_set_bytes": getattr(memory, "peak_wset", memory.rss),
                "weights_sha256": {arm: save_weights(stage / f"{arm}-epoch-{epoch:02}.npz", model)
                                   for arm, model in models.items()},
                "optimizer_sha256": {
                    arm: item.save(stage / f"{arm}-optimizer-{epoch:02}.npz")
                    for arm, item in optimizer.items()
                },
                "adaptation_l2": {
                    arm: float(np.linalg.norm(model.weights["native_left"]
                                              @ model.weights["native_right"]))
                    for arm, model in models.items()
                },
            }
            write_new(stage / f"epoch-{epoch:02}.json", signal)
            print(signal, flush=True)
            source_mean.append([result["mean_source_loss"] for result in loss.values()])
            if epoch >= 6 and np.all(
                np.min(source_mean[-3:], axis=0) >= 0.995 * np.min(source_mean[:-3], axis=0)
            ):
                break
        tests = development[:8] if smoke else development
        measured, cases = diagnostic(
            encoder, {"untrained": DirectNecessity(backbone.gain, seed=SEED), **models}, tests
        )
        write_new(stage / "development-diagnostic.json", {
            "results": measured,
            "cases": cases,
            "full_history_without_capacity_or_compression": True,
            "elapsed_seconds": perf_counter() - started,
            "answering_calls": 0,
        })
        print("Development diagnostic", measured, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    parser.add_argument("--max-epochs", type=int, default=12)
    parser.add_argument("--threads", type=int, default=1)
    parser.add_argument("--cache-mib", type=int, default=0)
    parser.add_argument("--recompute-features", action="store_true")
    parser.add_argument("--support-supplement", action="store_true")
    parser.add_argument("--material-unique", action="store_true")
    parser.add_argument("--prefix-roster", type=Path)
    parser.add_argument("--continue-from", type=Path)
    parser.add_argument("--stage", type=int, choices=STAGES)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    if args.max_epochs < 1 or args.threads < 1 or args.cache_mib < 0:
        raise ValueError("Invalid epoch, thread or cache setting")
    if args.support_supplement and (args.stage != 4000 or args.smoke):
        parser.error("The support supplement is reserved for the localized 4,000-request study")
    if args.prefix_roster and not args.material_unique:
        parser.error("A prefix roster requires the materially distinct schedule")
    if args.continue_from and (args.stage is None or args.smoke):
        parser.error("A weight-only continuation requires a single registered stage")
    schedule = (16,) if args.smoke else (args.stage,) if args.stage else STAGES
    run(
        args.output, schedule, 1 if args.smoke else args.max_epochs, args.threads,
        args.smoke, args.cache_mib, not args.recompute_features, args.support_supplement,
        args.material_unique, args.prefix_roster, args.continue_from,
    )
