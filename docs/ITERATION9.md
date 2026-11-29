# Iteration 9 — Candidate selectivity

The experiment uses the 6,090 frozen Set A cases from Iteration 8. The
original 4,699 synthetic, 547 RUMBA, 344 LUFY and 500 ConvoMem cases and
their internal partitions are preserved. The base control reuses the
verified, uncensored individual-message control receipts. Set B remains
encrypted. The production default is two-seed BM25 with whole-bundle
assembly. The new indexes and policies are available only through the
offline benchmark runner.

## Design

| Configuration | Search representation | Admission |
|---|---|---|
| Individual independent | Original source messages | Frozen lexical floor 0, unique anchors, semantic cosine floor 0 |
| Context independent | Original messages plus indexed exchanges | Development-selected independent lexical and semantic floors, unique anchors |
| Individual unified | Original source messages | One development-selected cutoff on a normalized fusion score |
| Context unified | Original messages plus indexed exchanges | One development-selected cutoff on a normalized fusion score |

An exchange is the two chronological originals connected by an explicit
reply or by adjacency between user and assistant turns in the same
conversation. Original reply fields and chronology identify the origin of
each pair. Duplicate instances of the same pair are indexed once. The
indexed text contains the original speaker-role labels and original
bodies in order. Each document maps to the two distinct original source
positions. The pair is never an assembled source. Individual retrieval
remains available even where an original has no exchange or its exchange
score is weaker. No provisional discourse edge is used as an index pair.

The exchange FTS corpus has independent BM25 statistics. Lexical scores
are negated and divided by the best score within that corpus and query.
The same rule applies separately within the original-message corpus.
Cosine uses the pinned CPU MiniLM encoder and existing exact best-span
routine. A literal anchor must be unique within the corpus where it
matched. Each projected path score is the strongest observation for its
source ID, whether from the original index or an exchange. Both indexes
remain source-backed. The unchanged graph and structural expansion run
after admission, and provenance-v1 packs original messages at 6,000
characters. Unrestricted results report evidence found before packing.

The exchange representation adds at least one document in 1,603 of the
4,699 synthetic cases and all 772 proposal cases. It adds none in the 819
wrong-crew variants. Their two historical speakers have no eligible reply
or alternating user–assistant link. The test therefore measures contextual
indexing of available exchanges. It offers no contextual representation
change for the wrong-crew cases. All four scored policies still include
them in their denominators.

## Calibration and comparison

The protocol is pinned by SHA-256
`8ae28d95682ee764874e433d0f9a529b2d183fc469cfd24f7afded5784ad8f8f`.
The development set comprises the existing 198 synthetic and 126 external
cases. Domain, source component and family boundaries stay fixed. The
external annotations are positive coverage labels. Only explicit synthetic
required and irrelevant labels contribute to score calibration.

Lexical relative strength and transformed cosine occupy 20 fixed bins each.
Only observed path scores contribute. Each query contributes at most one
unit of weight per known class. Adjacent bins with inverted empirical
relevance rates are pooled, with .05 pseudocount per class per bin. These
are developmental calibration scores. They are not estimated ordinary
precision for external dialogue. Rank fusion uses inverse per-path
competition rank, with equal scores sharing a rank. The grid tests maximum,
equal mean, and reliability-weighted mean for each normalization. The
reliability weight is .05 plus the nonnegative difference between mean
calibrated score for required and explicitly irrelevant development
sources. The weighted grid is pinned by a separate amendment before
fitting. Missing votes remain absent. A single-path candidate keeps its
sole normalized vote under both mean and maximum.

The development grid prioritizes recall after existing structural
expansion, then minimizes the number of admitted seeds. The graph can
carry a final subset to a different result. The principal configurations
therefore rerun actual graph expansion and packing on all four corpora.
The archived individual control retains its original rank and scores.
Matched recall and volume curves use the common structural expansion
analysis without graph or packing. Each selected principal receipt gives
exact before- and after-packing group IDs for the full execution. The
curves are descriptive for their cohort and do not lead to new parameter
selection on the internal partition.

The frozen selection receipt SHA-256 is
`091ede7d1c8894e79d7aae6d94dcdcd76492c22a3dae37b6edd10caa9ea473f5`.
All three alternatives recovered the 795 development groups after
structural expansion. Their selected development operating points were:

| Configuration | Frozen cutoff | Development seed occurrences | Change from 58,932 control seeds |
|---|---|---:|---:|
| Context independent | Relative BM25 ≥ .50 or cosine ≥ .10, plus unique anchors | 33,100 | −43.8% |
| Individual unified | Reliability-weighted mean of calibrated votes ≥ .20 | 24,956 | −57.7% |
| Context unified | Maximum inverse per-path competition rank ≥ .02 | 21,612 | −63.3% |

The context rank rule is equivalent to a signal at competition rank 50 or
better in at least one path. It includes every tie, has no fixed number
of possible seeds, and runs on complete candidate enumeration. This is a
development-derived rank operating point. Its behavior should still be
judged on ties, long histories and weak references in the full replay.

Individual scores and the original control are reused from authenticated
Checkpoint 2 receipts. Exchange documents use the same encoder and only
exact-compatible batch reuse. The main replay reconstructs original
source and graph stores without recalculating individual vectors.
Separate fresh-engine profiles include serial preparation of the original
and exchange indexes, storage, exact scanning and candidate selection.
The conversational preparation worker retains exact encoder batches in an
ignored SQLite scratch archive, keyed by model signature and ordered input
IDs, masks and token types. It can reuse completed batches across pilot and
principal preparation. The feature has no production entry point, and the
fresh profiles exclude the experiment's persisted batch archive.

## Reproduction and resumption

```powershell
$python = '.\.venv\Scripts\python.exe'
& $python -m llm_memory_lab.iteration9 plan
foreach ($track in 'synthetic', 'conversational', 'convomem') {
    & $python -m llm_memory_lab.iteration9 prepare --track $track
}
& $python -m llm_memory_lab.iteration9 calibrate
foreach ($track in 'synthetic', 'conversational', 'convomem') {
    & $python -m llm_memory_lab.iteration9 principal --track $track
}
& $python -m llm_memory_lab.iteration9 report
& $python -m llm_memory_lab.iteration9 profile
& $python -m llm_memory_lab.iteration9 seal
```

Resume an interrupted track with the same command. `--limit` limits new
cases in a manual `prepare` or `principal` batch. Run at most one worker
per track and stage. The receipts are committed individually under the
ignored `outputs/iteration9/` directory, with the frozen plan and selection
hashes. The report marks any unfinished principal cases.
The optional `principal --track synthetic --shard 1/2` and `2/2`
commands use disjoint receipt filenames and the same experiment hashes.
The measured run resumed two such shards from the completed serial cases.

## Principal results

All **6,090 cases** completed under each configuration, giving 24,360
principal comparisons. Each entry below gives unrestricted hits followed
by hits at the existing 6,000-character limit. Synthetic values count
independent required groups. RUMBA counts annotated sessions. LUFY and
ConvoMem count annotated original turns.

| Corpus | Cases / annotated units | Individual independent | Context independent | Individual unified | Context unified |
|---|---:|---:|---:|---:|---:|
| Synthetic | 4,699 / 20,599 | 20,599 / 20,269 | 20,599 / 20,027 | 20,598 / 20,480 | 20,598 / 19,125 |
| RUMBA | 547 / 803 | 803 / 716 | 801 / 692 | 801 / 629 | 796 / 687 |
| LUFY | 344 / 360 | 360 / 306 | 359 / 344 | 359 / 324 | 359 / 345 |
| ConvoMem | 500 / 685 | 685 / 583 | 685 / 571 | 683 / 544 | 676 / 569 |

| Corpus | Complete packed questions, individual independent / context independent / individual unified / context unified |
|---|---:|
| Synthetic, 4,070 evidence-bearing cases | 3,781 / 3,645 / 3,952 / 3,558 |
| RUMBA, 547 cases | 476 / 456 / 412 / 453 |
| LUFY, 344 cases | 296 / 332 / 316 / 333 |
| ConvoMem, 500 cases | 404 / 397 / 375 / 396 |

The numbers above retain original family variants inside their assigned
partitions. In unrestricted conditions the complete evidence-bearing
synthetic counts were 4,070, 4,070, 4,069 and 4,069. The corresponding
counts were 547, 545, 545 and 540 on RUMBA, 344, 343, 343 and 343 on
LUFY, and 500, 500, 498 and 492 on ConvoMem. The full
`evidence-changes.jsonl` records missing and recovered group identities.
The following paired packed changes are counts of distinct group
occurrences within cases. They compare evidence identity, not just totals.

| Corpus | Context independent losses / gains | Individual unified losses / gains | Context unified losses / gains |
|---|---:|---:|---:|
| Synthetic | 250 / 8 | 40 / 251 | 1,156 / 12 |
| RUMBA | 39 / 15 | 104 / 17 | 42 / 13 |
| LUFY | 6 / 44 | 11 / 29 | 5 / 44 |
| ConvoMem | 25 / 13 | 61 / 22 | 29 / 15 |

Individual unified retrieval had the strongest synthetic packing result,
with 251 recoveries and 40 new packing losses. It nevertheless lost one
required synthetic group and five external annotation units before
packing. The context independent result preserved unrestricted synthetic
recall and lost three unrestricted external units. Context unified lost
one synthetic and 17 external units before packing. All three alternatives
therefore miss the recall-first acceptance criteria.

### Grouped validation

| Existing internal fold | Cases / units | Individual independent | Context independent | Individual unified | Context unified |
|---|---:|---:|---:|---:|---:|
| Synthetic | 1,486 / 6,867 | 6,867 / 6,785 | 6,867 / 6,688 | 6,867 / 6,833 | 6,867 / 6,533 |
| RUMBA | 134 / 197 | 197 / 179 | 197 / 175 | 197 / 160 | 195 / 175 |
| LUFY | 145 / 147 | 147 / 132 | 147 / 145 | 147 / 139 | 147 / 145 |
| ConvoMem | 72 / 93 | 93 / 81 | 93 / 78 | 93 / 74 | 93 / 77 |

The two contextual configurations recovered 13 more packed turns in the
existing LUFY fold, reaching 145/147. Each also introduced new packed or
unrestricted losses elsewhere. The previous checkpoints exposed these
developmental folds. They remain grouped tests within Set A. Per-corpus
cluster-bootstrap comparisons and archetype results are in `report.json`.

### Candidate volume and crowding

| Corpus | History positions examined | Individual independent seeds / expanded | Context independent seeds / expanded | Individual unified seeds / expanded | Context unified seeds / expanded |
|---|---:|---:|---:|---:|---:|
| Synthetic | 1,969,243 | 1,768,985 / 1,965,754 (99.82%) | 1,139,799 / 1,626,614 (82.60%) | 1,007,661 / 1,539,377 (78.17%) | 617,007 / 1,387,081 (70.44%) |
| RUMBA | 256,208 | 202,911 / 242,944 (94.82%) | 117,500 / 155,845 (60.83%) | 89,474 / 148,315 (57.89%) | 41,123 / 62,013 (24.20%) |
| LUFY | 22,068 | 20,667 / 22,036 (99.85%) | 20,034 / 21,391 (96.93%) | 9,410 / 16,414 (74.38%) | 17,981 / 20,883 (94.63%) |
| ConvoMem | 77,514 | 67,546 / 76,132 (98.22%) | 54,808 / 64,108 (82.71%) | 41,676 / 62,317 (80.39%) | 34,242 / 47,910 (61.81%) |

All configurations examined the full original-source history. The context
configurations also scored the exchange index. Percentages are the
expanded share of each corpus's available history positions. Mean and
tail summaries can differ substantially from the pooled counts. For
example, individual unified used a median of eight synthetic seeds and a
P95 of 380. Its median expanded context was 2,713 characters before
packing and 2,711 after, compared with 4,360 and 4,357 for the control.

Synthetic unrestricted explicitly irrelevant occurrences fell from
1,945,139 to 1,605,999, 1,518,763 and 1,366,467 respectively. Packed
irrelevance was 41,218, 36,716, 31,539 and 42,559. The context rank
rule packed more irrelevant records despite the largest reduction in
unrestricted evidence. External annotations have no explicit negative
label. Their unlabelled sources contribute to volume only.

On the original 56 failed similar-500 cases, individual unified retrieved
all 463 required groups before assembly, restored 64 of the 69 original
missing groups and fully repaired 51 of the families. Context independent
repaired two families and context unified four. Across all 300 matched
similar-500 pairs, cases with a packed loss relative to their own base
were 56, 108, 16 and 143 in configuration order. At 500 unrelated
distractors the counts were 24, 25, 12 and 24. Changes to admission and
ordering can trade packing away from the required evidence even when
unrestricted recall remains high.

All 197 wrong-crew groups rejected by the previous filter remained
available before packing in all four configurations. On the 819
wrong-crew variants, packed hits were 3,120, 3,096, 3,243 and 3,036 of
3,315. Across all 199 synthetic groups previously rejected by the filter,
all were available again before packing in all four configurations.
Their packed counts were 133, 126, 135 and 131. In the 834 cases tagged
low-overlap, unrestricted recall was 4,733 in the control and first two
alternatives. The context rank rule lost one group. Individual unified
packed 4,727 of those 4,733, up from 4,682 for the control.

Every configuration activated all 333 strict no-memory families. The
individual unified rule reduced the median from four to two seeds and
from four to three expanded sources. Median packed characters fell
from 2,054 to 1,799. The other alternatives kept the same strict median
context size as the control. Admission thresholds had no reliable empty
context signal.

| Nested condition | Cases / required groups | Median seeds by configuration | Median expanded sources by configuration | Packed groups by configuration |
|---|---:|---:|---:|---:|
| 250 messages | 101 / 466 | 250 / 126 / 126 / 65 | 250 / 249 / 249 / 158 | 454 / 454 / 458 / 454 |
| 2,500 messages | 101 / 466 | 2,500 / 1,251 / 1,251 / 627 | 2,500 / 2,499 / 2,499 / 1,565 | 454 / 454 / 458 / 454 |
| 25,000 messages | 51 / 196 | 25,000 / 12,506 / 12,506 / 6,252 | 25,000 / 25,000 / 25,000 / 15,627 | 188 / 188 / 191 / 188 |

All four preserved unrestricted groups in the nested conditions. For the
largest histories, reducing seed admission by half left median expanded
volume at the full history with independent context or individual unified
scoring. Rank ties kept thousands of sources eligible even at the
derived rank cutoff. The median 250-to-25,000 increase in unrestricted
characters was 5,506,872 for the first three configurations and 3,455,550
for context unified. The median packed change was zero in each case.

### Matched recall and candidate volume

The complete structural threshold sweep compares operating points without
retuning any principal configuration. It keeps required group identity,
source corpus, and structural expansion constant. The table reports
minimum seeds at matched complete structural recall and the best observed
coverage under a common half-control seed budget. Actual seed counts are
shown because the discrete threshold grid does not always land exactly
on the budget.

| Scope / representation and scoring | Min seeds to recover every group | Best hits at ≤ half of control seeds | Actual seeds at that point |
|---|---:|---:|---:|
| All A, individual independent grid | 1,722,229 | 22,430 / 22,447 | 481,176 |
| All A, context independent grid | 1,774,236 | 22,434 / 22,447 | 553,835 |
| All A, individual unified grid | 1,245,328 | 22,446 / 22,447 | 956,803 |
| All A, context unified grid | 1,245,335 | 22,446 / 22,447 | 964,966 |
| Internal fold, individual independent grid | 341,599 | 7,301 / 7,304 | 101,050 |
| Internal fold, context independent grid | 355,089 | 7,301 / 7,304 | 121,718 |
| Internal fold, individual unified grid | 209,711 | 7,304 / 7,304 | 209,711 |
| Internal fold, context unified grid | 258,333 | 7,304 / 7,304 | 258,333 |

The full-A half budget was 1,030,054 seeds. The internal-fold budget was
277,023. Totals in this table count units across sources for sweep
bookkeeping. The corpus results remain separately interpretable. On the
synthetic cases, individual and contextual independent rules at the same
.50 lexical and .10 semantic cutoff used 1,139,649 and 1,139,799 seeds.
Both recovered all 20,599 groups at nearly identical volume. At matched
complete structural recall on all A, individual and contextual unified
used nearly identical seed counts, differing by seven occurrences.
These full-grid operating points are retrospective structural diagnostics.
They do not establish final packing recall or an independently validated
replacement cutoff. `matched_structural_frontiers` also reports 99%
and 99.5% recall points and 25%, 75% and full-control volume ceilings.

The learned individual reliability weights were .28868 lexical, .08378
semantic and .05000 anchor. Contextual weights were .38623, .10199 and
.05000 respectively. Averaging only available votes preserves a sole
available signal. It can still penalize a strong signal if a second
available signal is weak. The individual unified synthetic omission was
a supplier-choice proposal paraphrase. The proposal had relative BM25
about .000001 and cosine .2690. Its combined score was .19938 and no
structural recovery route scored above .20. In the context rank rule's
`pump-calibration` failure, the required reason had cosine .2646 and
only a weak semantic rank vote of .00199. The strongest structural route
scored .00595 against the .02 cutoff. Context indexing could not help
that case because it had no eligible exchange.

## Cost and fresh-engine verification

The complete run took about 61 min 42 s from protocol creation to the
end of fresh profiling. The elapsed phases overlap. The synthetic context
worker used 117.79 s wall, 87.06 s CPU and 132.82 MB peak working set.
Resumed contextual workers measured 2,326.01 s wall for the final 468
conversational scopes and 2,152.78 s for the final 380 ConvoMem scopes.
Earlier scopes were retained after rescheduling. The peak contextual
preparation process was 231.92 MB. The conversational compatibility
archive occupied 31,391,744 bytes outside any measured engine index.
The synthetic principal used 944.36 accumulated CPU seconds across its
serial run and two disjoint shards, with 148.30 MB maximum process peak.
RUMBA and LUFY principal replay used 191.65 s wall and 61.69 MB peak.
ConvoMem main replay used 60.64 s wall and 110.53 MB peak. These are
offline trace harness costs. The original individual vectors were not
regenerated in these runs.

| Corpus | Median exchange documents | Additional index bytes, median | Additional prep ms, median / P95 | Additional search ms, median / P95 |
|---|---:|---:|---:|---:|
| Synthetic | 0 | 32,768 | 1.1 / 10.5 | 0.3 / 16.4 |
| RUMBA | 377 | 4,333,568 | 41.4 / 72,955.4 | 12.1 / 31.1 |
| LUFY | 53 | 311,296 | 3.7 / 2,385.6 | 8.3 / 15.1 |
| ConvoMem | 152.5 | 839,680 | 5,668.6 / 9,017.6 | 13.9 / 24.3 |

The RUMBA median includes compatible cached batches across dialogue
scopes and substantially understates first indexing for a long dialogue.
Fresh CPU profiles used on-disk original and exchange databases. All 10
profiled histories reproduced all four archived seed counts and packed
and unrestricted group totals, source counts, and character counts.
The benchmark recorded prep and query costs separately.

| Fresh history | Original serial prep | Additional exchange prep | Original / exchange storage | Individual independent / context independent / individual unified / context unified retrieval |
|---|---:|---:|---:|---:|
| Synthetic growth, 250 messages | 0.89 s | 0.26 s | 1.31 MB / 0.033 MB | 65 / 33 / 35 / 33 ms |
| Synthetic growth, 2,500 messages | 0.81 s | 0.27 s | 12.52 MB / 0.033 MB | 240 / 127 / 142 / 150 ms |
| Synthetic growth, 25,000 messages | 4.40 s | 0.32 s | 124.59 MB / 0.033 MB | 2,495 / 1,339 / 1,565 / 1,479 ms |
| Dense-eligible nested family, 25,000 messages | 5.13 s | 0.47 s | 124.28 MB / 0.037 MB | 3,370 / 1,142 / 1,332 / 1,249 ms |
| LUFY, 86 messages | 1.13 s | 1.47 s | 0.512 MB / 0.471 MB | 87 / 53 / 29 / 39 ms |
| RUMBA, 430 messages | 40.70 s | 53.95 s | 3.44 MB / 4.41 MB | 193 / 88 / 54 / 61 ms |
| ConvoMem, 176 messages | 2.79 s | 7.14 s | 0.995 MB / 0.946 MB | 51 / 42 / 32 / 47 ms |

Retrieval time sums the original search, any exchange search, admission,
graph expansion and the measured assembly pass. It excludes label scoring
and harness IO. Additional prep is serial after the original prep. The
index retains its empty schema when no exchanges are eligible. The warm
model initialization for the profile process took 0.80 s wall.
The process includes both databases for contextual cases. Its Windows
peak working set was **243.27 MB**. The end working set was 178.43 MB and
private commitment 254.80 MB. The measured peak stayed under the 250 MB
target and the 500 MB ceiling. Storage and private commit are separate
from active working-set RAM. Each profile measures an independent history
on this host. The 25,000-message synthetic data contains few eligible
exchange documents and does not bound storage or prep on a history
with 25,000 alternating turns.

## Decision and closeout

**Hypothesis A did not meet the objective.** The independently tuned
context index preserved all synthetic groups before packing, and improved
LUFY packing. At matched structural recall it did not lower required seed
volume versus individual indexing. It added exchange preparation and
storage, worsened packed evidence in three corpora, and left all
wrong-crew source representations unchanged. Context helps some connected
dialogue. This test does not establish it as a general selectivity gain.

**Hypothesis B improved selectivity and synthetic packing, with recall
regressions.** The individual weighted score cut synthetic seeds by 43.0%
and expanded history share by 21.65 percentage points. It substantially
improved synthetic crowding while producing six new unrestricted misses
across the four corpora. Packing worsened on RUMBA and ConvoMem. The
context rank combination had the lowest aggregate volume, more pre-packing
losses, and the poorest synthetic packing. No selected configuration
satisfied the recall-first acceptance rule.

Neither hypothesis establishes a recall-preserving shortlist small enough
to justify a cross-encoder across the full population. Individual unified
scoring leaves a median eight expanded synthetic sources overall but
25,000 in the largest condition. The contextual rank alternative leaves
a median 15,627 there and loses evidence elsewhere. Small-case candidate
sets are computationally more promising. There is no measured
cross-encoder throughput or RAM figure from this offline experiment.

All 81 tests, Ruff lint and format, dependency checks and Git hygiene
checks passed. Git found zero tracked ignored or benchmark artifact files
and zero unignored dataset files. Actual indexes, receipts and report
paths matched the existing ignore rules. Git status reported the two
known access warnings for old ignored Checkpoint 1 scratch directories.
All 5,406 encrypted Set B receipts and ciphertext hashes reverified.
No Set B outcomes were accessed. The production default stays at two-seed
BM25 with whole-bundle assembly. No cross-encoder was implemented.
Nothing was staged, committed or pushed. **Iteration 9 is complete.**
