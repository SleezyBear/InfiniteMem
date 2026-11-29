# Iteration 7 evidence-aware assembly

## Packing-only ceiling

The frozen packer visits seeds in retrieval rank order. Each attempt adds
the seed and its entire expansion neighborhood, with sources deduplicated
by ID. It serializes the accepted set plus the new bundle in source-log
chronology. A bundle that exceeds the character budget is rejected as a
unit and the next seed gets a turn. Reply, adjacency and graph members
within a bundle have equal admission priority. A shared source costs
nothing extra once accepted and can still enter through a later bundle
if an earlier attempt failed. Long original text and its JSON escaping
count at their actual serialized size. Chronology governs presentation.

The diagnostic rehydrates exact bundles from pinned original histories,
recorded seed order and ordered expansion links. It verifies final JSON
and exclusion lists against each frozen checkpoint. Forty independent
retrievals across all five configurations also matched candidates, seeds,
expansion links and packing. All gold-only calculations happen after
retrieval. The count ceiling takes the cheapest gold source objects with
the question shell and separators. It is an upper bound that ignores
exchange dependencies and competition from other sources.

| LoCoMo development | Seed hits | Pre-packing annotated | Final annotated | Packing losses | Ceiling |
|---|---:|---:|---:|---:|---:|
| BM25 2 | 119 | 189 | 189 | 0 | 189 |
| BM25 4 | 156 | 231 | 231 | 0 | 231 |
| BM25 6 | 170 | 247 | 245 | 2 | 247 |
| Graph 4 | 156 | 234 | 234 | 0 | 234 |
| Additive 2+2 | 129 | 214 | 214 | 0 | 214 |

These counts use 360 annotations across 290 primary questions. At BM25 6,
113 annotations were outside the pre-packing source set and two more
were lost in packing. In both failures the sixth seed was itself the
omitted annotation. In one trace the first five bundles occupied 5,389
characters. The sixth bundle needed another 1,266 and would reach 6,655.
Its annotated seed's serialized object was 617 characters and its
question-plus-gold payload was 849. In the other trace the first five
bundles occupied 5,690 and the sixth would reach 7,031. Reversing bundle
order recovered each of those two annotated seeds in the offline
diagnostic. That probe makes no guarantee about other retained evidence.
Exact candidate order, source IDs, provenance, metadata-inclusive object
costs, remaining space and attempts are in
`outputs/iteration7/diagnosis/locomo/packing-failures.json`.

The prior 20-question Small breadth run had 18 eligible questions and 37
annotations. BM25 4 lost 6 of 19 pre-packing annotations, BM25 6 lost 7 of
22, and Graph 4 lost 5 of 19. All corresponding gold-only payloads fit.
This is the main evidence for trying a minimal packing alternative.

## Experimental assembly rule

`provenance-v1` returns the frozen assembly whenever it includes every
available source. After a real omission it considers the same fixed
sources in seed rank order, then structural expansions in recorded order,
then provisional graph expansions. For each source it considers the
connected component of explicit `reply_to` links within the available
set as one group. It admits the group only if exact serialized JSON fits
the remaining budget. It tries each group once, deduplicates by source ID,
preserves separate records with similar text, and serializes the final
payload in source-log order with the existing format. It rejects a
question that alone exceeds the budget.

Explicit links establish grouping and carry no inference about endorsement,
correction or causation. Structural or graph proximity has no dependency
force on its own. An explicit dependency outside the retrieved set stays
outside the packer's reach and is recorded separately. Oversized exchanges
may be omitted together. Stable seed priority can still spend the budget
on a low-value source. The experiment can admit more unannotated material
when a whole bundle would previously have been skipped.

Each paired comparison holds the query, candidate paths, seed order,
available source IDs, expansion metadata, original text and 6,000-character
limit fixed. The comparison writes every regained and lost annotation,
exact group admission decisions and all expansion paths to ignored outputs.
The existing assembler is the reference and the application default uses
two-seed BM25 with that assembler.

## LoCoMo paired development results

Each configuration covers 631 questions overall and 290 strict primary
questions across three conversations. Mean, median and P95 size use all
631 questions. Recall is micro-averaged over annotated turns. Retention
divides retained annotations by annotated sources already in the
pre-packing set. Zero-annotation and zero-prepack cases have separate
counts. LoCoMo has no supporting-session annotation.

| Setting | Turn micro before / after | Packing retention before / after | Mean chars before / after | Median / P95 before → after |
|---|---:|---:|---:|---:|
| BM25 2 | 52.5% / 52.5% | 100% / 100% | 2,041 / 2,041 | 2,081 / 2,571 → 2,081 / 2,571 |
| BM25 4 | 64.2% / 64.2% | 100% / 100% | 3,656 / 3,656 | 3,693 / 4,487 → 3,693 / 4,487 |
| BM25 6 | 68.1% / 68.6% | 99.2% / 100% | 5,101 / 5,189 | 5,198 / 5,911 → 5,327 / 5,954 |
| Graph 4 | 65.0% / 65.0% | 100% / 100% | 3,928 / 3,930 | 3,961 / 4,843 → 3,961 / 4,864 |
| Additive 2+2 | 59.4% / 59.4% | 100% / 100% | 3,554 / 3,554 | 3,578 / 4,591 → 3,578 / 4,591 |

BM25 6 recovered both primary losses and added four annotated turns across
all cohorts while losing one previously retrieved annotation in a secondary
cohort. The same change added 168 unannotated source occurrences and
removed 14. Graph 4 gained one annotation in a secondary cohort and
recovered the same primary annotations. The remaining settings made
identical selections. The lost source came from an adjacency expansion.
The original payload was 5,749 characters. The new priority admitted
5,649 characters before considering that source, whose 579-character
increment would have reached 6,228. The final new payload used 5,924.
The local decision report identifies the source and all of its paths.
The observed LoCoMo change is too small
and brings an individual regression, so the reserved partition received
no new assembly evaluation.

The paired JSON includes turn macro, any/all coverage, session metrics
where applicable, original-message counts, selected-history fractions,
exact UTF-8 bytes, omitted groups, reply-edge coverage, categories,
conversations and cohorts. Unannotated source counts do not establish
irrelevance. Exact Gemma-compatible token accounting is unavailable.
The external snapshots had zero available explicit reply edges, so
behavior under pressure for explicit exchanges comes from synthetic tests.

## LongMemEval Small paired results

All 60 IDs in the existing fixed development cohort now have matched
results. The first invocation reused 20 already-complete breadth
checkpoints and prepared 14 histories. Resumption prepared the other 26.
Of the 40 newly prepared histories, 25 were previously unevaluated and
15 needed breadth backfill. The two invocations took 666 and 1,607
seconds. The full frozen baseline was consolidated to 65/500 without
rebuilding those completed histories. The chronology-safe protocol
remains in effect, with the documented Oracle–Small temporal differences.

The final cohort has 50 eligible questions, 86 annotated turns and 86
supporting sessions. All pre-packing gold payloads fit under 6,000
characters. Mean and percentile context sizes cover all 60 matched
histories. Gains and losses in the table are for primary annotated turns.

| Setting | Pre-packing annotated | Turn micro before / after | Session micro before / after | Annotated gains / losses | Mean chars before / after | P95 chars before / after |
|---|---:|---:|---:|---:|---:|---:|
| BM25 2 | 46 | 40.7% / 52.3% | 52.3% / 66.3% | 11 / 1 | 3,963 / 4,717 | 5,761 / 5,922 |
| BM25 4 | 57 | 43.0% / 66.3% | 54.7% / 77.9% | 20 / 0 | 4,747 / 5,352 | 5,894 / 5,972 |
| BM25 6 | 64 | 45.3% / 70.9% | 57.0% / 81.4% | 22 / 0 | 5,079 / 5,680 | 5,948 / 5,972 |
| Graph 4 | 57 | 43.0% / 66.3% | 54.7% / 77.9% | 20 / 0 | 4,696 / 5,444 | 5,930 / 5,972 |
| Additive 2+2 | 53 | 44.2% / 60.5% | 52.3% / 76.7% | 15 / 1 | 4,162 / 5,077 | 5,765 / 5,972 |

Packing was material on Small. BM25 4 retained 37/57 available annotations
before and 57/57 after. BM25 6 retained 39/64 before and 61/64 after.
BM25 4 added 109 and removed 42 unannotated source occurrences. BM25 2
and additive 2+2 each lost the same annotated adjacency turn on one
question. The baseline context was 3,650 characters. The new context
occupied 5,922 before the 526-character adjacency increment would have
taken it to 6,448. This single lost occurrence is recorded under both
configurations in the local reports. The other Small configurations lost
zero previously recovered annotations, including secondary cases.

On Small, seeds three and four helped two of 50 primary questions with
bundle packing and 12 with provenance packing. Seeds five and six helped
two and four respectively. Greater context with no added annotation
occurred on 29 and 31 queries for these transitions under provenance
packing. Of 35 questions with multiple-path agreement on the top source,
ten still gained evidence from seeds three and four under provenance
packing. Adaptive evaluation should account for the interaction with
packing and preserve the cost of stopping too early.

Retain the existing assembler as the default. The four-seed provenance
variant warrants further offline comparison on long histories, where it
recovered 20 primary annotations in this cohort. The added context,
configuration-specific losses and small LoCoMo effect support keeping
the new rule experimental. The results support investigating adaptive
retrieval with stronger signals and paired packing controls.

## Marginal evidence and adaptive readiness

On the 290 primary LoCoMo questions, seeds three and four gained annotations
on 40 questions with either assembler. There were 42 newly retained turns
via those seeds or their expansions. Seeds five and six gained annotations
on 13 questions with bundle packing and 15 with provenance packing.
They recovered 14 and 16 turns respectively. The larger contexts brought
no new annotated evidence on 249 questions at the first step and 273
at the second under either assembler.

Of 80 questions with an annotated top seed, four gained further evidence
from seeds three and four and one from five and six. Of 169 where multiple
retrieval paths found the top source, 19 and four gained further evidence.
A descriptive upper quartile of the relative top-vs-runner-up BM25 score
gap still included four of 73 questions helped by seeds three and four.
The observed gain rate in that quartile was 5.5%, compared with 16.6% for
the other questions. Path agreement had an 11.2% gain rate versus 17.4%
for other questions. These are associations on this development sample.
Both signals still coexist with late evidence, so they do not support
stopping on their own. Packing must be controlled in such comparisons.

## Synthetic behavior

All five existing suites were replayed with both assemblers. BM25 2,
BM25 4, BM25 6, Graph 4 and additive 2+2 recovered 28, 30, 33, 33 and
43 of 45 groups respectively under both assemblers. Explicitly irrelevant
source totals were also equal in each pair. The main fixtures stayed on
the no-omission path. Four-seed BM25 retains the historical resolution
and isolated distant transport reason. The combined-distractor transport
miss and additive unnecessary recall on the strict no-history case persist.
Focused pressure tests exercise independent seeds, explicit proposal and
endorsement or qualification pairs, correction pairs, shared sources,
verbatim text, byte accounting and inference guards.

## Resources

Each workload shares one prepared FTS and graph index. The full read
measurement includes a real retrieval, exact assembly and guarded snapshot.
Both methods have a first read and ten warm reads per configuration, with
alternating warm order. Ten extra exact serializations of each final
context measure single-payload encoding separately. One extra measured
assembly supplies the Python allocation peak through `tracemalloc`.
Working-set peaks include the process and prepared index. The resource
workloads cover lexical and graph assembly, with semantic comparisons
reusing recorded candidate traces. Timing inside the paired comparison
JSON measures the provenance decision pass with the baseline assembly
already available. The standalone resource reads measure the entire
call, including its baseline pass and any fallback.

| Workload | Initial serial wall / CPU | Peak working set | BM25 6 warm assembly before / after | BM25 6 complete read before / after |
|---|---:|---:|---:|---:|
| 250 | 463 / 16 ms | 26.1 MB | 0.85 / 0.85 ms | 3.62 / 3.63 ms |
| 2,500 | 694 / 250 ms | 27.4 MB | 0.86 / 0.85 ms | 5.30 / 5.41 ms |
| 25,000 | 3,088 / 2,188 ms | 40.0 MB | 0.81 / 0.77 ms | 22.01 / 21.76 ms |
| Small pressure, 513 turns | 663 / 94 ms | 50.3 MB | 0.99 / 3.51 ms | 4.72 / 7.96 ms |

The pressured BM25 6 allocation peak was about 31.7 KB before and 35.7 KB
after, and a final serialization took 0.155 and 0.122 ms. Pressure-case
warm read CPU medians were 0 and 15.625 ms at the coarse Windows process
timer resolution. Raw samples include Graph 4 and ordinary incremental
source and index timings. These are offline read measurements.

## Reproduction

```powershell
$python = '.\.venv\Scripts\python.exe'
& $python -m llm_memory_lab.iteration6 --output outputs/iteration7/frozen-breadth synthetic
& $python -m llm_memory_lab iteration3 --protected --output outputs/iteration7/frozen-synthetic
& $python -m llm_memory_lab.iteration7 --output outputs/iteration7/diagnosis/locomo diagnose --run outputs/iteration6/locomo-dev --verify-independent
& $python -m llm_memory_lab.iteration7 --output outputs/iteration7/diagnosis/small-prior diagnose --run outputs/iteration6/small-dev
& $python -m llm_memory_lab.iteration7 --output outputs/iteration7/comparison/locomo compare --run outputs/iteration6/locomo-dev --assembler provenance-v1
& $python -m llm_memory_lab.iteration7 --output outputs/iteration7/comparison/small-prior compare --run outputs/iteration6/small-dev --assembler provenance-v1
& $python -m llm_memory_lab.iteration7 --output outputs/iteration7/synthetic synthetic
& $python -m llm_memory_lab iteration3 --protected --output outputs/iteration7/post-frozen-synthetic
& $python -m llm_memory_lab.iteration6 --output outputs/iteration7/post-frozen-breadth synthetic
foreach ($size in (250, 2500, 25000)) {
    & $python -m llm_memory_lab.iteration7 --output "outputs/iteration7/resources/$size" resources --size $size
}
& $python -m llm_memory_lab.iteration7 --output outputs/iteration7/resources/small-pressure resources --run outputs/iteration6/small-dev
& $python -m llm_memory_lab external --dataset longmemeval --variant small --partition development --development-sample 60 --sample-order pending-first --full --breadth sweep frozen --reuse-checkpoints outputs/iteration6/small-dev --reuse-checkpoints outputs/iteration6/small-frozen --limit-histories 14 --output outputs/iteration7/small-breadth
& $python -m llm_memory_lab external --dataset longmemeval --variant small --partition development --development-sample 60 --sample-order pending-first --full --breadth sweep frozen --reuse-checkpoints outputs/iteration6/small-dev --reuse-checkpoints outputs/iteration6/small-frozen --resume --output outputs/iteration7/small-breadth
& $python -m llm_memory_lab external --dataset longmemeval --variant small --policy all --full --resume --limit-histories 0 --reuse-checkpoints outputs/iteration7/small-breadth --output outputs/external/small
& $python -m llm_memory_lab.iteration7 --output outputs/iteration7/diagnosis/small diagnose --run outputs/iteration7/small-breadth
& $python -m llm_memory_lab.iteration7 --output outputs/iteration7/comparison/small compare --run outputs/iteration7/small-breadth --assembler provenance-v1
& $python -m pytest --basetemp .\.pytest_cache\lab-tmp
& $python -m ruff check
& $python -m ruff format --check
& $python -m pip check
```

Run the commands from the repository root with the pre-existing virtual
environment and pinned datasets. Benchmark JSON, decision traces and
resource reports stay under ignored `outputs/iteration7/`.
