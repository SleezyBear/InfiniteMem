"""Hold source evidence fixed when checking transfer to independently worded requests."""

import re

from research.context_selection.data import digest, read

from .counterfactual_data import DESTINATION, key, write_new

DATA = DESTINATION / "diverse-scale-v3"
PREDICATE = re.compile(r"^What did the (first|second) speaker explicitly say they (.+)\?$")
REASON = re.compile(r"^Why did the (first|second) speaker say, “(.+)”\?$")
BACKGROUND = re.compile(
    r"^What did the (first|second) speaker say about when or where they grew up\?$"
)


def wording(text):
    if match := REASON.fullmatch(text):
        return f'The {match[1]} speaker said, “{match[2]}”. What explanation did they give?'
    if match := BACKGROUND.fullmatch(text):
        return f"Recall the {match[1]} speaker's own account of where or when they grew up."
    if match := PREDICATE.fullmatch(text):
        speaker, predicate = match.groups()
        if predicate.startswith("had "):
            return f"Name the thing the {speaker} speaker reported having {predicate[4:]}."
        return f"From the {speaker} speaker's own words, recall what they {predicate}."
    return None


def main():
    source = DATA / "topical-development.json"
    if digest(source) != read(DATA / "topical-receipt.json")["development_sha256"]:
        raise ValueError("The frozen natural development data differ from the source receipt")
    untouched = read(source)["cases"]
    rows = []
    for row in untouched:
        alternate = wording(row["question"]["text"])
        if alternate is None:
            continue
        identity = key("topical-wording-probe-v3", row["case_id"], alternate)
        rows.append(row | {
            "case_id": identity,
            "question": row["question"] | {"id": identity + "-q", "text": alternate},
            "original_request_case_id": row["case_id"],
        })
    if not rows:
        raise ValueError("The verified wording probe is empty")
    write_new(DATA / "topical-development-wording-probe.json", {
        "source_roster_sha256": digest(source), "cases": rows,
        "scope": "Same development originals and evidence under different question wording.",
        "additional_independent_families": 0, "answering_calls": 0,
    })
    print(f"Frozen the wording probe on {len(rows)} existing development requests.", flush=True)


if __name__ == "__main__":
    main()
