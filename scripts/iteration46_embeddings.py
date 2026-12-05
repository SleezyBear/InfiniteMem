"""Experimental causal MiniLM representations in a disposable local index."""

import re
import sqlite3
from collections import Counter
from itertools import islice
from time import perf_counter, process_time

from llm_memory_lab.iteration9_context import exchanges, render
from llm_memory_lab.semantic import MAX_TOKENS, MODEL_BATCH

CONTEXTUAL = ("message", "sentence")
REPRESENTATIONS = ("standalone", "exchange", *CONTEXTUAL)
BREAK = re.compile(r"[.!?]+[\"'”’)]*(?=\s|$)|\n\s*\n")


def sentence_ranges(text):
    """Divide evaluated text into sentence-like original spans without editing it."""
    boundaries = [0, *(m.end() for m in BREAK.finditer(text) if m.end() < len(text)), len(text)]
    return list(zip(boundaries[:-1], boundaries[1:], strict=True))


class TokenWindows:
    def __init__(self, model):
        self.model = model
        self.np = model.np
        # The production tokenizer instance retains its original truncation/overflow settings.
        from tokenizers import Tokenizer

        self.tokenizer = Tokenizer.from_str(model.tokenizer.to_str())
        self.tokenizer.no_padding()
        self.tokenizer.no_truncation()
        self.cls = self.tokenizer.token_to_id("[CLS]")
        self.sep = self.tokenizer.token_to_id("[SEP]")
        if self.cls is None or self.sep is None:
            raise ValueError("The pinned tokenizer's special token IDs are unavailable.")
        self.stats = Counter()

    def bare(self, text):
        return self.tokenizer.encode(text, add_special_tokens=False)

    def prepare(self, segments, target):
        target_tokens = self.bare(target)
        prefix = self.bare("".join(segments)).ids
        for start in range(0, len(target_tokens.ids), MAX_TOKENS - 2):
            end = start + MAX_TOKENS - 2
            ids = target_tokens.ids[start:end]
            offsets = target_tokens.offsets[start:end]
            # A long target still receives representations for all overflow tokens.
            # Its target is never clipped to leave space for background.
            space = MAX_TOKENS - 2 - len(ids)
            context = prefix[-space:] if space else []
            self.stats.update(windows=1, target_tokens=len(ids), prefix_tokens=len(context))
            if prefix and not context:
                self.stats["windows_without_context"] += 1
            if len(context) < len(prefix):
                self.stats["prefix_tokens_omitted"] += len(prefix) - len(context)
            yield [self.cls, *context, *ids, self.sep], len(context) + 1, offsets

    def hidden(self, windows):
        np = self.np
        shape = len(windows), max(len(ids) for ids in windows)
        values = np.full(shape, self.model.pad, dtype=np.int64)
        mask = np.zeros(shape, dtype=np.int64)
        for row, ids in enumerate(windows):
            values[row, : len(ids)] = ids
            mask[row, : len(ids)] = 1
        start, cpu = perf_counter(), process_time()
        (hidden,) = self.model.session.run(
            ["last_hidden_state"],
            {"input_ids": values, "attention_mask": mask, "token_type_ids": np.zeros_like(mask)},
        )
        self.stats["hidden_ms"] += (perf_counter() - start) * 1000
        self.stats["hidden_cpu_ms"] += (process_time() - cpu) * 1000
        self.stats["token_slots"] += values.size
        self.stats["calls"] += 1
        if hidden.shape != (*shape, self.model.dimensions) or not np.isfinite(hidden).all():
            raise ValueError("MiniLM did not return finite token-level representations.")
        return hidden

    def vector(self, rows):
        np = self.np
        mean = np.mean(rows, axis=0, dtype=np.float32)
        return (mean / max(np.linalg.norm(mean), 1e-12)).astype("<f4", copy=False).tobytes()

    def verify(self):
        values = ["A compact café example.", "An overlong sample with café text. " * 110]
        short = self.model.tokenizer.encode(values[0])
        bare = self.bare(values[0])
        if short.ids != [self.cls, *bare.ids, self.sep] or short.offsets[1:-1] != bare.offsets:
            raise ValueError("Standalone special token layout or offsets differ.")
        ids, start, offsets = next(self.prepare([], values[0]))
        long = self.model.tokenizer.encode("echo " * 300)
        whole, _ = self.hidden([ids, long.ids])
        expected = self.model._embed([short, long])[0]
        pooled = self.vector(whole[: len(ids)])
        cosine = self.model.cosine(expected, [pooled])[0]
        if cosine < 0.99999 or start != 1 or len(offsets) != len(bare.ids):
            raise ValueError("Masked pooling does not reproduce the standalone vector.")
        windows = list(self.prepare(["user: Existing context.\n"], values[1]))
        actual_offsets = [offset for _, _, offsets in windows for offset in offsets]
        if actual_offsets != self.bare(values[1]).offsets or len(windows) < 2:
            raise ValueError("Context encoding lost target tokens on overflow.")
        from onnxruntime.capi.onnxruntime_pybind11_state import InvalidArgument, RuntimeException

        larger_windows = {}
        for length in (512, 513):
            try:
                self.hidden([[self.cls, *([bare.ids[0]] * (length - 2)), self.sep]])
                larger_windows[str(length)] = "accepted"
            except (InvalidArgument, RuntimeException) as error:
                larger_windows[str(length)] = type(error).__name__
        # Context capacity for this experiment is the approved sentence-encoder length.
        return {
            "output": "last_hidden_state",
            "dimensions": self.model.dimensions,
            "providers": self.model.providers,
            "approved_tokens": MAX_TOKENS,
            "runtime_larger_window_probes": larger_windows,
            "standalone_masked_pool_cosine": cosine,
            "overflow_windows": len(windows),
            "overflow_target_tokens": len(actual_offsets),
            "model": self.model.signature,
        }

    def representations(self, messages, pairs):
        """Index only linked targets. Roles and prior originals are context, never target tokens."""
        for target, predecessors in pairs.items():
            current = messages[target - 1]
            context = [
                f"{messages[seq - 1].role}: {messages[seq - 1].text}\n" for seq in predecessors
            ]
            context.append(f"{current.role}: ")
            sentence = sentence_ranges(current.text)
            index = 0
            saw_tokens = False
            for ids, first, offsets in self.prepare(context, current.text):
                saw_tokens = True
                targets = []
                for begin, end in offsets:
                    if not 0 <= begin < end <= len(current.text):
                        raise ValueError("Unexpected target token offsets.")
                    while end > sentence[index][1] and begin >= sentence[index][1]:
                        index += 1
                    if end > sentence[index][1]:
                        # Some tokenizer offsets can overlap punctuation boundaries.
                        # Assign the whole original token to its starting sentence.
                        self.stats["boundary_crossings"] += 1
                    targets.append(index)
                yield target, ids, first, targets
            if not saw_tokens:
                self.stats["empty_linked_targets"] += 1


class ContextIndex:
    def __init__(self, path, model):
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE vectors(seq, mode, vector)")
        self.db.execute("CREATE INDEX by_source ON vectors(seq)")
        self.model = model
        self.stats = Counter()

    def close(self):
        self.db.close()

    def insert(self, seq, mode, vector):
        self.db.execute("INSERT INTO vectors VALUES (?, ?, ?)", (seq, mode, vector))
        self.stats[f"{mode}_vectors"] += 1
        self.stats[f"{mode}_bytes"] += len(vector)

    def update(self, messages, *, guard=lambda: None):
        """Build causal rows from original update order, before any query is available."""
        wall = perf_counter()
        pairs = list(exchanges(messages))
        prefix = {}
        for earlier, target in pairs:
            if earlier >= target:
                raise ValueError("A contextual input contains a future source.")
            prefix.setdefault(target, set()).add(earlier)
        prefix = {target: sorted(prior) for target, prior in prefix.items()}
        self.stats.update(links=len(pairs), linked_messages=len(prefix), history=len(messages))
        self.late(messages, prefix, guard)
        self.stats["late_update_ms"] = (perf_counter() - wall) * 1000
        exchange_clock, exchange_cpu = perf_counter(), process_time()
        pair_rows = iter(pairs)
        while batch := list(islice(pair_rows, MODEL_BATCH)):
            bodies = [render(messages, pair) for pair in batch]
            encoded = self.model.encode(bodies)
            for (_, target), vectors in zip(batch, encoded, strict=True):
                for span in vectors:
                    self.insert(target, "exchange", span.vector)
            guard()
        self.stats["exchange_update_ms"] = (perf_counter() - exchange_clock) * 1000
        self.stats["exchange_cpu_ms"] = (process_time() - exchange_cpu) * 1000
        self.db.commit()
        self.stats["sqlite_bytes"] = (
            self.db.execute("PRAGMA page_count").fetchone()[0]
            * (self.db.execute("PRAGMA page_size").fetchone()[0])
        )
        self.stats["combined_update_ms"] = (perf_counter() - wall) * 1000
        return dict(self.stats)

    def late(self, messages, prefix, guard):
        windows = TokenWindows(self.model)
        rows = iter(windows.representations(messages, prefix))
        prior, result = None, []

        def flush(seq):
            if not result:
                return
            np = self.model.np
            hidden = np.concatenate([vectors for vectors, _ in result], axis=0)
            sentence_ids = np.asarray([key for _, keys in result for key in keys])
            self.insert(seq, "message", windows.vector(hidden))
            for key in np.unique(sentence_ids):
                self.insert(seq, "sentence", windows.vector(hidden[sentence_ids == key]))

        while batch := list(islice(rows, MODEL_BATCH)):
            output = windows.hidden([row[1] for row in batch])
            for matrix, (seq, _, first, keys) in zip(output, batch, strict=True):
                if seq != prior:
                    flush(prior)
                    result.clear()
                    prior = seq
                result.append((matrix[first : first + len(keys)].copy(), keys))
            guard()
        flush(prior)
        self.stats.update(windows.stats)

    def scores(self, candidate_sequences, query_vectors):
        scores = {name: {} for name in ("exchange", *CONTEXTUAL)}
        # Each candidate contributes its best same-mode span and original query span.
        for seq in candidate_sequences:
            rows = self.db.execute(
                "SELECT mode, vector FROM vectors WHERE seq=?", (seq,)
            ).fetchall()
            vectors = [row[1] for row in rows]
            if not vectors:
                continue
            best = [
                max(scores)
                for scores in zip(
                    *(self.model.cosine(query, vectors) for query in query_vectors), strict=True
                )
            ]
            for (mode, _), value in zip(rows, best, strict=True):
                scores[mode][seq] = max(value, scores[mode].get(seq, -1.0))
        return scores
