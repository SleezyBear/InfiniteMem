"""Train joint question, selected-original and candidate decisions on BERT states."""

import argparse
from collections import defaultdict
from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from research.context_interaction.model import Network
from research.context_selection.data import digest, read, rows, write
from research.context_selection.engine import tokens
from research.context_selector.data import witnesses

from .data import OUT, key
from .export_teacher import SOURCE
from .selector import Model
from .train import roster

MODEL = OUT / "contextual-verifier.npz"
NATIVE_MODEL = OUT / "native-contextual-verifier.npz"


class ContextReader:
    def __init__(self, *, bounded=False):
        artifact = SOURCE / "joint-readout.int8.onnx"
        expected = read(SOURCE / "joint-readout.json")
        vocabulary = SOURCE / "tokenizer.json"
        if (
            digest(artifact) != expected["artifact"]
            or digest(vocabulary) != read(SOURCE / "conversion.json")["tokenizer_sha256"]
        ):
            raise ValueError("Context reader materials changed")
        self.tokenizer = Tokenizer.from_file(str(vocabulary))
        self.tokenizer.enable_truncation(512)
        self.tokenizer.enable_padding()
        self.bounded = bounded
        self.heads = 12
        self.pad = self.tokenizer.token_to_id("[PAD]")
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 1
        opts.inter_op_num_threads = 1
        opts.enable_cpu_mem_arena = False
        opts.enable_mem_pattern = False
        self.session = ort.InferenceSession(str(artifact), opts, providers=["CPUExecutionProvider"])

    def representations(self, pairs):
        if self.bounded:
            return self.bounded_representations(pairs)
        packed = self.tokenizer.encode_batch(pairs)
        data = {
            field: np.asarray([getattr(p, attr) for p in packed], dtype="int64")
            for field, attr in (("ids", "ids"), ("mask", "attention_mask"), ("types", "type_ids"))
        }
        return self.session.run(["joint_readout"], data)[0]

    def bounded_representations(self, pairs):
        # Each attention score tensor consumes batch * heads * length²
        # floats. Chunk by that cost to cap simultaneous runtime buffers.
        # Every input is still scored in its original order.
        encodings = [self.tokenizer.encode(*p) for p in pairs]
        indices = sorted(range(len(encodings)), key=lambda i: len(encodings[i].ids))
        out = np.empty((len(indices), 384), dtype="f")
        layers_budget_bytes = 16 * 1024 * 1024
        start = 0
        while start < len(indices):
            end = start + 1
            while end < len(indices):
                longest = len(encodings[indices[end]].ids)
                if (end - start + 1) * self.heads * longest**2 * 4 > layers_budget_bytes:
                    break
                end += 1
            members = indices[start:end]
            length = len(encodings[members[-1]].ids)
            shape = (len(members), length)
            ids = np.full(shape, self.pad, dtype="int64")
            mask = np.zeros(shape, dtype="int64")
            types = np.zeros(shape, dtype="int64")
            for k, i in enumerate(members):
                enc = encodings[i]
                n = len(enc.ids)
                ids[k, :n] = enc.ids
                mask[k, :n] = enc.attention_mask
                types[k, :n] = enc.type_ids
            out[members] = self.session.run(
                ["joint_readout"], {"ids": ids, "mask": mask, "types": types}
            )[0]
            start = end
        return out


def source_text(message):
    if isinstance(message, dict):
        role, text = message["role"], message["text"]
    else:
        role, text = message.role, message.text
    return f"{role}: {text}"


def prompt(question, current, candidate):
    present = "\n".join(source_text(m) for m in current)
    offered = (
        "\n".join(source_text(m) for m in candidate)
        if isinstance(candidate, (list, tuple))
        else source_text(candidate)
    )
    return (
        f"Question: {question}\nContext already selected:\n{present}",
        f"Candidate original:\n{offered}",
    )


def cases(rows):
    cohorts = defaultdict(list)
    for c in sorted(rows, key=lambda r: key(r["case_id"])):
        cohorts[c["cohort"]].append(c)
    return [r for rs in cohorts.values() for r in rs[:16]]


def grounded_prompt(c, current, offered, encoder):
    q = c["question"]["text"]
    package = list(offered) if isinstance(offered, (list, tuple)) else [offered]
    addresses = {m["id"] for m in package}
    sessions = {m["conversation_id"] for m in package}
    antecedents = {m.get("reply_to") for m in package}
    symbols = tokens(q) | set().union(*(tokens(m["text"]) for m in package))
    order = sorted(
        (m for m in current if m["id"] not in addresses),
        key=lambda m: (
            m["id"] not in antecedents and m.get("reply_to") not in addresses,
            m["conversation_id"] not in sessions,
            -len(tokens(m["text"]) & symbols),
            m["timestamp"],
            m["id"],
        ),
    )
    selected = []
    for m in order:
        pack = prompt(q, [*selected, m], package)
        if encoder.encode(*pack).overflowing:
            continue
        selected.append(m)
    return prompt(q, selected, package)


def examples(c, *, encoder=None, mined=None, source_ids=False):
    sets = witnesses(c)
    needed = set().union(*sets)
    if not needed:
        return [], [], []
    originals = {m["id"]: m for m in c["history"]}
    ordered = {m["id"]: j for j, m in enumerate(c["history"])}
    negative = set(c.get("distractors", ())) - needed
    negative = sorted(negative, key=key)[:4]
    needed = sorted(needed, key=ordered.__getitem__)
    groups = {frozenset()}
    source_stock = frozenset()
    if encoder is not None and mined:
        source_stock = frozenset(
            mined["history"][i]["id"]
            for i in mined["options"][0]["indices"]
            if mined["history"][i]["id"] in originals
        )
        groups.add(source_stock)
    for s in sets:
        groups.add(s)
        groups.update(s - {i} for i in s)
        if source_stock:
            groups.update((source_stock | s) - {i} for i in s)
        if negative:
            groups.update((s - {i}) | {negative[0]} for i in s)
    inputs, labels, cross = [], [], []
    examined = {}

    def record(material, proposal):
        if source_ids:
            offered = proposal if isinstance(proposal, list) else [proposal]
            inputs.append((tuple(m["id"] for m in material), tuple(m["id"] for m in offered)))
        elif encoder is None:
            inputs.append(prompt(c["question"]["text"], material, proposal))
        else:
            inputs.append(grounded_prompt(c, material, proposal, encoder))

    def progress(s):
        return max(1 if not w else len(w & s) / len(w) for w in sets)

    for current in sorted(groups, key=lambda s: (len(s), sorted(s))):
        material = [originals[k] for k in sorted(current, key=ordered.__getitem__)]
        before = progress(current)
        for identity in (*needed, *negative):
            selected = identity in current
            if selected:
                status = [-1, int(progress(current - {identity}) < before), -1]
            else:
                useful = bool(progress(current | {identity}) > before)
                status = [int(useful), -1, int(identity in negative)]
                if identity not in negative:
                    examined.setdefault((identity, useful), []).append(len(labels))
            labels.append(status)
            record(material, originals[identity])
        if encoder is not None:
            proposals = {w - current for w in sets if len(w - current) > 1}
            for package in sorted(proposals, key=lambda s: (len(s), sorted(s))):
                valid = [originals[i] for i in sorted(package, key=ordered.__getitem__)]
                record(material, valid)
                labels.append([int(progress(current | package) > before), -1, 0])
                if negative:
                    bad = (package - {min(package, key=ordered.__getitem__)}) | {negative[0]}
                    rivals = [originals[i] for i in sorted(bad, key=ordered.__getitem__)]
                    record(material, rivals)
                    labels.append([0, -1, 1])
    for k in needed:
        cross.extend(
            (i, j) for i in examined.get((k, True), ()) for j in examined.get((k, False), ())
        )
    return inputs, labels, cross


def directory(native):
    return OUT / ("joint-native-parts" if native else "joint-parts")


def materialize(native):
    collection = roster()
    if native:
        extra = OUT / "spoken-fit-supplement.json"
        lock = read(OUT / "spoken-fit-supplement-pin.json")
        if digest(extra) != lock["weights_inputs"]:
            raise ValueError("Verified spoken contrast supervision changed")
        reviewed = read(extra)
        spoken = defaultdict(list)
        for case in sorted(reviewed, key=lambda c: key(c["case_id"])):
            spoken[case["family"]].append(case)
        source = []
        for i in range(max(map(len, spoken.values()))):
            source.extend(bucket[i] for bucket in spoken.values() if i < len(bucket))
            if len(source) >= 48:
                break
        source = source[:48]
    out = directory(native)
    out.mkdir(exist_ok=True)
    reader = ContextReader()
    for name, split in collection.items():
        tag = "train" if name == "fit" else "validation"
        proposals = (
            {
                v["case_id"]: v
                for v in rows(
                    Path("outputs/context-selection-representation") / f"mined-{tag}.jsonl"
                )
            }
            if native
            else {}
        )
        pool = cases(split)
        if native and name == "fit":
            pool = [*pool, *source]
        for i, c in enumerate(pool, 1):
            path = out / f"{name}-{i:04}.npz"
            if not path.exists():
                texts, target, matched = examples(
                    c,
                    encoder=reader.tokenizer if native else None,
                    mined=proposals.get(c["case_id"]),
                )
                if not texts:
                    continue
                arrays = [
                    reader.representations(texts[k : k + 12]) for k in range(0, len(texts), 12)
                ]
                next_path = path.with_suffix(".next.npz")
                np.savez_compressed(
                    next_path,
                    x=np.concatenate(arrays),
                    y=np.asarray(target, dtype="f"),
                    matches=np.asarray(matched, dtype="int32").reshape(-1, 2),
                    case=c["case_id"],
                )
                next_path.replace(path)
            if i % 25 == 0:
                print("Joint cross-encoded contexts", name, i, flush=True)


def load(name, native):
    x, y, pairs, w = [], [], [], []
    offset = 0
    for path in sorted(directory(native).glob(f"{name}-[0-9][0-9][0-9][0-9].npz")):
        with np.load(path, allow_pickle=False) as a:
            rows = a["x"]
            x.append(rows)
            y.append(a["y"])
            pairs.append(a["matches"] + offset)
            w.append(np.full(len(rows), 1 / len(rows), dtype="f"))
            offset += len(rows)
    return tuple(np.concatenate(t) for t in (x, y, pairs, w))


def train(native):
    x, y, pairs, w = load("fit", native)
    dev, observer, comp, _ = load("development", native)
    model = Model(Network.create(x, 3, 772))
    tag = "native-contextual" if native else "contextual"
    resume = OUT / ("joint-native-progress.npz" if native else "joint-progress.npz")
    registered = digest(OUT / "training-inventory.json")
    if native:
        registered += digest(OUT / "spoken-fit-supplement.json")
    start = 0
    if resume.exists():
        model = Model.load(resume)
        with np.load(resume, allow_pickle=False) as a:
            if str(a["registered"]) != registered:
                raise ValueError("Context supervision inputs changed")
            start = int(a["completed"])
    for epoch in range(start, 160, 20):
        model.network.fit(x, y, 20, w, pairs)
        stage = resume.with_suffix(".next.npz")
        np.savez_compressed(
            stage, **vars(model.network), registered=registered, completed=epoch + 20
        )
        stage.replace(resume)
        print("Joint contextual epochs", epoch + 20, flush=True)
    predicted = model.network.forward(dev)[0]
    valid = observer >= 0
    dest = NATIVE_MODEL if native else MODEL
    model.save(dest)
    write(
        OUT / f"{tag}-receipt.json",
        {
            "weights": digest(dest),
            "fitting_rows": len(x),
            "development_rows": len(dev),
            "directional_matches": int((predicted[comp[:, 0], 0] > predicted[comp[:, 1], 0]).sum()),
            "matched_comparisons": len(comp),
            "development_errors_by_head": (
                (((predicted >= 0) != (observer > 0)) & valid).sum(axis=0).astype(int).tolist()
            ),
            "parameters": sum(
                int(getattr(model.network, k).size) for k in ("first", "bias", "last", "final")
            ),
            "answering_calls": 0,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reuse-prepared", action="store_true")
    parser.add_argument("--native", action="store_true")
    args = parser.parse_args()
    if not args.reuse_prepared:
        materialize(args.native)
    train(args.native)
