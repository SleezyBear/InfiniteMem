"""Verified cross-conversation supervision inside realistic, routed multi-conversation stores.

Why. Open development requests at 25,000 originals fail mainly by selecting same-subject
originals of other conversations. The inherited fitting roster never contains a request
posed inside one conversation whose evidence lies in another, or a current conversation
whose similar content is out of scope; its only cross-conversation negatives are the
continuation distractor blocks. Conversation identity must inform, not decide, necessity,
so this module supplies both directions with verified labels.

Episodes. Verified units are placed into conversations of a fitting-side store:

* ``continuation`` reviewed continuation turns (scope: the conversation they continue);
* ``inconv_unscoped`` reviewed natural requests asked inside their own conversation;
* ``current_scoped`` the same requests saying "in this conversation";
* ``earlier_scoped`` the same requests asked later inside another conversation (half the
  time a same-subject conversation of the same article), saying "an earlier conversation";
* ``earlier_implicit`` asked inside another conversation with no conversation reference;
* ``joint`` two units from two conversations asked together, with or without reference;
* ``phrase_scope`` matched pairs: a cue opening a sentence of the same speaker in exactly two
  same-article conversations of the store; the request text differs only in "earlier in
  this conversation" versus "in one of our earlier conversations", which moves the evidence;
* ``reply`` matched pairs: identical text replying to one of those two cue sentences; the
  reply target moves the evidence.

Store and routes. Distractors are fitting-side Topical-Chat conversations outside the
full-scale evaluation store, outside every development board and protected article.
Every request is routed by the unchanged live route over the wave's store; a training row
is the routed history. Rows whose route misses all accepted options are dropped (counted).

Labels. Gold and same-conversation negatives come from the units' own verified labels or
from an exhaustive phrase rescan. A routed original outside them is a negative only if
(a) the request's scope excludes its conversation (explicit "this conversation", explicit
"an earlier conversation" for the current one, a reply target, a continuation turn), or
(b) for an in-scope conversation of a phrase request, it does not contain the cue, or
(c) it shares no salient content with the request or the evidence (no proper noun or
digit token and no content word of four or more letters in common; stricter than the
ConvoMem certificate). Everything else stays unlabeled. No teacher, no answering model.
"""

import argparse
import json
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter

from llm_memory_lab.store import Message
from research.context_interaction.data import original
from research.context_selection.data import digest, read

from .convomem_supervision import STOP, proper_nouns, words
from .counterfactual_data import DESTINATION, write_new
from .counterfactual_scoped_supervision import Request, evidence, minimal_options, sentences
from .counterfactual_verified_scale import audited_pairs, reason_to_exclude
from .requirement_binding_joint_evaluation import NATURAL
from .requirement_continuation_review import board_sessions, protected_articles, side_of, stable

ROOT = NATURAL / "xconv"
EVAL_BASE = NATURAL / "fullscale" / "base.json"
DISTRACTOR_TARGET = 25_000
WAVE_EPISODES = 240

CURRENT = (
    "{q} I'm asking about this conversation.",
    "Earlier in this chat: {q}",
    "In this conversation, {ql}",
    "{q} (Just from what we've said in this conversation.)",
    "Going back to something from this chat, {ql}",
    "Thinking about what we discussed in this conversation, {ql}",
    "{q} I mean here, in this chat.",
    "From earlier in this conversation: {ql}",
    "Quick question about this chat. {q}",
    "Based on this conversation only, {ql}",
)
EARLIER = (
    "In one of our earlier conversations, {ql}",
    "Thinking back to a previous chat we had, {ql}",
    "{q} This was in an earlier conversation, not this one.",
    "From a past conversation of ours: {ql}",
    "We talked about this another time. {q}",
    "Going back to an older conversation, {ql}",
    "Not from this chat, but from before: {ql}",
    "Remember when we talked a while ago? {q}",
    "{q} I'm thinking of a previous conversation.",
    "This came up in a different conversation. {q}",
)
JOINT_EARLIER = (
    "Two things from our earlier chats. {q1} And {q2l}",
    "{q1} Also, from a different conversation, {q2l}",
    "From our previous conversations: {q1} {q2}",
    "I have two questions about older chats. {q1} {q2}",
)
JOINT_PLAIN = ("{q1} And {q2l}", "{q1} Also, {q2l}", "{q1} {q2}")
PHRASE_BODY = {
    "user": ("I said something starting with “{cue}”. How did I finish that?",
             "how did I end the sentence that began “{cue}”?",
             "what came after “{cue}” when I said it?"),
    "assistant": ("you said something starting with “{cue}”. How did you finish that?",
                  "how did you end the sentence that began “{cue}”?",
                  "what came after “{cue}” when you said it?"),
}
PHRASE_SCOPE = {"current": ("Earlier in this conversation, ", "In this chat, "),
                "earlier": ("In one of our earlier conversations, ", "In a previous chat, ")}
REPLY_BODY = {
    "user": ("Remind me how I finished this sentence starting “{cue}”.",
             "What did I say after “{cue}” here?"),
    "assistant": ("Remind me how you finished this sentence starting “{cue}”.",
                  "What did you say after “{cue}” here?"),
}


def lower_first(text):
    if text.startswith(("I ", "I'", "I’")):
        return text
    return text[:1].lower() + text[1:]


def pick(options, *parts):
    return options[int(stable(*parts)[:8], 16) % len(options)]


def content(texts):
    strong, plain = set(), set()
    for text in texts:
        strong |= proper_nouns(text)
        for w in words(text):
            if not w or w in STOP:
                continue
            if any(c.isdigit() for c in w):
                strong.add(w)
            elif len(w) >= 4:
                plain.add(w)
    return strong | plain


def disjoint(text, vocabulary):
    return not (set(words(text)) & vocabulary)


# ---------------------------------------------------------------------------- inputs


def topical():
    from .counterfactual_topical import inputs
    from .requirement_binding_fullscale import reserved_conversations

    raw, allowed, excluded, source_sha, _ = inputs()
    development, _ = reserved_conversations()
    held = board_sessions() | development
    blocked = (excluded | {raw[s]["article_url"] for s in held if s in raw}
               | protected_articles(raw))
    evaluation = set(read(EVAL_BASE)["conversation_of"].values())
    pool = sorted(s for s in allowed
                  if s not in held and s not in evaluation
                  and raw[s]["article_url"] not in blocked
                  and side_of(raw[s]["article_url"]) == "fit")
    return raw, pool, source_sha


def natural_units():
    units = []
    for row in read(NATURAL / "natural-requests-fit.json")["cases"]:
        if row["status"] != "sufficient":
            continue
        units.append({"unit": row["case_id"], "conversation": row["question"]["conversation_id"],
                      "text": row["question"]["text"], "gold": row["accepted_selections"],
                      "negative": sorted(set(row["verified_unnecessary"])
                                         | set(row["verified_distractors"])),
                      "kind": row.get("request_kind")})
    return units


def continuation_units():
    by_conversation = defaultdict(list)
    for row in read(NATURAL / "continuation-fit2.json")["cases"]:
        if row["status"] != "sufficient":
            continue
        own = row["question"]["conversation_id"]
        prefix = [m["id"] for m in row["history"] if m["conversation_id"] == own]
        negative = (set(row["verified_unnecessary"]) | set(row["verified_distractors"]))
        by_conversation[own].append({
            "unit": row["case_id"], "conversation": own, "question": row["question"],
            "text": row["question"]["text"],
            "prefix": prefix, "gold": row["accepted_selections"],
            "negative": sorted(negative & set(prefix)),
            "supporting": row.get("supporting_originals") or [],
        })
    units = []
    for own, rows in sorted(by_conversation.items()):
        rows.sort(key=lambda r: stable("xconv-continuation", r["unit"]))
        units.extend(rows[:3])
    return units


# ---------------------------------------------------------------------------- planning


def openings(messages, role, low=3, high=6):
    """Sentence openings of a speaker (casefolded word prefixes), non-questions only."""
    found = set()
    for m in messages:
        if m["role"] != role:
            continue
        for sentence in sentences(" ".join(m["text"].split())):
            tokens = sentence.split()
            for k in range(low, min(high, len(tokens) - 1) + 1):
                found.add(" ".join(tokens[:k]).casefold())
    return found


def plan():
    raw, pool, source_sha = topical()
    article = {s: raw[s]["article_url"] for s in pool}
    by_article = defaultdict(list)
    for s in pool:
        by_article[article[s]].append(s)
    natural, continuation = natural_units(), continuation_units()
    unit_conversations = {u["conversation"] for u in natural + continuation}
    missing = unit_conversations - set(pool)
    natural = [u for u in natural if u["conversation"] not in missing]
    continuation = [u for u in continuation if u["conversation"] not in missing]
    # A conversation has one form everywhere: whole (it may also be a store distractor)
    # or a fixed prefix (it never enters the store beyond that prefix).
    whole = {u["conversation"] for u in natural}
    prefixed = {u["conversation"] for u in continuation}
    current_length, current_uses = {}, Counter()

    def length_of(s):
        return min(len(raw[s]["content"]), 4 + int(stable("xconv-length", s)[:2], 16) % 7)

    def current(candidates, salt, reuse=3):
        """A request-side conversation shown as a fixed prefix, reused at most ``reuse`` times."""
        for s in sorted(candidates, key=lambda c: stable("xconv-current", salt, c)):
            if s in whole or (s in prefixed and s not in current_length):
                continue
            if current_uses[s] >= reuse:
                continue
            current_length.setdefault(s, length_of(s))
            prefixed.add(s)
            current_uses[s] += 1
            return s
        raise ValueError("No request-side conversation is available")

    # Matched pairs first: a cue opening a sentence of one speaker in exactly two
    # same-article conversations of the pool.
    index = defaultdict(set)
    for s in pool:
        messages = original(raw, s)
        for role in ("assistant", "user"):
            for o in openings(messages, role):
                index[role, o].add(s)
    pairs = []
    for art in sorted(by_article, key=lambda a: stable("xconv-art", a)):
        members = sorted(by_article[art], key=lambda m: stable("xconv-pair", m))
        for _ in range(2):
            found = None
            for x in members:
                if x in prefixed:
                    continue
                for c in members:
                    if c == x or c in whole or c in prefixed:
                        continue
                    mx, mc = original(raw, x), original(raw, c)
                    for role in ("assistant", "user"):
                        # The rescan of "an earlier conversation" is exhaustive over the
                        # store, so a cue may also occur in one more conversation.
                        shared = sorted((o for o in openings(mx, role) & openings(mc, role)
                                         if len(index[role, o]) <= 3),
                                        key=lambda o: (len(index[role, o]), -len(o.split()),
                                                       stable("xconv-cue", x, c, o)))
                        if shared:
                            found = (x, c, role, shared[0])
                            break
                    if found:
                        break
                if found:
                    break
            if not found:
                break
            x, c, role, cue = found
            mc = original(raw, c)
            witness = next(i for i, m in enumerate(mc) if m["role"] == role and any(
                t.casefold().startswith(cue) for t in sentences(" ".join(m["text"].split()))))
            length = min(len(mc), witness + 1 + int(stable("xconv-tail", c)[:2], 16) % 4)
            whole.add(x)
            prefixed.add(c)
            pairs.append({"article": art, "x": x, "c": c, "role": role, "cue": cue,
                          "length": length})

    episodes = []
    for u in continuation:
        episodes.append({"id": stable("xconv-ep", "continuation", u["unit"]),
                         "scenario": "continuation", "units": [u["unit"]],
                         "parts": {u["conversation"]: {"prefix": u["prefix"]}},
                         "question": u["question"], "scope": "continuation"})
    for u in natural:
        x = u["conversation"]
        base_question = {"conversation_id": x, "timestamp": "", "role": "user", "model": None,
                         "reply_to": None}
        episodes.append({"id": stable("xconv-ep", "inconv", u["unit"]),
                         "scenario": "inconv_unscoped", "units": [u["unit"]],
                         "parts": {x: {"full": True}}, "scope": "unscoped",
                         "question": base_question | {"text": u["text"]}})
        text = pick(CURRENT, "current", u["unit"]).format(q=u["text"], ql=lower_first(u["text"]))
        episodes.append({"id": stable("xconv-ep", "current", u["unit"]),
                         "scenario": "current_scoped", "units": [u["unit"]],
                         "parts": {x: {"full": True}}, "scope": "current",
                         "question": base_question | {"text": text}})
        same = int(stable("xconv-same", u["unit"])[:2], 16) % 2 == 0
        c = None
        if same:
            try:
                c = current([s for s in by_article[article[x]] if s != x], u["unit"])
            except ValueError:
                c = None
        if c is None:
            same = False
            c = current([s for s in pool if article[s] != article[x]], u["unit"])
        text = pick(EARLIER, "earlier", u["unit"]).format(q=u["text"], ql=lower_first(u["text"]))
        episodes.append({"id": stable("xconv-ep", "earlier", u["unit"]),
                         "scenario": "earlier_scoped", "units": [u["unit"]],
                         "same_subject_current": same,
                         "parts": {x: {"full": True}, c: {"length": current_length[c]}},
                         "scope": "earlier", "question": {
                             "conversation_id": c, "timestamp": "", "role": "user",
                             "model": None, "reply_to": None, "text": text}})
        d = current([s for s in pool if article[s] != article[x]], "implicit" + u["unit"])
        episodes.append({"id": stable("xconv-ep", "implicit", u["unit"]),
                         "scenario": "earlier_implicit", "units": [u["unit"]],
                         "parts": {x: {"full": True}, d: {"length": current_length[d]}},
                         "scope": "unscoped", "question": {
                             "conversation_id": d, "timestamp": "", "role": "user",
                             "model": None, "reply_to": None, "text": u["text"]}})
    # Joint requests over two units from two different articles (two orderings).
    for turn in ("a", "b"):
        ordered = sorted(natural, key=lambda u: stable("xconv-joint", turn, u["unit"]))
        for a, b in zip(ordered[0::2], ordered[1::2]):
            if article[a["conversation"]] == article[b["conversation"]]:
                continue
            scoped = int(stable("xconv-joint-scope", a["unit"], b["unit"])[:2], 16) % 2 == 0
            template = pick(JOINT_EARLIER if scoped else JOINT_PLAIN, "joint", a["unit"],
                            b["unit"])
            text = template.format(q1=a["text"], q2=b["text"], q2l=lower_first(b["text"]))
            c = current([s for s in pool if article[s] not in (article[a["conversation"]],
                                                               article[b["conversation"]])],
                        "joint" + a["unit"] + b["unit"])
            episodes.append({"id": stable("xconv-ep", "joint", a["unit"], b["unit"]),
                             "scenario": "joint", "units": [a["unit"], b["unit"]],
                             "parts": {a["conversation"]: {"full": True},
                                       b["conversation"]: {"full": True},
                                       c: {"length": current_length[c]}},
                             "scope": "earlier" if scoped else "unscoped", "question": {
                                 "conversation_id": c, "timestamp": "", "role": "user",
                                 "model": None, "reply_to": None, "text": text}})
    for p in pairs:
        family = stable("xconv-family", p["x"], p["c"])
        body = pick(PHRASE_BODY[p["role"]], "body", family)
        for scope in ("current", "earlier"):
            prefix = pick(PHRASE_SCOPE[scope], "prefix", family, scope)
            text = prefix + lower_first(body.format(cue=p["cue"]))
            episodes.append({"id": stable("xconv-ep", "phrase", family, scope),
                             "scenario": "phrase_scope", "family": family, "scope": scope,
                             "phrase": p, "parts": {p["x"]: {"full": True},
                                                    p["c"]: {"length": p["length"]}},
                             "question": {"conversation_id": p["c"], "timestamp": "",
                                          "role": "user", "model": None, "reply_to": None,
                                          "text": text}})
        reply = pick(REPLY_BODY[p["role"]], "reply", family).format(cue=p["cue"])
        for side in ("x", "c"):
            episodes.append({"id": stable("xconv-ep", "reply", family, side),
                             "scenario": "reply", "family": family, "scope": "reply",
                             "reply_side": side, "phrase": p,
                             "parts": {p["x"]: {"full": True}, p["c"]: {"length": p["length"]}},
                             "question": {"conversation_id": p["c"], "timestamp": "",
                                          "role": "user", "model": None, "reply_to": side,
                                          "text": reply}})
    distractors, total = [], 0
    for s in sorted(pool, key=lambda s: stable("xconv-distractor", s)):
        if s in prefixed:
            continue
        distractors.append(s)
        total += len(raw[s]["content"])
        if total >= DISTRACTOR_TARGET:
            break
    for e in episodes:
        e["question"]["id"] = f"{e['id']}-q"
    result = {"source_sha256": source_sha, "episodes": episodes, "distractors": distractors,
              "distractor_originals": total,
              "scenarios": dict(Counter(e["scenario"] for e in episodes)),
              "units": {"natural": len(natural), "continuation": len(continuation),
                        "outside_pool_conversations": len(missing)}}
    ROOT.mkdir(parents=True, exist_ok=True)
    write_new(ROOT / "plan.json", result)
    print(json.dumps({k: v for k, v in result.items() if k not in ("episodes", "distractors")}))


# ---------------------------------------------------------------------------- stores


def episode_messages(raw, episode):
    out = {}
    for conversation, form in episode["parts"].items():
        messages = original(raw, conversation)
        if "prefix" in form:
            keep = set(form["prefix"])
            messages = [m for m in messages if m["id"] in keep]
        elif "length" in form:
            messages = messages[:form["length"]]
        out[conversation] = messages
    return out


def wave_plan(raw, episodes):
    waves = []
    for e in episodes:
        parts = {c: frozenset(m["id"] for m in ms) for c, ms in episode_messages(raw, e).items()}
        for wave in waves:
            if len(wave["episodes"]) < WAVE_EPISODES and all(
                    wave["parts"].get(c, v) == v for c, v in parts.items()):
                wave["parts"].update(parts)
                wave["episodes"].append(e["id"])
                break
        else:
            waves.append({"parts": dict(parts), "episodes": [e["id"]]})
    # Matched pairs must share a wave so both endpoints see the same store.
    return waves


def build_base(raw, distractors):
    sys.path.insert(0, str(Path("scripts").resolve()))
    from .bounded_runtime import BatchStockRuntime

    store = ROOT / "base.sqlite3"
    marker = ROOT / "base.json"
    if marker.exists():
        return
    for path in (store, store.with_suffix(".tokens.sqlite3")):
        path.unlink(missing_ok=True)
    messages = [Message(**m) for s in distractors for m in original(raw, s)]
    begin = perf_counter()
    with BatchStockRuntime(store) as runtime:
        for i in range(0, len(messages), 512):
            runtime.extend(messages[i:i + 512])
    write_new(marker, {"originals": len(messages), "conversations": len(distractors),
                       "seconds": perf_counter() - begin})


class Recorder:
    """Stands in for the binder only to observe the routed history; selects nothing."""

    def select(self, question, history):
        if self.history is None:
            self.history = list(history)
        return (), None


def capture(worker=0, workers=1):
    sys.path.insert(0, str(Path("scripts").resolve()))
    from .audit_live_inputs import load_settings
    from .bounded_runtime import BatchStockRuntime
    from .requirement_binding_live import BindingCapacityFailure, live_binding
    from .requirement_binding_resources import MAP
    from .semantic_features import MappedSemanticFeatures

    raw, _, _ = topical()
    planned = read(ROOT / "plan.json")
    episodes = {e["id"]: e for e in planned["episodes"]}
    build_base(raw, planned["distractors"])
    waves = wave_plan(raw, planned["episodes"])
    settings = load_settings(read(DESTINATION.parent / "takeover-qaconv-freeze.json"))
    output = ROOT / f"routes-{worker}.jsonl"
    done = set()
    if output.exists():
        done = {json.loads(line)["episode"] for line in output.read_text(
            encoding="utf8").splitlines() if line.strip()}
    work = ROOT / f"wave-{worker}"
    with output.open("a", encoding="utf8") as handle:
        for number, wave in enumerate(waves):
            if number % workers != worker:
                continue
            pending = [episodes[i] for i in wave["episodes"] if i not in done]
            if not pending:
                continue
            shutil.rmtree(work, ignore_errors=True)
            work.mkdir(parents=True)
            store = work / "history.sqlite3"
            shutil.copyfile(ROOT / "base.sqlite3", store)
            shutil.copyfile(ROOT / "base.tokens.sqlite3", store.with_suffix(".tokens.sqlite3"))
            added = {}
            for i in wave["episodes"]:
                for ms in episode_messages(raw, episodes[i]).values():
                    for m in ms:
                        added.setdefault(m["id"], m)
            with BatchStockRuntime(store) as runtime:
                runtime.extend([Message(**m) for m in added.values()])
                semantic = MappedSemanticFeatures(MAP, runtime.encoder.encoder,
                                                  canonical_spans=True)
                for e in pending:
                    q = dict(e["question"])
                    if e["scenario"] == "reply":
                        q["reply_to"] = target_of(raw, e)
                    question = Message(**q)
                    recorder = Recorder()
                    recorder.history = None
                    begin = perf_counter()
                    try:
                        live_binding(runtime, question, settings, None, semantic, recorder,
                                     matched_tokens=False)
                    except BindingCapacityFailure:
                        pass
                    routed = [vars(m) for m in recorder.history or ()]
                    handle.write(json.dumps({"episode": e["id"], "wave": number,
                                             "question": q, "routed": routed,
                                             "seconds": perf_counter() - begin}) + "\n")
                    handle.flush()
            print(json.dumps({"wave": number, "of": len(waves), "episodes": len(pending)}),
                  flush=True)
    shutil.rmtree(work, ignore_errors=True)


def target_of(raw, episode):
    p = episode["phrase"]
    conversation = p["x"] if episode["reply_side"] == "x" else p["c"]
    messages = episode_messages(raw, episode)[conversation]
    for m in messages:
        if m["role"] == p["role"] and any(s.casefold().startswith(p["cue"])
                                          for s in sentences(" ".join(m["text"].split()))):
            return m["id"]
    raise ValueError("The reply target has no cue sentence")


# ---------------------------------------------------------------------------- labels


def phrase_gold(messages, role, cue):
    """Exhaustive rescan of one scope: options and the originals that may restate the cue."""
    request = Request("all", role, cue, "phrase")
    facts = {}
    for completion, witnesses in evidence(messages, request).items():
        facts[completion] = witnesses
    # ``evidence`` matches the cue case-insensitively on sentence openings.
    options = [set(o) for o in minimal_options(list(facts.values()))] if facts else []
    containing = {m["id"] for m in messages if cue in " ".join(m["text"].split()).casefold()}
    return options, containing


def label(raw, episode, routed, units, wave_messages):
    """Return (accepted options, negatives, accounting) for one routed episode, or None."""
    ids = [m["id"] for m in routed]
    conversation_of = {m["id"]: m["conversation_id"] for m in routed}
    current = episode["question"]["conversation_id"]
    scenario, scope = episode["scenario"], episode["scope"]
    negatives, reasons = set(), Counter()
    if scenario in ("phrase_scope", "reply"):
        p = episode["phrase"]
        if scenario == "reply":
            target = episode["question"]["reply_to"]
            options = [{target}]
            in_scope = {target}
            negatives = {i for i in ids if i != target}
            reasons["reply_scope"] += len(negatives)
            vocabulary_texts = [p["cue"]]
        else:
            if scope == "current":
                scope_messages = [m for m in wave_messages if m["conversation_id"] == current]
            else:
                scope_messages = [m for m in wave_messages if m["conversation_id"] != current]
            options, containing = phrase_gold(scope_messages, p["role"], p["cue"])
            if not options:
                return None, Counter({"no_scope_evidence": 1})
            in_scope_conversations = ({current} if scope == "current"
                                      else set(conversation_of.values()) - {current})
            for i in ids:
                if conversation_of[i] not in in_scope_conversations:
                    negatives.add(i)
                    reasons["phrase_out_of_scope"] += 1
                elif i not in containing and not any(i in o for o in options):
                    negatives.add(i)
                    reasons["phrase_rescan"] += 1
        return options, negatives, reasons
    texts = [episode["question"]["text"]]
    options, own_negative, owned = [set()], set(), set()
    for unit_id in episode["units"]:
        u = units[unit_id]
        gold = [set(o) for o in u["gold"]]
        options = [a | b for a in options for b in gold]
        own_negative |= set(u["negative"])
        owned.add(u["conversation"])
        texts += [m["text"] for m in routed if any(m["id"] in o for o in gold)]
    vocabulary = content(texts)
    union = set().union(*options)
    # Another unit's conversation originals are only certified for the unit that owns them;
    # for every other part of a joint request they must also be salient-disjoint.
    unit_texts = {}
    for unit_id in episode["units"]:
        u = units[unit_id]
        unit_texts[u["conversation"]] = content([u["text"]] + [
            m["text"] for m in routed if any(m["id"] in set(o) for o in u["gold"])])
    for m in routed:
        i, c = m["id"], m["conversation_id"]
        if i in union:
            continue
        if c in owned:
            if i in own_negative and all(disjoint(m["text"], v) for cc, v in unit_texts.items()
                                         if cc != c):
                negatives.add(i)
                reasons["unit_verified"] += 1
            continue
        if scope == "continuation" or (scope == "current" and c != current):
            negatives.add(i)
            reasons["scope_current"] += 1
        elif scope == "earlier" and c == current:
            negatives.add(i)
            reasons["scope_earlier_excludes_current"] += 1
        elif disjoint(m["text"], vocabulary):
            negatives.add(i)
            reasons["salient_disjoint"] += 1
        else:
            reasons["unlabeled_overlap"] += 1
    return options, negatives, reasons


ELSEWHERE = ("earlier_scoped", "earlier_implicit", "joint")


def build(name, augment_current=False):
    """Write the routed rows (and audited pairs) as fitting supervision.

    With augment_current, an episode whose evidence lies outside the request's conversation
    also receives the request conversation's own originals that the route left out, after
    the routed history (they are the latest originals of the store). The live route rarely
    reaches them, so without this the fitting rows almost never show an original of the
    current conversation that is not needed, and a conversation-aware model learns that the
    current conversation is necessary by itself. The added originals are labeled by the same
    certificates as routed ones; the rows of these scenarios go to `{name}-elsewhere` so they
    can be weighted separately.
    """
    raw, _, source_sha = topical()
    planned = read(ROOT / "plan.json")
    episodes = {e["id"]: e for e in planned["episodes"]}
    units = {u["unit"]: u for u in natural_units() + continuation_units()}
    base_messages = [m for s in planned["distractors"] for m in original(raw, s)]
    records = {}
    for path in sorted(ROOT.glob("routes-*.jsonl")):
        for line in path.read_text(encoding="utf8").splitlines():
            if line.strip():
                r = json.loads(line)
                records[r["episode"]] = r
    waves = wave_plan(raw, planned["episodes"])
    wave_of = {i: n for n, w in enumerate(waves) for i in w["episodes"]}
    wave_texts = {}
    rows, counts, reasons = {}, Counter(), Counter()
    for episode_id, episode in episodes.items():
        r = records.get(episode_id)
        if r is None:
            counts["not_routed"] += 1
            continue
        episode = episode | {"question": r["question"]}
        n = wave_of[episode_id]
        if n not in wave_texts:
            added = {}
            for i in waves[n]["episodes"]:
                for ms in episode_messages(raw, episodes[i]).values():
                    for m in ms:
                        added.setdefault(m["id"], m)
            wave_texts = {n: base_messages + list(added.values())}
        routed = r["routed"]
        if augment_current and episode["scenario"] in ELSEWHERE:
            current = episode["question"]["conversation_id"]
            present = {m["id"] for m in routed}
            fields = list(routed[0]) if routed else None
            added = [m for m in episode_messages(raw, episode).get(current, ())
                     if m["id"] not in present]
            if fields:
                added = [{k: m.get(k) for k in fields} for m in added]
            counts[episode["scenario"] + ":current_originals_added"] += len(added)
            routed = routed + added
        result = label(raw, episode, routed, units, wave_texts[n])
        if result[0] is None:
            counts[episode["scenario"] + ":no_scope_evidence"] += 1
            continue
        options, negatives, why = result
        reasons.update(why)
        routed_ids = {m["id"] for m in routed}
        options = [o for o in options if o <= routed_ids]
        if not options:
            counts[episode["scenario"] + ":route_missed_evidence"] += 1
            continue
        minimal = [o for o in options if not any(p < o for p in options)]
        negatives -= set().union(*minimal)
        supporting = set()
        for unit_id in episode.get("units", ()):
            supporting |= set(units[unit_id].get("supporting", ())) & set().union(*minimal)
        case = stable("xconv-row-v1", episode_id)
        family = episode.get("family") or stable("xconv-family", *sorted(episode["parts"]))
        row = {
            "case_id": case, "family": family,
            "source_dialogues": sorted(episode["parts"]),
            "source_service": "Topical-Chat cross-conversation routed episode",
            "source_row": ",".join(episode.get("units", ())) or episode_id,
            "question": episode["question"], "history": routed,
            "required_facts": sorted(set.intersection(*minimal) - supporting),
            "supporting_originals": sorted(supporting),
            "verified_distractors": [], "verified_unnecessary": sorted(negatives),
            "masked_possible_restatements": [],
            "accepted_selections": [sorted(o) for o in minimal], "status": "sufficient",
            "distinction": f"xconv_{episode['scenario']}", "scope": episode["scope"],
            "same_subject_current": episode.get("same_subject_current"),
            "synthetic": episode["scenario"] in ("phrase_scope", "reply"),
            "original_request_verified": episode["scenario"] not in ("phrase_scope", "reply"),
            "episode": episode_id,
        }
        reason = reason_to_exclude(row)
        if reason:
            counts[episode["scenario"] + ":" + reason] += 1
            continue
        rows[episode_id] = row
        counts[episode["scenario"] + ":kept"] += 1
    pairs = []
    by_family = defaultdict(dict)
    for episode_id, row in rows.items():
        e = episodes[episode_id]
        if e["scenario"] in ("phrase_scope", "reply"):
            by_family[e["scenario"], e["family"]][e.get("reply_side") or e["scope"]] = row
    for (scenario, family), sides in by_family.items():
        keys = ("current", "earlier") if scenario == "phrase_scope" else ("c", "x")
        if not all(k in sides for k in keys):
            continue
        left, right = sides[keys[0]], sides[keys[1]]
        before = set().union(*map(set, left["accepted_selections"]))
        after = set().union(*map(set, right["accepted_selections"]))
        pairs.append({"left": left["case_id"], "right": right["case_id"],
                      "type": "scope_switch" if scenario == "phrase_scope"
                      else "same_question_reply_target",
                      "became_unnecessary": sorted(before - after),
                      "became_necessary": sorted(after - before), "aligned": []})
    approved, audit = audited_pairs(list(rows.values()), pairs)
    path = NATURAL / f"{name}.json"
    elsewhere = [r for r in rows.values()
                 if augment_current and r["distinction"].removeprefix("xconv_") in ELSEWHERE]
    kept = [r for r in rows.values() if r not in elsewhere]
    write_new(path, {"cases": kept, "pairs": approved})
    extra = {}
    if elsewhere:
        other = NATURAL / f"{name}-elsewhere.json"
        write_new(other, {"cases": elsewhere, "pairs": []})
        extra = {"elsewhere_sha256": digest(other), "elsewhere_rows": len(elsewhere)}
        write_new(NATURAL / f"{name}-elsewhere-receipt.json", {
            "sha256": digest(other), "rows": len(elsewhere), "part_of": f"{name}.json",
            "augment_current": True, "answering_calls": 0})
    write_new(NATURAL / f"{name}-receipt.json", extra | {
        "augment_current": augment_current,
        "sha256": digest(path), "rows": len(rows), "pairs": len(approved),
        "pair_audit": dict(audit), "counts": dict(sorted(counts.items())),
        "negative_reasons": dict(reasons), "plan_sha256": digest(ROOT / "plan.json"),
        "source_sha256": source_sha, "answering_calls": 0,
        "by_scenario": dict(Counter(r["distinction"] for r in rows.values())),
    })
    print(json.dumps(read(NATURAL / f"{name}-receipt.json"), indent=1))


# Held-out scope wording: none of these phrasings occur in the fitting episodes.
DEV_CURRENT = (
    "{q} Only counting what's in this chat.",
    "Within this conversation: {ql}",
    "{q} From this conversation, please.",
    "Looking just at our current chat, {ql}",
)
DEV_EARLIER = (
    "{q} We covered that in some other conversation.",
    "Back in a previous conversation of ours, {ql}",
    "Earlier, in another chat: {ql}",
    "{q} (That was a past conversation, not the current one.)",
)
DEV_JOINT = ("Two questions from past chats. {q1} Plus, {q2l}",
             "{q1} And from a separate conversation: {q2l}")


def dev_board():
    """Open natural development cases placed across conversations, scored at full scale.

    Units are the open ``natural`` and ``new-natural`` cases with their reviewed labels.
    Request-side conversations come from development-side articles outside every board,
    the evaluation store and the fitting pool. Scope wording is held out from fitting.
    """
    from .counterfactual_topical import inputs
    from .requirement_binding_fullscale import reserved_conversations
    from .requirement_binding_joint_evaluation import JOINT_BOARDS

    raw, allowed, excluded, source_sha, _ = inputs()
    development, fitting = reserved_conversations()
    held = board_sessions() | development
    evaluation = set(read(EVAL_BASE)["conversation_of"].values())
    blocked = excluded | protected_articles(raw)
    currents = sorted(s for s in allowed if raw[s]["article_url"] not in blocked
                      and s not in held and s not in evaluation and s not in fitting
                      and side_of(raw[s]["article_url"]) == "dev")
    length = {s: min(len(raw[s]["content"]), 4 + int(stable("xdev-length", s)[:2], 16) % 7)
              for s in currents}
    units = []
    for board in ("natural", "new-natural"):
        for case in read(JOINT_BOARDS[board][0])["cases"]:
            if case["status"] == "no_history_needed" or not case["accepted_selections"][0]:
                continue
            units.append((board, case))
    cases = []

    def prefix(s):
        return original(raw, s)[:length[s]]

    def make(kind, scope, text, conversation, history, options, unnecessary, units_used):
        identity = stable("xdev-case", kind, *units_used, text)
        return {"case_id": identity, "family": stable("xdev-family", *units_used),
                "question": {"id": f"{identity}-q", "conversation_id": conversation,
                             "timestamp": "", "role": "user", "text": text, "model": None,
                             "reply_to": None},
                "history": history, "accepted_selections": options,
                "supporting_originals": [], "verified_distractors": [],
                "verified_unnecessary": unnecessary, "status": "sufficient",
                "distinction": f"xdev_{kind}", "scope": scope, "units": list(units_used)}

    for board, u in units:
        q = u["question"]["text"]
        x = u["question"]["conversation_id"]
        hist = u["history"]
        negatives = sorted(set(u.get("verified_unnecessary") or ())
                           | set(u.get("verified_distractors") or ()))
        uid = u["case_id"]
        cases.append(make("current_scoped", "current",
                          pick(DEV_CURRENT, "xdev-c", uid).format(q=q, ql=lower_first(q)),
                          x, hist, u["accepted_selections"], negatives, [uid]))
        c = pick(currents, "xdev-cur", uid)
        cases.append(make("earlier_scoped", "earlier",
                          pick(DEV_EARLIER, "xdev-e", uid).format(q=q, ql=lower_first(q)),
                          c, hist + prefix(c), u["accepted_selections"],
                          negatives + [m["id"] for m in prefix(c)], [uid]))
        d = pick(currents, "xdev-imp", uid)
        cases.append(make("earlier_implicit", "unscoped", q, d, hist + prefix(d),
                          u["accepted_selections"], negatives, [uid]))
    ordered = sorted(units, key=lambda bu: stable("xdev-joint", bu[1]["case_id"]))
    for (_, a), (_, b) in zip(ordered[0::2], ordered[1::2]):
        xa, xb = a["question"]["conversation_id"], b["question"]["conversation_id"]
        if xa == xb:
            continue
        text = pick(DEV_JOINT, "xdev-j", a["case_id"]).format(
            q1=a["question"]["text"], q2l=lower_first(b["question"]["text"]))
        c = pick(currents, "xdev-jc", a["case_id"])
        options = [sorted(set(o1) | set(o2)) for o1 in a["accepted_selections"]
                   for o2 in b["accepted_selections"]]
        cases.append(make("joint", "earlier", text, c, a["history"] + b["history"] + prefix(c),
                          options, [m["id"] for m in prefix(c)], [a["case_id"], b["case_id"]]))
    path = NATURAL / "xconv-dev.json"
    write_new(path, {"cases": cases})
    write_new(NATURAL / "xconv-dev-receipt.json", {
        "sha256": digest(path), "rows": len(cases), "currents": len(currents),
        "by_kind": dict(Counter(c["distinction"] for c in cases)), "source_sha256": source_sha,
        "answering_calls": 0})
    print(json.dumps(read(NATURAL / "xconv-dev-receipt.json")))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("plan", "capture", "build", "dev-board"))
    parser.add_argument("--worker", type=int, default=0)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--name", default="xconv-fit")
    parser.add_argument("--augment-current", action="store_true")
    args = parser.parse_args()
    if args.command == "plan":
        plan()
    elif args.command == "capture":
        capture(args.worker, args.workers)
    elif args.command == "dev-board":
        dev_board()
    else:
        build(args.name, augment_current=args.augment_current)


if __name__ == "__main__":
    main()
