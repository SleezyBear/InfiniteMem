from itertools import combinations
from struct import pack
from types import SimpleNamespace

from tokenizers import AddedToken, Regex, Tokenizer
from tokenizers.models import BPE
from tokenizers.pre_tokenizers import ByteLevel, Sequence, Split

from llm_memory_lab.memory import Bundle, Expansion, Source
from llm_memory_lab.store import Message
from research.context_development.bounded_runtime import FastStockRuntime
from research.context_repair.tools import count_only_qwen
from research.context_selection.data import digest, write


def test_count_only_matches_native_bpe_with_byte_level_splits(tmp_path, monkeypatch):
    alphabet = {letter: i for i, letter in enumerate(sorted(ByteLevel.alphabet()))}
    extra = {text: len(alphabet) + i for i, text in enumerate(("aa", "aaa", "aaaa", "Ġa"))}
    vocabulary = alphabet | extra
    pairs = [("a", "a"), ("aa", "a"), ("aa", "aa"), ("Ġ", "a")]
    root = tmp_path / "packed"
    root.mkdir()
    source_pin = tmp_path / "pin.json"
    write(source_pin, {"tokenizer_sha256": "test-tokenizer"})
    monkeypatch.setattr(count_only_qwen, "PIN", source_pin)
    table = root / "merges.bin"
    width = count_only_qwen.WIDTH
    table.write_bytes(b"".join(
        pack("<QQ", (vocabulary[a] << width) | vocabulary[b],
             (rank << width) | vocabulary[a + b]) for rank, (a, b) in enumerate(pairs)
    ))
    manifest = {
        "merges_sha256": digest(table), "tokenizer_sha256": "test-tokenizer",
        "alphabet": alphabet, "special": ["<A>", "<A>x"],
    }
    write(root / "manifest.json", manifest)
    native = Tokenizer(BPE(vocab=vocabulary, merges=pairs))
    native.pre_tokenizer = Sequence([
        Split(Regex(count_only_qwen.PRE), behavior="isolated"),
        ByteLevel(add_prefix_space=False, use_regex=False),
    ])
    native.add_special_tokens([AddedToken(marker, special=True, normalized=False)
                               for marker in ("<A>", "<A>x")])
    counter = count_only_qwen.CountOnlyQwen(root)
    packed = root / "pair-index.bin"
    count_only_qwen.compile_index(table.read_bytes(), packed)
    write(root / "manifest.json", manifest | {"pair_index_sha256": digest(packed)})
    mapped = count_only_qwen.CountOnlyQwen(root)
    for text in ("", "a", "aaaaaaaa", "aaaaaa aaaaa", "a<A>x a", "a<A>b<A>x",
                 " emoji 🙂\n日本語 ", "a\x00a", "   a\t\r\n"):
        expected = len(native.encode(text).ids)
        assert len(counter.encode(text).ids) == expected
        assert len(mapped.encode(text).ids) == expected

    from iteration64_packing import Meter

    question = Message("q", "a", "", "user", "a<A>x\n  why?")
    timestamps = ("", "9:26 pm on 20 March, 2022", "a<A>", "just now!", "\t", "é", "\nA")
    sources = {
        f"m-{i}": Source(i, Message(f"m-{i}", "a", stamp, "user", f"Original {i}, <A>x"))
        for i, stamp in enumerate(timestamps)
    }
    template = {"reasoning": "off", "system_prompt": "a<A>x"}
    full = Meter(question, sources, native, template)
    indexed = count_only_qwen.QwenBoundaryMeter(
        question, sources, mapped, template,
        middle_count=lambda source: len(mapped.encode(" " + source.decode() + ",").ids),
    )
    for size in range(len(sources) + 1):
        for ids in combinations(sources, size):
            assert full.count(ids) == indexed.count(ids)
    from iteration64_packing import pack_tokens

    ordered = list(sources)
    bundles = [
        Bundle(sources[ordered[i]], (Expansion(sources[ordered[(i + 2) % 7]], "adjacent"),), ())
        for i in (5, 1, 3, 0, 4, 2, 6)
    ]
    engine = object.__new__(FastStockRuntime)
    engine.token_meter = lambda *args: indexed
    for cap in range(full.count(()), full.count(sources) + 1, 7):
        baseline = pack_tokens(question, bundles, indexed, cap)
        _, observed = engine.compression_stocks(
            question, bundles, sources, SimpleNamespace(limit=cap), "token",
        )
        assert observed == [m.id for m in baseline.evidence]


def test_fast_stock_matches_original_provenance_fallback_and_full_union():
    from iteration64_packing import pack_tokens

    question = Message("q", "session", "", "user", "Which topic?")
    originals = [
        Message("m1", "session", "", "user", "early point"),
        Message("m2", "session", "", "assistant", "response", "model", "m1"),
        Message("m3", "session", "", "user", "later correction"),
        Message("m4", "session", "", "assistant", "later response", "model", "m3"),
    ]
    sources = [Source(i, m) for i, m in enumerate(originals, 1)]
    bundles = [Bundle(sources[2], (Expansion(sources[3], "reply"),), ()),
               Bundle(sources[0], (Expansion(sources[1], "reply"),), ())]
    pool = {m.id: source for m, source in zip(originals, sources, strict=True)}
    meter = SimpleNamespace(count=lambda ids: 6 + sum(len(pool[i].message.text) for i in ids))
    engine = object.__new__(FastStockRuntime)
    engine.token_meter = lambda *args: meter
    for cap in range(8, 75):
        baseline = pack_tokens(question, bundles, meter, cap)
        _, selected = engine.compression_stocks(
            question, bundles, pool, SimpleNamespace(limit=cap), "token",
        )
        assert selected == [m.id for m in baseline.evidence]
