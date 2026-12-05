# Iteration 33 — Can existing search establish reliable memory connections?

## What was tested

Iteration 19 found that existing links mostly represented adjacency or
possible continuation. Iteration 20 showed why selecting the right event
matters even when the link is accurate. Iteration 27 found that adding
context could raise a passage model's score for an irrelevant turn. In
Iteration 31, a word-overlap rule sometimes linked separate experiences
and lost previously delivered evidence. Iteration 32 showed the value
of supplying genuine links by hand. Those links gained 30 required
groups and lost zero.

The Iteration 33 experiment tests one mechanism. At each chronological
update, it looks at one hop of the existing reply, adjacency and
provisional discourse relationships. It fixes the original messages it
can use before searching. A message with an identifying detail searches
the prefix already indexed at its arrival. Earlier related probes reuse
their recorded results from their own update points. Word search uses
the existing BM25 index. Meaning search uses the existing CPU MiniLM
span scorer, with the original message's already indexed vectors on the
query side. Existing search scores and literal details independently
constrain the result. No additional encoding call is made for a search.

Search agreement proposes an old conversation. Confirmation requires one
named referent and one separate numeric detail, each grounded in a
different original source turn on both sides. Both probes must point to
the same earlier conversation, and the identifying literals must still
be unique to that conversation among the older conversations. An
incompatible grounded lead causes abstention. A repeated name,
paraphrasing that repeats the same identifying detail, or two high scores
for the same search cannot satisfy the test. Distinct literal types are
still only a proxy for independent facts. They can refer to different
events inside one conversation or be echoed by the assistant. The
review of original evidence checks that failure mode.

The builder sees no benchmark questions, gold answers, required evidence
labels or later turns. Older probes retain the scores calculated at
their original prefix. Retrieved turns and inferred links cannot
schedule more searches. Updates run synchronously through the existing
store write guard in a retrieval-only harness. The assembler and
6,000-character allowance are unchanged. The automatic arm uses the
same in-pool link handling as Iterations 31 and 32.

The frozen comparison covers the original 157 questions and 13 fresh
natural questions on Set A. The fresh questions come from distinct RUMBA
and LUFY source components outside the reused panel, with eight in
development and five in internal validation. The latter uses all
remaining eligible component slots in those corpora. The selected
ConvoMem populations share registered components with the reused panel.
The Iteration 32 verified condition is available for the 157 matched
questions. No verified delivery result exists for the 13 fresh questions.
The reused change panel is a mechanism comparison, and the fresh panel
checks generalization to other conversations.

## Delivery

| Set A scope | Questions | Compression groups | Automatic groups | Verified groups | Automatic gains / losses |
| --- | ---: | ---: | ---: | ---: | ---: |
| Reused development | 117 | 185 | 185 | 208 | 0 / 0 |
| Reused internal validation | 40 | 45 | 45 | 52 | 0 / 0 |
| Fresh development | 8 | 10 | 10 | — | 0 / 0 |
| Fresh internal validation | 5 | 5 | 5 | — | 0 / 0 |

Across the 111 registered change cases, unchanged Compression and the
automatic arm both delivered both states on 79 questions. The verified
condition delivered both on 107. The automatic arm changed the delivered
messages in 12 of 170 questions, adding 19 message occurrences and
displacing 18. Among the 11 reviewed supporting-message instances there
were zero gains or losses. No known dependency broke and no explicitly
irrelevant message was introduced. Those last counts reflect sparse
annotations. Unjudged messages were never counted as irrelevant.

## Link accuracy and what was missed

A retrospective audit inspected both endpoints and their neighboring
original turns without using the benchmark question or delivery score.
It reviewed all 52 confirmed links. **22 were correct, 25 were incorrect,
and five remained uncertain.** The packer received 35 links meeting the
unchanged pool requirement. Of those, 21 were correct, 11 were incorrect
and three were uncertain. On the 13 fresh questions, the method proposed
five links, of which three were incorrect and two were uncertain. These
judgments come from one source-text review, without a second rater.

The method never recovered the exact endpoints of the 114 links supplied
in Iteration 32. It touched the correct pair of original episodes in 18
of 111 change cases through different turns. This looser check does not
establish that each chosen pair concerns the same experience. At the
designated newer endpoint, 59 of the 114 misses lacked a literal unique
to one prior conversation under this rule, 47 failed the separate
corroboration requirement and eight failed search agreement. Across
all updates, the method also explicitly abstained 11 times because
grounded leads pointed to competing episodes.

The method correctly linked the original West Valley project code and the
assistant's later confirmation that it changed. It also found the extra
admissions workload and the resulting change to the outreach schedule,
the earlier summit plan and a later venue decision, and the original
potluck reminder and its revised dish. Those are examples of a change,
consequence, decision and clarification. The exact labeled newer user
turn still went unlinked in those cases. Linking adjacent supporting
turns did not increase measured support delivery.

The method also linked opposite-direction trips on I-10, a Dostoevsky
assignment with a separate Turgenev paper, and a business performance
review with a weekend hike. In the hike example the name and numeric
detail came from different facts, but neither grounded a shared event.
This is the main precision problem. Conversations can carry several
independent topics, so two matches to the same conversation can still
point to different experiences.

## Cost and decision

Across 31,685 chronological updates, the method ran 3,818 BM25 searches
and 2,510 meaning searches, read 453,583 BM25 result rows and compared
760,859 vector pairs. Per update, the median search counts were zero.
The P95 and the maximum were one per search path. At most five original
probes were considered and at most three prior results were reused in
one update. The replay reused a prior probe 840 times. Normal indexing
reused 6,246 whole-text embedding calls from cache. Search used the
existing indexed vectors and added no embedding inference.

| Measured time | Median | P95 | Maximum |
| --- | ---: | ---: | ---: |
| Added link work, all updates | 0.06 ms | 4.02 ms | 100.46 ms |
| Added link work, updates that searched | 2.30 ms | 13.62 ms | 100.46 ms |
| Full update, including original indexing and commit | 6.29 ms | 53.23 ms | 1,868.46 ms |
| Added retrieval work when an in-pool link applied | 3.18 ms | 6.16 ms | 6.31 ms |

The longest full update spent 18.58 ms in link code and did not launch
a search. The table separates indexing and commit cost from added link
work. Resident model setup was measured separately. Peak process
working set was **212.4 MB** across the panel, including the embedder,
database and harness. That is below the 250 MB target and 500 MB ceiling.

| Pre-indexed history | Dot products on the confirming update | Added work, slower of two search updates | Slower full update | Indexed Compression retrieval, median of three requests |
| --- | ---: | ---: | ---: | ---: |
| 250 messages | 254 | 1.35 ms | 7.04 ms | 2.39 ms |
| 2,500 messages | 2,504 | 8.08 ms | 8.54 ms | 13.39 ms |
| 25,000 messages | 25,004 | 287.14 ms | 574.65 ms | 269.74 ms |

The growth profiles added the same two original-sized messages after
each synthetic prefix to exercise real searches and a confirmed link.
The two updates per size measure an observed tail, not a production
latency distribution. The indexed retrieval measurements repeat the
same question, so they can reuse its embedding. The model and store
remain resident. Non-recursive execution limits searches per update,
while exact meaning search still scans every indexed span when triggered.

The experiment failed its delivery and accuracy criteria. Cost fit
within RAM and was small for most updates, but reaching 25,000 messages
made even one meaning search appreciable for a synchronous update.
The larger observed obstacle was reliable event identification. Exact
literal checks missed legitimate paraphrases and changed values, while
apparently independent clues often described different events inside
the same conversation. These results do not establish which misses
were intrinsically ambiguous. They show that this mechanism rarely
recognized the connections that the original conversations supported.

All 152 tests passed, including three focused safeguards. Repository
Ruff lint, format checks on the experimental Python files and the
dependency check passed.

## Reproduce and inspect

For a fresh offline run from the project root with the approved local
dataset and model files:

```powershell
& .\.venv\Scripts\python.exe -sB scripts/iteration33.py prepare
& .\.venv\Scripts\python.exe -sB scripts/iteration33.py dev
& .\.venv\Scripts\python.exe -sB scripts/iteration33.py validation
& .\.venv\Scripts\python.exe -sB scripts/iteration33.py growth
& .\.venv\Scripts\python.exe -sB scripts/iteration33_report.py witnesses
& .\.venv\Scripts\python.exe -sB scripts/iteration33_report.py summary
```

The protocol, per-case receipts, update measurements, original witnesses,
manual review and summary are stored in `outputs/iteration33/`. The
summary can be regenerated from the finished receipts and existing
`human-audit.json` without rerunning searches.
