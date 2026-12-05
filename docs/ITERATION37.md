# Iteration 37 — Local exchanges in fallback assembly

**The correction failed the pilot's zero-loss gate.** It recovered
three required original turns and displaced two. It delivered more
complete exchanges, while dropping the only statements naming the
current home internet provider and Finnegan's current food brand.
The 6,090-case expansion was therefore skipped.

## Comparison

An opt-in experimental fallback offers the seed with its existing
same-conversation adjacency and any mandatory reply-connected turns.
If that exchange exceeds the available space, it offers the seed and
its mandatory replies alone. Rejected optional neighbours keep their
original later opportunity. Source IDs prevent duplication and the
existing serializer retains chronology and attribution. The production
assembler, candidate discovery, scoring and relationships were left
untouched. The replay used archived scores and matched the exact
Iteration 36 baseline source IDs on all ten cases.

| Measure | Unchanged Compression | Local-exchange fallback |
| --- | ---: | ---: |
| Labeled required groups delivered | 17/20 | 18/20 |
| Both recorded states delivered | 7/10 | 8/10 |
| Audited update–neighbour pairs delivered | 4/10 | 8/10 |
| Distinct complete existing seed exchanges, summed across cases | 41 | 90 |
| Total serialized characters | 59,501 | 59,673 |
| Median fallback time | 0.74 ms | 0.99 ms |
| P95 fallback time | 1.28 ms | 1.55 ms |

The paired changes were **three required gains and two losses**, **two
reviewed supporting gains and one loss**, and **74 complete exchanges
gained and 25 lost**. The ten specifically audited pairs gained five
completions and lost one. Neither registered dependencies nor explicit
reply dependencies newly broke. The comparison recorded zero explicitly
irrelevant additions or removals; these ConvoMem cases supply no
explicit irrelevance labels. There were 85 added and 78 displaced
message occurrences. Final context rose by 172 characters across all ten
cases, with individual changes from a 20-character reduction to a
142-character increase. Every case used the same 6,000-character cap.

The median paired fallback overhead was **0.24 ms**, with a P95 of
**0.62 ms**. Peak working set was **183.6 MB** for the replay process,
which reused archived retrieval scores and loaded no model. These are
assembly timings and a process-wide peak. They do not isolate the
correction's incremental RAM or end-to-end retrieval latency.

## What was useful, and what was lost

The correction recovered the original user updates for Element
Financial's version, the completed server work order and the new
speaker login. Earlier contexts already contained answer-level
assistant confirmations. The added turns restore the user's account
of what happened, such as the primary contact confirming the migration
and the user reporting that the diagnostic issue was resolved.
The two added reviewed neighbours identify the GlobalConnect QBR and
HelloFresh, which already appeared elsewhere in the baseline context.
These neighbours make the reference more explicit. No answer-quality
testing was performed.

| Regression | What the correction delivered instead | Exact rejection |
| --- | --- | --- |
| Home internet | The older Comcast statement remained. Earlier exchanges added support troubleshooting, gaming and generic fiber discussion. The sole AT&T Fiber statement disappeared. | With **5,978** characters occupied, the current-provider seed alone would have brought the context to **6,312**. |
| Finnegan's food | The old Nature's Best order remained. Earlier exchanges added dog-training advice and another reminder. The Royal Canin update and the reviewed neighbour identifying the recurring order both disappeared. | With **5,979** characters occupied, the new-food seed alone would have brought the context to **6,291**. |

Other displacements included GlobalConnect's support-ticket history
and customer email draft, and the speaker welcome-packet outline.
Additions included lodging prices in the speaker-portal question.
The complete exchange count gives the same credit to these additions
as to a useful correction. It cannot measure usefulness or justify
the observed recall losses.

**Decision.** Keep the experiment and receipts. The correction does
not qualify for wider evaluation or integration.

All **161 tests** passed, including four focused regression tests.
Repository Ruff lint, formatting checks for the new Python files and
the dependency check passed.

The [pilot receipts](../outputs/iteration37/pilot.json),
[summary](../outputs/iteration37/summary.json) and
[regression trace](../outputs/iteration37/regression-trace.json)
retain the paired selections, measurements and exact rejected offers.
