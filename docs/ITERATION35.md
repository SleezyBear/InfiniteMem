# Iteration 35 — Explicit reference matching

The experimental matcher recovered one required evidence group and lost
none. Both states reached context in **80 of 111** change cases, compared
with **79** for unchanged Compression and **107** with the verified
Iteration 32 links. The fresh cases showed no delivery gain. The matcher
also emitted six incorrect links, so it failed the acceptance gates.

## Method

The experiment ran one automatic matcher for explicit updates,
cancellations and similar references. It extracts literal names, record
identifiers and explicitly marked old times from original messages. It
checks that the earlier source describes a compatible event or record.
An available reply or adjacent original turn can establish that the
local exchange already identifies the record, or supply a missing
identifier for the cross-conversation search. The matcher performs at
most one word-index search. It rejects competing conversations and
competing original turns. Search results cannot start more searches.
No annotations, question text or expected answers enter this step.

The replay used chronological scratch stores and archived Compression
score channels. Each case matched the archived baseline. A new
connection entered the existing packing mechanism only when both of its
endpoints were already in Compression's expanded pool. All arms used
the 6,000-character allowance and original messages. Earlier experimental
link generators were absent from the comparison. The run used no model
inference or API calls.

The diagnostic panel is the 125 distinct questions underlying Iteration
34's 114 positive pairs and 37 known errors. The fresh panel comprised six
natural histories and three synthetic contrasts selected before
evaluation. The natural histories have different registered source
components from the diagnostic cases and use question families absent
from the two earlier link pilots. The synthetic contrasts use separate
registered source clusters. The archived verified-link arm is available
for the diagnostic panel only.

## Delivery and link accuracy

| Scope | Questions | Compression groups | Explicit-reference groups | Verified-link groups | Explicit gains / losses |
| --- | ---: | ---: | ---: | ---: | ---: |
| Diagnostic development | 100 | 170 | 170 | 189 | 0 / 0 |
| Diagnostic internal validation | 25 | 32 | 33 | 39 | 1 / 0 |
| Fresh validation | 9 | 10 | 10 | — | 0 / 0 |

The gain was the move from a 7 AM yoga class to 6 PM. The earlier
registration and the revised time reached context together. Across
all questions the matcher changed context on five, adding seven
message occurrences and displacing seven. It gained and lost zero of
the ten measured supporting turns and broke no labeled dependency.
The releases did not supply explicit irrelevance judgments for the
displaced turns, so their usefulness is unresolved.

A single source-text reviewer checked every emitted link. **27 of 34**
identified a genuine connection, **six** were incorrect and **one**
remained uncertain. Of the 27 links passed to the packer, 25 were correct,
one was wrong and one was uncertain. The mechanism did not reproduce
the exact endpoint pairs of the 37 historical errors. All six new false
links occurred in one history, where general sociology wording linked
separate assignments. One reached packing. The only fresh link correctly
followed an explicitly continued story, but it did not reach packing
or change any answer evidence.

The matcher recovered **eight of 114** exact reference pairs and
missed **106**. It connected at least one pair of turns in **18 of 113**
registered conversation pairs. That looser count includes correct
links about other events in the same conversations. For example, it
found the campaign work block in the patio-chair delivery history, a
real reference which did not connect the two delivery states.
At the 106 missed newer reference turns, 44 failed the explicit-change
check, 29 lacked a recognized event scope, 23 lacked an extracted old
literal, six had no matching candidate and four had competing turns.

## Nearby references

For all **ten** audited one-hop cases, the existing Compression
expansion already placed the newer turn and its identifying neighbor in
the same candidate bundle. Unchanged Compression delivered them
together in **four**. The explicit matcher also delivered them together
in **four**. The older cross-conversation endpoint was already delivered
in all ten. In these cases the existing relationships found the nearby
information. Delivery within the allowance was the remaining obstacle.
The experiment also skipped a search for seven updates with an existing
nearby original record. It used one connected turn to supply an
identifier for one emitted link.

## Cost and decision

Across **23,674** updates, the matcher issued **149** word searches and
examined **493** result rows. Each triggered update used one search.

| Measured time | Median | P95 | Maximum |
| --- | ---: | ---: | ---: |
| Added matching work across all updates | 0.02 ms | 0.21 ms | 32.30 ms |
| Added matching work on updates that searched | 1.03 ms | 13.47 ms | 32.30 ms |
| Entire offline update | 0.37 ms | 1.06 ms | 34.52 ms |
| Compression retrieval replay using archived scores | 14.18 ms | 24.14 ms | 44.62 ms |
| Added retrieval work when a link applied | 3.46 ms | 7.32 ms | 7.32 ms |

Peak working set was **181.6 MB** for the diagnostic and fresh panels and
**182.1 MB** in the growth check. These measurements are for the offline
harness without a resident encoder. At 250, 2,500 and 25,000 indexed
messages, the single controlled lookup at each size took 0.83, 0.56 and
0.94 ms, respectively. At 25,000, the full update took 395.92 ms in the
disk-backed scratch store. The one probe per size does not characterize
the latency distribution of large histories with many recurring matches.

The evidence supports keeping this as a recorded experiment. It does
not support integration. Exact text can still be incidental when it
comes from quoted prose or nearby tasks. The gates required a fresh
delivery gain and no confirmed wrong links. Neither passed, despite the
single recovery and zero measured losses. The fresh cohort was small
and produced only one link, so it cannot establish general precision.

All **157 tests** passed, including five focused regressions. Repository
Ruff lint, formatting checks on the experimental Python files and the
dependency check passed.

All case receipts, the frozen panel and code pins, source review,
nearby-reference verification and resource results are under
`outputs/iteration35/`. The summary can be regenerated with
`scripts/iteration35_report.py` from the finished receipts.
