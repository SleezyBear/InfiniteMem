# Iteration 19 — Do accurate relationships help deliver useful memories?

## Prior evidence

Existing links serve different purposes. Explicit reply relationships can carry an
antecedent into context with the reply. The structural expander also includes
nearby turns in the same conversation. The experimental association graph uses
a short list of openings such as “they”, “that” and “because” and links them to
up to four earlier turns in the same conversation. It records possible
continuations, with no representation of subject identity, a specific event,
cause, consequence, or a distinction between two similar experiences.

- [Iteration 6](ITERATION6.md) found a 0.8 percentage-point development recall
  gain for graph expansion at four BM25 seeds, at a cost of 272 mean context
  characters. The comparable seed count matters.
- [Iteration 8](ITERATION8.md) compared combined retrieval with and without its
  graph. The graph added 345 RUMBA, 21 LUFY and 185 ConvoMem source occurrences
  and recovered zero additional annotated units in that comparison.
- [Iteration 10](ITERATION10.md) found 476 groups beyond the direct seeds in a
  6,090-case replay. Structural adjacency and replies accounted for all 476.
  The 1,284 added provisional graph sources contributed zero unique required
  groups at that operating point. The frozen graph traversal had a one-extra-source
  allowance, so the result describes that policy.
- [Iterations 13](ITERATION13.md) and [14](ITERATION14.md) established that some
  whole-message, dependency-preserving evidence could fit under the budget if
  earlier choices were different. The Iteration 14 ordering ablations also lost
  already delivered groups. [Iterations 17](ITERATION17.md) and [18](ITERATION18.md)
  explain why matching the requested fact type or words for the subject is
  insufficient on its own.

## Method

The runner builds one scratch graph and expands frozen Compression seeds once per
case using archived score channels. It reuses the expanded source pool for all
conditions and checks the Set A seed count, pool count, pool evidence-group hits
and the complete archived Compression packing summary. No encoder or LLM is
loaded. A keeps the original pack. B can use stored reply links and provisional
edges incident to a single located source. Structural adjacency is already in
the common pool. B considers the stored incident links for diagnosis beyond the
original graph expander’s one-extra-source allowance. C uses hand-reviewed
directed links marked by role and explicit distinctions between separate events.
C only promotes links matching the requested relation, and rejects newly broken
hand-annotated meaning dependencies by keeping A's pack.

The experimental focus is either an explicit query reply within the pool or a
unique best lexical overlap among the existing seeds. The experiment abstains
on a tie or absent match. It makes no claim to resolve intent. On overflow, B
or C can try the focus and its in-pool related sources earlier in the existing
whole-message packer. All remaining opportunities stay in the same relative
order. Reply components, chronology, source text and the 6,000-character
condition are preserved. A link outside the pool is measured as a reachability
diagnostic and is never admitted to this comparison. Gold evidence, explicit
irrelevance and reference dependencies are joined after preparation.

The Set A A/B panel combines the Iteration 18 recognized-intent overflow cohort
with the registered strict no-memory controls. It targets cases where prioritization
can matter and is unsuitable for extrapolating to all Set A traffic. For C, one
history per fold and external corpus (RUMBA, LUFY and ConvoMem) was chosen from
the overflow cohort by the smallest SHA-256 of
`iteration19-blind-history/<family>/<variant>`. Only the first 18 and last eight
original turns were reviewed before pinning the annotations. This deliberately
question-blind protocol gives the experiment a small sample of accurately
described relationships with sparse coverage. The author also assembled six
development and six internal-validation conversations around realistic situations
for a controlled demonstration. Histories, annotations and post hoc evidence
probes are separate from preparation. Controlled seeds are declared in the
fixtures to stress the decision after retrieval, using the same expander and
packer. The long handover message in these fixtures creates a known budget
collision. The authored fixtures are a mechanism test. Set A internal
validation is a separate family fold and has been used in earlier iterations.

Required signals are measured as original evidence-group hits; for datasets
with session-level labels “positive source” means a source from a labelled
session. Additional positive and explicitly irrelevant source counts are
reported separately from unlabelled sources. A false association is counted
only where the manual history independently documents distinct experiences.
Known dependencies, manual clarification dependencies and strict no-memory
activation have separate fields.

## Reproduction and retained data

From the workspace root with local Set A data available:

```powershell
& .\.venv\Scripts\python.exe -sB scripts/iteration19.py dev
& .\.venv\Scripts\python.exe -sB scripts/iteration19.py validation
```

The runner pins its code, frozen inputs and fixtures in
`outputs/iteration19/protocol.json` before development, then checks that same hash
before validation. The `run-dev.json` and `run-validation.json` files retain
each fold's summary, per-case evidence IDs, suggestions, gain and loss fields,
dependency outcomes and timing samples. Implementation lives in
`scripts/iteration19.py` and `scripts/iteration19_links.py`, with fixture files
under `tests/fixtures/iteration19_*` and three development regressions in
`tests/test_iteration19.py`.

## Measured results

### Set A, archived benchmark questions

| Scope | Cases | Groups available in fixed pool | A packed | B packed | B gained | B lost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Development | 425 | 188 | 148 | 147 | 0 | 1 |
| Internal validation | 190 | 660 | 641 | 640 | 0 | 1 |
| Total | 615 | 848 | 789 | 787 | 0 | 2 |
| Six manually annotated histories, A/B/C matched | 6 | 9 | 6 | 6 | 0 | 0 |

C packed 6 of 9 in the six-case panel, with no gain, loss or shift in the
delivered sources. The annotations recorded 41 relations and distinctions,
including 16 explanations, five same-experience links, five distinctions,
four person-fact links and 11 links across other types. Three of the original
queries had no unique focus. The other three found a focus with no applicable
hand-reviewed outgoing link. The overlap between annotated history slices
and original question targets was zero. This panel cannot estimate the Set A
gain from correctly targeted relationships.

B changed the actual sources delivered in 37 cases. It proposed 125 in-pool
source occurrences, of which six were known positive and 119 were unlabelled.
No proposal matched an explicit irrelevant label in this panel. The six
positive sources were already seeds, so the suggestions added no evidence
group to the seed set. B delivered three additional positive source
occurrences and lost three previously delivered positive occurrences.
Group losses are separate from source losses because an evidence group can
have alternative witnesses. The number of complete positive questions fell
from 228 to 226. There were no newly broken annotated dependencies or
additional recovered known supporting sources. The only existing out-of-pool
target, in validation, recovered no known missing group. One labelled group
was unavailable in the shared Set A pool.

Both packed group losses were LUFY cases. The development location question
asked where Keiko's boyfriend would be. B anchored on a turn mentioning
Keiko and a Japanese music festival. Six provisional targets gained priority,
and the original message that distinguishes Keiko living in Tokyo from her
boyfriend remaining in Kyoto was omitted. The validation preference question
asked about Mateo's favorite less-known place. B anchored on a message
asking whether he explored less crowded places in Kyoto. The actual
recommendation of a café outside the city dropped out. The losses illustrate
that even a correctly identified person or a good topical match can supply
the wrong focus for a particular question.

A and B each packed 1,861 explicitly irrelevant source occurrences containing
266,262 original-text characters. A packed 2,251,280 serialized characters
overall and B packed 2,252,031. Both activated on **333/333** strict
no-memory cases and produced the same 587,479 serialized characters on
those cases. As in the earlier work, the external unlabelled pool precludes
an exact total of unnecessary context.

### Controlled conversations, fixed pool

| Fold | Cases | Groups in pool | A packed | B packed | C packed | B gain / loss vs A | C gain / loss vs A |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Development | 6 | 5 | 1 | 4 | 5 | 3 / 0 | 4 / 0 |
| Internal validation | 6 | 5 | 1 | 4 | 4 | 3 / 0 | 3 / 0 |
| Total | 12 | 10 | 2 | 8 | 9 | 6 / 0 | 7 / 0 |

| Measure | A | B | C |
| --- | ---: | ---: | ---: |
| Positive sources singled out by a relationship, including sources already seeded | 0 | 3 | 6 |
| Explicitly irrelevant sources suggested by a relationship | 0 | 7 | 0 |
| Documented separate occurrences incorrectly linked to the focus | 0 | 7 | 0 |
| Newly delivered supporting sources | 0 | 2 | 3 |
| Newly broken annotated or clarification dependencies | 0 | 0 | 0 |
| Explicitly irrelevant sources delivered | 16 | 15 | 14 |
| Original text characters from explicitly irrelevant sources | 64,150 | 37,861 | 32,540 |
| Total serialized context characters | 70,344 | 45,004 | 39,765 |
| Strict no-memory activation | 1/1 | 1/1 | 1/1 |
| New outside-pool groups reachable, never packed | 0 | 0 | 1 |

The cases show where links help and where their benefit ends.

- **Clarification and dependency.** “Leave it under glass” referred to a
  separately locked display case because the cabinet alarm was unreliable.
  Nearby language described picture frames. Only the typed link recovered
  the clarifying turn while retaining the original message. In validation,
  a direct reply explained the empty-chair note as an unobstructed route
  for a walker. Both B and C recovered the complete exchange.
- **Reasons and separate events.** The kiln workshop ended because an exhaust
  fan relay failed. The neighboring turn about children catching a bus
  concerned a previous pottery demo. B promoted both; C directed priority to
  the reason for the matching workshop. Both packs still contained the
  neighboring material because it fit under the unchanged packing rules.
  In the spring-fair example, both packed the correct recollection, but B's
  link pointed to the autumn fair. An earlier budget decision changed, so
  the correct source then fit. That is a packing gain, not a correct
  relationship identification.
- **Across conversations.** The Wednesday fire-door inspection explained
  moving the commons booking. The original explanation was outside the
  fixture's fixed pool; only the hand-linked diagnostic could reach it.
  The separate canal-switch probe found no unique focus, so even its accurate
  consequence link did not fire. An accurate link cannot compensate for a
  missed starting point.
- **Ambiguous and self-contained.** The two lantern-trial accounts tied at
  the focus step, so the experiment made no relationship claim. No reliable
  focus was found in the controlled person-fact and two-box cases either.
  The lift-inspection question supplied the cause itself; all three conditions
  still included history.

The shorter controlled context mainly reflects excluding the deliberately long
irrelevant handover when earlier useful messages take its place. These relative
character reductions do not predict normal workloads. Some unrelated turns fit
and remained. The test assessed ordering, without a relevance rejection gate.

## Cost

| Panel | A packing, median / P95 | B added pass, median / P95 | C added pass, median / P95 |
| --- | ---: | ---: | ---: |
| Set A development | 0.15 / 2.63 ms | 0.51 / 14.54 ms | — |
| Set A internal validation | 0.87 / 4.37 ms | 0.75 / 12.37 ms | — |
| Six annotated cases, per-fold medians | 1.23 / 1.76 ms | 2.38 / 3.12 ms | 1.54 / 1.45 ms |

B and C times include focus lookup and another fallback packing pass when
triggered. They are additive to the shared A pass in this experiment.
The largest B sample was 65.68 ms and the largest C sample on annotated Set A
was 14.03 ms. Six real and 12 controlled cases were profiled separately with
Python allocation tracing. The largest B or C traced peak was 152,690 bytes
per pass. This excludes the native SQLite heap and does not measure production
incremental RSS. The complete offline replay, including archive access and
scratch indexes, peaked at 153.4 MB working set. Development took 90.50 seconds
and validation took 27.96 seconds. The development replay overlapped the test
suite on this machine. These are CPU-only offline figures, without model
loading, embedding inference, or automatic relationship construction.

## Decision

Keep explicit replies and structural support. The existing proximity graph
has some uses as a continuation hint, but the broader Set A test gives no reason
to use it as a priority signal. Accurate clarification and reason links can
provide the missing text in a controlled setting. Typed distinctions can keep
a related but separate event from being promoted. The manual links added one
group over B in development and zero in validation. There was no demonstrated
gain from the manually annotated histories on the original Set A questions.

The next investigation worth approving is a larger panel of original history
segments, annotated independently of the probes, with each resolvable reference
paired with a similar competing experience and a genuinely unresolved reference.
Use it to establish whether correct clarification and cause links offer a
repeatable advantage over explicit replies alone. An anchor-only comparison
would separate the effect of a correct link from the effect of merely changing
the packing order. Automatic creation is premature. It would have to distinguish
separate events involving the same people, tell causes from plausible nearby
explanations, carry older antecedents across conversations, and abstain on
ambiguous wording. The experiment provides no measured cost or accuracy for
creating such links automatically.

Validation completed with **138 tests passing**, clean Ruff lint and formatting
of the experiment files, and a clean dependency check. The experimental scripts
sit outside the application package. There was no Set B evaluation.
