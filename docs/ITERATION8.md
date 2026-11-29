# Iteration 8 Checkpoint 1

The threshold experiment is still at Checkpoint 1. Candidate admission and final
filtering remain untested. The production policy is two-seed BM25 with whole-bundle
assembly. All benchmark work used the local CPU, existing dependencies and pinned
MiniLM where a frozen policy required it.

## Populations and eligibility

The [NoLiMa acquisition](DATASETS.md#nolima--a-f) contains 21 verified files
totalling 18,384,758 bytes. The document adapter reserves 116 regular/distractor
instances from five underlying families. The common book pool is one protected
source component, so all of NoLiMa stays in Set B. Source units pack complete
released lines up to 950 characters, with longer lines kept intact. Their
concatenation preserves the original content. The insertions are deterministic
and shared by paired variants, with no gold markers in document metadata.
The document store uses a document role and excludes answering inference.
The remaining release variants were validated structurally. NoLiMa contributes
zero evaluated cases and its future document results belong in a separate track.

The synthetic starter contains independently authored cases, some with phrasing
variants, exact repetitions or related distractor histories. The planner checks
evidence positions, mutually exclusive labels, reply chronology, nonempty texts,
and exact cross-set text overlap. Cases include 0, 1, 2, 3, 5, 8 and 12
independent required groups, alternative support, strict negatives, corrections,
dense overlaps and reply dependencies, exact 6,000-character feasibility, and a
case whose required source records exceed capacity. Path-isolation tags describe
construction intent and require outcome verification. The nested runs share a
fixed question, timestamps, and needed originals across 250, 2,500, and 25,000
messages. Repeated distractor text creates additional historical occurrences
within one family. Similar-distractor sweeps add 10, 50, 100 and 500 records.
Ground truth stays outside retrieval and assembly. Unlabelled and optional sources
are distinct from explicitly irrelevant ones.

RUMBA uses the timestamp of each released session and excludes sessions at or
after the question timestamp. Its evidence is an original session index.
Questions with identical normalized wording inside a dialogue share one denominator entry.
LUFY keeps the source order within the listed conversation and resolves turn IDs
inside the released user and conversation only. Its questions are evaluated
post hoc on that conversation. It excludes system prompts and keeps missing dates
and unreported model identities unfilled. Speaker roles come from the release.
The population groups each participant's conversations and joins participants
with an identical normalized session or turn of at least 160 characters. This
exact-match check cannot resolve all paraphrased or latent source reuse.

| Corpus | A eligible / evaluated | A dialogues / participants / source components | B eligible / evaluated | B dialogues / participants / source components |
|---|---:|---:|---:|---:|
| RUMBA English | 547 / 547 | 30 / 30 / 24 | 990 / 0 | 55 / 55 / 31 |
| LUFY | 344 / 344 | 48 / 12 / 12 | 136 / 0 | 20 / 5 / 5 |

The RUMBA inventory has 1,543 questions with six same-dialogue repeats dropped.
LUFY has 497 questions with 17 excluded for absent, ambiguous or empty evidence
after scoping. The two conversational tracks yield 891 eligible evaluated
questions under the three frozen lexical policies in A and 1,126 eligible
registered questions in B. They supply only two completed source families and
pooling their session and turn recall would obscure the source semantics.

The previous Oracle run evaluated every released LongMemEval question. All
Oracle, Small and Medium versions of those questions remain in the exposed
regression pool. The new Small and Medium commands verify the same Oracle plan
and match by original question identity. Chronology, source sessions and the
contents of a released history may differ between variants. LoCoMo's 10 source
conversations were already exercised. The linked LoCoMo-Conv and LoCoMo-Plus
reformulations remain in the same exposed group. The pinned LoCoMo-Conv
documentation identifies the licensed base and does not grant specific terms
for the added annotations, so this checkpoint did not evaluate that extension.
MemUse pairs stay together by participant. Its negative is an answer-level
annotation and the released positive facts lack verbatim evidence IDs.
MemUse and overlapping LMEB qrels tracks remain supplementary work. LMEB
copies of exposed benchmark source families cannot independently qualify Set B.

The fixed seeds are `iteration8-starter-v1`, `iteration8-external-v1` for
conversational IDs and partitioning, and `iteration8-nolima-document-v1`.
Run manifests and checkpoints reside under `outputs/iteration8/checkpoint1`.
The synthetic plan SHA-256 is
`289023e36445dadb750465a896c7d1790cdc1d4fca89bb4fa1e5b7e742f578c4`.
The conversational plan SHA-256 is
`24d8d997e4c41f1fc75b91d5a8fe99867a34fa25237850c70ec3d95849204f78`.

| Completed requirement | Set A | Set B | Required per set |
|---|---:|---:|---:|
| Synthetic families | 18 | 0 | 1,500 |
| Strict no-memory families | 5 | 0 | 300 |
| Crowding families with matched sweeps | 3 | 0 | 300 |
| Eligible conversational questions | 891 | 0 | 500 |
| Conversational source families | 2 | 0 | 3 |
| Fully evaluated nested growth families | 1 | 0 | 100 |
| Families evaluated at 25,000 turns | 1 | 0 | 50 |

A completed 37 synthetic instances. B has 18 registered families and 34
registered instances, with no B outcomes generated. Exposed regression questions
and reserved NoLiMa document variants are outside the conversational denominator.
The NoLiMa plan SHA-256 is
`6b79c7448ff6d0b1eeabaa070d468c6cd1ae55809a2524e1843ba4a8c35681f42`.

## Fixed baselines

All 41 protected fixture reports and 61 breadth reports exactly reproduced
the Iteration 7 post-change JSON once runtime timing fields were removed.
The saved Iteration 7 provenance-v1 recall for BM25 4 and 6 was 57/86
and 61/86 annotated turns on the 50 eligible Small questions, and 231/360 and
247/360 on the 290 eligible LoCoMo development questions. The original
`changes_and_paraphrase` indirect-reference case had required support retrieved
as a semantic candidate at cosine 0.3014392853. Prior regressions showed that
semantic and anchor slot competition can displace lexical evidence. Strong
initial scores and path agreement still co-occurred with useful later evidence.

The new synthetic baselines pair whole-bundle with provenance-v1 on fixed
retrieval from BM25 2, 4 and 6, Graph 4, Combined 2, BM25-protected Combined 2,
and additive 2+2. Checkpoints record available candidates, seed identities,
provenance, expansions, candidate/seed/prepack/final required-group coverage,
packing omissions and exact serialized characters and UTF-8 bytes. The
new conversations have completed only the lexical baselines, at their original
evidence granularity.

| Corpus and evidence unit | BM25 2 whole / provenance | BM25 4 whole / provenance | BM25 6 whole / provenance |
|---|---:|---:|---:|
| RUMBA sessions | 448/803 / 466/803 | 498/803 / 557/803 | 511/803 / 584/803 |
| LUFY turns | 275/360 / 275/360 | 307/360 / 307/360 | 324/360 / 325/360 |

RUMBA's mean assembled context grew from 3,580 characters with BM25 2
whole-bundle to 5,674 with BM25 6 provenance-v1. The corresponding LUFY
means were 1,832 and 4,455 characters. These counts include the serialized
question and source metadata. Packing omissions occur in the existing policies.
The datasets' annotations do not enumerate every useful turn, so those omissions
and context sizes cannot establish avoidable crowding or justify a final filter.

Both Small and Medium completed the original 101 development QA histories.
Of those, 80 were eligible for paired primary turn recall. On whole-bundle
BM25 2, 4, and 6, Small's macro recall was 47.2%, 50.3%, and 52.2%;
Medium's was 39.6%, 42.1%, and 44.3%. This paired exposed-material regression
does not isolate the effect of history length.

| Synthetic base policy | Groups in candidates / seeds / prepack | Whole-bundle final | Provenance-v1 final |
|---|---:|---:|---:|
| BM25 2 | 20 / 16 / 29 | 26 | 27 |
| BM25 4, BM25 6, Graph 4 | 20 / 20 / 31 | 28 | 29 |
| Combined, protected Combined, additive 2+2 | 42 / 19 / 34 | 31 | 32 |

There were 46 required groups across 18 base questions. All seven policies
activated memory on all five strict no-memory questions. For each policy,
the three whole-bundle packing losses and two provenance-v1 packing losses
were confined to a case where the necessary records alone occupied 10,178
characters. Across all 37 matched and base instances there was no feasible-gold
prepack-to-final group loss. Candidate or selection misses remained possible,
including with related distractors. These observations are descriptive pilot
results and cannot establish a population-level crowding mechanism.

On the single nested family, Combined assembled 1,279 characters at all three
sizes. Retrieval wall time was 13, 28, and 255 ms at 250, 2,500, and 25,000 turns.
Shared initial ingest and index build took 1.33, 9.89, and 99.34 seconds.
An isolated Combined benchmark on the standard 25,000-turn workload measured
123.8 MB OS peak working set and 200.1 MB peak process commit on Windows.
Its warm median retrieval was 288.7 ms wall and 218.8 ms CPU, and warm
whole-bundle assembly was 0.13 ms. Median guarded single-update-to-read wall
time was 243.1 ms. These measurements cover a frozen policy on one host.
Threshold and filter resource measurements, confidence intervals, and
internal development validation await the complete populations.

## Current truncation boundaries

| Stage | Existing boundary and behavior |
|---|---|
| Broad FTS5 | BM25 ranking with sequence tie-breaking. Fetches the 12-candidate default plus one to detect saturation. The default admits two seeds. |
| Anchors | Uses at most two anchor phrases and four chronologically ranked candidates per phrase, with one extra match used to detect a cap. The default anchor merge can reserve one seed slot. |
| Semantic | Exact cosine over existing vector spans, 128 vectors per batch. Retains the best span per source and the top eight sources. Combined can substitute a semantic slot. Protected Combined retains the top lexical seed. |
| Structural | At most one adjacent source on each side in a conversation, the explicit reply target, and up to two direct replies. Reasons and traced limit flags survive in the benchmark. |
| Graph | SQL ranks up to eight incident edge candidates per seed. Existing extra traversal admits at most one additional source across selected bundles. |
| Additive | Keeps the two lexical seeds, then adds at most two experimental seeds in the frozen 2+2 policy, deduplicated by source ID. |
| Assembly | Both assemblers enforce the 6,000-character experimental budget. The whole-bundle reference packs complete bundles. Provenance-v1 uses the same baseline first and switches to its reply-aware method after a bundle omission. |

This audit shows that removing fixed seed limits alone would leave several
paths censored. No uncapped threshold diagnostic or separate final filter ran.

## Analysis protocol for the remaining work

Use complete necessary-group recall and the incidence of new losses against the
paired frozen reference as synthetic primary endpoints. For external evidence,
report released session or turn recall per corpus and mark exclusions. Count
strict no-memory activation and its context cost, explicit irrelevance, packing
loss under feasible gold, dependency losses, and exact context consumption.
Trace admissions, expansions, and packing separately. Compare the same query
under each policy and keep all variants within their group. Report 95% paired
cluster-bootstrap intervals by synthetic family and within an external corpus by
participant or connected source component, using the wider grouping. Resample the
whole group and report the effective cluster count. An exact binomial interval is
appropriate only for genuinely independent cases. With zero failures, about
300 such cases put a one-sided 95% upper bound near 1%, and about 3,000
near 0.1%. Those bounds do not transfer to the current starter or to real users.

Count a preventable packing loss when an answerable question's full required
support and dependencies fit, a necessary group exists in prepack, it is omitted
from context, and a paired accounting check shows admitted explicitly irrelevant
sources displaced it. Use matched distractor or growth sweeps to attribute
population-level jumps, and distinguish capacity failures and seed-stage misses.
A candidate final filter is eligible for investigation only if repeated matched
cases show preventable loss or materially increasing unnecessary context. Treat a
10% increase in paired median irrelevant characters, or a five percentage-point
increase in strict no-memory activation, as practical crowding signals only if the
cluster interval excludes zero and the effect recurs across groups. Preserve
pre-existing failures in the report even if a change adds no new ones. Any
introduced necessary-group loss or broken dependency fails the synthetic
comparison. Require a material context improvement with uncertainty reported,
audit every newly lost external annotation, and keep the filter disabled absent
independent validation. Neither filter features nor thresholds have been chosen.

Use A-only grouped internal validation, fixed baselines and a written config
freeze before opening B, including its baselines. Report thresholds, features,
sampling, and exclusion rules with the frozen config. A revision after viewing B
requires new independent validation material. Capacity and candidate censoring
need reporting in both the constrained and future unrestricted offline
diagnostics. There is no unrestricted retrieval mode in this checkpoint.

## Reproduction and resumption

Run from the repository root. The download command is required only to reacquire
missing release artifacts. The other commands are offline. The baseline modes
resume from completed checkpoint files and refuse mismatched population manifests.

```powershell
$python = '.\.venv\Scripts\python.exe'
# Reacquire missing NoLiMa files if needed: & $python scripts/download_datasets.py --only nolima
& $python scripts/download_datasets.py --only nolima --verify-only
& $python scripts/validate_nolima.py
& $python -m llm_memory_lab.iteration8 plan
& $python -m llm_memory_lab.iteration8_external plan
& $python -m llm_memory_lab.iteration8_nolima
& $python -m llm_memory_lab.iteration8_external baseline-a
& $python -m llm_memory_lab.iteration8 baseline-a
& $python -m llm_memory_lab.iteration8 coverage
& $python -m llm_memory_lab iteration3 --protected --output outputs/iteration8/frozen-synthetic
& $python -m llm_memory_lab.iteration6 --output outputs/iteration8/frozen-breadth synthetic
foreach ($variant in ('small', 'medium')) {
    $destination = "outputs/iteration8/regression/$variant"
    if (Test-Path (Join-Path $destination 'run.json')) {
        & $python -m llm_memory_lab external --dataset longmemeval --variant $variant --partition development --full --breadth fts5-bm25-dialogue-v1 bm25-4 bm25-6 --resume --output $destination
    } else {
        & $python -m llm_memory_lab external --dataset longmemeval --variant $variant --partition development --full --breadth fts5-bm25-dialogue-v1 bm25-4 bm25-6 --output $destination
    }
}
& $python -m llm_memory_lab external-pair --small outputs/iteration8/regression/small --medium outputs/iteration8/regression/medium --output outputs/iteration8/regression/paired
& $python -m llm_memory_lab memory-bench --policy combined-v1 --size 25000 --output outputs/iteration8/resources
```

Finishing Checkpoint 1 requires substantially more independently constructed
scenario families and a third eligible conversational benchmark source for each
population, with startup eligibility and grouping audited before scoring.
Use a fresh plan directory when adding families. When switching implementations,
retain the two current assignments, preserve the source-component grouping and
keep B outcomes sealed. The starter provides no threshold- or filter-tuning
entry point. Keep the existing policy in use.
