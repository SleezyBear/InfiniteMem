"""Exact memory-bounded BPE counting for the registered Qwen request format."""

import argparse
import heapq
import re
from functools import lru_cache
from mmap import ACCESS_READ, mmap
from pathlib import Path
from struct import Struct, iter_unpack, pack
from types import SimpleNamespace

from iteration63_tokens import PRE
from iteration64_packing import SegmentedMeter
from tokenizers import Regex
from tokenizers.pre_tokenizers import ByteLevel, Sequence, Split

from research.context_selection.data import digest, read, write

from ..data import OUT
from ..runtime import ANSWER, CAPACITY_RECEIPT, SETTINGS, Capacity
from .token_cache import CACHE, PIN

DEFAULT = OUT / "qwen-count-only"
WIDTH = 18
MASK = (1 << WIDTH) - 1
RECORD = Struct("<QQ")
MOD64 = (1 << 64) - 1


def hash_index(pair, mask):
    pair = (pair ^ (pair >> 23)) * 11400714819323198485 & MOD64
    return (pair ^ (pair >> 31)) & mask


def compile_index(source, destination):
    slots = 1 << (len(source) // RECORD.size * 2 - 1).bit_length()
    packed = bytearray(RECORD.size * slots)
    for key, value in iter_unpack("<QQ", source):
        tag = key + 1
        slot = hash_index(key, slots - 1)
        while RECORD.unpack_from(packed, slot * RECORD.size)[0]:
            slot = (slot + 1) & (slots - 1)
        RECORD.pack_into(packed, slot * RECORD.size, tag, value)
    with destination.open("xb") as file:
        file.write(packed)


class MappedPairs:
    def __init__(self, path):
        with path.open("rb") as file:
            self.entries = mmap(file.fileno(), 0, access=ACCESS_READ)
        self.mask = len(self.entries) // RECORD.size - 1
        if self.mask & (self.mask + 1):
            raise ValueError("Invalid mapped tokenizer index")

    def get(self, pair):
        slot = hash_index(pair, self.mask)
        wanted = pair + 1
        while True:
            key, value = RECORD.unpack_from(self.entries, slot * RECORD.size)
            if key == wanted:
                return value
            if key == 0:
                return None
            slot = (slot + 1) & self.mask


def prepare(destination, *, mapped=False):
    pin = read(PIN)
    if digest(CACHE) != pin["tokenizer_sha256"]:
        raise ValueError("The registered Qwen tokenizer cache changed")
    encoded = read(CACHE)
    model = encoded["model"]
    settings = ("dropout", "unk_token", "continuing_subword_prefix", "end_of_word_suffix")
    if (model["type"] != "BPE" or any(model[k] for k in settings)
            or encoded["normalizer"] or model["ignore_merges"] or model["byte_fallback"]):
        raise ValueError("Unsupported tokenizer configuration for exact count-only BPE")
    special = encoded["added_tokens"]
    flags = ("single_word", "lstrip", "rstrip", "normalized")
    if any(not row["special"] or any(row[k] for k in flags) for row in special):
        raise ValueError("Unsupported added-token configuration")
    vocabulary = model["vocab"]
    if max(vocabulary.values()) > MASK:
        raise ValueError("Token identifiers exceed the packed vocabulary width")
    alphabet = {key: value for key, value in vocabulary.items() if len(key) == 1}
    destination.mkdir()
    table = destination / "merges.bin"
    with table.open("xb") as output:
        for rank, entry in enumerate(model["merges"]):
            left, right = entry.split(" ") if isinstance(entry, str) else entry
            lookup = (vocabulary[left] << WIDTH) | vocabulary[right]
            value = (rank << WIDTH) | vocabulary[left + right]
            output.write(pack("<QQ", lookup, value))
    mapped_path = destination / "pair-index.bin"
    if mapped:
        compile_index(table.read_bytes(), mapped_path)
    write(destination / "manifest.json", {
        "tokenizer_sha256": pin["tokenizer_sha256"], "merges_sha256": digest(table),
        "pair_index_sha256": digest(mapped_path) if mapped else None,
        "alphabet": alphabet, "special": [row["content"] for row in special],
    })


class CountOnlyQwen:
    def __init__(self, directory):
        expected = read(PIN)["tokenizer_sha256"]
        manifest = read(directory / "manifest.json")
        merges = directory / "merges.bin"
        if manifest["tokenizer_sha256"] != expected or digest(merges) != manifest["merges_sha256"]:
            raise ValueError("Count-only tokenizer differs from its verified source")
        self.alphabet = manifest["alphabet"]
        if manifest.get("pair_index_sha256"):
            index = directory / "pair-index.bin"
            if digest(index) != manifest["pair_index_sha256"]:
                raise ValueError("Mapped Qwen pair index differs from its manifest")
            self.merges = MappedPairs(index)
        else:
            self.merges = dict(iter_unpack("<QQ", merges.read_bytes()))
        registered = sorted(manifest["special"], key=lambda value: (-len(value), value))
        self.special = re.compile("(" + "|".join(map(re.escape, registered)) + ")")
        self.split = Sequence([
            Split(Regex(PRE), behavior="isolated"),
            ByteLevel(add_prefix_space=False, use_regex=False),
        ])
        self.piece_count = lru_cache(maxsize=8192)(self._piece_count)

    def _piece_count(self, value):
        items = [self.alphabet[code] for code in value]
        if len(items) < 2:
            return len(items)
        partial = len(items)
        before = [i - 1 for i in range(partial)]
        after = [i + 1 for i in range(partial - 1)] + [-1]
        offers = []

        def offer(i, j):
            if i != -1 and j != -1:
                pair = (items[i] << WIDTH) | items[j]
                encoded = self.merges.get(pair)
                if encoded is not None:
                    heapq.heappush(offers, (encoded >> WIDTH, i, j, pair, encoded & MASK))

        for i in range(partial - 1):
            offer(i, i + 1)
        while offers:
            _, i, j, pair, token = heapq.heappop(offers)
            if after[i] != j or (items[i] << WIDTH) | items[j] != pair:
                continue
            items[i] = token
            following = after[j]
            after[j] = -1
            after[i] = following
            if following != -1:
                before[following] = i
            partial -= 1
            offer(before[i], i)
            offer(i, following)
        return partial

    def encode(self, text, *, add_special_tokens=False):
        if add_special_tokens:
            raise ValueError("The registered serializer emits its own special tokens")
        segments = self.special.split(text)
        count = len(segments) // 2
        for source in segments[::2]:
            pieces = self.split.pre_tokenize_str(source)
            count += sum(self.piece_count(token) for token, _ in pieces)
        return SimpleNamespace(ids=range(count))


class CountOnlyCapacity(Capacity):
    def __init__(self, directory=DEFAULT):
        accounting = read(CAPACITY_RECEIPT)["token_accounting"]
        meta = read(PIN)["gguf"]
        if meta != accounting["gguf"]:
            raise ValueError("Tokenizer pin differs from the registered capacity")
        self.tokenizer = CountOnlyQwen(directory)
        self.metadata = meta | {"counter": "pinned-count-only-qwen-v1"}
        self.limit = accounting["maximum_input_tokens"]
        self.reserve = accounting["reserved_output_tokens"]
        if self.limit + self.reserve != accounting["configured_context"]:
            raise ValueError("Configured token allowance differs")
        self.template = SETTINGS | {
            "model": accounting["model"]["instance"], "system_prompt": ANSWER, "input": "",
            "max_output_tokens": self.reserve,
        }

    def meter(self, question, messages, *, token_parts=None):
        parts = self.token_parts if token_parts is None else token_parts
        return QwenBoundaryMeter(question, messages, self.tokenizer, self.template,
                                 middle_count=parts.count)


class QwenBoundaryMeter(SegmentedMeter):
    """Reuse exact indexed counts for first and last JSON objects where the split permits."""

    def __init__(self, question, pool, tokenizer, template, *, middle_count):
        super().__init__(question, pool, tokenizer, template, middle_count=middle_count)
        self.first_delta = self.fragment(self.head + '{"') - self.fragment(' {"')
        self.last_delta = {
            ending: self.fragment(ending + self.tail) - self.fragment(ending + ',')
            for ending in ('"}', ' ""}')
        }

    def fragment(self, text):
        return len(self.tokenizer.encode(text, add_special_tokens=False).ids)

    def _part(self, kind, key):
        if kind == "middle":
            return super()._part(kind, key)
        values = self.case["messages"][key]
        if kind == "first" and min(values) == "conversation_id":
            # Both punctuation runs stop before the initial letter in conversation_id.
            return self._part("middle", key) + self.first_delta
        if kind == "last" and max(values) == "timestamp" and isinstance(values["timestamp"], str):
            stamp = values["timestamp"]
            # A JSON delimiter space, or an ASCII alphanumeric immediately before
            # the closing quote, separates the terminal punctuation run.
            if not stamp:
                return self._part("middle", key) + self.last_delta[' ""}']
            if stamp[-1].isascii() and stamp[-1].isalnum():
                return self._part("middle", key) + self.last_delta['"}']
        return super()._part(kind, key)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT)
    parser.add_argument("--mapped", action="store_true")
    args = parser.parse_args()
    prepare(args.output, mapped=args.mapped)


if __name__ == "__main__":
    main()
