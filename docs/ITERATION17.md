# Iteration 17 — Question-specific priority

**Decision. Retain Compression as the experimental reference.** The new rule recovered
4 packed required groups and displaced 17 that Compression had delivered. It did not reduce
explicitly irrelevant context. The experiment used the original Set A split.

## What ran

The experiment operates on Compression's original admitted seeds and expanded sources.
It reuses archived score channels and the existing graph and assembly functions. It
keeps the first whole-bundle pass and the 6,000-character condition. If a case overflows,
it can move a complete reply component earlier within its original seed, structural,
or graph phase. It leaves the relative order of other opportunities intact. Unknown
or mixed request types use the existing order.

One simple rule recognizes requests for a reason, decision, location, preference, or
experience. It looks for wording that supplies that type of information in original
messages. It checks scope using question terms, an explicit reply, or a shared episode
identifier. An explicit ISO date or first/second-person attribution constrains promotion
when those cues are recognized. A requested fact can be in one message and its scope
in another within the same reply component. With an unresolved indirect reference,
the rule leaves the existing order. It never changes, summarizes, or removes original
messages from the candidate pool.

A separate shadow flag looks for arithmetic operands and an operation supplied by the
question. It had no effect on retrieval or delivery.

The same rule was pinned before the 4,253 development cases and used once on the
1,837 internal-validation cases. The evaluator checks Compression's archived seed count,
expanded evidence, and packed result on rebuilt cases. It joins labels after assembly.
Packets whose entire Compression pool fit were reused. Only the 2,101 overflow cases
needed archived-channel packing replays. The short-history shadow cohort was measured
separately where necessary.

## Measured results

| Fold or dataset | Cases | Required groups packed before → after | Gained | Lost | Newly broken annotated dependencies |
| --- | ---: | ---: | ---: | ---: | ---: |
| Development | 4,253 | 14,812 → 14,800 | 3 | 15 | 0 |
| Internal validation | 1,837 | 7,220 → 7,219 | 1 | 2 | 0 |
| Synthetic | 4,699 | 20,535 → 20,535 | 0 | 0 | 0 |
| RUMBA | 547 | 629 → 617 | 4 | 16 | 0 |
| LUFY | 344 | 324 → 324 | 0 | 0 | 0 |
| ConvoMem | 500 | 544 → 543 | 0 | 1 | 0 |
| All Set A | 6,090 | 22,032 → 22,019 | 4 | 17 | 0 |

Complete evidence-bearing questions fell from **5,110** to **5,101**. The experiment
also caused zero newly broken replies within the retrieved pools. It changed the set
of delivered messages in 109 cases, all external. Synthetic crowding (2,388 cases),
history growth (253), strict no-memory (333), and other cases with no annotated
requirement (296) had zero evidence gains or losses. The archived case records include
exact paired group IDs and their fold, source and question type.

| Automatically recognized question type among overflow cases | Cases | Gained | Lost |
| --- | ---: | ---: | ---: |
| Decision | 92 | 1 | 0 |
| Experience | 6 | 0 | 0 |
| Location | 60 | 2 | 6 |
| Preference | 100 | 1 | 9 |
| Reason | 24 | 0 | 2 |
| Other or ambiguous | 1,819 | 0 | 0 |

Among **611,147** evaluable pairs of required and explicitly irrelevant reply
components in overflow cases, required components came first in **605,415** pairs
under both rules. The pairs are repeated observations within cases. Their negative
annotations come from the synthetic corpus. External annotations identify required
evidence, with earlier unlabelled context of unknown usefulness.

Packed source count fell from 55,476 to 55,274 while serialized size rose from
20,291,657 to 20,292,019 characters. Both policies packed **14,699** explicitly
irrelevant messages, with zero measured change in their serialized text cost.
All **333** strict no-memory cases still received context, including **999**
explicitly irrelevant messages. In the matched shadow cohort, the arithmetic cue
flagged **16/333** strict cases and **0/336** memory-required cases. Its coverage
is too narrow to establish a general no-memory test.

## Matched examples

The regression tests hold the original pump history fixed. Asking why the pump was
moved puts the explanation first. Asking where it was moved puts the destination
first. Under overflow, a reply beginning with “Because” can enter with its original
parent, which supplies the scope. An indirect question pointing to a reply uses that
link. The same indirect wording with no scope cue preserves Compression's order.
The fixture also checks explicit speaker and date restrictions.

A development RUMBA dialogue shared the exact same 372 original messages across three
queries. The university-choice question gained its required session after the rule
promoted a message discussing the son's application. On the poets question, the rule
promoted a book-gift recommendation that lacked the required preference evidence, and
one previously delivered group disappeared. On the question about where the user's
wife worked, the rule promoted a passage about the location of a car's gearbox and
again lost one required group. Those contrasts show that a fact-type match plus a scope
cue did not reliably bind the fact to the right person or object. They were inspected
after both frozen runs, with no tuning.

## Cost

Timings are paired CPU-only archived-channel replay measurements. Shared index
preparation and identical discovery are outside the timed difference. Medians and
P95s include overflow cases where the new rule did not recognize an eligible request.

| Added time per overflow case | Median | P95 | Maximum |
| --- | ---: | ---: | ---: |
| Development | 0.091 ms | 4.31 ms | 72.25 ms |
| Internal validation | 0.099 ms | 12.72 ms | 43.29 ms |

The isolated ordering code used up to **309,910 bytes** of traced Python allocation in
five development samples. The largest sampled recognized history had 998 messages.
The complete offline replay peaked at **152.83 MB** working set. These figures do
not establish additional end-to-end engine RAM on unsampled inputs. No extra model
inference was required.

The low median cost does not justify the observed evidence losses. The next
investigation should test whether a fact belongs to the requested person, episode
and attribute using matched examples with topical competitors and explicit support
links. Use examples with ambiguous names, pronouns, and overlapping episodes. Measure
that distinction before testing another broad reordering. Keep labels on the evaluation
side and report individual losses and broken dependencies separately.

## Files and reproduction

- [Priority rules](../scripts/iteration17_priority.py)
- [Set A replay and evaluator](../scripts/iteration17.py)
- [Five regression tests](../tests/test_iteration17.py)
- [Frozen protocol](../outputs/iteration17/protocol.json)
- [Development results](../outputs/iteration17/run-dev.json)
- [Internal-validation results](../outputs/iteration17/run-validation.json)
- [Combined summary](../outputs/iteration17/summary.json)

Run in repository-root PowerShell with access to the pinned local Set A sources.

```powershell
& .\.venv\Scripts\python.exe -sB .\scripts\iteration17.py dev
& .\.venv\Scripts\python.exe -sB .\scripts\iteration17.py validation
& .\.venv\Scripts\python.exe -sB -m pytest -q
& .\.venv\Scripts\ruff.exe check .
& .\.venv\Scripts\python.exe -m pip check
```

The protocol SHA-256 is `03a663fe2e4bb81f4f16015fef834476f22fc110f0514fe0ffa82dbb9f5de482`.
The protocol records the exact two experiment source hashes and input pins. The
fold reports reference this protocol and the combined summary binds both reports.
The ignored cases directory contains all 6,090 individual receipts. The full test
suite passed 130 tests. Ruff and the dependency check passed.
