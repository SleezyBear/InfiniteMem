# Iteration 39 — Redundancy-aware memory selection

The pilot failed the useful-recovery gate. It removed one genuinely
redundant acknowledgement, recovered zero required evidence groups,
and restored zero of the five previously missing sufficient contexts.
There were no evidence losses or new dependency breaks. The 6,090-case
evaluation did not run.

## Frozen comparison

The offline experiment uses Compression's unchanged candidate pool,
relationships, character allowance and stock fallback. It lowers the
priority of a previously delivered turn only when its entire text is
a routine assistant courtesy, it is a verbatim repeat of an immediately
preceding turn from the same role, conversation and timestamp, or it
is an explicitly attributed verbatim echo of the preceding user turn.
Both turns must be in the baseline context for an echo or repetition.
The existing fallback keeps the retained original and protects explicit
reply and graph-evidence endpoints. It tries the stock omitted candidates
next and gives the deferred turns a final chance to fit. It serializes
the selected original messages in their original order.

The natural pilot covered the five reused Iteration 38 failures and
11 fresh Set A questions from separate source families. The fresh
panel had six ConvoMem cases, two LUFY cases and three RUMBA cases.
The conversational cases use the archived validation fold. The ConvoMem
cases come from the earlier development fold because its three original
validation components overlapped Iteration 38. They were held out from
developing this rule. Four controlled tests covered verbatim repetition
and requests, attribution, separate experiences, added details, updates,
reply protection and the final opportunity for a deferred turn.

## Pilot results

| Measure | Five diagnostics | Eleven fresh cases |
| --- | ---: | ---: |
| Registered evidence groups delivered, before → after | 3 → 3 | 9 → 9 |
| Evidence groups gained / lost | 0 / 0 | 0 / 0 |
| Complete omitted evidence sets recovered | 0 | 0 |
| Verified useful background gained / displaced | 0 / 0 | 0 / 0 |
| Redundant turns left out | 1 | 0 |
| Incorrect redundancy flags observed | 0 | 0 |
| New registered or explicit-reply dependency breaks | 0 | 0 |
| Total serialized characters, before → after | 29,721 → 29,744 | 65,477 → 65,477 |

For the SFMOMA question, the rule deferred “Any time!” (177 serialized
characters). Its space let the earlier question about crowds fit
(200 characters). The actual weekday-afternoon advice still did not fit.
The other four diagnostic contexts were identical to Compression's.
The manual audit could also recognize redundancy in context-dependent
turns, such as an earlier request to show a test lead whose result was
already present or an assistant turn echoing Mia's Geography history
while asking a follow-up. Those need more interpretation than the
frozen exact-match rule allows.

The fresh contexts included similar wording with distinct facts.
For example, two journal recommendations both mentioned The Five
Minute Journal, but one described its prompts and the other added
The 6-Minute Diary. Both remained available. The magazine context
kept the change from Aperture to Dwell. The natural pilot contained
only one positive redundancy decision and supplied no natural
evidence about the accuracy of the controlled echo and repeat rules
when they trigger.

## Cost and decision

On archived-score replay, baseline assembly took 1.42 ms median and
4.77 ms at P95 and maximum. The incremental decision and repacking pass
took 0.20 ms median and 1.19 ms at P95 and maximum. Its measured extra
Python allocation peak was 65,390 bytes in a separate instrumented
pass. The replay process peaked at 181.3 MB of working set. These
measurements cover the assembly change, so end-to-end retrieval time
and model-loaded RAM were outside this pilot.

The low processing cost and the one correct decision were insufficient
to justify keeping the mechanism for deployment or expanding it to
all Set A cases. Preserve the experiment for comparison.

All 165 tests passed. Repository Ruff lint, formatting for the three
new Python files and the dependency check passed.

- [Frozen protocol](../outputs/iteration39/protocol.json)
- [Paired pilot receipts](../outputs/iteration39/pilot.json)
- [Summary](../outputs/iteration39/summary.json)
