"""Build scoped, independently checkable evidence tasks from original human dialogue."""

import argparse
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import combinations, product
from math import prod
from pathlib import Path

from research.context_interaction.data import original
from research.context_selection.data import digest, read

from .counterfactual_data import add_pair, key, write_new
from .counterfactual_diverse_training import DATA
from .counterfactual_topical import SPEAKER, inputs
from .counterfactual_training import material_signature

OUTPUT = DATA / "source-verified-v4"
# These are public task boundaries, never selection features. All original
# sentences are examined, including ones followed by unrelated sentences.
SENTENCES = re.compile(r"(?:^|(?<=[.!?])\s+)([^.!?]+)([.!?]+|$)")
START = re.compile(
    r"^(I\s+(?:(?:also|really|still|just|often|always|sometimes)\s+)?"
    r"(like|love|prefer|enjoy|hate|dislike|watched|visited|played|tried|"
    r"met|saw|bought|remember|used to |grew up |started |stopped ))\b(.*)$",
    re.I,
)
BECAUSE = re.compile(r"\s+because\s+", re.I)
OPEN_WORD = re.compile(r"\w+", re.UNICODE)
SIMPLE_ACTION = re.compile(
    r"^I (?:liked?|loved?|prefer(?:red)?|enjoy(?:ed)?|hate[ds]?|disliked?|"
    r"stopped|started|watched|visited|tried|played|bought)\b",
    re.I,
)
SHORT_REPLY = re.compile(r"^(?:yes|no|yeah|yep|nope)(?:[.!]+)?$", re.I)
DIRECT_QUESTION = re.compile(r"^(?:do|did|have|are|can|would) you [^?!]+\?$", re.I)
NESTED = re.compile(
    r"[,;:”“\"()]|\b(?:that|which|who|when|if|but|although|after|before|because)\b",
    re.I,
)
COLLECTIVE_LIMIT = 3


@dataclass(frozen=True)
class Request:
    mode: str
    role: str
    cue: str
    kind: str

    def prompt(self):
        who = SPEAKER[self.role]
        if self.mode == "exchange":
            return (
                f'Which original turns show “{self.cue}” was asked and how the {who} replied? '
                "Substantiate both sides of each distinct matching exchange."
            )
        if self.mode == "causal_clause":
            return (
                f'Complete the {who}’s original explanation beginning “{self.cue}”. '
                "Include each distinct continuation if that opening occurs more than once."
            )
        timing = "the earliest statement" if self.mode == "first" else "every distinct statement"
        return (
            f'What did the {who} explicitly write after “{self.cue}” in {timing} '
            'starting with that wording? Ignore capitalization and spacing in the opening.'
        )


def words(value):
    return OPEN_WORD.findall(value)


def sentences(text):
    for match in SENTENCES.finditer(text.strip()):
        # A question with the same opening is evidence of neither a statement
        # nor an explanation. A period is a sentence boundary in this task.
        if "?" not in match[2]:
            yield match[1].strip()


def starts_with(sentence, cue):
    boundary = re.match(re.escape(cue) + r"(?=\s|$)", sentence, re.I)
    if boundary:
        return sentence[boundary.end():].strip()
    return ""


def evidence(history, request):
    """Enumerate every distinct requested completion, with all original witnesses."""
    facts = defaultdict(set)
    if request.mode == "exchange":
        for previous, current in zip(history[:-1], history[1:], strict=True):
            if (current["role"] == request.role and previous["role"] != request.role
                    and previous["text"].strip() == request.cue
                    and SHORT_REPLY.fullmatch(current["text"].strip())):
                facts[current["text"].strip()].add(frozenset({previous["id"], current["id"]}))
        return dict(facts)
    for message in history:
        if message["role"] != request.role:
            continue
        for sentence in sentences(" ".join(message["text"].split())):
            result = starts_with(sentence, request.cue)
            if not result:
                continue
            facts[result].add(frozenset({message["id"]}))
            if request.mode == "first":
                return dict(facts)
    return dict(facts)


def minimal_options(facts):
    sets = {frozenset().union(*combo) for combo in product(*facts)}
    return sorted((sorted(s) for s in sets if not any(t < s for t in sets)),
                  key=lambda choice: (len(choice), choice))


def make_case(history, requests, family, session, *, full_history=None):
    facts = []
    for request in requests:
        witnesses = evidence(history, request)
        if len(witnesses) > COLLECTIVE_LIMIT:
            return None
        facts.extend((request, value, ids) for value, ids in witnesses.items())
    if not facts or len(facts) > COLLECTIVE_LIMIT:
        return None
    if prod(len(locations) for _, _, locations in facts) > 64:
        return None
    choices = minimal_options([locations for _, _, locations in facts])
    prompt = " ".join(request.prompt() for request in requests)
    identity = key("scoped-supervision-v4", session, prompt, *(m["id"] for m in history))
    necessary = sorted(set.intersection(*(set(option) for option in choices)))
    possible_supports = {
        h["id"] for h in history for req in requests
        if req.mode == "exchange" and req.role != h["role"] and req.cue == h["text"].strip()
    }
    supports = sorted(possible_supports & set(necessary))
    return {
        "case_id": identity,
        "question": {"id": identity + "-q", "conversation_id": session, "role": "user",
                     "timestamp": "", "text": prompt},
        "history": history, "accepted_selections": choices,
        "required_facts": sorted(set(necessary) - set(supports)),
        "supporting_originals": supports, "verified_distractors": [],
        "status": "sufficient" if full_history is None else "insufficient",
        "family": family, "source_service": "Topical-Chat human dialogue",
        "source_dialogues": [session], "source_row": session, "synthetic": full_history is not None,
        "distinction": "historical_prefix" if full_history is not None else (
            "joint_facts" if len(requests) > 1 else requests[0].kind
        ),
        "source_requests": [vars(request) for request in requests],
        "source_proof": [
            {"mode": request.mode, "speaker": request.role,
             "opening": request.cue, "completion": value,
             "original_sets": sorted(sorted(group) for group in ids)}
            for request, value, ids in facts
        ],
    }


def candidates(history, rejected):
    expected = set()
    for previous, current in zip(history[:-1], history[1:], strict=True):
        question = previous["text"].strip()
        if (previous["role"] != current["role"] and DIRECT_QUESTION.fullmatch(question)
                and SHORT_REPLY.fullmatch(current["text"].strip())
                and 4 <= len(words(question)) <= 17):
            expected.add(Request("exchange", current["role"], question, "reply_dependency"))
    for message in history:
        role = message["role"]
        for sentence in sentences(" ".join(message["text"].split())):
            if match := START.fullmatch(sentence):
                if len(words(match[3])) < 2:
                    rejected["incomplete_statement"] += 1
                else:
                    kind = "preference" if match[2].casefold() in {
                        "like", "love", "prefer", "enjoy", "hate", "dislike",
                    } else "experience"
                    expected.add(Request("all", role, match[1].strip(), kind))
            bounds = BECAUSE.split(sentence)
            if len(bounds) == 2:
                claim, reason = bounds
                if (SIMPLE_ACTION.match(claim) and not NESTED.search(claim)
                        and 4 <= len(words(claim)) <= 15 and 3 <= len(words(reason)) <= 32):
                    expected.add(
                        Request("causal_clause", role, claim + " because", "direct_reason"),
                    )
                else:
                    rejected["unverified_causal_scope"] += 1
    return sorted(expected, key=lambda r: key(r.mode, r.role, r.cue))


def same_question_prefix(history, requests, case, family, session):
    goal = {(request, value) for request in requests for value in evidence(history, request)}
    needed = {m for option in case["accepted_selections"] for m in option}
    endpoints = [i for i, m in enumerate(history) if m["id"] in needed]
    for stop in endpoints[1:]:
        prefix = history[:stop]
        retained = {(req, value) for req in requests for value in evidence(prefix, req)}
        if retained and retained < goal:
            return make_case(prefix, requests, family, session, full_history=history)
    return None


def self_contained(history, reference):
    line = reference["source_proof"][0]["completion"]
    prompt = f'Put this text in quotation marks and copy it as supplied: {line}'
    identity = key("scoped-self-contained-v4", reference["source_dialogues"][0], prompt)
    question = reference["question"] | {"id": identity + "-q", "text": prompt}
    return reference | {
        "case_id": identity, "question": question,
        "history": history, "status": "no_history_needed", "accepted_selections": [[]],
        "required_facts": [], "supporting_originals": [], "source_proof": [], "source_requests": [],
        "distinction": "self_contained", "synthetic": True,
    }


def compile_one(history, family, session, rejected):
    singles = []
    pairs = []
    cases = []
    seen = set()

    def admit(case):
        if case is None:
            return False
        if not verify(case, history):
            rejected["independent_source_scan_disagreement"] += 1
            return False
        signature = material_signature(case)
        if signature in seen:
            return False
        seen.add(signature)
        cases.append(case)
        return True

    for request in candidates(history, rejected):
        case = make_case(history, (request,), family, session)
        if not admit(case):
            rejected["duplicate_or_unbounded_task"] += 1
            continue
        singles.append((request, case))
        first_request = Request("first", request.role, request.cue, "chronology")
        if request.mode == "all" and len(case["source_proof"]) > 1:
            first = make_case(history, (first_request,), family, session)
            if admit(first):
                add_pair(pairs, case, first, "same_history_changed_requirement")
        partial = same_question_prefix(history, (request,), case, family, session)
        if admit(partial):
            add_pair(pairs, case, partial, "same_question_changed_history")
    for (_, a), (_, b) in zip(singles[::2], singles[1::2]):
        add_pair(pairs, a, b, "same_history_different_question")
    joints = 0
    for (r1, a), (r2, b) in combinations(singles, 2):
        if a["required_facts"] == b["required_facts"]:
            continue
        combined = make_case(history, (r1, r2), family, session)
        if not admit(combined):
            continue
        add_pair(pairs, combined, a, "same_history_changed_requirement")
        add_pair(pairs, combined, b, "same_history_changed_requirement")
        partial = same_question_prefix(history, (r1, r2), combined, family, session)
        if admit(partial):
            add_pair(pairs, combined, partial, "same_question_changed_history")
        joints += 1
        if joints == 2:
            break
    if singles:
        current = self_contained(history, singles[0][1])
        if admit(current):
            add_pair(pairs, singles[0][1], current, "same_history_new_intent")
    return cases, pairs


def verify(case, full_history):
    """Independently rescan both speakers and recompute the minimal evidence sets."""
    history = case["history"]
    if history != full_history[:len(history)]:
        return False
    if not case["source_requests"]:
        return case["status"] == "no_history_needed" and case["accepted_selections"] == [[]]
    full, scanned = {}, {}
    for index, request in enumerate(case["source_requests"]):
        cue = request["cue"]
        for i, message in enumerate(full_history):
            if message["role"] != request["role"]:
                continue
            add = []
            if request["mode"] == "exchange":
                if (i and full_history[i - 1]["role"] != message["role"]
                        and full_history[i - 1]["text"].strip() == cue):
                    reply = message["text"].strip()
                    if reply.lower().rstrip(".!") in ("yes", "no", "yeah", "yep", "nope"):
                        add.append((reply, {full_history[i - 1]["id"], message["id"]}))
            else:
                for line in re.split(r"(?<=[.!?])\s+", " ".join(message["text"].split())):
                    line = line.strip()
                    if line.endswith("?") or len(line) <= len(cue):
                        continue
                    if line[:len(cue)].casefold() == cue.casefold() and line[len(cue)].isspace():
                        add.append((line[len(cue):].strip().rstrip(".!"), {message["id"]}))
                        if request["mode"] == "first":
                            break
            for continuance, ids in add:
                item = (index, continuance)
                full.setdefault(item, set()).add(frozenset(ids))
                if i < len(history):
                    scanned.setdefault(item, set()).add(frozenset(ids))
            if add and request["mode"] == "first":
                break
    if case["status"] == "insufficient" and not (scanned.keys() < full.keys()):
        return False
    if case["status"] == "sufficient" and (scanned != full):
        return False
    reported = [
        (proof["mode"], proof["speaker"], proof["opening"], proof["completion"],
         frozenset(map(frozenset, proof["original_sets"]))) for proof in case["source_proof"]
    ]
    observed = [
        (case["source_requests"][i]["mode"], case["source_requests"][i]["role"],
         case["source_requests"][i]["cue"], result, frozenset(ids))
        for (i, result), ids in scanned.items()
    ]
    if set(reported) != set(observed):
        return False
    choices = {frozenset(r) for r in case["accepted_selections"]}
    if prod(map(len, scanned.values())) > 64:
        return False
    possible = {frozenset().union(*groups) for groups in product(*scanned.values())}
    return choices == {s for s in possible if not any(other < s for other in possible)}


def main(*, commit, samples=False):
    raw, sessions, excluded, source, registration = inputs()
    rejected = Counter()
    rows = {"fit": [], "development": []}
    comparisons = []
    prior_fitting_file = DATA / "topical-fit.json"
    prior_fitting = {family["family"] for family in read(prior_fitting_file)["cases"]}
    prior_development_file = DATA / "topical-development.json"
    prior_development = {family["family"] for family in read(prior_development_file)["cases"]}
    for session in sorted(sessions, key=key):
        article = raw[session]["article_url"]
        if article in excluded:
            continue
        family = key("topical-article-v3", article)
        # Preserve the existing article partition, including families that did
        # not produce a task in the earlier compiler.
        split = "development" if int(family[:2], 16) < 35 else "fit"
        if split == "fit" and family in prior_development:
            raise ValueError("A previous development article entered fitting")
        if split == "development" and family in prior_fitting:
            raise ValueError("A previous fitting article entered development")
        cases, pairs = compile_one(original(raw, session), family, session, rejected)
        rows[split].extend(cases)
        if split == "fit":
            comparisons.extend(pairs)
    receipt = {
        "source_sha256": source, "registration_sha256": registration,
        "compiler_sha256": digest(Path(__file__)),
        "eligible_sessions": len(sessions), "quarantine_counts": rejected,
        "categories": {s: Counter(row["distinction"] for row in values)
                       for s, values in rows.items()},
        "statuses": {s: Counter(row["status"] for row in values) for s, values in rows.items()},
        "distinct_cases": {s: len({material_signature(row) for row in values})
                           for s, values in rows.items()},
        "independent_families": {s: len({r["family"] for r in values})
                                 for s, values in rows.items()},
        "pair_types": Counter(edge["type"] for edge in comparisons), "answering_calls": 0,
    }
    if samples:
        fit = rows["fit"]
        for category in sorted(receipt["categories"]["fit"]):
            examples = sorted((r for r in fit if r["distinction"] == category),
                              key=lambda r: key("source-independent-qa", r["case_id"]))
            for row in examples[:3]:
                print(category, row["case_id"][:12], row["question"]["text"],
                      row["source_proof"], flush=True)
    if commit:
        OUTPUT.mkdir()
        for split, cases in rows.items():
            path = OUTPUT / f"{split}.json"
            write_new(path, {"cases": cases, "pairs": comparisons if split == "fit" else []})
            receipt[f"{split}_sha256"] = digest(path)
        write_new(OUTPUT / "source-receipt.json", receipt)
    print(receipt, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", action="store_true")
    parser.add_argument("--review-sample", action="store_true")
    args = parser.parse_args()
    main(commit=args.commit, samples=args.review_sample)
