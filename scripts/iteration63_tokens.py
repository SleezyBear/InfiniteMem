"""Read and count with the installed Qwen GGUF vocabulary. Never load tensors."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from struct import calcsize, unpack

from tokenizers import AddedToken, Regex, Tokenizer
from tokenizers.models import BPE
from tokenizers.pre_tokenizers import ByteLevel, Sequence, Split

DEFAULT = (
    Path.home() / ".lmstudio/models/lmstudio-community/Qwen3.5-4B-GGUF"
    / "Qwen3.5-4B-Q4_K_M.gguf"
)
FORMATS = {0: "B", 1: "b", 2: "H", 3: "h", 4: "I", 5: "i", 6: "f",
           7: "?", 10: "Q", 11: "q", 12: "d"}
# Unicode split used for the qwen35 vocabulary in llama.cpp.
PRE = (
    r"(?i:'s|'t|'re|'ve|'m|'ll|'d)|[^\r\n\p{L}\p{N}]?[\p{L}\p{M}]+|"
    r"\p{N}| ?[^\s\p{L}\p{M}\p{N}]+[\r\n]*|\s*[\r\n]+|\s+(?!\S)|\s+"
)


def header(path):
    with path.open("rb") as f:
        magic, version, _, count = unpack("<4sIQQ", f.read(24))
        if magic != b"GGUF" or version != 3 or count > 1024:
            raise ValueError("Expected local GGUF v3 model metadata")

        def number(fmt):
            return unpack("<" + fmt, f.read(calcsize("<" + fmt)))[0]

        def value(kind, keep):
            if kind == 8:
                size = number("Q")
                if not keep:
                    f.seek(size, 1)
                    return None
                return f.read(size).decode("utf-8")
            if kind == 9:
                elem, size = number("I"), number("Q")
                if not keep and elem in FORMATS:
                    f.seek(size * calcsize("<" + FORMATS[elem]), 1)
                    return None
                if not keep:
                    for _ in range(size):
                        value(elem, False)
                    return None
                return [value(elem, True) for _ in range(size)]
            return number(FORMATS[kind])

        params = {}
        for _ in range(count):
            key = value(8, True)
            kind = number("I")
            keep = key.startswith("tokenizer.") or key in (
                "general.name", "general.architecture", "general.file_type"
            )
            item = value(kind, keep)
            if keep:
                params[key] = item
        end = f.tell()
        f.seek(0)
        checksum = sha256(f.read(end)).hexdigest()
    return params, checksum, end


def build(path=DEFAULT):
    config, checksum, size = header(path)
    prefix = "tokenizer.ggml."
    if config[prefix + "model"] != "gpt2" or config[prefix + "pre"] != "qwen35":
        raise ValueError("Unexpected tokenizer metadata")
    raw = config[prefix + "tokens"]
    merges = [tuple(x.split(" ")) for x in config[prefix + "merges"]]
    tok = Tokenizer(BPE({t: i for i, t in enumerate(raw)}, merges))
    tok.pre_tokenizer = Sequence([
        Split(Regex(PRE), behavior="isolated"),
        ByteLevel(add_prefix_space=False, use_regex=False),
    ])
    special = [AddedToken(t, special=True, normalized=False)
               for t, kind in zip(raw, config[prefix + "token_type"], strict=True)
               if kind in (3, 4)]
    tok.add_special_tokens(special)
    meta = {
        "gguf_metadata_sha256": checksum, "metadata_bytes": size, "filename": path.name,
        "model_name": config["general.name"], "file_type": config["general.file_type"],
        "tokenization": config[prefix + "pre"], "token_types": Counter(
            config[prefix + "token_type"]
        ),
        "model_bytes": path.stat().st_size,
        "template_sha256": sha256(config["tokenizer.chat_template"].encode()).hexdigest(),
    }
    return tok, config, meta


def formatted(request):
    """Text-only system/user branch with thinking disabled and no tools or attachments."""
    if request["reasoning"] != "off":
        raise ValueError("Unexpected reasoning mode")
    system = request["system_prompt"].strip()
    user = request["input"].strip()
    return (
        f"<|im_start|>system\n{system}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n"
        "<|im_start|>assistant\n<think>\n\n</think>\n\n"
    )
