from copy import deepcopy

from llm_memory_lab.assembly import assemble_provenance
from llm_memory_lab.iteration8_checkpoint3 import COMBINED, metrics, trace_pipeline
from llm_memory_lab.iteration8_evidence_filter import Rule, observe, retain
from llm_memory_lab.iteration8_evidence_report import changes
from llm_memory_lab.iteration8_threshold_eval import Labels
from llm_memory_lab.memory import Bundle, Expansion, Source
from llm_memory_lab.store import Message


def message(key, text, parent=None):
    return Message(key, "thread", "", "user", text, reply_to=parent)


def test_filter_retains_original_exchanges_and_duplicate_occurrences():
    q = message("q", "Was the option accepted?")
    originals = [
        message("first", "We might wait."),
        message("endorsement", "Yes, that option.", "first"),
        message("later", "We might wait."),
        message("other", "Distinct unrelated note."),
    ]
    sources = {i: Source(i, source) for i, source in enumerate(originals, 1)}
    admission = {2: {"bm25": [-3, 1, 1], "semantic": [0.8, 1, 0, 1]}}
    semantic = [(0.8, -2, 0, 1), (0.8, -3, 0, 1), (0.1, -1, 0, 1)]
    saved_provenance = deepcopy(admission)
    rule = Rule("cosine", 0.5)
    features = observe(q, sources, admission, [(2, -3)], semantic, {}, rule=rule)
    full_features = observe(q, sources, admission, [(2, -3)], semantic, {})
    assert retain(features, rule) == retain(full_features, rule) == {1, 2, 3}
    assert retain(full_features, Rule("cosine", 0.5, replies=False)) == {2, 3}
    assert retain(full_features, Rule("cosine", 0.9)) == set()
    assert admission == saved_provenance
    assert [source.message for source in sources.values()] == originals


def test_mask_preserves_expansion_only_record_and_original_assembly_budget():
    q = message("q", "What should I do?")
    removed = Source(1, message("removed", "Distractor" * 900))
    original = Source(2, message("kept", "Preserve \u00e9 and chronology."))
    bundles = [Bundle(removed, (Expansion(original, "previous"),), ())]
    baseline = assemble_provenance(q, bundles, 6000)
    assert baseline == assemble_provenance(q, bundles, 6000, retained={"removed", "kept"})
    filtered = assemble_provenance(q, bundles, 6000, retained={"kept"})
    assert filtered.evidence == [original.message]
    assert filtered.characters <= 6000 and not filtered.omitted_ids
    assert assemble_provenance(q, bundles, 6000, retained=set()).evidence == []
    assert bundles[0].seed == removed


def test_trace_order_and_filter_losses_remain_separate_from_evaluator_labels():
    messages = [message("a", "Draft."), message("b", "Accepted.", "a")]
    q = message("q", "Did we accept the draft?")
    trace = {
        "policies": {
            COMBINED: {
                "admission": {"2": {"semantic": [0.8, 1, 0, 1]}},
                "links": [(2, 1, "explicit_reply", None)],
            }
        },
        "metadata": [(2, "b", "thread", "a", len(messages[1].text), 0)],
    }
    bundles, sources, admission, incoming = trace_pipeline(messages, trace)
    features = observe(q, sources, admission, [], [(0.8, -2, 0, 1)], incoming)
    source_rule = Rule("cosine", 0.5, replies=False)
    selected = retain(features, source_rule)
    check, _ = metrics(q, bundles, sources, Labels([["a"]], dependencies=(("b", "a"),)))
    initial, _ = check()
    filtered, _ = check(selected)
    counts, details = changes(
        {
            "unfiltered": initial,
            "filtered": filtered,
            "groups": 1,
            "strict": False,
            "gold_capacity_chars": 400,
            "initial_losses": {},
        },
        "filtered",
    )
    assert details["prepack_lost"] == [0]
    assert counts["prepack_newly_broken_dependencies"] == 1
    unlabelled, _ = metrics(q, bundles, sources, Labels([]))
    assert unlabelled(selected)[1] == check(selected)[1] == {"b"}
