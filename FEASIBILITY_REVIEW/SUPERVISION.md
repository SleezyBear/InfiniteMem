# Direct supervision by source

Distinct means an original fitting case ID after removing emphasis suffixes. Natural paraphrases, related source families and the two ends of a pair can each have different IDs. These are counts of supervised cases rather than independent human judgments. The reached set uses the first 1,771 actual batches of the archived f1 schedule. It counts a base ID once when any corresponding view was seen. It describes the base annotation. Every emphasized copy in this roster was checked against its base exclusion set and matched. The analysis uses the pinned training roster and never updates it.

Own means any conversation contributing to the union of acceptable answers. A negative in an alternative-bearing conversation is counted as own, even if that particular option was not selected. There is no inferred rival for an empty target. The other column includes both plausible rivals and ordinary distractors. Available positions exclude the union of accepted IDs. Explicitly labeled exclusions only, with no extra negatives inferred from omissions.

| Population | N | Nonempty target | With own negative | Single source with own negative | With other negative | Own source IDs hit | Own negatives | Own available | Other negatives | Other available | Empty negatives |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Distinct roster | 30641 | 25382 | 21337 | 17295 | 22226 | 15115 | 188540 | 272155 | 2697298 | 3465442 | 800722 |
| Reached by f1 | 12965 | 10963 | 8691 | 7195 | 9306 | 6100 | 80199 | 125485 | 1423538 | 1853278 | 394647 |
| All swap endpoints | 1306 | 1306 | 0 | 0 | 1306 | 0 | 0 | 22301 | 2712 | 25728 | 0 |
| Diagnostic panel | 144 | 136 | 75 | 54 | 116 | 92 | 834 | 1811 | 5181 | 9424 | 196 |
| Panel alternatives | 8 | 8 | 5 | 5 | 4 | 5 | 60 | 116 | 35 | 35 | 0 |
| Panel changing evidence | 8 | 8 | 8 | 0 | 8 | 16 | 113 | 135 | 67 | 71 | 0 |
| Panel cross window | 24 | 24 | 0 | 0 | 24 | 0 | 0 | 405 | 49 | 470 | 0 |
| Panel earlier implicit | 8 | 8 | 5 | 5 | 8 | 5 | 19 | 20 | 927 | 1931 | 0 |
| Panel empty | 8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 196 |
| Panel explicit reply | 8 | 8 | 5 | 5 | 8 | 5 | 14 | 14 | 1478 | 1478 | 0 |
| Panel implicit | 8 | 8 | 8 | 2 | 8 | 14 | 102 | 121 | 80 | 80 | 0 |
| Panel joint chats | 8 | 8 | 7 | 0 | 8 | 10 | 26 | 30 | 1209 | 2681 | 0 |
| Panel multi | 8 | 8 | 8 | 8 | 0 | 8 | 164 | 167 | 0 | 0 | 0 |
| Panel partial | 8 | 8 | 8 | 8 | 8 | 8 | 66 | 66 | 64 | 64 | 0 |
| Panel same topic scope | 8 | 8 | 5 | 5 | 8 | 5 | 14 | 15 | 1065 | 1980 | 0 |
| Panel same window | 24 | 24 | 0 | 0 | 24 | 0 | 0 | 419 | 51 | 478 | 0 |
| Panel single | 8 | 8 | 8 | 8 | 0 | 8 | 160 | 163 | 0 | 0 | 0 |
| Panel support | 8 | 8 | 8 | 8 | 8 | 8 | 96 | 140 | 156 | 156 | 0 |

## Completeness and support

Status complete is the annotation flag for sufficient history. Covered means every candidate belongs to an accepted option or the explicit exclusion set. Typed here requires a nonempty binding. Support is a distinct ID in the published support list or annotated support role and also in a reference. For nonliteral counts only, require the exact identifier template recognized by the existing swap_controls.field pattern. This is a conservative measurable subset, not an assumption that other support repeats an identifier. Typed nonliteral counts ID occurrences. Links are distinct directed support-fact edges within each request.

| Population | Status complete | Covered | Unknown positions | Typed | Alternatives | With support | Support IDs | With typed support | Links | Template matches | With nonliteral support | Nonliteral IDs | Typed nonliteral |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Distinct roster | 20816 | 12402 | 851759 | 12329 | 30 | 4770 | 5237 | 1387 | 1164 | 2470 | 338 | 347 | 35 |
| Reached by f1 | 9209 | 4869 | 475026 | 4553 | 11 | 2689 | 2970 | 671 | 613 | 1669 | 221 | 229 | 22 |
| All swap endpoints | 1306 | 0 | 45317 | 0 | 0 | 1306 | 1361 | 0 | 0 | 1306 | 53 | 55 | 0 |
| Diagnostic panel | 127 | 40 | 5220 | 14 | 8 | 66 | 70 | 5 | 9 | 54 | 4 | 4 | 0 |
| Panel alternatives | 7 | 5 | 56 | 2 | 8 | 2 | 2 | 1 | 3 | 0 | 0 | 0 | 0 |
| Panel changing evidence | 8 | 1 | 26 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Panel cross window | 24 | 0 | 826 | 0 | 0 | 24 | 25 | 0 | 0 | 24 | 1 | 1 | 0 |
| Panel earlier implicit | 8 | 0 | 1005 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Panel empty | 0 | 8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Panel explicit reply | 8 | 8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Panel implicit | 8 | 0 | 19 | 8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Panel joint chats | 8 | 0 | 1476 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Panel multi | 8 | 5 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Panel partial | 0 | 8 | 0 | 0 | 0 | 8 | 8 | 0 | 0 | 0 | 0 | 0 | 0 |
| Panel same topic scope | 8 | 0 | 916 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Panel same window | 24 | 0 | 846 | 0 | 0 | 24 | 25 | 0 | 0 | 24 | 1 | 1 | 0 |
| Panel single | 8 | 5 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Panel support | 8 | 0 | 44 | 4 | 0 | 8 | 10 | 4 | 6 | 6 | 2 | 2 | 0 |

## Directly reached supervision

The 14,356 actual f1 presentations include 9372 views with an explicit own-chat negative. Among the 12965 unique base IDs, 8691 received an own-chat exclusion on at least one presented view and 8691 on all presented views. This calculation reads the actual annotation for each suffixed view. It does not infer any exposures from future schedule rows.
