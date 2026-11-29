# Iteration 6 retrieval breadth

## Reserved configuration

The development sweep selected `bm25-4` for the single reserved evaluation.
It uses broad BM25 with a maximum of four seeds, the existing 12-candidate cap,
existing per-seed structural expansion, and the 6,000-character context budget.
BM25 with two seeds remains the application default.

Four broad seeds raised development turn micro recall from 52.5% to 64.2%.
Six reached 68.1% and raised mean context from 3,656 to 5,101 characters.
The matched four-seed graph variant added 0.8 percentage points and 272 mean
characters. The two-plus-two additive hybrid reached 59.4%. Four broad seeds
provide the development tradeoff selected for confirmation on the locked
reserved partition.

## Experiment

The two-seed BM25 control reproduced every frozen LoCoMo development trace,
including ranked candidates, seeds, expansions, packing and final context.
The two-seed broad graph control also reproduced Iteration 5's 192/360
annotated turns. Before the sweep, an independent development history
matched 1,194 saved rows across all six frozen policies. All 41 frozen
synthetic JSON files matched apart from timings.

The broad controls keep the original BM25 path, its deterministic order and
its 12-candidate cap. Structural expansion runs per admitted seed. The graph
controls use the existing ranked one-hop graph search and share a global
allowance of one additional source. The additive experiment preserves up to
two distinct broad seeds and considers at most the two seeds the frozen
Combined selector would choose. The one- and two-extra variants skip
duplicates in that original order. If the broad path is empty, the
additive variants use the frozen Combined seed list. The existing ordered
bundle packer makes the final inclusion decision. The sweep uses the
offline evaluator's `--breadth` flag.

## LoCoMo development

All 631 questions in three development conversations ran under each
configuration. Recall below uses the 290 strict text-supported questions
and 360 annotated turn occurrences. Context costs cover all 631 questions.
P95 uses nearest rank. Selected seed and expansion counts are observed
means. Expanded sources count distinct non-seeds before packing.

| Configuration | Turn micro / macro | Any / all evidence | Mean chars | Median / p95 chars | Mean seeds / expanded / final sources |
|---|---:|---:|---:|---:|---:|
| BM25 1 | 41.4% / 46.4% | 49.3% / 44.5% | 1,201 | 1,206 / 1,483 | 1.00 / 1.90 / 2.90 |
| BM25 2 | 52.5% / 59.2% | 62.1% / 56.9% | 2,041 | 2,081 / 2,571 | 2.00 / 3.47 / 5.46 |
| BM25 3 | 58.9% / 65.3% | 68.6% / 62.1% | 2,852 | 2,891 / 3,595 | 3.00 / 4.97 / 7.97 |
| BM25 4 | 64.2% / 70.4% | 73.8% / 66.9% | 3,656 | 3,693 / 4,487 | 3.99 / 6.47 / 10.46 |
| BM25 6 | 68.1% / 73.7% | 77.2% / 70.0% | 5,101 | 5,198 / 5,911 | 5.98 / 9.53 / 15.03 |
| Graph 2 | 53.3% / 59.9% | 62.8% / 57.6% | 2,236 | 2,268 / 2,892 | 2.00 / 4.04 / 6.04 |
| Graph 3 | 59.4% / 65.7% | 69.0% / 62.4% | 3,094 | 3,122 / 3,892 | 3.00 / 5.69 / 8.68 |
| Graph 4 | 65.0% / 71.1% | 74.5% / 67.6% | 3,928 | 3,961 / 4,843 | 3.99 / 7.29 / 11.27 |
| Graph 6 | 68.6% / 74.1% | 77.6% / 70.3% | 5,261 | 5,355 / 5,912 | 5.98 / 10.42 / 15.51 |
| Additive 2+1 | 53.9% / 60.4% | 63.1% / 58.3% | 3,031 | 3,080 / 3,690 | 2.97 / 5.82 / 8.78 |
| Additive 2+2 | 59.4% / 65.6% | 68.3% / 63.1% | 3,554 | 3,578 / 4,591 | 3.56 / 6.85 / 10.41 |
| Frozen Combined | 33.1% / 35.5% | 37.9% / 33.4% | 2,140 | 2,134 / 2,590 | 2.00 / 4.17 / 6.16 |

### Candidate coverage and missing evidence

| Frozen Combined stage | Annotated occurrences |
|---|---:|
| Chronologically available history | 360 |
| Broad BM25 candidate path | 202 |
| Anchor paths | 26 |
| Semantic path | 137 |
| Deduplicated path union | 224 |
| Selected seeds | 49 |
| Structural expansion destinations | 75 |
| Graph expansion destinations | 0 |
| Deduplicated sources before packing | 119 |
| Final assembled context | 119 |

The path and expansion counts overlap. Of the 241 missed annotations,
134 were candidates that never became seeds and 107 were absent from the
candidate union. An evaluator-side probe of existing structural expansion
and ranked graph choices from unselected candidates connected to 122 misses.
Three misses had a persisted edge from an already selected seed. Sixty-one
misses had no candidate or observed expansion path in these probes. The
probe checks each seed's neighborhood independently, so those paths can
still compete for the global graph slot and for packing space.

### Marginal evidence and budget

Broad BM25 gained 40, 23, 19 and 14 annotated turns moving from 1 to 2,
2 to 3, 3 to 4 and 4 to 6 seeds. No transition lost previously included
annotated turns on development. The 4-to-6 transition consumed an extra
1,445 mean characters for its 14 gains. At matched allowances, graph
expansion added 3, 2, 3 and 3 annotated turns at 2, 3, 4 and 6 seeds.
One of the three graph gains at two seeds was also recovered by six-seed
ordinary BM25. The graph gains at four and six seeds were outside that
wider lexical result. At six seeds, graph expansion also displaced one
annotation through packing.

Relative to their matched graph controls, additive 2+1 gained one and lost
21 annotated turns, while additive 2+2 gained 14 and lost 34. The 2+2
subset with identical actual seed counts still recovered 113/208
annotations against 122/208 for Graph 4. Additive recovered five and 25
more turns than two-seed BM25, respectively, with zero annotation losses
relative to those two lexical seeds on this development split.

All 290 primary gold payloads would fit under the 6,000-character ceiling
if their annotated turns could be selected directly. Actual packing omitted
bundles on 40 primary questions with BM25 6 and 76 with Graph 6, omitting
two and three annotated turns respectively. The four-seed variants and
additive configurations had zero primary packing exclusions on development.
Detailed reports distinguish bundle exclusion from output size, since a
bundle can fail to fit before the output reaches 6,000 characters. This
character budget has no verified equivalence to a Gemma token limit.

Four seeds recovered 64.2% on development and 59.3% on reserved, where
it gained 56 annotated turns and lost zero relative to the frozen two-seed
baseline. The reserved run covers all 1,355 questions and 544 strict
text-supported questions. Its mean context was 3,748 characters and
median/p95 were 3,811/4,475. Four-seed multi-hop, open-domain, single-hop
and temporal recall was 31.8%, 31.4%, 82.0%, 62.9% on development and
29.5%, 25.0%, 72.1%, 56.8% on reserved. Category, conversation, cohort,
byte, selected-history fraction and unannotated-source results are in
`outputs/iteration6/analysis/`. Unannotated text carries no verified
irrelevance label here. LoCoMo has no separate supporting-session annotation.

Broad BM25 deserves the next controlled comparison because its evidence
gains were larger than the graph increment or the matched hybrid gains.
The diminishing seed gains, 11 extra four-seed admissions with no distinct
final source on primary development questions, and packing pressure at six
seeds support studying a future adaptive strategy. Low first-seed recall
and the 42 annotations recovered by seeds three and four caution against
early stopping without stronger evidence signals. The current default
remains two-seed BM25.

## Synthetic suites

All five fixture suites were replayed. The wider BM25 configurations at
1, 2, 3, 4 and 6 seeds recovered 22, 28, 30, 30 and 33 of 45 groups.
Graph at 2, 3, 4 and 6 recovered 31, 33, 33 and 36 groups. Both additive
variants matched Combined at 43/45, with 26/28 complete memory questions.
They included 29 explicitly irrelevant sources versus 19 for Combined.
The old-concern resolution lost by Protected Combined is present with
BM25 4 and both additive settings. The indirect tree/patio case has an
empty broad path and succeeds with the Combined fallback. Wider BM25
recovers the isolated distant transport reason at four seeds, and the
combined-distractor fixture still misses that reason even at six.
The strict no-history case supplies no sources and 181 characters with
wider BM25, and five sources and 1,083 characters with both additive
variants. The full query-level reports retain the original endorsement,
ambiguity, correction, similar-name and varnish expectations.

## Resource measurements

Every main workload prepared one index shared across the settings, including
one batch of history embeddings. The benchmark records wall and process CPU
time for encoder load plus initial guarded setup and ingestion. The synthetic
workloads also measure a directly timed ordinary one-turn append plus an
additive retrieval and assembly. Warm reads alternate configuration order.
Graph readers on the shared semantic index include verification of that index.

| Workload | Initial serial wall / CPU | Peak working set | Shared SQLite size | Warm read BM25 2 / 4 / Graph 4 / additive 2+2 |
|---|---:|---:|---:|---:|
| 250 | 4.72 / 2.86 s | 105.7 MB | 1.29 MB | 2.64 / 3.79 / 3.90 / 21.65 ms |
| 2,500 | 19.40 / 21.23 s | 107.0 MB | 12.34 MB | 4.87 / 4.79 / 7.95 / 46.70 ms |
| 25,000 | 201.03 / 244.31 s | 116.5 MB | 123.70 MB | 16.29 / 17.75 / 42.68 / 305.06 ms |
| LoCoMo, 680 turns | 16.64 / 20.69 s | 115.1 MB | 3.60 MB | 1.87 / 3.08 / 4.23 / 17.19 ms |
| Oracle, 24 turns | 7.46 / 9.92 s | 160.2 MB | 0.37 MB | 2.37 / 3.42 / 4.15 / 11.95 ms |

The incremental serial operations took 192, 200 and 537 ms on the three
synthetic histories. Measured peaks were below the 250 MB working-set
target. The JSON reports under `outputs/iteration6/resources/` include
candidate generation, selection, structural expansion, graph traversal,
assembly, direct wall and CPU timings, and separate index bytes.

The supplemental 25,000-record run shared a lexical and graph index with
no embeddings. It prepared in 3.50 seconds wall and 2.50 seconds CPU,
used 6.67 MB of SQLite storage, and peaked at 39.8 MB working set.
Graph 4 took 23.30 ms versus 23.92 ms for BM25 4 in this short run,
with 0.49 ms median graph traversal. The full serial graph append and read
took 188 ms. These numbers separate graph-only costs from verification
and vector scanning on the shared semantic workload.

## LongMemEval

The chronology-safe partition, source ordering and annotation rules are
unchanged. Oracle is an evidence-selected diagnostic. Small and Oracle
still differ temporally across variants.

Oracle completed a fixed, proportional 12-question development subset.
Eleven questions were strict turn- and session-eligible. The frozen
five-policy rows were reused for the same question IDs.

| Oracle policy | Turn micro | Session micro |
|---|---:|---:|
| BM25 2 | 52.6% | 57.9% |
| Combined | 42.1% | 52.6% |
| BM25 4 | 52.6% | 63.2% |
| Graph 4 | 52.6% | 63.2% |
| Additive 2+2 | 52.6% | 57.9% |

All 19 annotated turns in the eligible Oracle cases fit when serialized
as gold-only context. Bundle packing still excluded evidence on 7/11
questions with BM25 2 and 9/11 with BM25 4, omitting three and five
annotated turns. Additive 2+2 lost one previously included unannotated
source through packing relative to BM25 2. The cutoffs can matter even
when the gold-only payload fits.

Small uses the exact existing 60-question development cohort. Its
pending-first schedule reads the frozen checkpoint IDs and prioritizes
the planned histories missing from Iteration 5. Each new history is
prepared once for the sweep and all six frozen policies. The paired
comparisons use only questions completed under every relevant setting.

The run added 20 previously unevaluated histories in two batches taking
910 and 509 seconds. Eighteen were strict turn- and session-eligible,
covering 37 annotated turns and 35 supporting sessions. This prefix contains
12 multi-session, five temporal, and three single-session-preference
questions. It gives a matched measurement for these questions and limited
coverage of the full cohort.

| Small policy | Turn micro / macro | Session micro | Mean chars | Median / p95 chars |
|---|---:|---:|---:|---:|
| BM25 2 | 35.1% / 32.9% | 45.7% | 4,029 | 4,299 / 5,732 |
| Combined | 35.1% / 34.3% | 40.0% | 3,889 | 4,209 / 5,702 |
| BM25 4 | 35.1% / 32.9% | 45.7% | 4,614 | 4,948 / 5,768 |
| Graph 4 | 37.8% / 35.6% | 48.6% | 4,581 | 5,078 / 5,768 |
| Additive 2+2 | 40.5% / 41.2% | 48.6% | 4,207 | 4,603 / 5,765 |
| BM25 6 | 40.5% / 41.2% | 51.4% | 5,093 | 5,234 / 5,894 |

All matched Small gold payloads fit when serialized directly. BM25 4
excluded bundles on all 18 primary questions, omitted six annotated turns,
and gained zero annotated turns over two seeds. Additive 2+2 gained two
annotated turns and displaced seven unannotated sources through packing
relative to BM25 2. Relative to Graph 4 it gained two annotated turns and
lost one through packing. The additive and six-seed lexical results each
recovered 15/37 turns. Their different session coverage and context sizes
are recorded separately.

Checkpoint consolidation puts the frozen cohort at 35/60 and the
full frozen Small baseline at 40/500. Twenty questions have matched breadth
results. The remaining 40 breadth questions comprise 25 with no completed
evaluation and 15 with frozen-policy results only. The measured new
histories averaged about 71 seconds each, which limited this run to the
two completed batches.

## Reproduction

```powershell
$python = '.\.venv\Scripts\python.exe'
& $python -m llm_memory_lab iteration3 --protected --output outputs/iteration6/frozen-synthetic
& $python -m llm_memory_lab external --dataset locomo --variant 10 --policy iteration5 --partition development --full --limit-histories 1 --output outputs/iteration6/frozen-locomo
& $python -m llm_memory_lab external --dataset locomo --variant 10 --partition development --full --breadth sweep --output outputs/iteration6/locomo-dev
& $python -m llm_memory_lab external --dataset locomo --variant 10 --partition reserved --full --breadth bm25-4 --output outputs/iteration6/locomo-reserved
& $python -m llm_memory_lab external --dataset longmemeval --variant oracle --partition development --development-sample 12 --full --breadth frozen bm25-4 graph-4 additive-2 --reuse-checkpoints outputs/external/oracle --output outputs/iteration6/oracle-dev
& $python -m llm_memory_lab.iteration6 --output outputs/iteration6/synthetic synthetic
& $python -m llm_memory_lab iteration3 --protected --output outputs/iteration6/post-frozen-synthetic
foreach ($size in (250, 2500, 25000)) {
    & $python -m llm_memory_lab.iteration6 --output "outputs/iteration6/resources/$size" resources --size $size
}
& $python -m llm_memory_lab.iteration6 --output outputs/iteration6/resources/25000-lexical resources --size 25000 --without-embeddings
& $python -m llm_memory_lab.iteration6 --output outputs/iteration6/resources/locomo resources --fixture outputs/external/locomo-check/development/resource-input.json
& $python -m llm_memory_lab.iteration6 --output outputs/iteration6/resources/oracle resources --fixture outputs/external/oracle-smoke/development/resource-input.json
& $python -m llm_memory_lab.iteration6 --output outputs/iteration6/analysis/locomo-dev analyze --run outputs/iteration6/locomo-dev --reference outputs/external/locomo
& $python -m llm_memory_lab.iteration6 --output outputs/iteration6/analysis/locomo-reserved analyze --run outputs/iteration6/locomo-reserved --reference outputs/external/locomo
& $python -m llm_memory_lab.iteration6 --output outputs/iteration6/analysis/oracle-dev analyze --run outputs/iteration6/oracle-dev --reference outputs/external/oracle
& $python -m llm_memory_lab external --dataset longmemeval --variant small --partition development --development-sample 60 --sample-order pending-first --full --breadth sweep frozen --reuse-checkpoints outputs/iteration5/small-dev --limit-histories 12 --output outputs/iteration6/small-dev
& $python -m llm_memory_lab external --dataset longmemeval --variant small --partition development --development-sample 60 --sample-order pending-first --full --breadth sweep frozen --reuse-checkpoints outputs/iteration5/small-dev --resume --limit-histories 8 --output outputs/iteration6/small-dev
& $python -m llm_memory_lab.iteration6 --output outputs/iteration6/analysis/small-dev analyze --run outputs/iteration6/small-dev
& $python -m llm_memory_lab external --dataset longmemeval --variant small --partition development --development-sample 60 --policy iteration5 --full --limit-histories 0 --reuse-checkpoints outputs/iteration5/small-dev --reuse-checkpoints outputs/iteration6/small-dev --output outputs/iteration6/small-frozen
& $python -m llm_memory_lab external --dataset longmemeval --variant small --policy all --full --resume --limit-histories 0 --reuse-checkpoints outputs/iteration6/small-dev --output outputs/external/small
& $python -m pytest --basetemp .\.pytest_cache\lab-tmp
& $python -m ruff check
& $python -m ruff format --check
& $python -m pip check
```

For further breadth coverage, resume `outputs/iteration6/small-dev`
with its same configuration and checkpoint reference, omitting the
history limit or selecting a new batch limit. The 60 IDs remain fixed in
`development-cohort.json`.
