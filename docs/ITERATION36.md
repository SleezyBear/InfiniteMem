# Iteration 36 — Why nearby memories separate during assembly

**All six failures occurred in packing.** Every update and its
identifying neighbour was in an existing Compression bundle. The
whole-bundle pass delivered eight of the ten pairs. The fallback
split five of those eight and recovered one of the two pairs the
whole-bundle pass missed. The final context contained four complete
pairs.

## What the assembler actually does

The replay used the ten Iteration 35 cases, frozen Iteration 12
Compression scores and the existing assembler. It reproduced the
archived packing receipts and the Iteration 35 outcomes. Iteration 12
documented the risk of restarting packing from an empty context.
Iteration 30 records Iteration 15's feasibility finding that 407 of
409 available omissions were theoretically recoverable. The original
Iteration 15 report was unavailable in the workspace. Iteration 32
showed that even accurate connections can be offered too late.

All ten cases used existing same-conversation adjacency for the
identifying neighbour. None had a stored explicit reply or a registered
mandatory dependency for the pair. The first pass offers bundles
together, but all ten triggered fallback because some sources were
omitted. The fallback starts with an empty context and groups only
available explicit replies. In this replay every fallback group was
a singleton. It offers all direct seeds before remaining structural
and graph sources. Both turns in each pair were also seeds in their
own right, so the later seed visit competes for whatever budget is left.
Moving optional graph context earlier or later would not fix that
split.

## The ten traces

The figures under “attempt” are the occupied characters immediately
before the offer and the characters needed for the offered turn. They
include the serializer and apply to the existing 6,000-character
allowance. Source numbers refer to the original history.

| Case | Whole-bundle pair → final pair | Fallback decision and earlier selections |
| --- | --- | --- |
| GlobalConnect meeting | Both → update only | Identifying QBR turn 90 needed **223** at **5,952**. Earlier picks included the customer email draft (104, 554 chars), internal postponement draft (98, 479) and support-ticket history (18, 451). |
| Element Financial version | Both → neighbour only | User update 55 needed **392** at **5,844**. Earlier picks included the assistant's migration timeline note (58, 431 chars), the original 8.0 report (19, 407) and an Apex Digital escalation (67, 341). |
| Home internet provider | Neither → update only | The whole-bundle offer first needed **6,945**. Fallback accepted the AT&T Fiber update at **3,304 + 334**, then rejected the Comcast neighbour at **5,979 + 311**. Earlier picks included fiber technology advice (71, 480 chars) and two certification explanations (6, 424 and 5, 420). |
| Meal-kit subscription | Both → update only | HelloFresh neighbour 98 needed **247** at **5,892**. Earlier picks included campaign-message discussion (5, 371 chars), the user's dog and hiking routine (11, 361) and a camping checklist (114, 353). |
| Work order | Both → neighbour only | User completion turn 49 needed **288** at **6,000**. Earlier picks included the day's appointment schedule (10, 467 chars), support-call history (12, 358) and driving conditions (4, 338). |
| Speaker portal | Both → neighbour only | User update 150 needed **417** at **5,929**. Earlier picks included the welcome-packet rewrite (153, 452 chars), a standard welcome-packet outline (115, 422) and the assistant's URL confirmation (151, 420). |
| Favourite coffee shop | Both → both | The neighbour and update fit by **1,440**, after the earlier café statement and the move-related lead-in. |
| Phone credential | Both → both | The device neighbour and update fit by **1,810**, after the original credential record and device discussion. |
| Dog park | Both → both | The update fit early and the Maplewood neighbour still fit at **3,012 + 274**. Earlier picks included the old and new park statements. |
| Finnegan's food | Neither → both | The earlier whole-bundle offers exceeded budget. In fallback the order neighbour and update fit at **4,635 + 311** and **4,946 + 312**, after food-order setup and dog-training discussion. |

The earlier picks are recorded to show where space went. Their
selection does not establish that they were unnecessary.

## Capacity and equivalent sources

For all ten cases, the two recorded states, the identifying neighbour,
and every other verified supporting turn fit together in **951–1,641
characters**, including the question and message metadata. In all six
failures, adding the missing material to the entire final context
would exceed the allowance by **139–346 characters**. Thus there was
enough space for the assessed evidence and support. Some previously
selected content would have to make room. The assessment does not
establish the usefulness of every unlabelled message.

All six incomplete pairs still had enough text for the basic answer
on human review. For the three missing user updates, delivered assistant
messages explicitly stated the new Element Financial version, the
completed work-order status, and the new speaker URL. The work-order
confirmation used **285** serialized source characters versus **521**
for the user update and identifying turn together. It does not include
the user's statement that the diagnostic issue was resolved. For the
three missing identifying neighbours, the delivered context retained
both original states. GlobalConnect's already delivered calendar-removal
request also named the QBR and day.

Among the successes, Finnegan's later assistant confirmation is a
shorter in-pool statement of the food-order change, with the user's
vet rationale absent. The café and dog-park user statements already
name both locations across their two state turns. No equivalent original
substitute for the newer phone value was verified. These are
answer-level observations. Substituting an assistant statement does not
satisfy the original-turn evidence label or preserve user attribution.
No LLM answer was tested.

## Recommended correction to test

In fallback, give an existing seed and its small structural exchange
one whole-bundle opportunity at that seed's normal priority, before
lower-priority singleton seeds consume the space. Keep the current
single-seed fallback when the exchange cannot fit. Use the existing
adjacency and reply information and the same cap. Do not give every
nearby turn mandatory-dependency status. Keeping the entire original
whole-bundle pack would also lose the useful fallback recovery seen
for Finnegan and the internet update.

At the earliest owning seed's actual visit, adding its whole existing
bundle to the **unchanged preceding selections** would have fit in
all ten cases. The six failed cases would have occupied **957–5,011**
characters at that point. This is a size check on the observed prefix,
not a replay of a new order. Applying the change across many earlier
bundles can move the budget pressure elsewhere. The next offline test
must therefore compare paired recall and reviewed support, with zero
losses, on fresh crowded cases before the correction is considered
for use.

The [packing receipts](../outputs/iteration36/assembly-audit.json)
retain the whole-bundle and fallback decisions, source identities,
capacity witnesses and alternative-source judgments.
