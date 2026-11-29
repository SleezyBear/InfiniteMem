"""Register the reserved NoLiMa document track without evaluating its outcomes."""

import argparse
import re
from dataclasses import asdict, dataclass
from pathlib import Path

from .external import safe_output, write_json
from .external_data import ExternalStore, opaque, pinned_file
from .iteration8 import digest, read
from .store import Message

VERSION = "iteration8-nolima-document-v1"
FIELDS = re.compile(r"\{([^{}]+)\}")
DISTRIBUTIONS = ("rand_shuffle", "rand_shuffle_long")
FILES = ("needle_set.json", "needle_set_w_Distractor.json")


class DocumentStore(ExternalStore):
    """Allow a document source type in the retrieval-only store."""

    _ROLE_CHECK = "role = 'document'"


@dataclass(frozen=True)
class Specification:
    release: str
    needle: str
    test: str
    modality: str
    haystack: int
    character: int
    insertion: int

    @property
    def family(self):
        return self.needle.removesuffix("Inv")

    @property
    def identity(self):
        return opaque(VERSION, *asdict(self).values())


def render(template, values):
    return FIELDS.sub(lambda match: values[match[1]], template)


def document_units(raw, size=950):
    """Pack complete released lines up to size, allowing long lines to stand alone."""
    pending = []
    length = 0
    for line in raw.splitlines(keepends=True):
        if pending and length + len(line) > size:
            yield "".join(pending)
            pending.clear()
            length = 0
        pending.append(line)
        length += len(line)
    if pending:
        yield "".join(pending)


def specifications(releases, backgrounds):
    for release, rows in releases.items():
        for row in rows:
            for test in row["tests"]:
                for modality in row["questions"]:
                    identity = opaque(VERSION, row["id"], test, modality)
                    haystack = int(identity[:8], 16) % len(backgrounds)
                    character = int(identity[8:16], 16) % len(row["character_set"])
                    insertion = int(identity[16:24], 16) % (len(backgrounds[haystack]) + 1)
                    yield Specification(
                        release, row["id"], test, modality, haystack, character, insertion
                    )


def materialize(spec, releases, backgrounds):
    row = next(row for row in releases[spec.release] if row["id"] == spec.needle)
    args = row["tests"][spec.test]["input_args"]
    answer = row["character_set"][spec.character]
    values = {str(i): value for i, value in enumerate(args, 1)}
    values["CHAR"] = answer
    needle = render(row["needle"], values)
    question_text = render(row["questions"][spec.modality], values)
    template = row.get("distractors", {}).get(spec.modality)
    distractor = render(template, values) if template else None
    units = backgrounds[spec.haystack].copy()
    units.insert(spec.insertion, needle)
    if distractor:
        units.insert(min(len(units), spec.insertion + 11), distractor)
    document = opaque(VERSION, spec.identity, "document")
    messages = [
        Message(opaque(document, i), document, "", "document", text) for i, text in enumerate(units)
    ]
    question = Message(
        opaque(spec.identity, "question"),
        opaque(spec.identity, "request"),
        "",
        "user",
        question_text,
    )
    return messages, question, messages[spec.insertion].id


def load_sources():
    releases = {}
    pins = []
    for filename in FILES:
        path, pin = pinned_file("nolima", filename)
        releases[filename] = read(path)
        pins.append(pin)
    manifest = read(Path("docs/datasets.manifest.json"))
    release = next(row for row in manifest["datasets"] if row["id"] == "nolima")
    entries = {row["path"]: row for row in release["files"]}
    backgrounds = []
    for directory in DISTRIBUTIONS:
        for index in range(1, 6):
            path = Path(f"datasets/nolima/haystack/{directory}/rand_book_{index}.txt")
            entry = entries[path.as_posix()]
            if path.stat().st_size != entry["bytes"] or digest(path) != entry["sha256"]:
                raise ValueError(f"NoLiMa haystack differs from its release pin: {path}")
            pins.append(entry)
            raw = path.read_bytes().decode("utf-8")
            units = list(document_units(raw))
            if not units or "".join(units) != raw:
                raise ValueError(f"Source segmentation changed the haystack: {path}")
            backgrounds.append(units)
    return releases, backgrounds, pins


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("outputs/iteration8/checkpoint1"))
    args = parser.parse_args()
    output = safe_output(args.output)
    releases, backgrounds, pins = load_sources()
    cases = {
        spec.identity: {**asdict(spec), "family": spec.family}
        for spec in specifications(releases, backgrounds)
    }
    if len(cases) != 116:
        raise ValueError("Unexpected NoLiMa case identities.")
    plan = {
        "version": VERSION,
        "set": "B",
        "source_component": "shared_book_pool",
        "pins": pins,
        "underlying_families": sorted({row["family"] for row in cases.values()}),
        "instances": cases,
    }
    path = output / "nolima-plan.json"
    if path.exists() and read(path) != plan:
        raise ValueError("Reserved NoLiMa plan has changed.")
    if not path.exists():
        write_json(path, plan, pretty=True)
    print(
        f"Reserved {len(cases)} instances from {len(plan['underlying_families'])} needle families."
    )


if __name__ == "__main__":
    main()
