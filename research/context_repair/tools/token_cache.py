"""Load the verified Qwen tokenizer without reconstructing the Python vocabulary."""

from hashlib import sha256

from iteration63_tokens import DEFAULT
from tokenizers import Tokenizer

from research.context_selection.data import digest, read, write

from ..data import OUT
from ..runtime import ANSWER, CAPACITY_RECEIPT, SETTINGS, Capacity

CACHE = OUT / "qwen-tokenizer.json"
PIN = OUT / "qwen-tokenizer-pin.json"


def prepare():
    verified = Capacity()
    verified.tokenizer.save(str(CACHE))
    write(PIN, {"tokenizer_sha256": digest(CACHE), "gguf": verified.metadata})


class CachedCapacity(Capacity):
    def __init__(self):
        accounting = read(CAPACITY_RECEIPT)["token_accounting"]
        lock = read(PIN)
        meta = lock["gguf"]
        if meta != accounting["gguf"] or lock["tokenizer_sha256"] != digest(CACHE):
            raise ValueError("Tokenizer cache does not match its verified materials")
        # Bind the lightweight load to the installed GGUF tokenizer metadata.
        remaining = meta["metadata_bytes"]
        sha = sha256()
        with DEFAULT.open("rb") as file:
            while remaining:
                block = file.read(min(remaining, 1024 * 1024))
                if not block:
                    raise ValueError("Installed GGUF is truncated")
                remaining -= len(block)
                sha.update(block)
        if sha.hexdigest() != meta["gguf_metadata_sha256"]:
            raise ValueError("Installed GGUF tokenizer metadata changed")
        self.tokenizer = Tokenizer.from_file(str(CACHE))
        self.metadata = meta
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


if __name__ == "__main__":
    prepare()
