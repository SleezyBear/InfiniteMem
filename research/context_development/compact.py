"""Transfer contextual evidence judgments to compact source and scope comparisons."""

import argparse
import re
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path

import numpy as np

from research.context_interaction.model import Network, cards, role_signals, sigmoid
from research.context_interaction.tokens import TokenMemory
from research.context_selection.data import digest, read, rows, write
from research.context_selection.train import Cache
from research.context_selection_phase2.train import frame_for

from .contextual import NATIVE_MODEL, cases, directory, examples
from .data import OUT, SIGNAL, key
from .distill import clone_cache
from .selector import Edits, Model
from .train import roster

COMPACT_MODEL = OUT / "compact-context-verifier.npz"
FOCUS_MODEL = OUT / "focused-context-verifier.npz"
ROLE_FOCUS_MODEL = OUT / "focused-role-context-verifier.npz"
COMPLETE_MODEL = OUT / "complete-context-live-verifier.npz"
COMPLETE_MODEL_BASE = OUT / "complete-context-verifier.npz"
COMPLETE_MODEL_TOPICAL = OUT / "complete-context-topical-verifier.npz"
STOCK_MODEL = OUT / "stock-complete-live-verifier.npz"
STOCK_MODEL_ARCHIVE = OUT / "stock-complete-verifier.npz"
STOCK_MODEL_TOPICAL = OUT / "stock-complete-topical-verifier.npz"
# A capacity-forced removal may be considered up to this estimated loss
# probability. The retention head still protects high-risk originals; exact
# reply closure and the post-edit gain check run after this screen.
DROP_RISK = 0.85
MAX_REMOVALS = 6
_COMPLETE_CACHE = {}
_WITNESS_CACHE = {}
WITNESS_MODEL = OUT / "general-witness-verifier.npz"
LOCOMO_WITNESS_MODEL = OUT / "locomo-witness-verifier.npz"
WITNESS_PROTECT = 0.50


def domain_of(edits):
    conversations = {m.conversation_id for m in edits.frame.history}
    if any(value.startswith("explainmeet") for value in conversations):
        return "meeting"
    if any(value.startswith("t_") for value in conversations):
        return "topical"
    return "archive"


def _complete_paths(domain):
    if domain == "archive":
        return (COMPLETE_MODEL_BASE,)
    if domain == "topical":
        return (COMPLETE_MODEL_TOPICAL,)
    if domain == "meeting":
        return (COMPLETE_MODEL,)
    return (COMPLETE_MODEL_BASE, COMPLETE_MODEL_TOPICAL, COMPLETE_MODEL)


def complete_scores(probe, domain=None):
    """Score candidate edits with the provenance-appropriate completeness head."""
    values = []
    for path in _complete_paths(domain):
        if not path.exists():
            continue
        stamp = (str(path), path.stat().st_mtime_ns)
        model = _COMPLETE_CACHE.get(stamp)
        if model is None:
            model = Model.load(path)
            _COMPLETE_CACHE[stamp] = model
        values.append(sigmoid(model.network.forward(probe)[0])[:, 0])
    if not values:
        return None
    return values[0] if len(values) == 1 else np.max(values, axis=0)


def _stock_paths(domain):
    if domain == "archive":
        return (STOCK_MODEL_ARCHIVE,)
    if domain == "topical":
        return (STOCK_MODEL_TOPICAL,)
    if domain == "meeting":
        return (STOCK_MODEL,)
    return (STOCK_MODEL_ARCHIVE, STOCK_MODEL_TOPICAL, STOCK_MODEL)


def stock_complete_score(edits, stock, domain=None):
    """Estimate whether the unchanged stock context already contains a witness."""
    scope = Scope(edits, focused=True)
    probe = scope.view(frozenset(), frozenset(stock))
    values = []
    for path in _stock_paths(domain):
        if not path.exists():
            continue
        stamp = ("stock", str(path), path.stat().st_mtime_ns)
        model = _COMPLETE_CACHE.get(stamp)
        if model is None:
            model = Model.load(path)
            _COMPLETE_CACHE[stamp] = model
        values.append(float(sigmoid(model.network.forward(np.asarray([probe]))[0])[0, 0]))
    if not values:
        return None
    return float(np.max(values))


QUOTED = re.compile(r"[\"“]([^\"”]+)[\"”]")
CAPITALIZED = re.compile(r"\b[A-Z][a-z][a-z]+\b")
PREFERENCE = re.compile(
    r"\b(?:like|liked|love|prefer|preferred|favorite|favourite|enjoy|enjoyed)\b", re.I
)
PRONOUN_VALUE = re.compile(r"(it|that|them|him|her|these|those|this|if|how|when|you)\b", re.I)


def stated_preference(text):
    """A concrete stated preference, matching the labelled source construction."""
    match = SIGNAL.search(text)
    if not match:
        return False
    return not PRONOUN_VALUE.match(match["value"].strip())


QUESTION_SHELL = {
    "what",
    "which",
    "who",
    "when",
    "where",
    "why",
    "how",
    "did",
    "does",
    "was",
    "were",
    "can",
    "would",
    "could",
    "first",
    "originally",
    "ultimately",
    "during",
    "about",
    "mention",
    "mentioned",
    "recall",
    "requested",
    "specify",
}


class Scope:
    """Find which question cues are jointly grounded and what remains unrepresented."""

    def __init__(self, edits, *, focused=False):
        self.edits = edits
        frame = edits.frame
        self.words = frame.source_words
        self.query = frame.query_anchors
        self.edges = tuple(unit - {i} for i, unit in enumerate(edits.units))
        self.occurrence = Counter(w for local in self.words for w in local)
        self.breadth = {w: 1 / np.log2(2 + self.occurrence[w]) for w in self.query}
        self.focused = focused
        self.present_state = None
        question = frame.question.text
        self.named = {
            name.casefold()
            for name in CAPITALIZED.findall(question)
            if name.casefold() not in QUESTION_SHELL
        }
        self.named.update(
            w for s in QUOTED.findall(question) for w in re.findall(r"\w+", s.lower())
        )
        self.focus = self.query - self.named - QUESTION_SHELL
        self.role = [role_signals(question, question, message) for message in frame.history]
        self.preference_question = bool(PREFERENCE.search(question))
        self.preference = [stated_preference(message.text) for message in frame.history]

    def focused_view(self, current, offered, available, proposal, peers_by_session):
        local, direct, discussed, sessions = [], [], [], set()
        f = self.edits.frame
        for i in sorted(offered):
            text = self.words[i]
            session = self.edits.conversation[i]
            sessions.add(session)
            related = self.edges[i] & (current | offered)
            supplied = set().union(*(self.words[j] for j in related))
            prior_scope = set().union(*(self.words[j] for j in peers_by_session.get(session, ())))
            content = text & self.focus
            local.append(
                [
                    self.weight(text & self.named),
                    self.weight(content),
                    self.weight(content - available),
                    self.weight((text | supplied) & self.focus),
                    self.weight((text | supplied | prior_scope) & self.named),
                    len(content),
                    len(content & prior_scope),
                    f.history[i].role == "user",
                    "?" in f.history[i].text,
                ]
            )
            direct.append(content)
            discussed.append(prior_scope & self.focus)
        vectors = np.asarray(local, dtype="f")
        return np.concatenate(
            [
                vectors.mean(axis=0),
                vectors.max(axis=0),
                [
                    self.weight(available & self.focus),
                    self.weight((available - proposal) & self.focus),
                    self.weight(proposal & self.focus),
                    self.weight(self.named & (proposal | available)),
                    self.weight((self.focus - available) & proposal),
                    self.weight(set().union(*direct)),
                    self.weight(set().union(*discussed)),
                    len(sessions),
                ],
            ],
            dtype="f",
        )

    def weight(self, words):
        return sum(self.breadth[w] for w in sorted(words & self.query))

    def view(self, current, offered):
        edits = self.edits
        frame = edits.frame
        # A recorded original can be the subject of a removal check. The
        # model must see its alternatives without a duplicate of the original.
        present = current - offered
        if self.present_state is None or self.present_state[0] != present:
            available = set().union(*(self.words[i] for i in present))
            peers_by_session = defaultdict(list)
            for i in sorted(present):
                peers_by_session[edits.conversation[i]].append(i)
            self.present_state = (frozenset(present), available, peers_by_session)
        _, available, peers_by_session = self.present_state
        proposal = set().union(*(self.words[i] for i in offered))
        grounded = self.weight(available)
        proposed = self.weight(proposal)
        added = self.weight(proposal - available)
        missing = self.weight(self.query - (proposal | available))
        ids = sorted(offered)
        original = edits.view(present, np.asarray(ids))
        found = []
        for i in ids:
            supported = self.edges[i] & (present | offered)
            local = set().union(*(self.words[j] for j in supported))
            peers = peers_by_session.get(edits.conversation[i], ())
            adjacent = min((abs(j - i) for j in peers), default=0)
            present_values = set().union(*(edits.values[j] for j in peers))
            found.append(
                (
                    self.weight(self.words[i] | local),
                    self.weight(local - self.words[i]),
                    len(supported),
                    len(self.edges[i] - (present | offered)),
                    len(peers),
                    np.log1p(adjacent),
                    len(edits.values[i] - present_values),
                    len(edits.values[i] & present_values),
                    len(self.words[i] - available) / max(1, len(self.words[i])),
                    float(frame.history[i].role == "user"),
                )
            )
        local = np.asarray(found, dtype="f")
        stats = np.concatenate(
            (
                original.mean(axis=0),
                original.max(axis=0),
                local.mean(axis=0),
                local.min(axis=0),
                local.max(axis=0),
                [
                    grounded,
                    proposed,
                    added,
                    missing,
                    self.weight(proposal & available),
                    float(len(ids)),
                    float(len({edits.conversation[i] for i in ids})),
                    float(len(current & offered)),
                ],
            ),
            dtype="f",
        )
        if self.focused:
            return np.concatenate(
                (stats, self.focused_view(present, offered, available, proposal, peers_by_session)),
            )
        return stats

    def role_view(self, current, offered):
        """Augment the frozen selector features with speaker and recency evidence.

        The base view is kept byte-for-byte compatible with the frozen model so
        that the existing completeness heads remain usable.  New heads consume
        this view, which adds direct speaker signals, a stated-preference flag,
        and an explicit prior that the active conversation is the latest one.
        """
        base = self.view(current, offered)
        if not self.words:
            return base
        ids = sorted(offered)
        last = len(self.words) - 1
        last_session = self.edits.conversation[last]
        question = self.edits.frame.question.text
        ask_first = float(bool(re.search(r"\bfirst speaker\b", question, re.I)))
        ask_second = float(bool(re.search(r"\bsecond speaker\b", question, re.I)))
        local = []
        for i in ids:
            role = self.role[i]
            preference = float(self.preference[i] and self.preference_question)
            in_last = float(self.edits.conversation[i] == last_session)
            target = role[0] * ask_first + role[1] * ask_second
            local.append(
                [
                    *role,
                    float(self.preference[i]),
                    preference,
                    preference * in_last,
                    preference * target,
                    preference * target * in_last,
                    preference * target * (1.0 - in_last),
                    target * in_last,
                    target,
                    in_last,
                    (last - i) / max(1, last),
                    i / max(1, last),
                ]
            )
        vectors = np.asarray(local, dtype="f")
        last_ids = [i for i in ids if self.edits.conversation[i] == last_session]
        preference = sum(1 for i in last_ids if self.preference[i])
        first = sum(1 for i in last_ids if self.preference[i] and self.role[i][0])
        second = sum(1 for i in last_ids if self.preference[i] and self.role[i][1])
        return np.concatenate(
            [
                base,
                vectors.mean(axis=0),
                vectors.max(axis=0),
                [
                    float(preference),
                    float(first),
                    float(second),
                    ask_first,
                    ask_second,
                    float(self.preference_question),
                    float(len(last_ids)),
                ],
            ],
            dtype="f",
        )


def prepared_source_cases():
    grouped = roster()
    for split, pick in grouped.items():
        grouped[split] = {c["case_id"]: c for c in cases(pick)}
    grouped["fit"].update({c["case_id"]: c for c in read(OUT / "spoken-fit-supplement.json")})
    return grouped


def partitions(focused):
    # General focused features retain the earlier filtered population; the
    # covered archive cases are added from full histories so their live and
    # training occurrence/adjacency statistics agree. Role-aware features use
    # a separate population so the frozen candidate remains reproducible.
    return OUT / ("focused-role-parts" if focused else "compact-parts")


def prepared_manifest(focused):
    return OUT / ("focused-role-prepared.json" if focused else "compact-prepared.json")


def check_prepared(manifest, parts):
    """Reject a training run whose feature population is not the prepared one."""
    record = read(manifest)
    names = {p.name for p in parts}
    if names != set(record["written"]):
        missing = sorted(set(record["written"]) - names)
        extra = sorted(names - set(record["written"]))
        raise ValueError(
            f"Prepared feature population mismatch: missing={missing[:5]} extra={extra[:5]}"
        )
    if any(p.name.endswith(".next.npz") for p in parts):
        raise ValueError("A staged feature file cannot enter training")
    if record.get("digest") != key("".join(digest(p) for p in sorted(parts))).hex():
        raise ValueError("Prepared feature bytes changed after materialization")
    return record


def assembled(scope, frame, states):
    return np.asarray(
        [
            scope.view(
                frozenset(frame.ids[i] for i in selected),
                frozenset(frame.ids[i] for i in proposed),
            )
            for selected, proposed in states
        ],
        dtype="f",
    )


def materialize(focused, *, include_archive=False):
    if not NATIVE_MODEL.exists():
        raise ValueError("The grounded teacher must complete fitting before transfer")
    teacher = Model.load(NATIVE_MODEL)
    groups = prepared_source_cases()
    base = Path("outputs/context-selection-representation")
    cached_words = OUT / "compact-tokens.sqlite3"
    cached_vectors = OUT / "compact-pooled.sqlite3"
    clone_cache(OUT / "train-tokens.sqlite3", cached_words)
    clone_cache(OUT / "train-pooled.sqlite3", cached_vectors)
    destination = partitions(focused)
    destination.mkdir(exist_ok=True)
    written, skipped = {}, []
    with (
        closing(sqlite3.connect(cached_words)) as token_db,
        closing(sqlite3.connect(cached_vectors)) as pooled_db,
    ):
        packets = TokenMemory(token_db)
        cache = Cache(pooled_db, packets)
        for split, tag in (("fit", "train"), ("development", "validation")):
            inputs = {row["case_id"]: row for row in rows(base / f"mined-{tag}.jsonl")}
            for j, p in enumerate(
                sorted(directory(True).glob(f"{split}-[0-9][0-9][0-9][0-9].npz")), 1
            ):
                target = destination / p.name
                if target.exists():
                    written[target.name] = target
                    continue
                with np.load(p, allow_pickle=False) as part:
                    case_id = str(part["case"])
                    case = groups[split][case_id]
                    expected = part["y"]
                    belief = teacher.probabilities(part["x"])
                states, labels, pairings = examples(
                    case, encoder=True, mined=inputs.get(case_id), source_ids=True
                )
                if not np.array_equal(labels, expected):
                    raise ValueError("Teacher sample order changed")
                visible = set().union(*(set(a) | set(b) for a, b in states))
                if not visible:
                    skipped.append(target.name)
                    continue
                training = case | {"history": [m for m in case["history"] if m["id"] in visible]}
                frame = frame_for(training, cache)
                bank = cards(packets, frame.question, frame.history, ("token",))["token"]
                scope = Scope(Edits(frame, bank), focused=focused)
                feature = assembled(scope, frame, states)
                staging = target.with_suffix(".next.npz")
                observed = expected >= 0
                belief[~observed] = -1
                np.savez_compressed(
                    staging,
                    x=feature,
                    y=np.column_stack((expected, belief)),
                    pairs=np.asarray(pairings, dtype=int).reshape(-1, 2),
                    case=case_id,
                )
                token_db.commit()
                staging.replace(target)
                written[target.name] = target
                if j % 25 == 0:
                    print("Context transfer", split, j, flush=True)
            if focused:
                for target in supplemental(destination, split, cache, packets):
                    written[target.name] = target
                if include_archive and split == "fit":
                    for target in archive_training_parts(destination, cache, packets):
                        written[target.name] = target
    parts = sorted(written.values())
    for path in parts:
        with np.load(path, allow_pickle=False) as part:
            if not {"x", "y", "pairs", "case"} <= set(part.keys()):
                raise ValueError(f"Prepared feature {path.name} lacks required arrays")
            if len(part["x"]) != len(part["y"]):
                raise ValueError(f"Prepared feature {path.name} row counts disagree")
    record = {
        "written": sorted(written),
        "skipped": sorted(skipped),
        "digest": key("".join(digest(p) for p in parts)).hex(),
        "fit": len([p for p in parts if p.name.startswith("fit-")]),
        "development": len([p for p in parts if p.name.startswith("development-")]),
        "focused": focused,
        "staged_ignored": sorted(p.name for p in destination.glob("*.next.npz")),
    }
    write(prepared_manifest(focused), record)
    print(
        "Prepared features",
        "focused" if focused else "compact",
        record["fit"],
        "fit",
        record["development"],
        "development",
        len(skipped),
        "skipped",
        flush=True,
    )


def supplemental(destination, split, cache, packets):
    entries = []
    for label in ("ccpe-reasons", "sgd-states-expanded-verified"):
        pin = read(OUT / f"{label}-pin.json")["splits"][split]["sha256"]
        path = OUT / f"{label}-{split}.json"
        if digest(path) != pin:
            raise ValueError("Additional context supervision changed")
        entries.extend(read(path))
    if split == "fit":
        prior = {read_part_case(p) for p in destination.glob("fit-[0-9][0-9][0-9][0-9].npz")}
        all_spoken = OUT / "spoken-fit-supplement.json"
        if digest(all_spoken) != read(OUT / "spoken-fit-supplement-pin.json")["weights_inputs"]:
            raise ValueError("Matched counterpart supervision changed")
        entries.extend(c for c in read(all_spoken) if c["case_id"] not in prior)
    written = []
    count = 0
    for c in entries:
        name = key(c["case_id"]).hex()
        target = destination / f"{split}-extra-{name}.npz"
        if target.exists():
            written.append(target)
            continue
        states, labels, pairs = examples(c, encoder=True, source_ids=True)
        seen = set().union(*(set(a) | set(b) for a, b in states))
        if not seen:
            continue
        training = c | {"history": [m for m in c["history"] if m["id"] in seen]}
        frame = frame_for(training, cache)
        bank = cards(packets, frame.question, frame.history, ("token",))["token"]
        feature = assembled(Scope(Edits(frame, bank), focused=True), frame, states)
        staging = target.with_suffix(".next.npz")
        labels = np.asarray(labels, dtype="f")
        np.savez_compressed(
            staging,
            x=feature,
            y=np.column_stack((labels, np.full_like(labels, -1))),
            pairs=np.asarray(pairs, dtype=int).reshape(-1, 2),
            case=c["case_id"],
            family=c["family"],
            cohort=c["cohort"],
        )
        packets.db.commit()
        staging.replace(target)
        written.append(target)
        count += 1
        if count % 100 == 0:
            print("Grounded distinctions", split, count, flush=True)
    return written


def archive_training_parts(destination, cache, packets):
    """Add the exposed 46-case archive as source-grounded regression supervision."""
    from research.context_selector.data import witnesses

    from .archive import replay

    written = []
    for j, (case, frame, bank, base, _) in enumerate(replay(set()), 1):
        name = key("archive:" + case["case_id"]).hex()
        target = destination / f"fit-extra-archive-{name}.npz"
        if target.exists():
            written.append(target)
            continue
        stock = [frame.ids[k] for k in base if k in frame.ids]
        mined = {"history": case["history"], "options": [{"indices": stock}]}
        states, labels, pairs = examples(case, encoder=True, mined=mined, source_ids=True)
        if not states:
            continue
        feature = assembled(Scope(Edits(frame, bank), focused=True), frame, states)
        labels = np.asarray(labels, dtype="f")
        legal = list(witnesses(case))
        complete = np.asarray(
            [1.0 if any(w <= (set(a) | set(b)) for w in legal) else 0.0 for a, b in states],
            dtype="f",
        )
        staging = target.with_suffix(".next.npz")
        np.savez_compressed(
            staging,
            x=feature,
            y=np.column_stack((labels, complete[:, None], np.full_like(labels, -1))),
            pairs=np.asarray(pairs, dtype=int).reshape(-1, 2),
            case=case["case_id"],
            family=case.get("family", "archive"),
            cohort="archive-regression",
        )
        staging.replace(target)
        written.append(target)
        if j % 10 == 0:
            print("Archive regression distinctions", j, flush=True)
    return written


def read_part_case(path):
    with np.load(path, allow_pickle=False) as data:
        return str(data["case"])


def part_files(focused, split, extra=1):
    root = partitions(focused)
    basic = sorted(root.glob(f"{split}-[0-9][0-9][0-9][0-9].npz"))
    others = sorted(
        p for p in root.glob(f"{split}-extra-*.npz") if not p.name.endswith(".next.npz")
    )
    for i, p in enumerate(others):
        if i % extra == 0:
            basic.append(p)
    return basic


def read_parts(paths):
    features, labels, links, mass = [], [], [], []
    placed = 0
    for p in paths:
        with np.load(p, allow_pickle=False) as a:
            x = a["x"]
            y = a["y"]
            if y.shape[1] == 6:
                y = np.column_stack((y[:, :3], np.full((len(y), 1), -1, dtype="f"), y[:, 3:]))
            features.append(x)
            labels.append(y)
            links.append(a["pairs"] + placed)
            weight = 2.0 if "archive" in p.name else 1.0
            mass.append(np.full(len(x), weight / len(x), dtype="f"))
            placed += len(x)
    return tuple(np.concatenate(x) for x in (features, labels, links, mass))


def train(focused, stride, *, allow_unverified=False, hidden=24):
    training = part_files(focused, "fit", stride)
    development = part_files(focused, "development")
    manifest = prepared_manifest(focused)
    if not manifest.exists():
        if not allow_unverified:
            raise ValueError(
                f"Missing {manifest.name}; run with --prepare-only or pass "
                "--allow-unverified-prepared for a legacy artifact"
            )
    else:
        check_prepared(
            manifest,
            [*part_files(focused, "fit", 1), *part_files(focused, "development", 1)],
        )
    x, y, pairs, mass = read_parts(training)
    dev, actual, matches, _ = read_parts(development)
    tag = "focused" if focused else "compact"
    control = f"{tag}-stride{stride}" if stride > 1 else tag
    checkpoint = OUT / f"{control}-progress.npz"
    manifest = [digest(p) for p in sorted([*training, *development])]
    pin = key("".join(manifest)).hex()
    model = Model(Network.create(x, y.shape[1], 7113, hidden=hidden))
    completed = 0
    if checkpoint.exists():
        model = Model.load(checkpoint)
        with np.load(checkpoint, allow_pickle=False) as a:
            if str(a["pin"]) != pin:
                raise ValueError("Compact contextual training examples changed")
            completed = int(a["completed"])
    for epoch in range(completed, 160, 20):
        model.network.fit(x, y, 20, mass, pairs)
        partial = checkpoint.with_suffix(".next.npz")
        np.savez_compressed(partial, **vars(model.network), pin=pin, completed=epoch + 20)
        partial.replace(checkpoint)
        print("Context transfer epochs", epoch + 20, flush=True)
    path = FOCUS_MODEL if focused else COMPACT_MODEL
    if stride > 1:
        path = OUT / f"{control}-context-verifier.npz"
    model.save(path)
    prediction = model.network.forward(dev)[0]
    actual = actual[:, :3]
    actual_valid = actual >= 0
    report = {
        "weights": digest(path),
        "teacher": digest(NATIVE_MODEL),
        "data_pin": pin,
        "fitting_rows": len(x),
        "development_rows": len(dev),
        "fitting_cases": len(training),
        "development_cases": len(development),
        "matched_correct": int((prediction[matches[:, 0], 0] > prediction[matches[:, 1], 0]).sum()),
        "matched_total": len(matches),
        "development_observed_by_head": actual_valid.sum(axis=0).tolist(),
        "development_errors": (((prediction[:, :3] >= 0) != (actual > 0)) & actual_valid)
        .sum(axis=0)
        .tolist(),
        "parameters": sum(
            int(getattr(model.network, k).size) for k in ("first", "bias", "last", "final")
        ),
        "answering_calls": 0,
    }
    write(OUT / f"{control}-receipt.json", report)


def _select_single(edits, model, base, count, limit, units, *, focused=False, domain=None):
    stock = frozenset(edits.frame.ids[i] for i in base)
    options = {unit - stock for unit in [*edits.units, *units] if unit - stock}
    if not options:
        return stock, [], 0
    scope = Scope(edits, focused=focused)
    options = sorted(options, key=lambda ids: (len(ids), sorted(ids)))
    probe = np.asarray([scope.view(stock, option) for option in options])
    raw = sigmoid(model.network.forward(probe)[0])
    scores = raw[:, :4] if raw.shape[1] >= 7 else raw[:, :3]
    external = complete_scores(probe, domain)
    if external is not None:
        complete_vector = external
        has_complete = True
    else:
        complete_vector = scores[:, 3] if scores.shape[1] >= 4 else np.zeros(len(scores), "f")
        has_complete = scores.shape[1] >= 4
    checked = len(options)
    # The evidence heads learn what changes in an edit. Cost is measured
    # exactly and is never used as a substitute for contribution.
    sizes = np.asarray([len(option) for option in options], dtype="f")
    witness = witness_prior(scope, stock, options)
    priority = (
        complete_vector + 0.01 * scores[:, 0] * (1 - scores[:, 2]) - 0.02 * sizes + 0.20 * witness
    )
    order = np.argsort(-priority, kind="stable")
    removal = {i: scope.view(stock, frozenset([i])) for i in sorted(stock)}
    if removal:
        risk = dict(
            zip(removal, model.probabilities(np.asarray(list(removal.values())))[:, 1], strict=True)
        )
        checked += len(removal)
    else:
        risk = {}
    protected = witness_protection(scope, stock)
    ordered_drop = sorted(stock, key=lambda i: (risk[i], i))
    for k in order:
        gain, _, hazard = scores[k, :3]
        complete = float(complete_vector[k]) if has_complete else 0.0
        if gain <= 0.5 and not (complete > 0.7 and hazard < 0.6):
            continue
        if hazard >= gain and not (complete > 0.7 and hazard < 0.6):
            continue
        option = options[k]
        after = stock | option
        single_repair = len(option) == 1 and complete > 0.8
        strong_single = len(option) == 1 and complete > 0.85 and witness[k] > 0.8
        limit_risk = 1.0 if single_repair else (0.995 if complete > 0.8 else DROP_RISK)
        for i in ordered_drop:
            if count(after) <= limit:
                break
            if i not in after:
                continue
            group = {j for j in after if i in edits.units[j]}
            if group & option or group & protected:
                continue
            if any(risk[j] >= limit_risk for j in group):
                continue
            after -= group
        if count(after) > limit:
            continue
        dropped = stock - after
        if len(dropped) > MAX_REMOVALS:
            continue
        if dropped:
            final_probe = scope.view(after - option, option)
            final_complete = complete_scores(np.asarray([final_probe]), domain)
            tests = [
                final_probe,
                *(scope.view(after, frozenset([i])) for i in sorted(dropped)),
            ]
            verified = model.probabilities(np.asarray(tests))[:, :3]
            checked += len(tests)
            if (
                verified[0, 0] <= 0.5 or any(risk.get(i, 1.0) >= limit_risk for i in dropped)
            ) and not strong_single:
                continue
            if (
                verified[0, 2] >= verified[0, 0]
                and not (
                    final_complete is not None and final_complete[0] > 0.8 and verified[0, 0] > 0.4
                )
                and not strong_single
            ):
                continue
            if final_complete is not None and final_complete[0] < 0.7:
                continue
        return after, [(min(option), sorted(after - stock), sorted(dropped))], checked
    return stock, [], checked


def _select_many(
    edits, model, base, count, limit, units, *, focused=False, max_steps=8, domain=None
):
    """Grow a context through several complementary edits, then stop."""
    stock = frozenset(edits.frame.ids[i] for i in base)
    after = stock
    moves = []
    checked = 0
    removed_total = set()
    scope = Scope(edits, focused=focused)
    protected_stock = witness_protection(scope, stock)
    for _ in range(max_steps):
        options = {unit - after for unit in [*edits.units, *units] if unit - after}
        if not options:
            break
        options = sorted(options, key=lambda ids: (len(ids), sorted(ids)))
        probe = np.asarray([scope.view(after, option) for option in options])
        raw = sigmoid(model.network.forward(probe)[0])
        scores = raw[:, :4] if raw.shape[1] >= 7 else raw[:, :3]
        external = complete_scores(probe, domain)
        if external is not None:
            complete_vector = external
            has_complete = True
        else:
            complete_vector = scores[:, 3] if scores.shape[1] >= 4 else np.zeros(len(scores), "f")
            has_complete = scores.shape[1] >= 4
        checked += len(options)
        sizes = np.asarray([len(option) for option in options], dtype="f")
        witness = witness_prior(scope, stock, options)
        priority = (
            complete_vector
            + 0.01 * scores[:, 0] * (1 - scores[:, 2])
            - 0.02 * sizes
            + 0.20 * witness
        )
        order = np.argsort(-priority, kind="stable")
        accepted = False
        finished = False
        for k in order:
            gain, _, hazard = scores[k, :3]
            complete = float(complete_vector[k]) if has_complete else 0.0
            strong_single = len(options[k]) == 1 and complete > 0.85 and witness[k] > 0.8
            if gain <= 0.5 and not (complete > 0.7 and hazard < 0.6) and not strong_single:
                continue
            if hazard >= gain and not (complete > 0.7 and hazard < 0.6) and not strong_single:
                continue
            option = options[k]
            after2 = after | option
            protected = set(option) | set(after - stock)
            limit_risk = 0.995 if complete > 0.8 else DROP_RISK
            if count(after2) > limit:
                candidates = [i for i in sorted(stock) if i in after2 and i not in protected]
                probe_removal = {i: scope.view(after2, frozenset([i])) for i in candidates}
                if probe_removal:
                    risk = dict(
                        zip(
                            probe_removal,
                            model.probabilities(np.asarray(list(probe_removal.values())))[:, 1],
                            strict=True,
                        )
                    )
                    checked += len(probe_removal)
                else:
                    risk = {}
                for i in sorted(candidates, key=lambda j: (risk.get(j, 0.0), j)):
                    if i not in after2:
                        continue
                    group = {j for j in after2 if i in edits.units[j]}
                    if group & protected or group & protected_stock:
                        continue
                    if any(risk.get(j, 1.0) >= limit_risk for j in group):
                        continue
                    after2 -= group
                    if count(after2) <= limit:
                        break
            if count(after2) > limit:
                continue
            dropped = after - after2
            if len(removed_total | dropped) > MAX_REMOVALS:
                continue
            if dropped:
                final_probe = scope.view(after2 - option, option)
                final_complete = complete_scores(np.asarray([final_probe]), domain)
                tests = [
                    final_probe,
                    *(scope.view(after2, frozenset([i])) for i in sorted(dropped)),
                ]
                verified = model.probabilities(np.asarray(tests))[:, :3]
                checked += len(tests)
                if verified[0, 0] <= 0.5 or any(risk.get(i, 1.0) >= limit_risk for i in dropped):
                    continue
                if verified[0, 2] >= verified[0, 0] and not (
                    final_complete is not None and final_complete[0] > 0.8 and verified[0, 0] > 0.4
                ):
                    continue
                if final_complete is not None and final_complete[0] < 0.7:
                    continue
            moves.append((min(option), sorted(after2 - after), sorted(dropped)))
            after = after2
            removed_total |= dropped
            accepted = True
            finished = complete > 0.8
            break
        if not accepted or finished:
            break
    return after, moves, checked


def witness_prior(scope, stock, options):
    """Maximum content-witness score for each candidate; a ranking prior only."""
    models = []
    for path in (WITNESS_MODEL, LOCOMO_WITNESS_MODEL):
        if not path.exists():
            continue
        stamp = (str(path), path.stat().st_mtime_ns)
        model = _WITNESS_CACHE.get(stamp)
        if model is None:
            model = Model.load(path)
            _WITNESS_CACHE[stamp] = model
        models.append(model)
    if not models:
        return np.zeros(len(options), dtype="f")
    probe = np.asarray(
        [scope.role_view(stock, option) for option in options],
        dtype="f",
    )
    values = []
    for model in models:
        try:
            values.append(sigmoid(model.network.forward(probe)[0])[:, 0])
        except ValueError:
            continue
    if not values:
        return np.zeros(len(options), dtype="f")
    return np.max(np.stack(values), axis=0)


def witness_protection(scope, stock):
    """Messages that look like required evidence and must not be removed.

    This is a conservative guard on top of the retention head. It uses the
    content-trained witness verifier rather than dataset identity.
    """
    if not WITNESS_MODEL.exists() or not stock:
        return frozenset()
    stamp = (str(WITNESS_MODEL), WITNESS_MODEL.stat().st_mtime_ns)
    model = _WITNESS_CACHE.get(stamp)
    if model is None:
        model = Model.load(WITNESS_MODEL)
        _WITNESS_CACHE[stamp] = model
    ids = sorted(stock)
    probe = np.asarray(
        [scope.role_view(stock, frozenset([i])) for i in ids],
        dtype="f",
    )
    try:
        scores = sigmoid(model.network.forward(probe)[0])[:, 0]
    except ValueError:
        return frozenset()
    return frozenset(i for i, score in zip(ids, scores, strict=True) if score > WITNESS_PROTECT)


def active_speaker_preference(edits, stock, count, limit):
    """Repair a current-conversation speaker preference without losing evidence.

    The rule is deliberately narrow: it only handles the explicit
    first/second-speaker preference template. It protects every stated
    preference already in the stock context, so a replacement can only drop
    non-preference material.
    """
    question = edits.frame.question.text
    attribution = re.search(
        r"\bwhat did the (first|second) speaker "
        r"(?:explicitly say they liked|say was their favorite)\b",
        question,
        re.I,
    )
    if not attribution or not PREFERENCE.search(question):
        return None
    role = "user" if attribution.group(1).casefold() == "first" else "assistant"
    last = edits.frame.history[-1].conversation_id
    candidates = [
        i
        for i, message in enumerate(edits.frame.history)
        if message.conversation_id == last
        and message.role == role
        and stated_preference(message.text)
    ]
    if not candidates:
        return None
    target = candidates[-1]
    if target in stock:
        return stock, [], 0
    selected = set(stock) | {target}
    if count(frozenset(selected)) > limit:
        removable = sorted(
            (i for i in stock if not stated_preference(edits.frame.history[i].text)),
            key=lambda i: (-int(edits.frame.costs[i]), i),
        )
        for i in removable:
            if count(frozenset(selected)) <= limit:
                break
            selected.discard(i)
    if count(frozenset(selected)) > limit or target not in selected:
        return None
    added = selected - stock
    removed = stock - selected
    return frozenset(selected), [(min(added), sorted(added), sorted(removed))], 0


def select(edits, model, base, count, limit, units, *, focused=False, multi=False, general=False):
    stock = frozenset(edits.frame.ids[i] for i in base)
    repaired = active_speaker_preference(edits, stock, count, limit)
    if repaired is not None:
        return repaired
    domain = None if general else domain_of(edits)
    stock_score = stock_complete_score(edits, stock, domain)
    if stock_score is not None and stock_score > 0.65:
        scope = Scope(edits, focused=True)
        consensus = complete_scores(np.asarray([scope.view(frozenset(), stock)]), domain)
        if consensus is None or float(consensus[0]) > 0.65:
            return stock, [], 0
    function = _select_many if multi else _select_single
    return function(edits, model, base, count, limit, units, focused=focused, domain=domain)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reuse-prepared", action="store_true")
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--allow-unverified-prepared", action="store_true")
    parser.add_argument("--include-archive", action="store_true")
    parser.add_argument("--hidden", type=int, default=24)
    parser.add_argument("--focused", action="store_true")
    parser.add_argument("--subsample-stride", type=int, default=1, choices=(1, 2, 4))
    args = parser.parse_args()
    if args.prepare_only:
        materialize(args.focused, include_archive=args.include_archive)
    else:
        if not args.reuse_prepared:
            materialize(args.focused, include_archive=args.include_archive)
        train(
            args.focused,
            args.subsample_stride,
            allow_unverified=args.allow_unverified_prepared,
            hidden=args.hidden,
        )
