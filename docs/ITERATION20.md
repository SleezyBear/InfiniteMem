# Iteration 20 — Finding a starting memory and following its relationships

## Study design

[Iteration 19](ITERATION19.md) found no overlap between the hand-checked links in
six original histories and their benchmark questions' selected starting points.
Iteration 20 tests the two operations separately on original Set A messages.

The panel contains 18 original histories, with three RUMBA, three LUFY and three
ConvoMem histories in each fold. Six carry forward the original blind annotations.
For the other 12, two distinct families per corpus and fold were selected from
eligible external Set A with the lowest
`SHA256("iteration20/<family>/<variant>")`, excluding the reused families.
The reviewer saw up to the first 15 and last five turns, without the original
benchmark question or evidence labels. The new manual inventory contains 79
links and explicit distinctions. Together with the 41 carried forward, it
covers decisions, reasons, clarifications, consequences, personal facts,
antecedents, and similar but separate experiences.

After recording those relations, the reviewer wrote 72 follow-up probes around
the original messages. Each applicable question has a designated starting turn
and separately judged required source groups. The same message can satisfy both,
only one, or neither. Probes also cover real referent ambiguities, self-contained
questions and two named referents checked absent from their complete histories.
The prose in the questions and the labels are new. The histories and original
conversation boundaries are unchanged. Each fold uses different families and
the same procedure, with the inputs pinned before development and checked before
validation. The author intentionally sampled different kinds of relationships
and used known relationships to construct many probes. This design measures
the mechanism on natural dialogue and does not estimate how often these
relationships occur in typical application traffic or the original benchmark.

## Comparisons

1. **Normal Compression** uses its existing BM25, literal anchors, pinned CPU
   MiniLM, frozen fusion and admission, structural and graph expansion, and
   the existing packer. Each history is indexed once and reused for all probes.
2. **Supplied starting memory** compares the starting turn plus any mandatory
   parent, stored explicit replies, other existing relationships, all
   verified links, and verified links of the type inferred from the question.
   A separate calculation supplies both the correct starting turn and the
   requested relationship type. It still selects source turns by matching
   recorded links. It measures what the graph can deliver when the request
   type is known.
3. **Automatically selected starting memory** compares the highest unique
   Compression fused score among admitted seeds with Iteration 19's unique
   lexical overlap choice on the same seeds. The frozen score is used without
   an added threshold. Exact ties abstain. An offline agreement check also
   abstains whenever the two choices disagree or are unresolved. Automatic
   passes receive original text and history metadata. Even the passes with
   verified links use no evaluator label, designated starting turn, or
   supplied relationship type. Manual links are experimental inputs, so an
   automatic anchor paired with those links still depends on human work.

“Other existing” combines adjacency at the original radius with all stored
incident provisional edges for that anchor. The relationship-only routes
compare direct links, allowing an original related source outside the
Compression pool as a reachability test. Necessary original reply parents
and hand-reviewed antecedents, where present, are packed with the dependent
source as complete components. A route tries the starting component before
later optional components. It serializes the original messages in source
order under the same 6,000-character condition. Normal Compression remains
the broad retrieval reference. The relationship-only routes are diagnostics
of sufficiency and should not be interpreted as a replacement design.

The Set A release adapters for RUMBA, LUFY and ConvoMem provide no explicit
`reply_to` pointers in these histories. The explicit-reply arm describes
the observed inventory, and [Iteration 19](ITERATION19.md)'s stored-reply
fixture remains a separate positive control for the mechanism.

Measures separate matched evidence groups, explicit unnecessary sources,
unjudged sources and documented separate experiences. An accepted anchor
below an annotated competing turn is different from an accepted turn absent
from admitted seeds. Exact score ties and independently identified semantic
ambiguity are also reported separately. A top-ranked true answer sometimes
provides the requested evidence directly even when it differs from the
designated starting turn.

## Reproduce and inspect

From the workspace root with local Set A sources and the pinned model available:

```powershell
& .\.venv\Scripts\python.exe -sB scripts/iteration20.py dev
& .\.venv\Scripts\python.exe -sB scripts/iteration20.py validation
& .\.venv\Scripts\python.exe -sB scripts/iteration20_report.py
```

`outputs/iteration20/` retains the source-review transcript, protocol,
per-probe fold receipts and summary. The transcript contains review excerpts;
full original messages are passed to the replay. Authored evidence judgments
are stored separately from original-history relationship annotations under
`tests/fixtures/iteration20_*`. The new code is confined to experimental
scripts and regression tests.

## Results

The 72 probes include 56 answerable questions with 58 required evidence groups,
eight self-contained questions, six ambiguous references, and two subjects
absent from the history. History sizes ranged from 26 to 794 turns.

### When given the starting memory

| Route | Delivered groups, dev / validation | Delivered groups, total | Gain / loss vs. starting turn | Gain / loss vs. Compression | Explicitly unnecessary sources | Broken dependencies |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Starting turn alone | 1 / 1 | 2 | 0 / 0 | 0 / 38 | 0 | 1 |
| Follow explicit replies | 1 / 1 | 2 | 0 / 0 | 0 / 38 | 0 | 1 |
| Follow other existing links | 9 / 11 | 20 | 18 / 0 | 6 / 26 | 6 | 0 |
| Follow all verified links | 30 / 27 | 57 | 55 / 0 | 17 / 0 | 3 | 1 |
| Verified links, infer requested relationship | 21 / 19 | 40 | 38 / 0 | 11 / 11 | 0 | 1 |
| Verified links, supply requested relationship | 29 / 27 | 56 | 54 / 0 | 16 / 0 | 0 | 1 |
| Normal Compression | 21 / 19 | 40 | — | — | 143 | 1 |

Other existing links reached 23 evidence groups before packing and delivered
20. They introduced explicitly unnecessary information on 5 of 56 answerable
probes and suggested one documented separate experience. Their suggestions
contained six explicitly unnecessary sources and the packed context contained
103 unjudged source occurrences. Following every verified link introduced
explicitly unnecessary information on 2 of 56 probes and delivered 17
unjudged sources. The supplied-type route delivered two unjudged sources.
There was one recurring dependency failure on the manual routes. The reply
about skiing since childhood lost the preceding question that established its
meaning. The inherited annotation recorded this as an explanation, so the
packer did not treat the earlier turn as a mandatory antecedent. Compression
also split that exchange. In the parrot example, a reviewed antecedent
preserved the meaning of “that's the problem” and repaired a dependency split
in the starting-turn condition. The result supports distinguishing optional
related information from an essential antecedent.

The missing brand-perception report illustrates the difference between an
accurate and a useful link. The exact report name answered the clarification
probe. A failed search and a suggested legacy folder were accurate links to
the same incident, but contributed no required information to that probe.
Selecting the explanation kept the exact answer and omitted both extra turns.
Conversely, the holiday probe required both what the speaker did during
holidays and the clarification that the speaker was a teacher. A single
requested link type missed one of those groups even with the right start.
These narrow routes are evidence about relationships, with coverage inflated
by deliberate probes of annotated scenes.

### When the starting memory had to be found

| Measure | Highest unique fused score | Unique lexical overlap | Require agreement |
| --- | ---: | ---: | ---: |
| Correct designated starting turn, dev / validation | 9/29 / 3/27 | 7/29 / 6/27 | 6/29 / 3/27 |
| Correct designated starting turn, pooled | 12/56 | 13/56 | 9/56 |
| Answerable probes with no unique choice | 35/56 | 25/56 | 44/56 |
| Chose a turn on ambiguous probes | 1/6 | 0/6 | 0/6 |
| Chose a turn for an absent subject | 0/2 | 0/2 | 0/2 |
| Activated memory on self-contained probes | 3/8 | 6/8 | 3/8 |
| Groups delivered with verified links and inferred type | 17/58 | 17/58 | 9/58 |

Compression assigned a score to all 56 designated starting turns and admitted
55 as seeds. Ranking and uncertainty, rather than the absence of the source,
dominated on this panel. A predesignated topical competitor outranked the
starting turn on six probes. One was independently marked a different
experience. In the Sedona probe, a turn about Prescott hikes outranked the
turn announcing the Sedona choice. The fused top tier tied, so it abstained.
Six fused choices differed from the designated start but directly carried
required evidence. Maxim's university decision is one example. The final
answer was at the top even though the earlier discussion of his interest in
IT was the annotated starting point.

Following other existing links from the fused choice delivered 14 groups,
eight more than the selected turn alone. Those links introduced explicitly
unnecessary sources on four probes. With verified links and inferred type,
the same start delivered 17 groups, gaining 11 and losing zero versus its
own starting-turn-only route. Versus normal Compression it gained five
and lost 28. It retained the one skiing dependency split. The unchanged
Compression reference included history on all eight self-contained probes.
The conservative agreement check abstained on all six ambiguous probes but
still used history on three self-contained questions. Neither score agreement
nor abstention on exact ties determines whether memory is needed.

### What failed first

Of the 41 required groups missed by the unique fused start plus the verified
typed route, 24 were recovered by supplying the start with the same type
inference, 15 more by also supplying the requested type, one by allowing
more than one type, and one by following an existing link outside the
verified route. The start accounted for 9 development and 15 validation
misses. Requested-type recognition accounted for 8 and 7. These are
sequential comparisons. A miss can involve more than one cause. Existing links reached three additional groups that the packer omitted with a supplied start. These three were recoverable with other routes and do
not add to the 41-miss breakdown. The no-memory and ambiguity probes have
no required evidence groups and are reported separately.

“Where does Ella prefer to get her fried chicken?” triggered both location
and preference patterns, so the type rule abstained. With the supplied start
and the relationship type, the link recovered “KFC” with the original context.
The Sedona result shows a different failure. Supplying the right turn made
the reason available through a verified link despite the misleading top tier.
Even accurate relationships need a meaningful starting point and a way to
distinguish the requested aspect.

## Costs and limitations

Normal Compression discovery, expansion and packing took 26.18 and 27.26 ms
median on development and validation after indexing. The two anchor lookups
together added 1.17 and 1.53 ms median, with P95s of 51.81 and 15.99 ms. The
lexical probe may scan many admitted seeds. From a supplied starting turn,
following other existing links took 0.46 ms median and 0.89 ms P95. Following
verified links with type inference took 0.17 ms median and 0.30 ms P95.
Measurements include the corresponding diagnostic pack. The largest extra
traced Python allocation was 32,352 bytes for a relationship pass, across
one profiled probe per history. The complete process peaked at 197.3 MB
working set. The fold runs took 207.82 and 178.06 seconds including model and
store setup. The development timing overlapped unit tests. The allocation
figures exclude native SQLite and model heaps and do not measure production
incremental RAM or the cost of creating links.

The 18 histories are a balanced panel with repeated probes within each
history. A single reviewer annotated links and authored probes. Independent
review, coverage on naturally asked benchmark questions and labeled
separate-event competitors remain limited. Explicit unnecessary counts are
lower bounds outside the self-contained examples. Unjudged turns are
reported independently. The experiment measures memory delivery and does
not judge what an LLM would answer.

## Decision

Accurate cause, clarification and antecedent links are useful once the
starting turn and what is being asked are clear. The larger observed obstacle
was choosing that turn, followed closely by recognizing the requested type.
The graph alone is insufficient as a retrieval strategy. The experiment
supports keeping broad Compression as the reference. There is no evidence
here that replacing its discovery system or building automatic relationships
now would improve delivered evidence.

The next step is one independently adjudicated **starting-memory ranking
evaluation using existing Compression candidates**, with same-person and
same-object experiences as matched competitors and an allowed ambiguous
answer. Keep the links fixed. Measure both correct starts and answers that
were already retrieved directly. This isolates whether current signals can
rank the right episode reliably enough to make relationship following useful.

The existing test suite passed all 141 tests. Ruff lint, formatting of the
experiment files, and the dependency check passed. This experiment used Set A
and left production retrieval and persistent memory storage untouched.
