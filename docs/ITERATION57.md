# Iteration 57 — Preserve semantic discrimination during score fusion

**Preserving raw semantic order across calibrated plateaus recovered 16 of 28 diagnosed direct originals. It also lost evidence and reviewed support already delivered by ordinary compact expansion.** The combined correction avoided validation losses but gained no validation evidence. None of the tested configurations passed the expansion gate.

## What changed

The frozen Compression scores still determine candidate discovery, the 0.2 admission threshold, the wide-tie stopping point, seed membership and structural expansion. The experimental selectors begin with every original delivered by unchanged Compression. Only the order of already admitted seed bundles can change. Every compact arm uses the same whole-bundle pass, seed and structural/graph fallback, native mandatory-parent closure, source chronology, 6,000-character cap and 7,400-byte guard.

| Arm | Extension priority |
| --- | --- |
| A — Compression | Archived unchanged baseline under its original serialization. |
| A — Ordinary compact | Iteration 53 compact expansion with original fused order. Verified against the exact archived output hashes. |
| B — Semantic plateau | Among unanchored seeds with an identical calibrated semantic vote, assign their original occupied rank positions by raw cosine. Seeds can cross existing fused-score boundaries. Anchored seeds hold their positions. |
| C — Weak lexical | Omit the lexical vote from priority only for an unanchored semantic candidate that matched just the single most widespread query term and whose raw BM25 is weaker than a match containing a rarer query term. Admission is evaluated without this change. |
| D — Combined | Apply C and then B's semantic ordering to lexical-free or screened seeds. Distinctive or otherwise unscreened lexical candidates and unique anchors keep their positions in C's order. |
| E — Diagnostic controls | Global raw cosine on the same admitted seeds, and raw cosine restricted to exact fused ties. Iteration 56's archived diagnostic orders matched both E controls exactly for all 30 diagnosed questions. The actual compact packing had to be replayed against those orders. |

The lexical screen compares the existing document frequencies and raw BM25 terms within a question. It has no learned threshold or stop word list. A match to multiple terms or a rarer term remains available. The rule screened 244 direct-seed occurrences in 21 diagnostic histories, 406 in 36 development histories, and 282 in 22 validation histories. It changed delivered ID sets in eight, 13 and ten of those respective study questions. The differences did not improve registered delivery. This is a result about the specified screen, and does not imply that it detects every incidental use of language.

All compact arms used the same serialization without attribution, which is the directly comparable Iteration 53 reference. The experimental inline verified speaker format remains recorded separately. Iteration 55 verified **2/7 → 7/7** grounded complete answers and **175 → 167** median Qwen input tokens on the targeted attribution panel. No answer requests ran in this scoring experiment.

## All 33 diagnosed targets

All 33 originals across 30 questions were evaluated. The first 28 were direct seeds. The other five reached the pool only through optional structural links.

| Arm | Direct targets ahead of their prior decisive rival | Direct targets delivered | Optional-only targets delivered | Delivered among the seven with no favorable shared raw signal |
| --- | ---: | ---: | ---: | ---: |
| A — Compression and ordinary compact | 0 | 0/28 | 0/5 | 0/7 |
| B — Semantic plateau | 22 | 16/28 | 0/5 | 2/7 |
| C — Weak lexical | 0 | 0/28 | 0/5 | 0/7 |
| D — Combined | 11 | 4/28 | 0/5 | 0/7 |
| E — Raw cosine | 21 | 15/28 | 0/5 | 2/7 |
| E — Exact fused ties | 7 | 8/28 | 0/5 | 1/7 |

The decisive rival was the recorded Iteration 55 direct-first crossover source. Precedence over this particular source is a diagnostic. In Iteration 57 the whole-bundle pass can exhaust the room via a different source. B recovered ten originals that the exact-fused-tie control missed. Nine of those also recovered under raw cosine. The one recovery unique to B was the user's account of juggling university classes and student organizations and learning resilience, in answer to the guitar-progress question. All four D recoveries also occurred under the exact-fused-tie control. Combining the corrections did not add a recovery beyond the controls.

No recovered target lacked support from the target-specific verified support lists. Those lists are sparse. B still displaced a previously delivered **reviewed supporting original elsewhere** on the diagnostic panel. It recovered the older LA Fitness visit but dropped the turn that said the LA Fitness membership was cancelled, leaving a broken reviewed dependency for the Phoenix Rock Gym update. Preserving the native reply graph did not preserve this independently reviewed relationship.

**Lungo.** B and D moved “I really love lungo” from seed 137 to 106, ahead of the trends message previously identified as decisive. C moved the trends message from 20 to 116 and left lungo at 137. No arm delivered the preference. Under B, the required unit alone would have taken **6,031 characters** by its first bundle offer. Under D it still fit by itself at **5,994 characters** during the first bundle offer, but the whole proposal required **6,253**. By the later individual seed offer it required **6,037**. The recovered score distinction was real, and the remaining failure under D was the order in which the preserved packer offered the bundle and seed.

**No favorable shared raw signal.** B and global cosine delivered two of these seven via changed competition elsewhere while still ranking the decisive competitor ahead of the target. For the current trip, the Rome turn reached context with B at rank 13, behind the Japan competitor at rank 8. That is a delivery gain with no demonstrated correction of the mistaken pairwise preference. The Cigna update remained missing. Its cosine was lower than competing evidence about UnitedHealthcare. The other five B cases in this stratum remained missing. None of the five optional-only targets was recovered by changing its parent bundle's ordering. Improving those cases would require an additional basis for identifying support or answer-bearing state, which this experiment did not attempt.

[All 33 original-by-original outcomes](../outputs/iteration57/target-results.md) · [Exact ranks and supporting originals](../outputs/iteration57/target-results.json) · [Lungo offer trace](../outputs/iteration57/worked-examples.json)

## Family-separated replay and collateral effects

The frozen comparison covered 30 diagnostic questions, 53 development questions from 20 families and 38 validation questions from 12 families. Validation shared no registered family component with the diagnostic or development sets. The previous ConvoMem validation families all intersected the diagnosed families, so two unrelated available ConvoMem components were assigned to validation by an outcome-independent hash of the family ID. LUFY and RUMBA retained their inherited validation folds outside the diagnostic components. Recipes and family assignments were frozen before the replay, with no threshold fitting or validation tuning. These are family-separated questions from previously available Set A archives.

Dashes in the group-change columns indicate the reference. Positive and negative changes are paired against ordinary compact expansion.

| Arm | Diagnostic required groups | Development groups, gain / loss | Validation groups, gain / loss | Diagnostic / development / validation complete questions |
| --- | ---: | ---: | ---: | ---: |
| Compression | 15 | 61, +0 / −16 | 37, +0 / −10 | 0 / 32 / 23 |
| Ordinary compact | 15 | 77 | 47 | 0 / 43 / 32 |
| B — Semantic plateau | 32, +17 / −0 | 82, +6 / −1 | 46, +1 / −2 | 14 / 47 / 32 |
| C — Weak lexical | 15, +0 / −0 | 77, +0 / −0 | 47, +0 / −0 | 0 / 43 / 32 |
| D — Combined | 20, +5 / −0 | 79, +2 / −0 | 47, +0 / −0 | 4 / 45 / 32 |
| E — Raw cosine | 31, +16 / −0 | 83, +7 / −1 | 47, +2 / −2 | 13 / 48 / 32 |
| E — Exact fused ties | 24, +9 / −0 | 79, +2 / −0 | 47, +2 / −2 | 8 / 45 / 32 |

Every arm preserved **all original messages delivered by unchanged Compression**. This did not preserve ordinary compact expansion's gains. B lost one earlier direct original on development. Its two validation group losses were RUMBA session-level hits, including the gemstone question's bracelet session and a younger-brother session. A lost session hit is a registered regression. It does not establish that the removed session excerpt contained the full requested fact. For the gemstone case, Iteration 54 already showed that delivering a bracelet turn could leave the actual gemstone preferences unanswered.

| Primary arm | Reviewed required-versus-distractor pair wins gained / lost, diagnostic | Development | Validation |
| --- | ---: | ---: | ---: |
| B | 4 / 5 | 6 / 2 | 6 / 0 |
| C | 0 / 0 | 0 / 0 | 2 / 0 |
| D | 2 / 5 | 1 / 1 | 2 / 0 |

There were 30, 31 and 30 reviewed pair occurrences respectively. This is sparse and cannot categorize unreviewed additions. B added one and removed one explicitly irrelevant source in diagnostics, and added one in development. It changed no labeled irrelevant output on validation. C changed no labeled irrelevant output in any phase. D added one and removed one in diagnostics, with no measured irrelevance change in the other phases. B gained seven useful-background occurrences and lost one on diagnostic questions, and added one in development and two on validation without loss there. C had no measured background change. D gained one diagnostic and one development background occurrence and changed none on validation. Aside from B's diagnostic reviewed dependency break, the primary arms added no measured dependency breaks or lost support on development or validation.

**Human–assistant conversations.** The 14 LUFY development and 14 LUFY validation questions were reported independently. Development compact delivered 16 groups and completed 12 questions. B delivered 18 and completed 14. D delivered 17 and completed 13. C matched compact. On the 14 separate LUFY validation questions all compact arms delivered the same 14 required groups and all questions were complete. Compression delivered nine groups and completed nine questions. This small validation stratum offered no room to improve group recall beyond compact.

The prerecorded gate required a positive required-group gain with zero evidence, reviewed support, useful-background or dependency regressions against ordinary compact in each separated phase. B failed on losses. C had no group gain in either phase. D passed development and failed to gain on validation. The **4,916-case authorized expansion did not run**. The remaining 4,795 authorized cases, including the authored controls and the other related-family natural cases, are outside this study's outcome claims. The 1,134 natural histories lacking a complete scoped replay archive also remain outside scope.

## Cost

Validation retrieval preparation from archives took **28.12 ms median, 85.16 ms P95 and 108.23 ms maximum**. Rebuilding the term-contribution evidence and checking frozen scores took **27.12, 74.07 and 84.62 ms**. For the diagnostic histories these term contributions were reused, and score preparation was **1.07, 2.75 and 3.13 ms**. These are offline reconstruction costs. They do not measure a live indexed retrieval request.

Computing all six compact priority orders in validation took **0.43 ms median**, **1.13 ms P95** and **1.33 ms maximum**. Packing medians for ordinary compact, B, C and D were **3.43**, **3.26**, **3.36** and **2.79 ms**. Peak process working set was **286.0 MB**. The offline harness exceeded the 250 MB target and stayed below the 500 MB hard ceiling. Its peak includes preloaded archives and earlier scoring traces, with per-arm live RAM unmeasured.

Validation median serialized sizes were **5,988**, **5,982**, **5,985** and **5,985 characters** for ordinary compact, B, C and D. Corresponding local MiniLM tokenizer medians were **1,780.5**, **1,788**, **1,785.5** and **1,796**. This used the existing tokenizer without embedding inference. Registered groups per 1,000 characters were **0.214**, **0.210**, **0.214** and **0.214**. B delivered less registered evidence for nearly the same size on validation. No Qwen token or answer-quality comparison was run.

## Decision

The experiment confirms that across-fusion plateau ordering can use raw discrimination lost in calibration and recover specific omissions. Its diagnostic benefit was close to the raw cosine control and did not preserve a stronger compact reference on separate families. The weak lexical screen protected existing evidence on validation and improved two reviewed rankings. It supplied no additional validation evidence. The combined variant did not yield a complementary gain. Keep the current reference and retain the inline attribution finding as a separate formatting result. No experimental ordering was integrated into production. The suite passed 180 tests with two embedding-inference tests excluded. Ruff and the dependency check passed.

[Structured results and receipts](../outputs/iteration57/summary.json) · [Frozen protocol](../outputs/iteration57/protocol.json) · [Expansion-gate decisions](../outputs/iteration57/qualification.json)
