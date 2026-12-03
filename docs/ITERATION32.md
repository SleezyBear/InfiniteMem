# Iteration 32 — What accurate memory connections buy

Compression delivered both recorded states in **107 of 111 ConvoMem
change cases**, up from **79 of 111**, with the same 6,000-character
allowance. The supplied connections restored both states in **28 of the 32**
previously incomplete cases. Across all 157 questions, **30 labeled evidence
groups were gained and zero were lost**. Four change cases remained
incomplete. One recovered update still lacked reviewed supporting detail.

## Comparison

This replay used the exact Iteration 31 relationship roster and its existing
family split. The baseline matched the archived Compression receipt on every
case and matched the exact state-turn delivery recorded in Iteration 30.
The replay used archived scoring channels and the original Set A messages.
It performed no inference or API calls.

For the change cases, the release annotations located the old and new
turns. The connection was checked against the wording in the original
messages and, when needed to establish the link, the surrounding exchanges.
For example, the conversation confirms that joining the climbing gym
coincided with cancelling the prior membership. The car-service example
links the user's change in service practice across two different cars.
The release-pair review was retrospective and visible to the reviewer.
The result measures what happens when the relevant link is supplied to
the offline packer. It does not measure how often a system could find that
link on its own.

For broader questions, the replay reused existing reviewed cross-conversation
connections. It excluded reviewed distinctions between separate experiences
and a same-person link based on consecutive conversations without a more
specific connection. This yielded three links on two broader questions.
One link was ineligible because an endpoint was outside the original pool.

The replay used Iteration 31's existing expansion and fallback-priority
mechanism. Each link was eligible only when both original turns were already
in Compression's expanded pool. The source pool, scoring, seed order,
6,000-character allowance and serialization order were checked or kept
fixed. A link gives its partner an earlier opportunity to be included.
It does not force the two turns to travel together. The experiment used
an offline audit harness separate from the operational memory system.

| Cohort | Questions | Labeled groups delivered, baseline → supplied | Group gains / losses |
| --- | ---: | ---: | ---: |
| ConvoMem change, development | 95 | 163 → 186 of 190 | 23 / 0 |
| ConvoMem change, internal validation | 16 | 22 → 29 of 32 | 7 / 0 |
| Broader questions | 46 | 45 → 45 of 56 | 0 / 0 |
| Full panel | 157 | 230 → 260 of 278 | 30 / 0 |

In change cases, both states were restored in 22 of 24 previously incomplete
development cases and six of eight previously incomplete internal validation
cases. Of the 32 incomplete baseline cases, 27 went from one state to two,
one went from zero to two, one went from zero to one and three stayed at
zero. All 79 baseline successes retained both states. The personal laptop
and yoga reschedule cases both recovered the newer turn. Median context
length was 5,947 serialized characters in both conditions across the panel.

On the broader panel, the Sedona trip and later pet-policy check were both
delivered under their reviewed connection without a labeled gain. The
eligible university-choice link delivered neither endpoint. The sparse
coverage makes the broader result inconclusive about the value of accurate
links on other kinds of questions.

## Supporting messages and available space

The paired replay and the focused follow-up on the remaining cases identified
11 reviewed supporting-message instances (10 in change cases). It measured
zero gains and zero losses for those messages. In one case it recovered the OneDrive
migration while still leaving out the reviewed message locating the
playbook folder. This created one newly exposed support gap. No released
dependency was newly broken. The releases and prior reviews offer sparse
support and irrelevance labels, so the 45 displaced message occurrences
cannot all be judged. Zero labeled group losses does not show that every
displaced message was dispensable.

In all 32 baseline misses, the two evidence turns were already in the
original pool and fit together with the question and all support recorded
in the paired audit. Those sets occupied 752–1,383 characters. Two cases
could fit both full original episodes from the original pool, including
the conversation about when the user's parents would visit. Full-episode
size is a conservative check. Episodes may contain unrelated turns, so an
oversized episode pair cannot establish a shortage of space for useful
context.

### Four remaining change cases

| Case | States delivered | What survived the space check |
| --- | ---: | --- |
| Painting versus building a bookshelf | 0/2 | Both complete original episodes fit together in 5,849 characters using only sources in the original pool. Earlier selections occupied 5,833 characters before the assembler attempted the two state turns. |
| Team KPI | 1/2 | Both states and the user's explanation of why the team changed metrics fit in 1,368 characters. The rejected older state needed 376 characters when 276 remained. The explanation was absent in both outputs. |
| Training software | 0/2 | Both states and the user's distinction between a developing skill and legacy experience fit in 1,427 characters. The packer had only 117 characters left when it attempted the turns. The skill distinction was absent in both outputs. |
| Health insurer | 0/2 | Both states and the statement that the new plan starts next plan year fit in 1,485 characters. The packer attempted the two states with only 10 characters left. Both outputs carried the effective-date statement, so zero labeled state turns did not mean zero useful information. |

All four connections were applied. Each case had a jointly fitting witness
in the original pool, including the support verified for that case. The
available annotations and focused review do not exhaust possible support.
The assembler reached the rejected turns
after spending most of the allowance on earlier selections. The nine
incomplete broader questions also had a jointly fitting witness in the
original pool for all of their labeled groups and recorded support. They
did not have complete verified cross-conversation coverage.

## Decision

Accurate connections have substantial demonstrated value for delivering
both sides of a change. The existing assembler uses them effectively in
most of the tested change cases and can still miss both linked messages
when it reaches them late. The clearest next question is whether memory
selection can retain a known update pair and its useful support under
the same allowance. The result justifies considering automatic connection
creation later, once the packer can use reliable links without dropping
useful context and there is more evidence across different question types.

The per-case receipt, focused support check and offline audit are in
`outputs/iteration32/replay.json`, `outputs/iteration32/residual-support.json`
and `outputs/iteration32/replay_audit.py`.
