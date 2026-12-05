# Iteration 34 — Explicit references between memories

Original messages provided enough evidence for a retrospective reviewer to
identify **105 of 114** missed links. A narrower check found **46** with
literal evidence worth testing with an exact lookup. In **15** of those
46, the shared literal terms isolated the exact earlier source turn in
its conversation. These counts support a small, abstention-first offline
prototype. Automatic link accuracy and any delivery improvement remain
unmeasured.

## Audit scope

Iteration 18's grammatical subject rules helped on controlled examples but
recognized zero of the 848 available labeled groups in its natural
benchmark sample. Iterations 19 and 20 showed what accurate starting
points and relationships can buy, and why provisional adjacency is not
evidence of event identity. Iteration 31's word overlap reached 26 of
111 registered change pairs but also linked separate work. Iteration 32
showed that supplied links helped deliver both states. Iteration 33
confirmed 52 links, 25 of which were wrong, and recovered none of the
exact reference pairs. This audit asks whether original wording identifies
an earlier record before general similarity is considered.

The review checked all 114 Iteration 32 pairs missed by Iteration 33,
all 25 previously labeled errors from Iteration 33, and all 13 previously
labeled error judgments from Iteration 31. The latter represent 12
distinct links because one appeared in both arms. The 114 positives
include 111 change pairs and three previously verified broader links.

Each case was reviewed at the original newer turn's storage cutoff. The
review distinguished the turn itself, an existing one-hop reply,
adjacency or provisional continuation available at that time, and
broader preceding conversation. For each positive, the reviewer chose
anchor phrases and compared their normalized literal occurrences across
all older original conversations in that registered prefix. The review
also checked whether matching turns inside the right conversation were
different experiences or repeated mentions of the same one. The
annotations identified the reference pair for the audit. A single reviewer
worked retrospectively, with the expected pair visible. No model or API
was used.

## What the original text supports

| Retrospective classification | Links | Share of 114 |
| --- | ---: | ---: |
| Identifiable from the newer turn itself | 81 | 71.1% |
| Identifiable with an existing one-hop connected turn | 10 | 8.8% |
| Identifiable from broader preceding conversation | 14 | 12.3% |
| **Total identifiable** | **105** | **92.1%** |
| Potentially identifiable but ambiguous | 7 | 6.1% |
| Insufficient evidence | 2 | 1.8% |

The yoga update says the **7 AM** registration was switched to **6 PM**.
The venue, registration and old time identify the same class. The
earlier identifier of the server work order was repeated in the reply
before the user marked the work complete. The wedding update said
“that wedding.” A preceding calendar exchange named Chloe and gave the
original date, but it was outside the one-hop context at the update.
The move to Spotify supplies a destination without naming the source
service or an older playlist. The university example names Maxim for
the first time, leaving ambiguous whether he is the son discussed
earlier.

For the 105 identifiable cases, another older conversation contained
at least one selected clue in **12** cases. In **two** cases it matched
all the literal clues shared with the newer turn. The competing uses of
“reporting” and “Buster” could be ruled out by the account and issue in
one case, and by the veterinary appointment in the other. No competing
older conversation contained all of the reviewer-selected distinguishing
terms together. Some of those terms came from the reference exchange
or relied on role interpretation and aliases. This is a collision check
using manually chosen clues, with no guarantee that a system could
extract them or find semantic alternatives.

The active conversation already contained all selected terms in **33**
of the 105 recognizable cases, including **17** of the 46 literal
candidates. Those earlier-in-time mentions often restated the relevant
event. They were checked separately from competing older conversations.
Simply counting each matching turn as independent evidence would
inflate the apparent support.

The **46** literal candidates comprise **40** visible in the newer turn
and **six** visible with an existing one-hop turn. Four shared individual
clues with other conversations. None shared the complete set of visible
literal clues with another older conversation in the registered prefix.
In 31, multiple earlier turns in the correct conversation matched the
shared literals, commonly because an assistant repeated what the user
said. In 15 the literals isolated the original earlier reference turn.
Of the 46 candidates, **31** had been missed by both Iteration 31
variants, including **nine** of the 15 with a unique older matching turn.
This is potential additional coverage on a previously reviewed panel.
Ordinary histories with more recurring appointments and similar
projects could contain more collisions.

## Which incorrect links could be prevented

| Earlier experiment | Unique reviewed errors | Distinguishable by the recorded event, entity or role | Withhold for lack of a unique reference |
| --- | ---: | ---: | ---: |
| Iteration 33 | 25 | 24 | 1 |
| Iteration 31 | 12 | 10 | 2 |
| **Total** | **37** | **34** | **3** |

The I-10 trips have opposite directions and different destinations, with
no wording that one trip replaced the other. The two one-page training
handouts concern API Integration and Lead versus Contact, respectively.
The product-marketing review and the block moved around furniture delivery
are distinct even though both occur on Friday. In the remaining three
errors, the wording and context support withholding the connection
without asserting the experiences are unrelated. These are potential
preventions judged from text, with no measured automatic rejection rate.

Changing a fact is different from changing the event that fact describes.
An explicit vehicle reassignment is evidence about the same dispatch
assignment even though the two vehicles have different identifiers.
A revised time can likewise belong to the same appointment. A mismatch
should only count against a link when it concerns the event, role or
object being referred to, or when the message gives no evidence of a
transfer between them.

## Proposed next test

Test a small exact-reference lookup offline after approval. Start with
explicit old identifiers or old values in a bounded list of statements
about revision, cancellation, replacement or continuation. Use verbatim
spans and simple normalization for formats such as times. Let one
already connected original message contribute a missing identifier when
it explicitly identifies the same event. Search once against the existing
word index, limited to earlier turns. Check that the matched identifier
or composite describes the same appointment, object, project role or
named record. A name, a time or a repeated topic alone supplies too
little information. Store the original source spans in the diagnostic
receipt and abstain when more than one distinct event remains plausible.

This proposal does not require a general grammar parser or an
interpretation of pronouns anywhere in the conversation. A confirmed
link would depend on an explicit old-side witness and matching event
scope. A new time, value or assignee can be recorded on the same event
when the text explicitly states the change. A shared road, similar
document type, common percentage or recurring weekday cannot substitute
for that evidence.

Measure the prototype on fresh natural histories with competing events,
and score event identity separately from choosing one exact earlier
turn. Require preserved evidence and supporting context before testing
integration. The audit supports that limited test. It does not justify
adding this behaviour to production or to persistent storage.

The case decisions and prefix collision checks are in
`outputs/iteration34/positive-concordance.json`. The error review and
original case/turn references are in `outputs/iteration34/negative-review.json`
and `outputs/iteration34/source-roster.json`. The totals and hashes are
recorded in `outputs/iteration34/summary.json`.
