# Iteration 8 Checkpoint 1

The first report below describes the initial checkpoint. The
[continuation](#checkpoint-1-continuation) records the expanded populations
and the interim baseline status. The [closure audit](#checkpoint-1-closure)
records the final results and completion checks.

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

## Checkpoint 1 continuation

### Source acquisition and partition amendments

ConvoMem is the third source-backed conversational track. The
[dataset manifest](datasets.manifest.json) pins the 329 acquired files and
their SHA-256 checksums. These files total 518,478,182 bytes. Evidence and
filler files come from 40 personas and include all six evidence categories.
Acquisition verified the dataset's CC BY-NC 4.0 terms before transfers.
The supporting [dataset documentation](DATASETS.md#convomem--a-c-f)
explains the difference from the older LMEB qrels adaptation.
The original benchmark runner and external judges were not used.

| Evidence category | Released in the acquired cohort | Mapped exactly and eligible | Exact mapping absent |
|---|---:|---:|---:|
| User | 5,110 | 3,429 | 1,681 |
| Assistant | 4,464 | 3,640 | 824 |
| Changing fact | 3,977 | 2,232 | 1,745 |
| Implicit connection | 2,580 | 1,635 | 945 |
| Preference | 1,747 | 1,406 | 341 |
| Abstention | 5,009 | — | — |

The scan fingerprinted 47,094 distinct source and filler conversations,
including 31,094 conversations with the original evidence flag. The
5,009 abstention items are a separate answer-level cohort. The audit of the
other categories found 5,536 missing exact mappings. Both an ambiguous
message occurrence and disagreement with the conversation-level label would
make a case ineligible. The acquired primary cohorts had zero of either.
The grouping pass excluded 24 related question, scenario or source variants
and left 6,318 eligible families in A and 6,000 in B. It selected 500 per
set across five evidence categories, with 20 personas and 20 source components
per set. The A and B selections contain 685 and 674 evidence conversations
respectively. Those counts exclude background records. A transitive audit
confirmed that the 1,000 selected questions occupy separate exact-source
question components with no connection across sets.

The new plans reference SHA-256 checksums of their parent plans. They add
family and persona assignments without reassigning the 36 initial synthetic
families or the existing RUMBA, LUFY, and NoLiMa cases. Persona-linked
evidence and filler pools stay in the same set. The overlap check joins
identical normalized conversations within the acquired ConvoMem source.
It cannot establish that differently worded source texts are unrelated.
NoLiMa stays a separate document track.

### Synthetic generation and annotation

The composition plan registers 1,500 generated cases in each population.
For recall tasks, authored domain catalogues define independent decisions.
The generator varies which decisions exist and which facts are necessary,
along with alternate corroboration, supersession, explicit proposals,
attribution, linked clarification or event order. It also generates matched
question paraphrases and distractors as variants. The plans record
archetype, domain, evidence count, temporal mode, query form, distractor
treatment, history sizes and exact minimum serialized gold cost. Required
source IDs and original chronology are preserved across variant growth.
Both related and unrelated distractor sweeps use 0, 10, 50, 100 and 500
added messages. Each population designates 100 nested 250/2,500 families
and extends 50 to 25,000 messages.

The initial generated no-memory cases use ordered arithmetic structures.
Reusing a calculation topology in multiple domains introduces dependence.
The separate standalone amendment supplies 300 additional cases per set
whose topologies are unique even under relabeling. A uses constrained
shortest routes verified by enumerating paths. B uses logical packing
constraints verified by enumerating assignments. Their histories overlap
the question vocabulary while withholding the new puzzle's inputs.
For a conservative strict-coverage count, credit the independently
authored starter negatives, the new non-isomorphic standalone cases, and
one arithmetic representative per affine function and direction, assigned
to only one set. This eligibility audit uses the problem specification.
Other rendered worksheets remain supplementary baseline observations.

The structural audit checks exact normalized dialogue and message overlap
across sets, known labels, support availability, reply order, nested-history
identity and serialized feasibility. It saves a stratified inspection
sample and reports lexical similarity among sampled questions. There was
no independent human review of every generated item. Catalogues reuse
individual facts within a set and many cases share an archetype. Group
them in later inference. Archetype labels describe construction, and a
tag such as path disagreement or capacity pressure needs an observed
baseline event before it can be counted as a demonstrated effect. Extended
over-capacity and realistic dense-association strata remain limited.

### Frozen execution and validation sealing

The continuation reuses the seven frozen retrieval configurations and
both existing assemblers at 6,000 serialized characters. It reuses all
completed A synthetic results and the three earlier lexical policies on
the 891 eligible A RUMBA/LUFY questions. The additional conversational
runner fills the missing four A policies and runs all seven policies
under the existing B assignments. New ambiguous or absent evidence does
not count toward primary coverage. Each case or conversational batch
has a resumable manifest-bound receipt, with independent prepared DBs.

Small histories use isolated SQLite memory databases. The 25,000-message
histories use independent disk databases. The benchmark caches only exact
encoder calls and exact model tensor batches. The keys include batch
order and padding inputs, and cached spans retain their offsets.
Original source rows and IDs are ingested for every occurrence as usual.
The caches are bounded, process-local, and separate by population.
On a real pinned MiniLM smoke, cached and uncached spans and vector bytes
were identical. The store tests cover disk and memory evidence parity,
and the existing inference guard continues to apply.

Set B writes encrypted payloads using Windows DPAPI and keeps receipt
JSON limited to manifest linkage, case IDs and ciphertext SHA-256.
The coverage commands check receipts and ciphertext integrity without a
decryption path. Run B in a Windows logon context able to use its DPAPI
profile. Sandbox tokens lacking that profile fail before a receipt can
claim the result. Sealed baseline execution is preparation for the later
frozen-policy validation.

The three amendment files and their SHA-256 values are listed below.
Their populated manifests and evaluation receipts remain under the ignored
`outputs/iteration8/continuation/` directory.

| Amendment | SHA-256 |
|---|---|
| Synthetic composition | `bde6c2b94337b6192398a6d7d87306cdbf353fda2e30085abd787768b811bfad` |
| Standalone topologies | `4df9a915d40568ee8e2c5a1d731a1030142f8f1920bde3f15165ee44b4c01970` |
| ConvoMem | `ce391b870ea5df8ff22464757aad20967ba11a523055375726ce91e1eef338d1` |

On the four-logical-CPU Windows host, the 300-case standalone workloads
completed in 311 seconds for A and 200 seconds for B while other benchmarks
were active. Resumed core batches took 362 and 400 seconds at peaks of
120 and 127 MB. The resumed growth batches took 950 and 914 seconds at
peaks of 144 and 145 MB. Snapshot peaks reached 191 MB for ConvoMem and
199 MB for NoLiMa. The conversation worker reached 250.5 MB while holding
the RUMBA release in memory, just above the 250 MB target and below the
500 MB cap. After switching to one streamed RUMBA dialogue at a time, the
two workers peaked at approximately 181 and 182 MB in the resumed sample.
All values are process working sets and include benchmark overhead.

### Interim completion snapshot

Both populations now have 1,818 registered and materialized base families
across nine new archetypes per set and the preserved starter fixtures.
The plans contain 4,699 A instances and 4,715 B instances including matched
variants. The core runs have finished. The denominator below credits
deduplicated eligible families only. A contributed the previous 37 synthetic
instances and its verified lexical results on RUMBA and LUFY.

| Completed coverage | A | B | Required per set |
|---|---:|---:|---:|
| Eligible synthetic base families | 1,522 | 1,514 | 1,500 |
| Strict no-memory families | 333 | 326 | 300 |
| Matched crowding families | 100 | 94 | 300 |
| Nested 250/2,500 families | 101 | 101 | 100 |
| Families at 25,000 messages | 51 | 51 | 50 |
| Conversational questions with all seven frozen policies | 739 | 537 | 500 |
| Completed conversational source families | 3 | 3 | 3 |

The receipt audit finished at 14:48 GST on November 29, 2026. It
verified 3,103 A and 3,050 B synthetic instances, leaving 1,596 and
1,665. The conversational evaluations include 275/500 and 266/500
ConvoMem cases, 344/344 and 136/136 LUFY cases, and 120/547 and
135/990 RUMBA cases for A and B respectively. All 48 A and 20 B LUFY
conversations completed. RUMBA completed eight A and nine B conversations.
The separate sealed NoLiMa track verified 35 of 116 document instances.
Workers checkpoint each result as they proceed.

Among the new completed base cases, the design tags cover 230/243
low-overlap, 457/243 association, 223/237 correction, 238/470 repetition,
236/231 phrasing, 297/300 matched-crowding assignments, 535/550
path-disagreement assignments and 622/561 mixed A/B cases. These are
construction counts. The current suite has evidence requirements of
0, 1, 2, 3, 5, 8 and 12 groups. Exact arities in between and the richer
over-capacity and dense-association strata are still sparse. The complete
stratification and due variants are in the frozen synthetic amendment.

At that snapshot, 200 A and 206 B matched crowding families remained to reach
the minimum. Some conversational and document baselines and the final audit
also remained.
The original 102 replay
reports still agree with Iteration 7 apart from timings. NoLiMa's 21 pins
and ConvoMem's 329 pins were reverified. Pytest passed all 69 tests,
and Ruff, format, dependency and Git checks passed. Git ignored the
downloaded data, generated outputs and inspected sealed artifacts.

### Resumption commands

Run from the repository root. An ordinary single-worker launch per track
and population avoids concurrent writes to the same receipt. A case
without a complete receipt is safe to retry.

```powershell
$python = '.\.venv\Scripts\python.exe'
& $python scripts/download_datasets.py --only convomem --verify-only
& $python scripts/download_datasets.py --only nolima --verify-only
& $python scripts/validate_nolima.py
& $python -m llm_memory_lab.iteration8_continue plan
& $python -m llm_memory_lab.iteration8_standalone plan
& $python -m llm_memory_lab.iteration8_convomem plan
foreach ($population in ('A', 'B')) {
    foreach ($cohort in ('core', 'growth', 'crowding')) {
        & $python -m llm_memory_lab.iteration8_continue run --set $population --cohort $cohort --limit-families 0
    }
    & $python -m llm_memory_lab.iteration8_standalone run --set $population
    & $python -m llm_memory_lab.iteration8_existing conversations --set $population
    & $python -m llm_memory_lab.iteration8_convomem baseline --set $population
}
& $python -m llm_memory_lab.iteration8_existing nolima
& $python -m llm_memory_lab.iteration8_continue coverage
& $python -m llm_memory_lab.iteration8_standalone coverage
& $python -m llm_memory_lab.iteration8_convomem coverage
& $python -m llm_memory_lab.iteration8_existing coverage
```

Use `--cohort core`, `--cohort crowding` or `--cohort growth` for
separate synthetic batches. `--limit-families 100` is the ordinary
bounded batch size. Use smaller batches when running only growth cases.
Reacquire this manifest's missing ConvoMem files by rerunning the
downloader without `--verify-only`.

## Checkpoint 1 closure

**PASS. Checkpoint 1 is complete.** All cases in the frozen execution plan
have verified receipts. The final receipt audit completed on November 29, 2026
at 16:07 GST. This closes baseline execution and verification. Iteration 8
stopped at Checkpoint 1.

### Verified coverage

| Requirement | Set A | Set B | Minimum per set | Status |
|---|---:|---:|---:|---|
| Eligible distinct synthetic families | 1,522 | 1,514 | 1,500 | PASS |
| Strict no-memory families | 333 | 326 | 300 | PASS |
| Complete matched crowding families | 300 | 303 | 300 | PASS |
| Nested history-growth families | 101 | 101 | 100 | PASS |
| Families evaluated at 25,000 messages | 51 | 51 | 50 | PASS |
| Eligible conversational questions with all seven policies | 1,391 | 1,626 | 500 | PASS |
| Completed conversational sources | 3 | 3 | 3 | PASS |
| Complete ConvoMem question families | 500 | 500 | 500 planned | PASS |

All 4,699 A and 4,715 B synthetic instances completed. Each set had 1,818
evaluated base families across nine generated archetypes and 18 preserved starter
families. The audit counted 1,711 distinct normalized base histories in A and
1,714 in B. Some within-set families share a rendered history and pose different
information requirements. The frozen arithmetic equivalence rule excluded
296 A and 304 B worksheets from the eligible family denominator.

The matched crowding totals include **2,688 A** and **2,715 B** test instances,
including each family's base case once. These comprise 2,388 and 2,412
distractor instances respectively. The new sweeps include related and
unrelated conditions at 10, 50, 100 and 500 added messages. Each set's three
preserved starter sweeps use the four related-distractor conditions in
their original plan.

| Conversational source | A questions | B questions | A conversations | B conversations | A participants | B participants |
|---|---:|---:|---:|---:|---:|---:|
| RUMBA | 547 | 990 | 30 | 55 | 30 | 55 |
| LUFY | 344 | 136 | 48 | 20 | 12 | 5 |
| ConvoMem | 500 | 500 | 685 | 674 | 20 | 20 |
| Total | 1,391 | 1,626 | 763 | 749 | 62 | 80 |

There are 56 connected source components in each conversational set.
ConvoMem conversation counts cover the selected evidence conversations.
Each set also used 160 distinct released filler conversations. The separate
NoLiMa document track completed all 116 cases from five needle families.

The continuation verified **12,547** planned instances across synthetic,
conversational and document tracks, including carried-forward results. These
account for **87,829 case-policy baseline evaluations** and **175,658 assembler
results** across the seven frozen policies and two assemblers. Zero eligible
planned instances are failed or incomplete. The original 102 frozen replay
reports also matched Iteration 7 after excluding timings.

The exclusions remain as registered. Seventeen LUFY questions had missing
or ambiguous turn evidence, and six B RUMBA questions were same-dialogue
repeats. From the acquired ConvoMem cohort, 5,009 abstention items stayed
outside the primary evidence denominator, 5,536 items lacked an exact
mapping, and 24 related variants were excluded during grouping. Another
11,318 eligible ConvoMem families were outside the selected 1,000-question
cohort.

### Integrity and closing checks

| Requirement | Status | Verification |
|---|---|---|
| Frozen scenario definitions and annotation integrity | PASS | Rebuilt the frozen source plans. Audited historical eligibility, evidence IDs, alternative evidence, reply chronology and gold cost. Rechecked all selected ConvoMem message mappings and reviewed a sample from each generated archetype. |
| Discovery and validation isolation | PASS | Family, question, participant and source-component inventories were disjoint. The rebuilt source audit found zero exact cross-set normalized dialogue fingerprints, including the selected ConvoMem filler conversations. |
| Complete frozen policy and assembler coverage | PASS | Compared plan-linked receipts against every expected case. Checked the policy and assembler records in A and retained the verified lexical runs. Checked B completion and integrity through receipts produced by the frozen runner. |
| Validation sealing | PASS | Verified the SHA-256 and DPAPI envelope of all 5,406 B payloads. Every receipt contained only the plan hash, case IDs and ciphertext hash. No validation results were decrypted. |
| Dataset integrity | PASS | Reverified all 329 ConvoMem files and 21 NoLiMa files. Rebuilt the RUMBA and LUFY assignments from their pinned releases. |
| Production retrieval behavior | PASS | Two-seed BM25 with whole-bundle assembly is the production default. Retrieval and assembly implementations still match the pre-Iteration 8 versions. |
| Resource budget | PASS | All measured closing workers were below the 250 MB working-set target. The earlier pre-streaming peak of 250.5 MB stayed below the 500 MB cap. |
| Tests and repository hygiene | PASS | All 69 tests passed. Ruff, format, dependency checks and `git diff --check` passed. The Git inventory checks found zero tracked benchmark artifacts or tracked ignored files. Actual data, generated outputs, ciphertext, model cache and local configuration paths matched ignore rules. |

The stratified structural inspection covered 159 synthetic exemplars.
Twenty-three sampled question pairs crossed the 0.8 lexical Jaccard threshold,
all within a set. The inspection is a sample rather than an exhaustive
semantic review. One A family exceeded the gold-only 6,000-character budget.
The B plan had no gold-only overflow case. This remains a limitation of the
frozen capacity stratum.

The experiment window from the first continuation plan to the last frozen
receipt was **2 h 8 min 44 s**. Several workers ran concurrently and reused
verified receipts. Measured elapsed times and peak working sets for the resumed
phases were as follows.

| Resumed phase | A elapsed / peak | B elapsed / peak |
|---|---:|---:|
| Matched crowding | 1,128.0 s / 141.1 MB | 1,241.9 s / 149.8 MB |
| RUMBA and LUFY | 4,344.8 s / 188.1 MB | 6,075.1 s / 186.5 MB |
| ConvoMem | 3,706.9 s / 191.4 MB | 3,821.4 s / 193.5 MB |
| NoLiMa | — | 6,078.5 s / 201.5 MB |

The final receipt, source and resource audits are saved as
`final-receipt-audit.json`, `final-source-audit.json` and
`final-resource-audit.json` under the ignored
`outputs/iteration8/continuation/` directory. The sealed inventory digest is
`3a14f665bafe6af36636f2ea87ed871d8812a3e0d6da10a6fc074e1e884ccaad`.
Git reported access warnings for two ignored scratch directories from prior
interrupted runs. The separate tracked-file and ignore checks passed.
