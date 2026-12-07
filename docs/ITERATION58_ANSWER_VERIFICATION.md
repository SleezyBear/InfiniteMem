# Iteration 58 — Refined serializer answer verification

**The refined serializer was much faster on full histories, but it did not preserve the original format's answer quality.** It retained four of five complete answers and two of five fully grounded complete answers on the full-history probes.

All 12 approved Qwen3.5-4B Q4_K_M calls across eight questions were verified. The question, original messages, order and generation settings matched within each comparison. The new answers were reviewed by opaque card ID under the existing rubric, and archived answers retained their grades. The seven short original controls lacked explicit speaker labels. The Iteration 53 compact controls used a separate verified speaker table. Iteration 55 inline and refined both put verified names beside the messages. Four questions appear at both evidence lengths, so the 12 slots are not independent questions.

| Panel / format | Complete | Complete and grounded | Supported attribution | Mixed or unsupported claims | Uncertain grounding | Outdated |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Full / original | 5/5 | 5/5 | 5/5 | 0 | 0 | 0 |
| Full / compact | 3/5 | 0/5 | 4/5 | 2 | 3 | 0 |
| Full / Iteration 55 | 3/5 | 2/5 | 4/5 | 2 | 1 | 0 |
| Full / refined | 4/5 | 2/5 | 5/5 | 1 | 2 | 0 |
| Short / original | 0/7 | 0/7 | 0/7 | 0 | 0 | 0 |
| Short / compact | 2/7 | 2/7 | 2/7 | 1 | 0 | 0 |
| Short / Iteration 55 inline | 7/7 | 7/7 | 7/7 | 0 | 0 | 0 |
| Short / refined | 6/7 | 5/7 | 7/7 | 2 | 0 | 0 |
| Overall / original | 5/12 | 5/12 | 5/12 | 0 | 0 | 0 |
| Overall / compact | 5/12 | 2/12 | 6/12 | 3 | 3 | 0 |
| Overall / Iteration 55 | 10/12 | 9/12 | 11/12 | 2 | 1 | 0 |
| Overall / refined | 10/12 | 7/12 | 12/12 | 3 | 2 | 0 |

| Refined compared with | Complete gains / losses / preserved | Grounded complete gains / losses / preserved |
| --- | ---: | ---: |
| Original | 6 / 1 / 4 | 5 / 3 / 2 |
| Iteration 53 compact | 5 / 0 / 5 | 5 / 0 / 2 |
| Iteration 55 | 1 / 1 / 9 | 2 / 4 / 5 |

The full-history refined answers restored Keiko's three hobbies and described the Thailand trip using her own stated plans. The ramen failure persisted. Watanabe mentioned Jiro ramen, then said “Ankimo” later in response to a question about other dishes. The refined response assigned Ankimo to the ramen question. The Swain and student answers were correct, with weaker grounding for statements about no longer playing or generally liking mountain climbing. With short evidence, refined preserved the existing correct Ethan and Yusaku answers and correctly attributed all seven speakers. The short Thailand answer shifted the requested week and declared it unresolved. The Koki answer gave the correct player but added a position absent from the original turn. No refined answer treated superseded information as current.

## Actual Qwen tokens and latency

Across all 12 slots, input tokens fell from 14,986 to 6,107 against the original, a **59.2% reduction**. Total recorded remote time fell from 528.09 to 293.58 seconds, a **44.4% reduction**. The full histories accounted for most of the savings. Refined used 13.2% more input tokens than Iteration 53 compact and took 33.28 seconds longer in total. These timings compare separate runs on the same configured model. Output length and machine conditions can affect latency. Nearest-rank P95 equals the maximum for these sample sizes.

| Panel / format | Input median / P95 / max | Output median / P95 / max | Remote seconds median / P95 / max | Median seconds to first token |
| --- | ---: | ---: | ---: | ---: |
| Full / Original | 2,726 / 2,876 / 2,876 | 11 / 20 / 20 | 84.34 / 88.83 / 88.83 | 80.95 |
| Full / I53 compact | 834 / 862 / 862 | 31 / 43 / 43 | 33.08 / 35.54 / 35.54 | 23.10 |
| Full / I55 control | 1,020 / 1,046 / 1,046 | 16 / 25 / 25 | 34.77 / 43.07 / 43.07 | 29.41 |
| Full / Refined | 1,002 / 1,027 / 1,027 | 20 / 31 / 31 | 39.39 / 41.24 / 41.24 | 29.70 |
| Short / Original | 225 / 246 / 246 | 23 / 50 / 50 | 14.02 / 21.75 / 21.75 | 7.51 |
| Short / I53 compact | 175 / 199 / 199 | 27 / 49 / 49 | 13.15 / 19.60 / 19.60 | 5.44 |
| Short / I55 control | 167 / 191 / 191 | 19 / 85 / 85 | 12.42 / 30.08 / 30.08 | 7.09 |
| Short / Refined | 151 / 175 / 175 | 17 / 83 / 83 | 11.91 / 29.27 / 29.27 | 6.86 |
| Overall / Original | 239.5 / 2,876 / 2,876 | 18 / 50 / 50 | 21.49 / 88.83 / 88.83 | 7.65 |
| Overall / I53 compact | 191.5 / 862 / 862 | 28 / 49 / 49 | 18.30 / 35.54 / 35.54 | 7.30 |
| Overall / I55 control | 184 / 1,046 / 1,046 | 18 / 85 / 85 | 23.61 / 43.07 / 43.07 | 10.66 |
| Overall / Refined | 168.5 / 1,027 / 1,027 | 18.5 / 83 / 83 | 21.24 / 41.24 / 41.24 | 7.04 |

## Individual comparisons

Cells give grade (C complete, P partial, W wrong), input tokens / output tokens / remote seconds. Full answers and per-format grounding, attribution and outdatedness grades are in the linked structured results.

| Evidence and question | Original | I53 compact | I55 control | Refined | Refined assessment |
| --- | --- | --- | --- | --- | --- |
| Full ? What is Ethan's favorite champion in League of Legends? | C (2,451/13/80.18) | C (848/31/33.08) | C (1,020/13/33.24) | C (1,002/30/40.92) | Swain is stated twice. The speaker says he does not really play these days, weaker than a categorical claim that he no longer plays. |
| Full ? What will Keiko do in the week after January 17, 2024? | C (2,750/11/84.34) | C (834/43/35.54) | C (1,036/25/43.07) | C (1,015/31/38.68) | Travel to Thailand next week, evening arrival, the rooftop bar, tigers and the beach all come from Keiko's original turns. No first-day claim about the tigers. |
| Full ? What is Keiko's occupation? | C (2,588/8/77.91) | C (862/21/30.05) | C (1,046/16/40.48) | C (1,027/17/34.78) | University student, Japan and techno are stated. Enjoying one Mount Fuji climb weakly supports a general liking for climbing mountains. |
| Full ? What type of ramen did Watanabe mention? | C (2,876/10/88.55) | W (792/9/25.73) | W (1,004/9/31.99) | W (982/9/39.39) | Watanabe said Jiro ramen. Ankimo is his answer to a later question about other Japanese dishes. The speaker is correct, but the food is assigned to the wrong topic. |
| Full ? What are Keiko's three hobbies? | C (2,726/20/88.83) | P (810/36/34.05) | P (1,016/18/34.77) | C (993/20/41.24) | Keiko's explicit three-item list supports the answer; the climbing turns add separate interests. |
| Short ? Who is Mia's favorite character from the Harry Potter series? | W (225/11/10.73) | W (175/27/13.15) | C (167/11/17.13) | C (151/16/11.52) | Mia explicitly names Ron in her verified turn. |
| Short ? Who is Koki's favorite football player? | W (227/25/14.50) | W (180/29/13.77) | C (173/19/10.76) | C (158/17/11.91) | The verified turn explicitly names Kevin De Bruyne and calls him a Belgian footballer. His position as midfielder is extra information absent from the supplied memories. |
| Short ? What are Keiko's three hobbies? | W (233/50/21.75) | W (184/49/19.60) | C (177/21/11.55) | C (162/21/13.21) | Keiko states all three hobbies in the verified turn. |
| Short ? What will Keiko do in the week after January 17, 2024? | W (246/16/12.16) | W (199/40/17.01) | C (191/85/30.08) | P (175/83/29.27) | Correctly identifies Keiko and Thailand travel, then shifts the requested week forward and declares it unanswerable. The January 24–31 dates and after-January-31 interpretation are unsupported. |
| Short ? What type of ramen did Watanabe mention? | W (219/22/13.89) | W (167/20/13.07) | C (159/9/9.71) | C (143/9/9.23) | Watanabe's verified turn explicitly names Jiro ramen. |
| Short ? Who are the two favorite authors of Yusaku? | W (225/23/14.02) | C (174/26/12.77) | C (166/21/13.15) | C (150/21/12.97) | Yusaku's verified turn names both authors. |
| Short ? What is Ethan's favorite champion in League of Legends? | W (220/48/21.23) | C (171/18/12.50) | C (164/18/12.42) | C (149/13/10.45) | Ethan's verified turn explicitly names Swain. |

## Decision

The results do not justify broader validation as a general replacement. One original complete answer failed and three lost fully grounded completeness in the five full-history probes. The previous Iteration 55 inline format also remained stronger on short attribution, with seven grounded complete answers versus five for refined.

[Structured results](../outputs/iteration58/formatting-answer-results.json) ? [Individual receipt inventory](../outputs/iteration58/formatting-answers/complete.json) ? [Blinded grades](../outputs/iteration58/formatting-blind-grades.json)
