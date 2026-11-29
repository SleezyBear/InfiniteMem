# Iteration 5 candidate selection

`combined-bm25-protected-v1` runs Combined's existing broad, anchor, and
semantic candidate paths. If the first broad candidate is already a Combined
seed or the broad path is empty, the existing seed order and provenance are
preserved. Otherwise the first broad candidate takes the first slot and
Combined's highest-priority distinct seed takes the second. The engine uses
the same structural bundles, one-hop graph expansion and 6,000-character
assembler. Putting a newly inserted protected seed first also determines which
seed gets first access to the existing graph and packing allowances. The
experiment leaves BM25 as the default. Gold labels are inspected after retrieval.

The anchor merge can remove the second broad seed before the semantic stage.
The full ranked broad path remains available throughout. The semantic merge
usually retains the anchor and gives the next slot to the top semantic candidate.
When the top broad seed is absent after both merges, protection can recover it
directly from that original path. This experiment changes seed selection only.

## LoCoMo10

The five frozen policies were reproduced on all 631 development questions and
matched the saved decision paths. The protected policy was then evaluated on all
1,355 reserved questions. The comparison uses the existing locked reserved
partition and verified frozen reference reports. The ten conversations are the
history units. Primary eligible questions total 290 and 544 respectively.

| Policy | Dev turn micro / macro | Dev any / all | Reserved turn micro / macro | Reserved any / all |
|---|---:|---:|---:|---:|
| BM25 | 52.5% / 59.2% | 62.1% / 56.9% | 50.8% / 56.5% | 59.0% / 54.4% |
| Anchors | 42.5% / 47.4% | 50.0% / 45.5% | 41.0% / 46.0% | 48.2% / 43.9% |
| Graph | 42.8% / 47.7% | 50.3% / 45.9% | 41.3% / 46.3% | 48.5% / 44.3% |
| Semantic | 33.1% / 35.5% | 37.9% / 33.4% | 21.0% / 23.0% | 24.6% / 21.5% |
| Combined | 33.1% / 35.5% | 37.9% / 33.4% | 21.2% / 23.1% | 24.8% / 21.7% |
| BM25-protected Combined | 43.3% / 48.4% | 51.0% / 46.6% | 41.9% / 47.0% | 49.3% / 44.9% |

| Primary category | Dev BM25 / Combined / protected | Reserved BM25 / Combined / protected |
|---|---:|---:|
| Multi-hop | 18.2% / 16.7% / 13.6% | 22.5% / 8.5% / 15.5% |
| Open-domain | 22.9% / 25.7% / 22.9% | 20.8% / 12.5% / 16.7% |
| Single-hop | 70.4% / 40.7% / 57.1% | 62.8% / 26.4% / 52.3% |
| Temporal | 51.4% / 31.4% / 44.3% | 48.3% / 19.5% / 41.5% |

Protected turn micro recall exceeded Combined and trailed BM25 in each
of the ten conversations. Development multi-hop and open-domain recall
declined relative to Combined. Protected had 142 no-hit and 13 partial
primary questions on development, and 276 no-hit and 24 partial on reserved.

Of the original 93 development evidence-turn losses, 77 reached a Combined
candidate path but missed seed selection. Twenty-three had been broad seeds
that disappeared at the anchor merge, and 40 had been presemantic seeds
that disappeared at the semantic merge. Thirty-eight were reachable through
BM25 expansion from displaced seeds. Sixteen were absent from the candidate
and expansion paths. These diagnostics overlap. None of the 93 appeared in
Combined's recorded budget exclusions or as a missed direct graph edge from
an existing Combined seed. Sixty-eight were reachable under BM25 via the top
broad seed. Protected final context recovered all 68 and lost 31 other
evidence turns that original Combined had included.

| Paired primary outcome | Development | Reserved |
|---|---:|---:|
| Turns recovered by BM25 and protected | 154 | 267 |
| Turns recovered by BM25 only | 35 | 69 |
| Turns recovered by protected only versus BM25 | 2 | 10 |
| Turns recovered by Combined and lost by protected | 31 | 31 |
| Turns added by protected versus Combined | 68 | 168 |
| Complete-question improvements / regressions versus Combined | 60 / 22 | 150 / 24 |
| Complete-question improvements / regressions versus BM25 | 2 / 32 | 7 / 59 |
| Changed seeds / changed context versus Combined | 191 / 191 | 437 / 437 |

Mean protected context was 2,165 characters and 6.17 sources in development
and 2,167 characters and 5.93 sources in reserved. Combined averaged 2,140
and 2,151 characters. BM25 averaged 2,041 and 2,047 characters. A protected
seed was unannotated in 210 development and 368 reserved primary questions.
The benchmark provides supporting turns rather than exhaustive relevance
judgments. Exact characters, bytes, history fractions, unannotated sources,
budget exclusions, no-hit and partial counts, categories, conversations, and
the unchanged secondary cohorts are in the local reports. LoCoMo has no
separate supporting-session annotation for session recall.

The remaining problem is finding the right second seed and deciding which
nearby evidence actually helps. Protection improved both splits compared
with Combined, while BM25 retained a lead of 9.2 and 8.9 percentage points.
The development-only control fixed both broad BM25 seeds and added the
existing Combined graph expansion. It recovered 192/360 annotated turns
(53.3% micro recall), compared with 189/360 (52.5%) from broad BM25.
The control averaged 6.04 sources and 2,236 characters, versus 5.46 sources
and 2,041 characters for BM25.

## Synthetic regression

The 36 original reports matched apart from timings. Protection recovers 42/45
evidence groups and completes 25/28 memory-dependent questions. Combined
recovers 43/45 and completes 26/28. The new miss is the explicit resolution
of the old concern in the Iteration 3 challenge. Both policies still miss
the separate distant transport reason in two Iteration 2 development cases.
The newly protected lexical seed displaced the turn that resolved the old
concern. The City A, offer distractor, proposal endorsement, ambiguous
agreement, immediate correction, varnish, equipment, preference, and
multi-conversation group outcomes matched Combined. The indirect tree/patio
case has zero broad candidates and preserves Combined's seeds and context.
The strict no-memory question gets five sources and 1,083 characters from
both semantic policies, versus zero sources and 181 characters from BM25.
Protection selected 20 explicitly irrelevant sources across the synthetic
suites, versus 19 for Combined and 28 for BM25. Matching
`protected_broad_id` against the synthetic fixtures' explicit irrelevant
lists identifies 10 irrelevant protected seeds, all included in final
context. Exact Gemma token counts remain unavailable.

## LongMemEval chronology

The pinned releases use date strings of the form `YYYY/MM/DD (Ddd) HH:MM`
with minute resolution and no timezone. Numeric ISO parsing and the
existing adapter agree on every timestamp. Every weekday label agrees with
its numeric date. The paired question text, categories, and marked support
occurrences match throughout. Zero of 500 timestamp pairs match after
normalization, only 207 share a calendar date, and zero have matching support
offsets relative to the question. The audit confirms release-level temporal
differences. Each variant keeps its own question timestamp and the existing
availability cutoff. Three Small sessions are in the same recorded minute as
their question and remain available at the published precision.

| Released population, excluding abstention | Oracle | Small |
|---|---:|---:|
| Released annotated turns / available annotated turns | 886 / 828 | 886 / 822 |
| Released supporting sessions / available supporting sessions | 890 / 831 | 890 / 820 |
| Questions with chronological loss of annotated turns | 39 | 40 |
| Post-question session occurrences including abstention | 65 | 1,475 |
| Marked turns in those occurrences including abstention | 62 | 67 |

Oracle and Small have 37 and 3,167 descending adjacent timestamp pairs. The
adapter uses recorded chronology with stable release-order ties and records
exclusions. The authors' flat retrieval baseline indexes the supplied
haystack without a question-date filter and indexes user turns. InfiniteMem's
chronology-safe protocol retains both roles and reports stand-alone annotation
coverage. Their published scores and ours use different eligibility and source
policies. The tested variants cannot establish a controlled history-length
effect. The audit found no date-parser defect requiring a protocol change.
[Official LongMemEval retrieval implementation](https://github.com/xiaowu0162/LongMemEval/blob/main/src/retrieval/run_retrieval.py).

Oracle completed all 500 questions with the five frozen policies, up from
120. Strict turn and session metrics each cover 82 development and 349
reserved questions. The continuation built 380 new histories, using the
existing checkpoints for the other 120.

| Frozen Oracle policy | Dev turn micro / session micro | Reserved turn micro / session micro |
|---|---:|---:|
| BM25 | 42.1% / 55.6% | 38.7% / 54.3% |
| Anchors | 41.4% / 56.3% | 39.0% / 55.2% |
| Graph | 40.1% / 55.6% | 37.6% / 53.5% |
| Semantic | 40.8% / 56.3% | 38.7% / 55.4% |
| Combined | 37.5% / 54.3% | 37.9% / 54.3% |

On all non-abstention Oracle questions, BM25 recovered 329 of the 886
released turn annotations, or 329 of the 828 available under the chronology
cutoff. The unchanged strict metric recovered 315 of 801 annotated turns
after excluding chronology-incomplete cases. The audit records these
denominators and session equivalents for every policy and partition.
The consolidated frozen baseline has 20 matched Oracle–Small evaluations,
19 strict-eligible in both variants. The paired report is descriptive because
of the temporal differences.

The Small plan fixes a 60-question development cohort before reading its
retrieval outcomes. Category quotas are proportional with a minimum of one
per category. Within a quota, IDs are ordered by SHA-256 using the existing
partition seed and an Iteration 5 prefix. The selected quotas are 17 temporal,
15 multi-session, 9 knowledge-update, 8 single-session-user, 7
single-session-assistant and 4 single-session-preference. IDs are recorded
locally in `development-cohort.json`. The restarted run prioritizes one
selected representative per category before the remainder. Checkpoints
from matching frozen configurations may be imported by policy.

Small completed 15 of the 60 planned development questions under all six
policies. Fourteen were strict turn- and session-eligible, and 45 planned
questions remain. The completed cases cover all six categories. The
prefix has eight single-session-user and three multi-session questions,
which limits generalization from it. The two resumed batches took 924
and 320 seconds for nine and three new histories. The first three
checkpoints came from the initial release-order run.
The resumed frozen Small baseline now covers 20 of 500 questions per
policy. It imports compatible frozen rows from the development cohort.

| Small development policy | Turn micro / macro | Session micro | All annotated turns | All supporting sessions |
|---|---:|---:|---:|---:|
| BM25 | 57.1% / 60.7% | 61.9% | 42.9% | 50.0% |
| Anchors | 57.1% / 60.7% | 61.9% | 42.9% | 50.0% |
| Graph | 52.4% / 58.3% | 57.1% | 42.9% | 50.0% |
| Semantic | 52.4% / 58.3% | 57.1% | 42.9% | 50.0% |
| Combined | 47.6% / 51.2% | 52.4% | 35.7% | 42.9% |
| BM25-protected Combined | 47.6% / 51.2% | 52.4% | 35.7% | 42.9% |

## Resource measurement

The isolated benchmark prepares one shared CPU index per adapted history.
Both policies read that index once in the documented order, then alternate
order for 12 warm repeats. First-read timings measure a freshly prepared
shared index. The second policy can benefit from the first read. Windows
process CPU timing is coarse for individual reads.

| History | Shared wall / CPU preparation | Observed peak working set | Combined / protected warm wall | Combined / protected seed selection |
|---|---:|---:|---:|---:|
| LoCoMo, 680 turns | 33.78 / 25.16 s | 115.4 MB | 23.16 / 23.63 ms | 0.032 / 0.045 ms |
| Oracle, 24 turns | 12.41 / 11.28 s | 161.2 MB | 16.12 / 20.66 ms | 0.022 / 0.029 ms |

The seed-selection deltas were below 0.02 ms in these runs. Read wall time
also includes candidate generation, expansion and assembly. Those phases,
raw working-set samples, first reads, and process commit are saved locally.

## Reproduction

```powershell
$python = '.\.venv\Scripts\python.exe'
& $python -m llm_memory_lab iteration3 --protected --output outputs/iteration5/synthetic
& $python -m llm_memory_lab external --dataset locomo --variant 10 --policy iteration5 --full --partition development --output outputs/iteration5/locomo-dev
& $python -m llm_memory_lab external --dataset locomo --variant 10 --policy combined-bm25-protected-v1 --full --partition reserved --output outputs/iteration5/locomo-reserved
& $python -m llm_memory_lab.iteration5 --output outputs/iteration5/comparison compare --baseline outputs/external/locomo --development outputs/iteration5/locomo-dev --reserved outputs/iteration5/locomo-reserved
& $python -m llm_memory_lab.iteration5 --output outputs/iteration5/comparison broad-control --baseline outputs/external/locomo
& $python -m llm_memory_lab.iteration5 --output outputs/iteration5/chronology chronology --run outputs/external/oracle --run outputs/external/small --run outputs/iteration5/small-dev
& $python -m llm_memory_lab.iteration5 --output outputs/iteration5/resources/locomo resources --fixture outputs/external/locomo-check/development/resource-input.json
& $python -m llm_memory_lab.iteration5 --output outputs/iteration5/resources/oracle resources --fixture outputs/external/oracle-smoke/development/resource-input.json
& $python -m llm_memory_lab external --dataset longmemeval --variant oracle --policy all --full --resume --output outputs/external/oracle
& $python -m llm_memory_lab external --dataset longmemeval --variant small --partition development --development-sample 60 --policy iteration5 --full --reuse-checkpoints outputs/external/small --resume --output outputs/iteration5/small-dev
& $python -m llm_memory_lab external --dataset longmemeval --variant small --policy all --full --resume --limit-histories 0 --reuse-checkpoints outputs/iteration5/small-dev --output outputs/external/small
& $python -m llm_memory_lab external-pair --oracle outputs/external/oracle --small outputs/external/small --output outputs/iteration5/longmem-paired
& $python -m pytest --basetemp .\.pytest_cache\lab-tmp
& $python -m ruff check
& $python -m ruff format --check
& $python -m pip check
```

The LongMemEval continuation commands use saved output directories. Omit
`--resume` and use a fresh ignored directory to start a new run. Full
development and aggregate reserved reports stay in `outputs/iteration5/`,
with detailed reserved traces left local.

To reproduce the partial Small trajectory from a fresh output directory,
the first command takes the three initial release-order checkpoints. The
next commands resume with priority for category representatives. All use the
same predeclared 60-question cohort.

```powershell
& $python -m llm_memory_lab external --dataset longmemeval --variant small --partition development --development-sample 60 --sample-order release --policy iteration5 --full --reuse-checkpoints outputs/external/small --limit-histories 3 --output outputs/iteration5/small-reproduction
& $python -m llm_memory_lab external --dataset longmemeval --variant small --partition development --development-sample 60 --policy iteration5 --full --reuse-checkpoints outputs/external/small --resume --limit-histories 9 --output outputs/iteration5/small-reproduction
& $python -m llm_memory_lab external --dataset longmemeval --variant small --partition development --development-sample 60 --policy iteration5 --full --reuse-checkpoints outputs/external/small --resume --limit-histories 3 --output outputs/iteration5/small-reproduction
```
