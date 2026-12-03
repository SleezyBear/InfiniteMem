# Iteration 18 — Subject matching diagnosis

**Decision. Keep the diagnostic separate from memory selection.** Reading the subject of the
fact-bearing clause reduced false matches in controlled dialogue. It did not recognize any
available required evidence group in the sampled Set A archive. Compression discovery,
candidate order, and final delivery were held fixed.

## Methods and scope

- **Iteration 17** treats topic or episode overlap plus a request-type cue as a match.
  It credits linked components together.
- **Clause matching** checks which person, object, or event the clause with the fact
  describes. It looks for a compatible subject, explicit event or date qualifiers, and
  speaker or episode agreement for first-person statements. It marks comparable, explicitly
  different subjects as other. Unresolved names, roles, or references remain unknown.
- **Clause matching with replies** also uses an explicit earlier reply in the same episode
  when it supplies a single clear subject. It records the earlier message as support
  separately. It treats message timestamps as evidence for an explicit statement-time
  request where applicable and does not equate the timestamp with the date of a described
  event.

The diagnostic reuses Iteration 17's fact-type cues to isolate what the subject check
adds. It reads original text and metadata and leaves every message and relationship
in the retrieved pool. Labels enter the scoring of the diagnostic outputs.

The fixed cohort contains the **282** Set A cases where Iteration 17 recognized a request
type and the original Compression pack overflowed. Development had 142 and internal
validation had 140. These are existing, previously exposed folds. A separate set of
18 short conversational contrasts has nine development and nine internal-validation
dialogues with different scenarios. The protocol pins the cases, controls, and code.
The same methods ran in each fold, with one internal-validation run.

## Controlled subject accuracy

The 49 message-level subject judgments comprise 16 definite matches, 14 definite
different subjects or events, and 19 deliberately unresolved messages. Four supporting
anchors are counted separately. The baseline's responsive flag counts as a match for
this comparison.

| Method | Correct same / different | Wrong confident decisions on known cases | Confident on unresolved cases | Unknown judgments | Support anchors recognized |
| --- | ---: | ---: | ---: | ---: | ---: |
| Iteration 17 | 14 / 0 | 12 | 17 | 6 | 4/4 |
| Clause matching | 12 / 11 | 0 | 0 | 26 | 0/4 |
| Clause matching with replies | 14 / 12 | 0 | 0 | 23 | 2/4 |

Clause-plus-reply correctly distinguished 7 same and 7 different in development
and 7 same and 5 different in internal validation. It wrongly applied a definite
subject assignment to zero controlled messages. It left four known cases unknown,
as well as all 19 intentionally unresolved messages. The small authored sample makes
these observations useful as contrasts and insufficient as a general precision estimate.

In the red-van contrast, a source named the red van while locating the blue one.
Iteration 17 flagged it as a match. Clause matching correctly attributed the parking
fact to the blue van. The drill and rehearsal contrasts distinguished events involving
the same pump or projector. Replies recovered the canvas-bag and parcel facts by
connecting “it” to the explicit parent and recognizing that parent as support. For
the hallway heater, “Because the timer switched itself off” mentioned a second
grammatical subject. The rule failed to connect the explanation to the heater and
left it unknown. The switch example also shows that a noun and a verb can share
the same word form.

## Set A evidence diagnostic

Set A labels measure evidence relevance through an original turn or supporting session.
They do not independently label all subjects or competing events. In particular,
unlabelled external messages cannot be counted as incorrect subject matches.

| Corpus | Cases | Available required groups | Groups with an Iteration 17 match | Groups with either clause-based match |
| --- | ---: | ---: | ---: | ---: |
| Synthetic | 79 | 590 | 0 | 0 |
| RUMBA | 87 | 129 | 58 | 0 |
| LUFY | 85 | 86 | 28 | 0 |
| ConvoMem | 31 | 43 | 10 | 0 |
| Total | 282 | 848 | 96 | 0 |

Iteration 17 flagged 192 annotated evidence occurrences across the 96 groups. Both
clause-based methods reported zero subject matches across all 50,994 candidate
occurrences. They marked **28** candidates as concerning a different subject or event,
including **three** positively annotated RUMBA occurrences. The other **50,966** were
unknown, including **2,131** positively annotated occurrences. None of the 12,953
explicitly irrelevant occurrences was marked as a subject match by any method.
Neither clause method recognized any of the 41 available Set A supporting anchors.
These are diagnostic outputs and did not exclude any supplied memory.

A post-run trace found that initial subject parsing passed on 121 questions. The
other 161 had no parsed explicit subject (81), a construction outside the question
grammar (36), unresolved content after the predicate (42), or an unlinked pronoun (2).
Even the 121 parsed questions yielded no confident matches. Exact phrases and
the reused fact cues did not bridge the way people phrase histories and questions.

Two RUMBA questions illustrate the tradeoff. The older rule flagged a book-gift
recommendation for a question about the speaker's favourite poets, and a gearbox
description for a question about where his wife worked. The new rule left both
passages unknown. It also left the annotated evidence in those histories unknown.
A superficially clean result achieved by abstaining on everything would not improve
memory supply.

## Cost

The timing comparison measures the diagnostic on the existing Compression pool.
It excludes history reconstruction, index preparation, and embedding. The baseline
time includes creating its priority list. Sampling differences and abstention limit
interpretation of the timings.

| Diagnostic | Development median / P95 | Internal-validation median / P95 |
| --- | ---: | ---: |
| Iteration 17 | 5.64 / 34.68 ms | 1.81 / 26.99 ms |
| Clause matching | 1.25 / 50.22 ms | 0.127 / 21.92 ms |
| Clause matching with replies | 1.11 / 51.73 ms | 0.113 / 22.53 ms |

The reply version took 0.234 ms less at the median in paired development cases
and 1.395 ms less in paired internal-validation cases. Its development P95 was
higher. Across the largest development pools per corpus, peak traced Python allocation
was 46,017 bytes for clause-plus-reply and 199,886 bytes for Iteration 17. The full
offline replay peaked at 153.11 MB working set. There were no extra model calls.

The result supports testing explicit, original-text-backed subject and event links
on natural cases with negative subject annotations. Useful measurements would separate
exact identity, event scope, and supporting attribution. The present coverage does
not justify subject filtering or reordering. A next investigation would need evidence
about which event or referent a competing clause is about, rather than more keyword
patterns or a guess about intended meaning.

## Files and reproduction

- [Subject rules](../scripts/iteration18_subject.py)
- [Offline diagnostic](../scripts/iteration18.py)
- [Controlled dialogues](../tests/fixtures/iteration18_subject.json)
- [Development regression tests](../tests/test_iteration18.py)
- [Frozen protocol and source hashes](../outputs/iteration18/protocol.json)
- [Cohort](../outputs/iteration18/cohort.json)
- [Development results](../outputs/iteration18/run-dev.json)
- [Internal-validation results](../outputs/iteration18/run-validation.json)
- [Combined results](../outputs/iteration18/summary.json)

From the repository root in PowerShell with access to the pinned local sources

```powershell
& .\.venv\Scripts\python.exe -sB .\scripts\iteration18.py dev
& .\.venv\Scripts\python.exe -sB .\scripts\iteration18.py validation
& .\.venv\Scripts\python.exe -sB -m pytest -q
& .\.venv\Scripts\ruff.exe check .
& .\.venv\Scripts\python.exe -m pip check
```

The protocol SHA-256 is `419edc0478288a623ec01f946b1f6b27b089f395879a417147e04053bf331738`.
The full test suite passed **135 tests**. Ruff and dependency checks passed.
