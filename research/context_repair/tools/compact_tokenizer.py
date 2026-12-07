"""Build the same Qwen tokenizer with shorter temporary vocabulary lifetimes."""

from hashlib import sha256

from iteration63_tokens import DEFAULT, PRE, header
from tokenizers import AddedToken, Regex, Tokenizer
from tokenizers.models import BPE
from tokenizers.pre_tokenizers import ByteLevel, Sequence, Split

from research.context_selection.data import read

from ..runtime import ANSWER, CAPACITY_RECEIPT, SETTINGS, Capacity


def qwen():
    expected = read(CAPACITY_RECEIPT)["token_accounting"]["gguf"]
    params, checksum, size = header(DEFAULT)
    prefix = "tokenizer.ggml."
    if (
        checksum != expected["gguf_metadata_sha256"]
        or size != expected["metadata_bytes"]
        or params[prefix + "model"] != "gpt2"
        or params[prefix + "pre"] != "qwen35"
        or sha256(params["tokenizer.chat_template"].encode()).hexdigest()
        != expected["template_sha256"]
    ):
        raise ValueError("Local tokenizer differs from the registered Qwen metadata")
    raw = params.pop(prefix + "tokens")
    types = params.pop(prefix + "token_type")
    special = [
        AddedToken(t, special=True, normalized=False)
        for t, kind in zip(raw, types, strict=True)
        if kind in (3, 4)
    ]
    del types
    vocab = {t: i for i, t in enumerate(raw)}
    del raw
    merges = [tuple(x.split(" ")) for x in params.pop(prefix + "merges")]
    del params
    model = BPE(vocab, merges)
    del vocab, merges
    tok = Tokenizer(model)
    del model
    tok.pre_tokenizer = Sequence(
        [Split(Regex(PRE), behavior="isolated"), ByteLevel(add_prefix_space=False, use_regex=False)]
    )
    tok.add_special_tokens(special)
    return tok, expected


class CompactCapacity(Capacity):
    def __init__(self):
        self.tokenizer, self.metadata = qwen()
        accounting = read(CAPACITY_RECEIPT)["token_accounting"]
        self.limit = accounting["maximum_input_tokens"]
        self.reserve = accounting["reserved_output_tokens"]
        if self.limit + self.reserve != accounting["configured_context"]:
            raise ValueError("Configured token allowance differs")
        self.template = SETTINGS | {
            "model": accounting["model"]["instance"],
            "system_prompt": ANSWER,
            "input": "",
            "max_output_tokens": self.reserve,
        }
