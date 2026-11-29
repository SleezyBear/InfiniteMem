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

## Checkpoint 2 — independent initial retrieval admission

Checkpoint 1 receipt verification was rerun using A records and Set B
receipt metadata and ciphertext hashes. It confirmed all 12,547 planned
baseline instances, all seven frozen configurations, and 5,406 intact
sealed payloads. The NoLiMa and ConvoMem pins also verified offline.
Set B's lack of a gold-only capacity-overflow case remains a limitation.
This checkpoint uses only Set A. Two-seed BM25 with whole-bundle packing
continues to serve production.

### Frozen protocol

`outputs/iteration8/checkpoint2/protocol.json` was written before the score
sweep. Its SHA-256 is
`f7c014184d05562abfafa40c9b82a979882b70bb9205bde4a698426519bfdaea`.
It declares **6,090** principal instances, comprising 4,699 synthetic
instances and 1,391 conversational questions. Synthetic domain groups
stay together across the internal split, and each synthetic family keeps
all history lengths, paraphrases and distractor variants together.
Standalone topologies use family-level splitting. Shared source components
govern the external folds. The library's original 333-case strict no-memory
denominator excludes the redundant arithmetic families. The internal
validation plan covers 1,486 synthetic cases, 279 original conversational
questions and 72 ConvoMem questions. Held-out synthetic domains are
`flood_response`, `mural_recovery` and `shift`. Set A's one gold-only
overflow case belongs to development. The stricter overflow conclusions
therefore have no cross-set or held-out replication.

The protocol uses paired matched-family comparisons. An avoidable-packing
witness requires that gold fits, the missing group was available before
packing, and replacing explicitly irrelevant packed evidence makes room
for that group and its declared dependencies. This is evaluator-only
accounting. Any nonempty assembled historical evidence activates memory on
a strict no-memory case. A five-percentage-point paired activation change
is material. Character growth uses a 10% paired median threshold, with
a grouped 95% interval excluding zero and replication across families.
Zero-reference medians are reported as absolute changes. Association
growth is flagged when unique nonseed expansion exceeds the seed count and
contains explicitly irrelevant material. Budget saturation requires an
actual source omission. These definitions were fixed before seeing the new
policy outcomes.

### Candidate-generation audit

| Boundary | Frozen behavior | Checkpoint 2 behavior |
|---|---|---|
| Broad BM25 | 12 retained FTS5 matches, with one extra read for saturation. Lower raw scores rank earlier. | Same literal term construction and BM25 scoring. Enumerate every matching original source. Strength is `-bm25` and the relative signal divides by the query's best strength. |
| Anchors | At most two proposed capitalized phrases and four chronology-ranked hits per phrase. The legacy merge can reserve one slot. | Same phrase generator and literal FTS match. Enumerate all proposed phrases and their hits. Widening the phrase and hit inventory intentionally differs from the older capped path. A match expresses no identity claim. |
| Exact semantic scoring | CPU MiniLM, best span per source, vector blocks of 128, eight retained results. | Same vectors, cosine and winning-span tie order. Scan all spans in bounded batches and retain compact per-source score records for thresholding and diagnostics. No fixed shortlist. |
| Path merge | Shared seeds, anchor reservation, semantic substitution and protection or additive allowances according to the frozen policy. | Each path contributes every qualifying source. Interleave relative path ranks for packing order and deduplicate by source ID while preserving path, phrase, score, rank and span provenance. |
| Structural expansion | One neighbor on each side and up to two explicit replies, including the parent where available. | Retained. A supporting record can enter through expansion regardless of its direct score. |
| Persistent graph | Graph construction looks back four earlier messages in the conversation. Expansion considers eight ranked incident edges, with one hop and one extra unique record globally. | Retained for combined-with-graph only. Report the graph allowance and structural-limit signals separately from initial admission. |
| Budget and provenance | Two-seed production whole-bundle. The provenance-v1 benchmark packs under 6,000 serialized characters. | Use provenance-v1 under 6,000 and independently measure the same complete source set without a budget. Measure original serialization exactly, including UTF-8 bytes. Exact Gemma token counts remain unavailable. |

No principal candidate scan uses a limit. A bounded diagnostic call exposes
which paths were censored if explicitly limited. Principal receipts reject
censorship. Offline replay uses the existing guarded retrieval-only store.
The large-history replay can opt into exact record-size accounting inside
the same assembler. Whole-bundle and provenance-v1 decisions, omissions,
source text and final JSON were parity-tested against the reference
serialization route. The timing report identifies both execution modes.
On the same 25,000-message `pump-calibration` case and the same 16,668
seeds, reference combined-graph packing took 35.53 seconds wall and
17.34 seconds CPU. Exact sizing including its preparation took 1.65
seconds wall and 1.14 seconds CPU. The assembly objects were identical.
These timings are one paired measurement under concurrent benchmark load.
The tree/patio regression separately reverified required semantic
evidence at cosine 0.3014392853 using the unchanged MiniLM.

### Development sweep and principal rules

The deterministic training sweep had 198 cases. It used Set A development
families, including selected matched variants, and excluded the internal
validation fold. For each path, the frozen rule first minimizes the count
of required per-case groups lost relative to the lowest grid setting, then
minimizes admitted seed volume. This is a recall-first diagnostic rather
than a claim that low thresholds provide useful relevance separation.

| Path | Tested criteria | Frozen diagnostic | Development evidence |
|---|---|---|---|
| BM25 | Relative strength 0, .10, .25, .50, .75, 1 | 0, every FTS match | .10 lost 18 of the 543 directly covered groups and cut admitted seeds from 5,895 to 1,187. |
| Anchors | All literal matches, one conversation, one matching source | Exactly one matching source per phrase | The unique condition retained all three directly covered groups in the calibration sample. Seeds fell from 67 to 19. |
| Semantic | Best-span cosine 0, .20, .25, .30, .35, .40, .50, .60 | Nonnegative cosine | .20 lost 51 of the 613 directly covered groups and cut seeds from 32,106 to 5,404. .30 lost 115 groups. |

The principal configurations are `iteration8-independent-admission-v1`
with the suffixes `-bm25`, `-anchors`, `-semantic`, `-combined` and
`-combined-graph`. All five receive the same case input and the same
before/after packing comparison. Retain the strongest and closest-volume
frozen comparisons for each corpus. The archived lexical RUMBA and LUFY
receipts give counts for some baseline comparisons. Counts of zero or
complete coverage determine the corresponding identities. A targeted
lexical-only replay reconciled the remaining 253 policy records across
134 A queries against archived hit, size and source counts. The per-case
loss audit can therefore compare group identities for every fixed
reference in the primary provenance-v1 comparison.

### Reproduction and resumption

```powershell
$python = '.\.venv\Scripts\python.exe'
& $python -m llm_memory_lab.iteration8_checkpoint2 plan
& $python -m llm_memory_lab.iteration8_checkpoint2 sweep
& $python -m llm_memory_lab.iteration8_checkpoint2 freeze
& $python -m llm_memory_lab.iteration8_checkpoint2 principal --track synthetic
& $python -m llm_memory_lab.iteration8_checkpoint2 principal --track conversational
& $python -m llm_memory_lab.iteration8_checkpoint2 principal --track convomem
& $python -m llm_memory_lab.iteration8_checkpoint2 reconcile
& $python -m llm_memory_lab.iteration8_checkpoint2 report
```

An interrupted worker resumes by checking its case receipts and candidate
trace hashes. Run one worker per track. `--limit` bounds the number of new
cases in a manual batch. The report shows actual completed denominators.
Detailed per-case metrics, candidates and expansion provenance stay under
the ignored `outputs/iteration8/checkpoint2/` directory.

### Completed Set A population

| Track | Development cases | Internal validation cases | Completed cases |
|---|---:|---:|---:|
| Synthetic | 3,213 | 1,486 | 4,699 |
| RUMBA | 413 | 134 | 547 |
| LUFY | 199 | 145 | 344 |
| ConvoMem | 428 | 72 | 500 |
| Total | 4,253 | 1,837 | 6,090 |

Each case has five threshold policy results and both context conditions.
The 30,450 policy evaluations give 60,900 threshold policy-condition
results. Case and family denominators count each planned unit once. All
1,391 external questions retained their seven frozen comparators across
the three original sources. The external benchmark covers 763 evidence
conversations and 62 participants or personas across 56 connected source
components. No CP2 cases were added to the frozen population.

### Completed synthetic stress tests

All 4,699 planned synthetic instances finished. They include 1,818 base
questions, 1,200 similar-distractor variants, 1,188 unrelated-distractor
variants, 253 history-growth variants and 240 paraphrases. The base inventory
retains 296 related arithmetic instances under their original eligibility
rules. They contribute to instance-level replay and stay outside the count
of 1,522 distinct eligible families. All 300 similar and 297 applicable
unrelated sweeps completed all four planned densities, at 10, 50, 100 and
500 distractors per family. All 101 nested families completed both 250 and
2,500 messages. Fifty-one also completed the 25,000-message condition.

For combined-graph admission, 56 of 300 families at 500 similar distractors
lost 69 groups that were packed in the corresponding base case. All 69
had an irrelevant-evidence exchange witness. All 300 saturated the budget
at 500 similar distractors, up from one base case. At 500 unrelated
distractors, 24 of 297 families lost one required group each, with the same
kind of witness. Two hundred ninety-three saturated the budget, up from zero
base cases. At 2,500 and 25,000 messages the matched growth conditions lost
zero groups relative to 250 messages. Every growth control already had a
packing omission at 250 messages. This distinguishes prior saturation from
the new losses in the distractor sweeps. The first paraphrase of each of
the 239 applicable families lost zero packed groups under combined-graph.

`pump-calibration` shows both outcomes with the same single required group.
The 250- and 25,000-message histories both packed 24 sources in 5,819
characters and retained the group. Unrestricted serialization grew from
58,679 to 5,833,679 characters. With 500 similar distractors, unrestricted
retrieval still found the group, while the 5,854-character packed result
contained 22 explicitly irrelevant sources and omitted the group. The
exchange witness verified that the evidence could fit.

### Evidence coverage and regressions

Each threshold entry gives packed hits followed by unrestricted hits from
the same source set. Synthetic hits count independent required groups.
RUMBA counts annotated sessions. LUFY and ConvoMem count annotated original
turns. The table uses case-level sums, including correlated variants.

| Policy | Synthetic / 20,599 | RUMBA / 803 | LUFY / 360 | ConvoMem / 685 |
|---|---:|---:|---:|---:|
| Threshold BM25 | 20,435 / 20,584 | 621 / 737 | 282 / 358 | 528 / 655 |
| Threshold anchors | 1 / 3 | 12 / 12 | 13 / 13 | 23 / 23 |
| Threshold semantic | 17,934 / 20,599 | 739 / 803 | 270 / 360 | 593 / 685 |
| Independent combined | 20,269 / 20,599 | 716 / 803 | 306 / 360 | 583 / 685 |
| Independent combined with graph | 20,269 / 20,599 | 716 / 803 | 306 / 360 | 583 / 685 |
| Frozen BM25 2 | 13,819 | 466 | 275 | 351 |
| Frozen BM25 4 | 17,781 | 557 | 307 | 456 |
| Frozen BM25 6 | 19,353 | 584 | 325 | 502 |
| Frozen Graph 4 | 17,781 | 557 | 307 | 456 |
| Frozen Combined | 13,669 | 508 | 236 | 347 |
| Frozen BM25-protected Combined | 13,669 | 500 | 250 | 337 |
| Frozen Additive 2+2 | 15,650 | 557 | 307 | 411 |
| Production BM25 2, whole-bundle | 13,818 | 448 | 275 | 351 |

BM25 6 was the strongest frozen reference and the closest in median
packed context across all four tracks. Its median packed context was
2,049, 5,850, 4,437 and 5,122 characters in table order. Only the RUMBA
comparison was within 10% of combined-graph's median. Threshold BM25
and frozen BM25 6 used the same synthetic median of 2,049 characters,
with 20,435 and 19,353 packed hits respectively. Unrestricted results
diagnose assembly loss and use a different context allowance from
the frozen references.

| Corpus | BM25 6 misses | Newly recovered by combined-graph | Newly lost by combined-graph | All combined-graph misses |
|---|---:|---:|---:|---:|
| Synthetic | 1,246 | 1,158 | 242 | 330 |
| RUMBA | 219 | 135 | 3 | 87 |
| LUFY | 35 | 16 | 35 | 54 |
| ConvoMem | 183 | 99 | 18 | 102 |

Every combined-graph group and external annotation was reached before
packing. Synthetic misses comprised 328 packing losses with an explicit
irrelevance exchange witness and two groups in the single gold-overflow
case. All 242 synthetic regressions relative to BM25 6 had a witness.
The other three corpora's losses occurred during packing. External
relevance annotations support the loss stage, with no basis for labelling
all other dialogue irrelevant. Threshold BM25 missed 15 synthetic groups
before packing because neither discovery nor expansion reached them.
The anchor policy had both discovery and admission failures. On RUMBA it
failed to discover or reach 643 annotated sessions and rejected matches
for another 148. No principal scan was censored. The per-case audit retains
every lost and recovered evidence identity for each frozen comparator.

### Grouped internal validation

| Corpus | Held-out cases / clusters | Combined-graph packed / unrestricted | Frozen BM25 6 | Paired difference per case with 95% grouped interval |
|---|---:|---:|---:|---:|
| Synthetic | 1,486 / 4 | 6,785 / 6,867 | 6,440 | +0.232 [0.000, 0.249] |
| RUMBA | 134 / 6 | 179 / 197 | 147 | +0.239 [0.155, 0.347] |
| LUFY | 145 / 5 | 132 / 147 | 136 | −0.028 [−0.049, −0.007] |
| ConvoMem | 72 / 3 | 81 / 93 | 66 | +0.208 [0.045, 0.345] |

Intervals resample the paired cluster sums within each source. The
synthetic interval includes zero, and LUFY regressed in the held-out fold.
Small cluster counts, shared synthetic templates and incomplete external
relevance labels limit generalization. `report.json` records the paired
intervals against all seven references and results for 31 synthetic
clusters and each applicable conversation, participant and archetype.

### Admission score behavior

The 198-case development probe yielded the following original-source
candidate distributions. Observations here are descriptive and correlated.

| Signal and annotation | Candidates | Min | Median | P95 | Max |
|---|---:|---:|---:|---:|---:|
| Raw FTS5 BM25, necessary | 544 | −39.70 | −1.637 | −0.00000392 | −0.00000087 |
| Raw FTS5 BM25, explicitly irrelevant | 5,350 | −17.05 | −0.00000582 | −0.00000300 | −0.00000097 |
| MiniLM cosine, necessary | 617 | −0.0449 | 0.4543 | 0.6583 | 0.8128 |
| MiniLM cosine, explicitly irrelevant | 39,354 | −0.0382 | 0.0911 | 0.5088 | 0.7704 |
| MiniLM cosine, optional | 4 | 0.1446 | 0.1578 | 0.3978 | 0.4398 |
| MiniLM cosine, unlabelled | 4 | 0.0795 | 0.2531 | 0.3119 | 0.3119 |

Lower raw FTS5 BM25 ranks earlier. Negated BM25 strength had a median
query-relative ratio of 0.801 for necessary matches and about 0.000001
for irrelevant matches, while both classes reached 1.0. Median coverage
of distinctive query terms was one third in both groups. In the 45
matched 250-to-25,000 pairs with a necessary BM25 match at both sizes, the
median strongest necessary raw score shifted from −15.66 to −32.32.
Adding 500 similar distractors shifted this median from −1.11 to −13.13
across 290 matched pairs. Corpus-dependent scores change even when the
question and necessary sources are fixed. The paired median best necessary
cosine change was zero in both tests. In the 239 first-paraphrase pairs,
the median paired change in best necessary cosine was −0.049.

An explicitly irrelevant match scored at least as strongly as a necessary
match on 179 of 571 comparable held-out synthetic BM25 cases and 609 of
1,010 comparable semantic cases. This is within-query overlap. A cutoff
that preserves the necessary match in those queries also admits some
irrelevant matches. The lowest semantic grid cutoff left one held-out
group without a directly admitted source. Expansion recovered it. Some
necessary development sources had negative cosine. The nonnegative rule
is a permissive diagnostic boundary with no claim of universal coverage.

Anchors match literal phrases and use chronological rank. All three
necessary development matches ranked first, and the median rank of the
176 explicitly irrelevant matches was also first. Median relative history
positions were 0.67 and 0.75 respectively. The development sample gave
few necessary anchor hits. In held-out synthetic cases the `all` and
`episode` rules admitted 180 sources each. The `unique` rule admitted 45.
Every admitted source in this slice was explicitly irrelevant. A single
conversation may contain several episodes sharing a name. Neither a
chronological position nor literal uniqueness establishes identity.
In held-out RUMBA, `all`, `episode` and `unique` admitted 322, 55 and
10 sources and directly covered 27, 11 and one annotated session,
respectively. In LUFY, restricting a phrase to one conversation left
all 3,609 literal hits. Restricting it to one source left 12 hits and
reduced covered turns from 33 to six.

| Held-out synthetic sensitivity | Direct groups covered | Admitted seeds | Explicitly irrelevant seeds |
|---|---:|---:|---:|
| BM25 0 | 6,265 | 75,566 | 69,301 |
| BM25 .10 | 6,089 | 14,988 | 8,899 |
| BM25 .25 | 5,855 | 7,998 | 2,143 |
| Semantic 0 | 6,866 | 474,875 | 468,009 |
| Semantic .20 | 6,570 | 91,066 | 84,496 |
| Semantic .30 | 6,245 | 71,151 | 64,906 |

At cosine .20, direct coverage fell from 3,316 to 3,173 on
`flood_response` and from 3,550 to 3,397 on `mural_recovery`. The 54
`shift` questions required no memory and retained all 162 semantic seeds
at both thresholds. The complete threshold grid and its cluster-level
results are in `direct_admission_sensitivity` and
`heldout_cluster_sensitivity` in `report.json`.

### Context volume, unnecessary activation and expansion

| Combined-graph track | Packed chars median / P95 / P99 | Unrestricted chars median / P95 / P99 | Median packed / unrestricted sources | Cases with omissions |
|---|---:|---:|---:|---:|
| Synthetic | 4,357 / 5,983 / 5,998 | 4,360 / 163,774 / 5,562,859 | 14 / 14 | 2,118 of 4,699 |
| RUMBA | 5,941 / 5,998 / 6,000 | 385,333 / 494,566 / 643,312 | 9 / 405 | 547 of 547 |
| LUFY | 5,934 / 5,995 / 6,000 | 16,284 / 35,078 / 39,916 | 18 / 54 | 344 of 344 |
| ConvoMem | 5,956 / 5,997 / 6,000 | 48,809 / 61,341 / 70,184 | 17 / 154 | 500 of 500 |

Exact UTF-8 byte counts are recorded. The RUMBA medians were 5,951
packed bytes and 388,454 unrestricted bytes. Exact Gemma token counts
remain unavailable. Synthetic constrained context models the number of
required groups poorly. The median was 4,034 characters with one group,
5,693 with two, 5,683 with three and 5,796 with twelve. The similar-name
archetype regressed from 3,261 of 3,315 groups with BM25 6 to 3,120 with
combined-graph. The correction archetype gained overall, from 4,246 to
4,558 of 4,611, with 53 witnessed packing losses. Historical-reason
questions lost 48 groups during packing despite full pre-packing recall.
Repeated and similar records can consume space needed for qualifications.
This replay supplies no temporal validity or staleness estimate.

Matched 500-distractor conditions added a median 500 seeds. Similar and
unrelated sweeps grew packed context by 4,216 and 4,199 characters,
respectively. Both exceeded the predefined 10% criterion. Clustered
95% intervals for the mean increase were [3,953, 4,098] and
[3,901, 4,057] characters. The median explicit irrelevant increases
were 4,203 and 4,180 packed characters, with grouped mean intervals
[4,006, 4,143] and [3,901, 4,064]. Their base medians were zero so the
protocol reports absolute changes. Similar densities 10, 50, 100 and
500 had paired net losses of 20, 78, 69 and 69 groups. At density 500,
the grouped mean difference per family was −0.230 [−0.293, −0.181]
for similar distractors and −0.081 [−0.105, −0.058] for unrelated ones.
From 250 to 2,500 messages the
median unrestricted increase was 500,622 characters. From 250 to
25,000 it was 5,506,872, with 24,750 additional seeds and 5,482,122
additional explicitly irrelevant pre-packing characters at the median.
Packed medians stayed flat in both growth comparisons.

BM25-only, semantic-only and both hybrid policies activated historical
evidence in all 333 strict no-memory families, as did the frozen policies
and the production reference. Anchor-only activated 300 of 333 (90.1%).
Its other 33 cases returned empty evidence. Unrestricted activation
matched constrained activation. Combined-graph packed a median four
sources and 2,054 characters, with P95 2,240 and P99 2,275 characters.
BM25 and semantic each activated in isolation. Combined-graph expansion
added zero unique records on this strict subset. On the anchor-only route,
expansion added a median two unique records.

Across the synthetic track, combined-graph recorded 219,964 BM25,
303 anchor and 1,768,985 semantic admissions. Deduplication reduced
1,989,252 path contributions to 1,768,985 unique seed occurrences.
Semantic-exclusive seeds covered 1,633 per-case required groups. The
3,053,066 expansion links added 196,769 unique nonseed occurrences and
reached 37 required groups absent from the seed set. Of the unique
nonseed occurrences, 196,732 were explicitly irrelevant. Only six
synthetic cases triggered the predefined association growth flag.
The dominant driver was direct permissive admission. The existing graph
allowance reached its limit on 220 RUMBA, five LUFY and 127 ConvoMem
queries. Adding graph expansion yielded the same aggregate hit counts
as independent combined. The report retains source counts, duplicate
links, origins, dependencies and per-query omissions.

### Resource measurements

The interval from protocol creation through the last principal receipt was
approximately 48 min 26 s. Independent replay workers overlapped. All
memory processing ran on CPU, with zero answering inference. Windows
recorded the following process working sets and private committed memory.

| Worker | New cases | Wall seconds | CPU seconds | Peak working set MB | End working set MB | End private MB |
|---|---:|---:|---:|---:|---:|---:|
| Development sweep | 198 | 15.67 | 5.67 | 177.30 | 132.36 | 209.20 |
| Synthetic resumed | 4,549 | 2,391.65 | 1,687.47 | 251.53 | 235.04 | 312.22 |
| RUMBA and LUFY | 891 | 2,856.18 | 3,303.42 | 215.78 | 144.61 | 221.44 |
| ConvoMem | 500 | 1,841.13 | 2,250.72 | 206.93 | 143.18 | 219.85 |

The initial synthetic worker checkpointed the other 150 cases before the
timed exact-size replay resumed. Its last sampled OS peak was 241.05 MB.
The resumed worker exceeded the 250 MB working-set target by 1.53 MB and
stayed below the 500 MB hard ceiling. End working sets are warm process
measurements after replay. Private commitment is a separate measurement.
These are per-worker offline measurements. Each worker contains its own
Python process, SQLite, the model and vector batches. Concurrent workers
represent independent replays. OS peaks include transient allocations,
whose individual costs were not separately instrumented.

| Combined-graph timing cohort | Cases | Retrieval ms median / P95 / P99 | Preparation ms median / P95 / P99 | Five-policy evaluator ms median / P95 / P99 |
|---|---:|---:|---:|---:|
| Synthetic exact sizing, under 25,000 messages | 4,500 | 14.5 / 62.4 / 215.7 | 39.2 / 160.3 / 307.3 | 33.3 / 393.0 / 1,378.1 |
| Synthetic exact sizing, 25,000 messages | 49 | 2,373.8 / 3,096.7 / 3,341.0 | 7,712.1 / 8,815.0 / 10,524.3 | 16,042.7 / 21,178.5 / 21,954.8 |
| RUMBA and LUFY | 891 | 138.5 / 358.2 / 505.5 | 0.2 / 1,860.9 / 80,238.7 | 503.1 / 1,262.4 / 1,629.4 |
| ConvoMem | 500 | 134.6 / 207.0 / 252.6 | 3,034.1 / 5,810.7 / 6,818.2 | 442.7 / 667.2 / 854.6 |

Retrieval here sums path enumeration, shared admission, merge, expansion
and constrained assembly. The five-policy evaluator also performs
annotation scoring, unrestricted sizing and trace preparation. Worker
wall time includes receipt IO and other harness work. Conversational
preparation covers incremental store updates. The first question of a
conversation may incur a large replay. The resource report retains CPU
and wall distributions by phase and distinguishes the reference and
exact sizing runs. At 25,000 messages with exact sizing, median combined
enumeration was 405 ms wall and 297 ms CPU. The median semantic search
was 376 ms, admission 19 ms, merge 54 ms, expansion 923 ms, unrestricted
sizing 679 ms and packing 939 ms. Median preparation was 3,641 ms CPU.
These timings reflect shared candidate enumeration and structural
bundle reuse under offline benchmark load. They provide no live-serving
latency guarantee.

The principal receipts use 50,453,764 bytes and compressed candidate
traces use 199,048,664 bytes. `report.json` and `case-diagnostics.jsonl`
use another 58,492,404 bytes. Prepared stores are temporary. Trace
sequences resolve to the pinned original histories for query-term and
context-cost diagnostics, with evaluation annotations kept separately.

### Regression and repository verification

All 74 tests passed, including the original 69 and five focused tests for
independent path admission, enumeration, guard behavior, exact sizing and
report accounting. Ruff lint and format checks, `pip check`, and
`git diff --check` passed. Git found zero tracked ignored files, zero
tracked paths under `datasets/`, `outputs/` or `data/`, and zero unignored
dataset files. The actual threshold criteria, compressed candidate traces,
model cache and local configuration matched the existing ignore rules.
Git status reported access warnings for two ignored Checkpoint 1 scratch
directories. All 5,406 Set B ciphertext hashes and opaque receipt fields
were reverified against the unchanged sealed inventory digest. No sealed
payload was decrypted. The production two-seed BM25 and whole-bundle path
continues using its existing serialization route.

### Checkpoint 2 decision

| Completion requirement | Status | Evidence |
|---|---|---|
| Full Set A coverage under the frozen plan | PASS | Verified every planned case identity and all 6,090 compressed trace SHA-256 hashes. All 30,450 policy runs include the two context conditions. Zero missing, failed or newly excluded planned cases. |
| Path-specific criteria and enumeration audit | PASS | All 198 calibration receipts reverified. The criterion receipt SHA-256 is `60b64231170392201a0a5db20c218c2dc0a26a13b2601a94390f9898d766130a`. Principal scans had zero censored paths. |
| Grouped internal validation and controlled comparisons | PASS | All 1,837 held-out A cases completed. Both conditions and every frozen comparator are in the report. |
| Crowding tests and failure-stage attribution | PASS | All 300 matched similar families and 297 applicable unrelated families completed. The witnessed losses and the independent gold-capacity diagnostic quantify avoidable crowding. |
| Resource measurement and ceiling | PASS | Timing, CPU, storage, private bytes and OS working sets recorded. Highest measured peak was 251.53 MB against the 500 MB ceiling. |
| 250 MB engineering adoption target | MISSED | The resumed synthetic worker exceeded the target. |
| Production preservation, Set B sealing and offline execution | PASS | Two-seed BM25 with whole-bundle assembly remains the default. The sealed inventory verified against the Checkpoint 1 digest. All replays stayed offline. |
| Regression checks and repository hygiene | PASS | 74 tests and the requested checks passed. No files were staged, committed or pushed. |

**Checkpoint 2 is complete.** Independent admission recovered every
annotated group or source before packing with the combined policies.
The permissive inputs saturated the constrained context and caused
repeatable evidence losses, including a held-out LUFY regression.
Raising single-path thresholds reduced candidate volume and lost necessary
evidence in both development and held-out groups. These results warrant
investigating a secondary evidence filter in a separately authorized
checkpoint. The current thresholds remain experimental. No run blockers
remain. Set B stays sealed, and work stops at Checkpoint 2.

## Checkpoint 3 — final evidence filtering

### Verified starting point

The verification matched all 6,090 A receipt identities and trace hashes
to the Checkpoint 2 protocol and checked every trace's uncensored status
and all seven frozen comparator records. The initial rule admitted all
literal BM25 matches at relative strength 0, anchors with exactly one
matching source per phrase, and best-span MiniLM cosine at or above 0.
The primary pipeline used all three paths, existing structural and graph
expansion, original-source deduplication and 6,000-character provenance-v1
assembly. The table counts history positions across cases, including
repeated histories across matched variants.

| Corpus | History positions | BM25 seeds | Anchor seeds | Semantic seeds | Unique seeds | Expanded original sources |
|---|---:|---:|---:|---:|---:|---:|
| Synthetic | 1,969,243 | 219,964 (11.17%) | 303 (0.02%) | 1,768,985 (89.83%) | 1,768,985 | 1,965,754 (99.82%) |
| RUMBA | 256,208 | 43,766 (17.08%) | 33 (0.01%) | 194,248 (75.82%) | 202,911 | 242,944 (94.82%) |
| LUFY | 22,068 | 11,017 (49.92%) | 22 (0.10%) | 20,419 (92.53%) | 20,667 | 22,036 (99.85%) |
| ConvoMem | 77,514 | 24,239 (31.27%) | 31 (0.04%) | 64,860 (83.68%) | 67,546 | 76,132 (98.22%) |

Full pre-packing coverage followed broad admission and expansion. All 330
synthetic misses occurred in packing. The verified split is 328 witnessed
avoidable losses and two misses on the one development case whose gold
evidence exceeded capacity. Against frozen BM25 6, combined-graph packed
1,158 newly recovered and 242 newly omitted synthetic groups. LUFY's
existing 145-question internal fold spans five source clusters. It reached
all 147 annotated turns before packing, retained 132, and trailed BM25 6's
136. Across all 344 LUFY questions, its 54 omissions were assembly losses.
These folds are previously exposed Set A cohorts. They provide developmental
evidence. All 5,406 Set B opaque receipts and ciphertext hashes verified
against the Checkpoint 1 sealed inventory digest, without decryption.

### Frozen design and discovery procedure

The Checkpoint 3 protocol was written before oracle or filter replay. Its
SHA-256 is `43a93339ef2f1f81cc582dd45ae1911c5ff7ab48f7408a499ee9659661afcb7d`.
It pins the Checkpoint 2 protocol, exact criteria and final report. It
retains the grouped folds, all 6,090 case identities and the existing
crowding definitions. The discovery cohort includes the 198 deterministic
synthetic development cases and up to three questions from each eligible
development source component within an external track. The total is
324 development cases, including 75 RUMBA and LUFY questions and 51
ConvoMem questions. Gold labels enter evaluator scoring only.

The replay reconstructs ordered bundles from each checked candidate trace
and original history. It checks source identity, thread, reply link and
text length against the pinned history. Filtering supplies an original-ID
mask to the same assembler. Accepted seeds and links retain their prior
order. An expansion-only record can survive even if its original carrier
seed fails the filter. The allowed sources alone participate in the existing
explicit-reply grouping and context budget. The unfiltered replay must
match exact source IDs, group IDs, characters, UTF-8 bytes and omissions
from Checkpoint 2 before either comparison runs.

The evaluator-only diagnostic removes explicitly irrelevant sources. It
preserves optional and unlabelled records, including all unlabelled
external dialogue. It raises synthetic packed coverage from 20,269 to
20,597 of 20,599 groups, restores all 56 original similar-500 crowding
families, and takes strict activation from 333 to zero. The two remaining
synthetic misses are in the gold-capacity case. External labels identify
supporting turns or sessions, so the diagnostic leaves their context and
coverage intact. These are oracle opportunity figures.

The exploratory grid covered BM25 relative strength (.10, .25, .50),
cosine (.10, .20, .30, .40), distance below the query's strongest cosine
(.40, .25, .15), at least two admitted paths, literal query-term coverage
(.15, .30, .60), and the union of a BM25 relative and cosine cutoff (.10,
.20, .30). Each was evaluated independently and with closure over existing
explicit reply components. The probe also recorded literal anchors, direct
versus expansion-only provenance, incoming link counts and existing reply
roles. The experiment used linear passes over sources and links. Position,
speaker, source length and repeated body text had no rejection rules.

The frozen ranking is lexicographic by synthetic pre-packing group loss,
broken annotated dependencies, external pre-packing annotation loss,
newly lost packed groups, witnessed recovery and explicit irrelevant
character reduction. Meaningful volume and activation changes use the
previous 10% and five-percentage-point criteria. Every tested rule lost
synthetic groups in development. The least-loss nontrivial diagnostic is
`iteration8-final-evidence-probe-v1`, with either relative BM25 or cosine
at least .10 followed by explicit-reply closure. It lost eight synthetic
groups in development and broke zero pre-packing annotated dependencies.
We froze that diagnostic for the complete comparison under the same rule.
It already fails the recall condition for adoption.

### Reproduction and resumption

```powershell
$python = '.\.venv\Scripts\python.exe'
& $python -m llm_memory_lab.iteration8_checkpoint3 plan
foreach ($track in 'synthetic', 'conversational', 'convomem') {
    & $python -m llm_memory_lab.iteration8_checkpoint3 opportunity --track $track
}
foreach ($track in 'synthetic', 'conversational', 'convomem') {
    & $python -m llm_memory_lab.iteration8_checkpoint3 probe --track $track
}
& $python -m llm_memory_lab.iteration8_checkpoint3 select
foreach ($track in 'synthetic', 'conversational', 'convomem') {
    & $python -m llm_memory_lab.iteration8_checkpoint3 principal --track $track
}
& $python -m llm_memory_lab.iteration8_checkpoint3 parity
& $python -m llm_memory_lab.iteration8_checkpoint3 profile
& $python -m llm_memory_lab.iteration8_checkpoint3 report
```

Reissue the interrupted mode and track to resume validated receipts. A
manual `--limit` limits new cases in a batch. The `profile` command replays
the Checkpoint 2 five-policy evaluator in a fresh process, separately from
the main trace-based comparisons. New artifacts are under the ignored
`outputs/iteration8/checkpoint3/` directory.

### Crowding diagnosis and score sensitivity

The diagnostic inspected the original 56 similar-500 failures and the 244
successful controls, including source IDs, ranks, original expansion links,
serialized costs and actual assembler decisions. In the failures, 584 of
615 explicitly irrelevant packed occurrences were appended distractors. In
the controls, 3,221 of 3,249 were appended distractors. All of these packed
irrelevant occurrences entered as direct seeds on both BM25 and semantic
paths. The paired fixture distractors repeat similar-looking statements
about other venues or attributes. They are distinct original occurrences.
All 69 originally lost groups had a budget-exclusion decision and an
irrelevance exchange witness. The irrelevant records received seed-exchange
priority in both failed and successful conditions. Rank, whole reply-group
cost and remaining space explain the observed exclusions. Agreement on the
same distractor offered no protection against crowding.

In the synthetic pilot, necessary and explicitly irrelevant sources had
median cosines of .45 and .09. Their P95 values were .66 and .51, with
substantial overlap. Median path agreement was two and one respectively,
but both classes reached three. Median literal coverage was .27 and zero,
while both classes reached .83. Median incoming link counts were two and
one. Direct admission was the median in both groups. The broad overlap and
the variation by family matter more than the candidate count. Probe reports
separate annotated external records from unlabelled dialogue. They also
preserve the feature histograms and per-archetype rule summaries.

| Development probe, with reply closure | Synthetic groups rejected before packing | External units rejected before packing | Synthetic irrelevant characters removed before packing |
|---|---:|---:|---:|
| BM25 relative .10 | 58 | 17 | 9,044,557 |
| Cosine .10 | 9 | 0 | 5,675,391 |
| Cosine .20 | 38 | 10 | 7,721,449 |
| Cosine .30 | 89 | 34 | 8,228,444 |
| At most .40 below best cosine | 14 | 7 | 7,846,697 |
| At least two admitting paths | 45 | 14 | 7,532,041 |
| Literal coverage .15 | 49 | 35 | 7,572,559 |
| Either cutoff .10 | 8 | 0 | 5,675,391 |
| Either cutoff .20 | 29 | 3 | 7,721,199 |
| Either cutoff .30 | 42 | 13 | 8,225,688 |

At .10 the source-only union lost 11 synthetic groups and broke three
annotated dependencies before packing. Existing reply closure reduced
that to eight group losses and zero broken dependencies. It preserved
the annotated proposal exchanges in the full run. It left other weakly
scored records exposed. Of the 199 full-run synthetic group omissions,
197 were from the similar-name archetype and two from starter cases.
There was one annotated missing source per group. Of these, 198 had no
BM25 match. Cosines ranged from −.0723 to .0997 with median .0591.
Thirty-five were negative and 164 were nonnegative but below .10.
The correction, proposal and historical-reason archetypes had zero new
synthetic group omissions. The negative result comes from real failures
on weak references, even where the filtered exchange boundary is intact.

### Complete principal comparison

| Corpus | Cases | Unrestricted hits, initial → filtered | Packed hits, initial → filtered | Newly lost / recovered packed units | Complete packed evidence cases, initial → filtered |
|---|---:|---:|---:|---:|---:|
| Synthetic required groups | 4,699 | 20,599 → 20,400 | 20,269 → 20,136 | 133 / 0 | 3,781 → 3,649 of 4,070 |
| RUMBA annotated sessions | 547 | 803 → 802 | 716 → 716 | 0 / 0 | 476 → 476 of 547 |
| LUFY annotated original turns | 344 | 360 → 352 | 306 → 307 | 0 / 1 | 296 → 297 of 344 |
| ConvoMem annotated original turns | 500 | 685 → 678 | 583 → 583 | 0 / 0 | 404 → 404 of 500 |

All 4,699 synthetic cases include the original 1,522 eligible families,
333 distinct strict families, 300 completed similar distractor sweeps,
297 applicable unrelated sweeps, 101 complete nested histories and
51 cases at 25,000 messages. Completed external coverage was 1,391 across
three sources. Each case has an exact unfiltered, oracle and diagnostic
result. The full filtered synthetic run rejected 825,754 explicitly
irrelevant occurrences and 184,216,288 record characters before packing.
It removed no optional useful source and one unlabelled source. It
introduced no broken annotated dependency or new packing exchange
witness. From the 328 original packing witnesses, 262 remained. The
other 66 became filter-stage losses. The two genuine capacity losses
remained after packing. No evidence-bearing query returned an empty
unrestricted set. For external omissions, `losses-and-recoveries.json`
records the exact case and annotation identities. Removed unlabelled
external sources have no inferred relevance class.

The archived provenance-v1 results for BM25 2, 4, 6 and the four graph
and hybrid references remain in `report.json`. BM25 6 packed 19,353,
584, 325 and 502 units in table order. Its median packed size was
2,049, 5,850, 4,437 and 5,122 characters. RUMBA's reference is closely
volume-matched to the 5,938-character filtered result. The same-budget
admission-only controls add context. Synthetic threshold BM25 packed
20,435 of 20,599 at a 2,049-character median. Semantic-only packed 739
RUMBA sessions and 593 ConvoMem turns at medians of 5,924 and 5,955.
LUFY threshold BM25 packed 282 turns at a 5,939-character median.
These controls use the existing styles of initial admission and the
same context budget. The primary effect is the paired comparison against
the identical initial combined-graph pipeline with the filter disabled.

| Existing internal developmental fold | Cases / clusters | Before/after unrestricted | Before/after packed | Paired packed difference per case, 95% grouped interval |
|---|---:|---:|---:|---:|
| Synthetic | 1,486 / 4 | 6,867 / 6,826 | 6,785 / 6,758 | −0.018 [−0.026, 0.000] |
| RUMBA | 134 / 6 | 197 / 197 | 179 / 179 | 0 [0, 0] |
| LUFY | 145 / 5 | 147 / 145 | 132 / 132 | 0 [0, 0] |
| ConvoMem | 72 / 3 | 93 / 93 | 81 / 81 | 0 [0, 0] |

The LUFY fold remained four packed turns behind BM25 6. The one packed
gain on the full corpus was outside that fold. Grouped intervals
resample paired source clusters and retain the family-level dependence.
With four synthetic validation clusters and only three ConvoMem clusters,
the intervals offer limited evidence about generalization. Full artifact
tables retain per-family, archetype, conversation and participant results.
Session hits and turn hits measure annotation coverage. They do not
establish answer sufficiency or ordinary precision.

### Matched effects, activation and context volume

| Synthetic stress | Pairs | Families with fewer packed groups than their matched control, initial → filtered | Median filtered unrestricted character increase over control | Median filtered packed character increase over control |
|---|---:|---:|---:|---:|
| 10 similar distractors | 300 | 19 → 19 | 3,218 | 3,218 |
| 50 similar distractors | 300 | 65 → 63 | 16,098 | 4,218 |
| 100 similar distractors | 300 | 56 → 54 | 32,200 | 4,216 |
| 500 similar distractors | 300 | 56 → 54 | 161,000 | 4,216 |
| 500 unrelated distractors | 297 | 24 → 13 | 54,875 | 4,140 |
| 250 to 2,500 messages | 101 | 0 → 0 | 246,939 | 0 |
| 250 to 25,000 messages | 51 | 0 → 0 | 2,716,532 | 0 |

The labelled oracle restored all 56 original similar-500 families. The
rule restored zero. Of their 69 missed groups, 66 remained witnessed
packing losses and three became pre-packing losses. A smaller count of
families with a matched packing decline can therefore coexist with zero
recovery and worse recall overall. Admission retained the distracting
records that both ranking paths scored most strongly. The rule reduced
the unrestricted median growth at 25,000 messages from 5,506,872 to
2,716,532 characters, while constrained medians stayed saturated. Unique
synthetic nonseed occurrences fell from 196,769 to two. Only the two reply
partners survived without their own initial seed membership. The large
unrestricted reduction did little to repair the cases where packing
already favored the wrong seeds.

Strict no-memory activation remained **333 of 333**. Median strict packed
size stayed four sources and 2,054 characters. The rule dropped one
strict irrelevant record across the entire stratum. In a separate
shared-history diagnostic on the four-message `pump-calibration` history,
the existing self-contained bicycle-pump question retained three sources
in 1,077 characters after filtering, down from four in 1,321. The original
memory-seeking question retained all four sources and its required group
at 1,279 characters. This paired diagnostic is outside the frozen case
counts. The rule has an empty-set outcome, as tested, and it did not
produce one for the strict questions.

| Corpus | Packed chars initial median → filtered median / P95 / P99 | Unrestricted chars initial median → filtered median / P95 / P99 |
|---|---:|---:|
| Synthetic | 4,357 → 3,796 / 5,980 / 5,998 | 4,360 → 3,798 / 163,047 / 557,170 |
| RUMBA | 5,941 → 5,938 / 5,998 / 6,000 | 385,333 → 160,576 / 308,482 / 433,723 |
| LUFY | 5,934 → 5,937 / 5,995 / 5,999 | 16,284 → 11,830 / 27,084 / 32,469 |
| ConvoMem | 5,956 → 5,947 / 5,997 / 6,000 | 48,809 → 29,589 / 47,826 / 52,732 |

The median paired synthetic packed character and irrelevant-character
reductions were both zero. Mean paired packed context fell 285 characters
with a grouped 95% interval from 72 to 526 characters of reduction. Mean
packed irrelevant characters fell by 277, with grouped interval [66, 517].
For the existing synthetic validation fold, the latter interval was
[0, 772]. This result misses the predefined meaningful paired reduction
criterion. The detailed report tracks exact bytes and all source counts.
Exact Gemma-compatible token counts remain unavailable.

### Runtime, RAM and trace verification

From protocol creation to the last principal receipt was about 8 min
50 s. The three tracks ran concurrently. The synthetic oracle worker
reported 149.7 seconds wall, 77.9 seconds CPU and a 142.53 MB working-set
peak. The 198-case synthetic probe took 17.7 seconds wall and 15.1
seconds CPU, with a 118.05 MB peak. Trace-based principal workers measured
the following. These workers reconstructed the histories and applied the
filter and assembler to saved retrieval data.

| Principal replay | Wall seconds | CPU seconds | Peak working set MB | End working set MB | End private MB |
|---|---:|---:|---:|---:|---:|
| Synthetic | 220.54 | 133.70 | 144.47 | 73.88 | 65.45 |
| RUMBA and LUFY | 44.15 | 34.23 | 58.38 | 50.65 | 42.82 |
| ConvoMem | 19.70 | 15.66 | 109.49 | 55.72 | 47.18 |

Seven fresh CPU engine replays verified exact seed order and provenance,
expansion links, original source IDs, retained IDs, packed IDs and
evaluation outcomes. They covered 250, 2,500 and 25,000 messages,
the similar-500 stress case and each external source. For one nested
family the fresh wall times were as follows. Total retrieval includes
enumeration, admission, expansion, deduplication, features, selection,
serialized-size preparation and assembly.

| History | Serial preparation ms | Retrieval ms | Feature computation ms | Filter ms | Assembly ms |
|---|---:|---:|---:|---:|---:|
| 250 | 217.86 | 89.06 | 0.52 | 0.16 | 5.38 |
| 2,500 | 300.78 | 527.23 | 6.63 | 1.19 | 49.86 |
| 25,000 | 6,946.06 | 2,860.90 | 28.89 | 3.56 | 213.37 |
| 504, similar distractors | 147.28 | 80.17 | 0.44 | 2.86 | 5.59 |

At 25,000 messages on the fresh pass, the preparation CPU time was
3,343.75 ms. Enumeration took 214 ms wall, expansion 2,094 ms,
deduplication 34 ms and serialized-size preparation 250 ms. The
selection uses linear scans and explicit-link traversal with no
candidate-to-candidate comparisons. Across the 4,699 synthetic trace
replays, feature computation median, P95 and P99 were .038, 1.158 and
20.093 ms. Filter times were .011, .339 and 2.985 ms. Individual
temporary allocations were measured only through their footprint at
process boundaries. CPU timer resolution is coarse for the smallest
phases.

The 25,000-message fresh replay reached a working-set peak of 195.32 MB
through filtered assembly and evaluator scoring. The separate trace
parity audit, which holds reconstructed engine and archived objects
together, raised the process peak to 248.89 MB and private commitment
to 314.61 MB. These figures include filter allocations. The warm sample
before the large run was 130.91 MB working set. The earlier Checkpoint 2
251.53 MB peak was an OS high-water reading for the whole resumed
synthetic worker across 4,549 new cases. That boundary included
preparation, all five policies, trace generation and receipt IO. It
has no recorded phase or case. A fresh phase-bracketed five-policy replay
at 25,000 messages measured 136.65 MB after preparation, 145.16 MB after
candidate measurements, 181.94 MB during expansion and an eventual
216.24 MB peak after assembly. Trace construction and compression did
not raise that peak. This identifies the peak phase in the replication.
The original 251.53 MB reading cannot be assigned retrospectively.

### Verification and decision

| Checkpoint 3 requirement | Status | Result |
|---|---|---|
| Verify Checkpoint 2 and freeze initial retrieval | PASS | All 6,090 A identities and trace hashes checked. Thresholds, enumeration, expansion, provenance, source granularity and the 6,000-character budget were preserved. |
| Identify crowding causes and measure the opportunity | PASS | Examined the 56 lost and 244 successful similar-500 cases. The oracle recovered all 328 witnessed groups across the full synthetic replay. |
| Probe operational relationships and preserve grouped validation | PASS | Thirty-four rule variants on 324 development cases. Replayed the selected diagnostic across every frozen development and internal-validation case. |
| Complete Set A replay and explain omissions | PASS | 6,090 exact unfiltered, oracle and filtered comparisons. No missing or newly excluded cases. Per-case annotation identities and causes are retained locally. |
| Runtime, trace equivalence and RAM | PASS | Seven fresh parity replays and a separate Checkpoint 2 phase profile. Current working-set observations stayed below 250 MB and the 500 MB ceiling. |
| Scientific adoption criteria | REJECTED | The best probe still lost 199 required groups before packing, restored none of the original 56 crowded families and improved no strict activation decisions. |
| Regressions, hygiene and Set B sealing | PASS | All 77 tests, Ruff lint and format, dependency consistency and Git checks passed. All 5,406 ciphertext hashes reverified without decryption. |

The selection receipt for the failed diagnostic is pinned by SHA-256
`39ba148cd1c337b35d7f84ce8b04841e4664acaf43f05b5112c59ea199638872`.
Its operational implementation `iteration8_evidence_filter.py` is
`796a19d54779a080dd85a84af2cc306a35f42a7b050ab8bd2cbb910ca03689cc`
at the tested snapshot. The budget, reply closure, features and exact
rule grid are in the protocol and source. No configuration qualifies to
freeze for independent validation. Saved reviews and experiment artifacts
remain ignored. Git found zero tracked ignored files, zero tracked data
or output paths and zero unignored dataset files. Git status issued the
same two access warnings for old ignored scratch directories. Nothing
was staged, committed or pushed.

**Checkpoint 3 is complete with a negative result.** The opportunity to
recover crowded evidence is real. The operational signals tested here
could not separate the necessary weak references from enough of the
strongly matched distractors to meet the recall-first criteria. Two-seed
BM25 with whole-bundle assembly remains the production default. Set B
remains sealed. Work stops at Checkpoint 3.

## Post-Checkpoint 3 failure analysis

### Verification and method

This analysis uses the frozen Checkpoint 2 Set A candidate traces and
Checkpoint 3 decision receipts. It checks all case identities, scopes,
trace checksums and protocol ancestry, and reconciles the saved unfiltered
and evaluator-only controls against the principal cases. No search,
embedding, inference or threshold selection runs. A bounded assembly audit
recovers exact packed source identities and packing decisions for the 300
existing similar-500 cases. The archive preserves the original text, speaker,
thread, reply and source identity. Local excerpts remain ignored.

All 6,090 cases reached every annotated unit before packing. The synthetic
packed result was 20,269 of 20,599 groups. The selected diagnostic removed
199 groups before packing and the packed result fell to 20,136. The labelled
irrelevance diagnostic recovered 328 groups, resolved all 56 original
crowding families and reduced strict activation from 333 to zero. The
selected rule resolved none and activated all 333. The 132/147 LUFY result
is the existing 145-question grouped internal fold. Across all 344 LUFY
questions the archived packed result changed from 306/360 to 307/360,
while unrestricted coverage fell from 360/360 to 352/360. The 195.32 MB
working-set peak belongs to the fresh 25,000-message run through assembly
and evaluator scoring. The separate trace-audit peak was 248.89 MB.

### Exact admission and measurement boundaries

BM25 used every matching FTS5 source with relative strength at least zero.
Relative strength is negated raw BM25 divided by the strongest negated
match. Anchors admitted a phrase's source only when that phrase matched
exactly one source. Semantic admission retained a source when its best
existing MiniLM span had cosine at least zero. The combined variants
interleave independently admitted paths, retaining all path provenance on
each original source ID. Both apply structural expansion. The principal
combined variant also has the existing graph expansion allowance.

Candidate counts refer to unique source IDs observed in trace evidence.
They exclude SQLite's internal posting-list work. The semantic trace saves
the winning span per source and cannot recover the number of span dot
products. Anchor phrase-hit counts can include one record in several
phrases. Character shares divide the exact serialized source-record cost
by the cost of all available records in the case scope. The question,
array delimiters and separators are outside this denominator. External
annotations identify supporting evidence. They supply no explicit negative
label for other turns or sessions.

The path ablations remove only seeds whose entire provenance came from the
withheld path. All edges from remaining seeds stay fixed. This isolates
the contribution represented in archived traces. It does not predict where
an available graph slot would go on a fresh run. Standalone path results
and evidence-group identities also give a separate indication of exclusive
coverage. The reported cases can share scenarios, histories and sources.
These analyses use occurrence counts and case-level distributions without
claiming each candidate or paired variant as an independent observation.

### Actual selectivity

The table gives candidate, seed and expansion counts summed over cases.
The shares are weighted by the available history across those cases.
The group column is direct admission followed by coverage after expansion.
An em dash indicates that the corpus supplies no explicit negative labels.

| Corpus / path | Available sources | Examined | Seeds | New expansion sources | Unique with expansion | History share / character share of seeds | Annotated units direct / expanded | Explicitly irrelevant seeds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Synthetic BM25 | 1,969,243 | 219,964 | 219,964 | 1,679 | 221,643 | 11.17% / 15.29% | 18,930 / 20,584 | 201,032 |
| Synthetic anchors | 1,969,243 | 1,203 | 303 | 600 | 903 | 0.02% / 0.02% | 3 / 3 | 300 |
| Synthetic semantic | 1,969,243 | 1,969,243 | 1,768,985 | 196,769 | 1,965,754 | 89.83% / 90.10% | 20,562 / 20,599 | 1,748,407 |
| Synthetic combined-graph | 1,969,243 | 1,969,243 | 1,768,985 | 196,769 | 1,965,754 | 89.83% / 90.10% | 20,562 / 20,599 | 1,748,407 |
| RUMBA BM25 | 256,208 | 43,766 | 43,766 | 42,070 | 85,836 | 17.08% / 29.84% | 737 / 737 | — |
| RUMBA anchors | 256,208 | 1,407 | 33 | 60 | 93 | 0.01% / 0.02% | 12 / 12 | — |
| RUMBA semantic | 256,208 | 256,208 | 194,248 | 43,605 | 237,853 | 75.82% / 76.51% | 803 / 803 | — |
| RUMBA combined-graph | 256,208 | 256,208 | 202,911 | 40,033 | 242,944 | 79.20% / 81.57% | 803 / 803 | — |
| LUFY BM25 | 22,068 | 11,017 | 11,017 | 9,552 | 20,569 | 49.92% / 56.48% | 267 / 358 | — |
| LUFY anchors | 22,068 | 8,277 | 22 | 43 | 65 | 0.10% / 0.13% | 8 / 13 | — |
| LUFY semantic | 22,068 | 22,068 | 20,419 | 1,462 | 21,881 | 92.53% / 92.40% | 359 / 360 | — |
| LUFY combined-graph | 22,068 | 22,068 | 20,667 | 1,369 | 22,036 | 93.65% / 93.80% | 359 / 360 | — |
| ConvoMem BM25 | 77,514 | 24,239 | 24,239 | 19,497 | 43,736 | 31.27% / 33.71% | 631 / 655 | — |
| ConvoMem anchors | 77,514 | 1,234 | 31 | 62 | 93 | 0.04% / 0.05% | 21 / 23 | — |
| ConvoMem semantic | 77,514 | 77,514 | 64,860 | 9,924 | 74,784 | 83.68% / 83.55% | 685 / 685 | — |
| ConvoMem combined-graph | 77,514 | 77,514 | 67,546 | 8,586 | 76,132 | 87.14% / 87.35% | 685 / 685 | — |

Combined without graph had the same seeds and recovered the same annotated
units. The graph version added 345 unique RUMBA, 21 LUFY and 185 ConvoMem
source occurrences, and zero synthetic occurrences. Semantic alone covered
every annotated group or unit after expansion. Under fixed-link removal of
semantic-only seeds, the combined graph trace lost 15 synthetic groups,
66 RUMBA sessions, two LUFY turns and 30 ConvoMem turns. Removing either
of the other paths lost zero. Exact direct-seed semantic exclusivity was
1,632 synthetic, 66 RUMBA, 92 LUFY and 54 ConvoMem units. The earlier
1,633 figure counts groups touched by a path-exclusive synthetic source,
including a group with an alternative retained through another path.
Expansion explains much of the gap between direct and expanded exclusivity.

| Synthetic cohort | Cases | BM25 source / character share | Anchor source / character share | Semantic and combined seed source / character share | Combined expanded sources / available |
|---|---:|---:|---:|---:|---:|
| Memory-bearing base cases | 1,189 | 92.13% / 93.20% | 0.05% / 0.54% | 99.83% / 99.85% | 6,377 / 6,377 |
| Strict no-memory | 333 | 99.69% / 99.78% | 23.09% / 19.33% | 100% / 100% | 1,299 / 1,299 |
| Crowding families and variants | 2,796 | 27.42% / 35.19% | 0% / 0% | 90.38% / 91.27% | 768,234 / 771,714 |
| Similar-500 sweep | 300 | 99.92% / 99.94% | 0% / 0% | 100.00% / 100.00% | 151,587 / 151,587 |
| Nested families and variants | 561 | 1.11% / 1.57% | 0% / 0% | 88.66% / 88.47% | 1,583,913 / 1,583,922 |
| 250-message condition | 101 | 1.77% / 2.26% | 0% / 0% | 88.53% / 88.37% | 25,248 / 25,250 |
| 2,500-message condition | 101 | 0.18% / 0.23% | 0% / 0% | 88.31% / 88.09% | 252,496 / 252,500 |
| 25,000-message condition | 51 | 0.01% / 0.02% | 0% / 0% | 88.56% / 88.31% | 1,274,997 / 1,275,000 |

The ordinary row uses memory-bearing base cases. Crowding and growth rows
can overlap and include the tagged families' other planned variants.
All per-path and cohort mean, median, P95 and P99 counts and shares are in
`audit.json`. For example, per-case combined seed share mean, median,
P95 and P99 was 96.83%, 100%, 100% and 100% in synthetic. RUMBA's values
were 79.16%, 80.22%, 93.48% and 96.25%. The 25,000-message condition
retained 196 of 196 groups through combined admission and expansion.
Its BM25-only path also covered those 196 groups after expansion, using
189 seeds and 23 additional sources. This selectivity reflects a
lexically distinguishable growth filler. In similar-500, BM25 matched
almost everything as well. Comprehensive combined recall primarily
reflects near-complete history coverage. Lexical discrimination remains
useful on some cohorts and can fail on same-topic distractors.

### What Checkpoint 3 actually tested

Each of the 17 cutoffs below ran twice on the same 324 development cases.
One mode applied the cutoff to individual original sources. The other
kept an entire explicit-reply component if any of its sources passed.
The synthetic denominator was 615 required groups in 198 cases, of which
607 packed without a filter. The 24 strict pilot families all activated
without filtering. External totals pool pilot omissions only for compact
display. Their separate session and turn results remain in `findings.json`.
Paired cells give source-only and reply-closure results in that order.

| Inclusive rule | Synthetic prepack misses | External prepack misses | Synthetic packed groups | Irrelevant prepack chars removed in either mode | Strict active | Original witnessed groups restored |
|---|---:|---:|---:|---:|---:|---:|
| Relative BM25 .10 | 90 / 58 | 17 / 17 | 523 / 554 | 9,044,557 | 24 / 24 | 3 / 2 |
| Relative BM25 .25 | 105 / 67 | 25 / 25 | 508 / 545 | 9,206,996 | 24 / 24 | 3 / 2 |
| Relative BM25 .50 | 188 / 150 | 50 / 50 | 425 / 463 | 9,218,620 | 24 / 24 | 1 / 1 |
| Best-span cosine .10 | 12 / 9 | 0 / 0 | 595 / 598 | 5,675,391 | 24 / 24 | 0 / 0 |
| Best-span cosine .20 | 53 / 38 | 10 / 10 | 558 / 572 | 7,721,449 | 24 / 24 | 1 / 0 |
| Best-span cosine .30 | 117 / 89 | 34 / 34 | 494 / 521 | 8,228,444 | 24 / 24 | 1 / 0 |
| Best-span cosine .40 | 210 / 168 | 69 / 69 | 401 / 442 | 8,406,931 | 23 / 23 | 1 / 0 |
| Cosine within .40 of best | 40 / 14 | 7 / 7 | 569 / 594 | 7,846,697 | 24 / 24 | 1 / 0 |
| Cosine within .25 of best | 122 / 75 | 23 / 23 | 489 / 535 | 8,288,790 | 24 / 24 | 1 / 0 |
| Cosine within .15 of best | 270 / 217 | 45 / 45 | 343 / 396 | 8,528,957 | 24 / 24 | 1 / 1 |
| At least 2 admitting paths | 72 / 45 | 14 / 14 | 539 / 565 | 7,532,041 | 24 / 24 | 1 / 0 |
| Literal query-term coverage .15 | 92 / 49 | 35 / 35 | 519 / 561 | 7,572,559 | 23 / 23 | 1 / 0 |
| Literal query-term coverage .30 | 426 / 385 | 64 / 64 | 189 / 230 | 8,049,031 | 2 / 2 | 0 / 0 |
| Literal query-term coverage .60 | 587 / 571 | 130 / 130 | 28 / 44 | 8,746,250 | 0 / 0 | 0 / 0 |
| Relative BM25 or cosine .10 | 11 / 8 | 0 / 0 | 596 / 599 | 5,675,391 | 24 / 24 | 0 / 0 |
| Relative BM25 or cosine .20 | 44 / 29 | 3 / 3 | 567 / 581 | 7,721,199 | 24 / 24 | 1 / 0 |
| Relative BM25 or cosine .30 | 67 / 42 | 13 / 13 | 544 / 568 | 8,225,688 | 24 / 24 | 1 / 0 |

The cutoffs were fixed exploratory values. BM25 and cosine use the
observed scores with zero and −1 respectively for an absent match.
Cosine distance subtracts the best scored source's cosine. Literal
coverage divides intersecting existing search terms by the number of
distinct query terms. Agreement counts admitting paths. The union compares
each score to the listed cutoff and accepts if either succeeds.
Selection on development prioritized preservation of required groups and
exchange dependencies. Every rule failed the synthetic pre-packing
criterion. Only the .10 union with reply closure was run across the
internal fold and full frozen population. The other pilot rules have no
internal-validation estimate. Exact context size and source reduction
distributions for every pilot rule are in the ignored analysis inventory.

The team recorded anchor presence, direct admission, incoming expansion
counts and explicit-reply membership in the pilot. Anchor presence,
directness and incoming count were not standalone filter rules. No entity
resolution, temporal reasoning, textual duplicate suppression, alternate
model or fitted classifier ran. Raw text, speaker, thread and explicit
links are available. Resolved real-world entity identity, requested slot,
episode equivalence and whether a historical record adds an answer-relevant
fact were not measured operational features. The measured work uses
linear scans over retained original-source records and reply links.
The 198-case synthetic probe recorded 17.68 s wall and 15.09 s CPU for
the full grid. Separate per-rule latency was not instrumented. Only the
selected rule has a fresh runtime comparison, including 28.89 ms for
features and 3.56 ms for selection on the measured 25,000-message case.

### Where the 199 omissions came from

The trace audit reproduced every omitted group and confirmed one available
required source per group. In each case both cutoff inputs were below .10.
No omitted source had an available explicit-reply partner. The omissions
span 68 families and include 133 previously packed groups. The other 66
were already missed during packing. Development accounts for 158 groups
in 51 families. The existing internal fold accounts for 41 in 17.

| Observed condition | Groups | Families |
|---|---:|---:|
| Zero relative BM25 because no lexical match | 198 | 67 |
| Lexical match below cutoff, relative BM25 about .00000196 | 1 | 1 |
| Negative cosine and present only through expansion | 35 | 9 |
| Nonnegative cosine below .10 | 164 | 60 |
| Similar-name crew attribution archetype | 197 | 67 |
| Independent checklist groups in the clinic starter | 2 | 1 |

These rows overlap. Across all omissions cosine ranged from −.0723 to
.0997, with median .0591. The generated crew cases place a topically
matching denial from another crew beside the actual instruction from the
requested crew. In one transport case the usable route instruction had
cosine .0121 and no lexical hit. A refusal mentioning transport and the
project label survived at cosine .4881 and relative BM25 .6309. In the
clinic starter, the vehicle prerequisite entered through expansion at
cosine −.0023. A separate supplies requirement had cosine .0798. Both
were genuine independent requirements, and the question listed neither
attribute explicitly. These are failures of direct relevance as a gate.
No evidence establishes a duplicate-suppression or recency cause. The
correction and historical-reason archetypes had zero new pre-packing
omissions. Reply closure addressed the dependencies it could see.

The same under-cutoff pattern occurred for one RUMBA session, eight LUFY
turns and seven ConvoMem turns. The RUMBA session had four available
member turns, all below both cutoffs. Two ConvoMem misses had nonzero
relative BM25 below .10. This verifies the rejection stage without
assigning relevance to surviving unannotated external dialogue.
`omissions.jsonl` and `external-omissions.jsonl` preserve the exact
source examples, scores and provenance.

### Why all 56 crowding failures persisted

The 56 failed similar-500 cases had 69 initial witnessed packing losses.
Filtering rejected three of those groups before packing. The other 66
still had an irrelevance exchange witness. None packed. In all 56 cases
the filtered packed source IDs exactly matched the unfiltered packed
source IDs. All 615 explicitly irrelevant packed occurrences survived.
They had direct BM25 and semantic provenance and seed-exchange priority.
Thirty-two of the 69 missing groups had every available alternative
weakly dominated on both inputs by a packed irrelevant source, with one
or both scores strictly worse. A monotone rule on those two scores cannot
favor those alternatives over the dominant distractor.

The median cosine of irrelevant packed sources was .5604 in failures
and .5094 in the 244 successful controls. The median best cosine of
the missing required groups was .2761. The median number of packed
irrelevant records was 11 in failures and 14 in controls. The presence
or count of noisy records alone therefore misses the outcome. The order
of first consideration, the carrying bundle, and available space after
earlier picks determine which required evidence fits. The 37 groups
without a two-input dominance witness do not establish a feasible
global cutoff. In `pump-calibration`, the reason for waiting had
cosine .2646 and no BM25 match, enough to survive the .10 filter.
A paperwork distractor had cosine .5975 and relative BM25 1.0.
It survived and the reason still failed assembly. The oracle shows that
removing the labelled distractors lets the required support fit.

The detailed audit records required alternatives, exact source IDs,
retained irrelevance and assembly decisions in `crowding.jsonl`. It
shows two simultaneous problems. The cutoff was already too restrictive
for some necessary evidence and permissive toward the records that had
been crowding it. Scores favored topic and word overlap, which could
refer to the wrong episode, requested attribute or speaker. No broken
explicit reply exchange accounts for these 56 outcomes.

### Discrimination and strict no-memory

The comparison below uses 2,931 synthetic cases with both a required and
an explicitly irrelevant combined-trace source. An inversion means an
irrelevant source scored strictly higher than a necessary source. BM25
uses zero for a source with no match, as the Checkpoint 3 probe did.
This differs from Checkpoint 2 comparisons restricted to a path's scored
candidates. The optimistic cutoff uses gold to choose the weakest group
among each group's best-scoring alternatives. It permits a separate cutoff
per case and counts only negatives strictly below it. It provides an upper
bound for a recall-preserving single-score cutoff on that case.

| Observed feature | Cases with an inversion / 2,931 | Tied positive-negative pairs | Median irrelevant removal at the optimistic cutoff |
|---|---:|---:|---:|
| Relative BM25 | 1,189 | 747,432 | 80.0% |
| Best-span cosine | 1,752 | 0 | 74.9% |
| Cosine minus best | 1,752 | 0 | 74.9% |
| Path agreement count | 1,079 | 1,603,020 | 0% |
| Literal query-term coverage | 1,646 | 1,203,523 | 0% |
| Incoming expansion links | 2,347 | 4,071,862 | 0% |

At similar-500 the median optimistic cosine and agreement removal were
both zero. Even with group identities available, agreement could remove
zero of 150,064 irrelevant occurrences in that sweep. Across all 819
similar-name variants, an irrelevant source outranked a necessary source
on both the lexical and semantic analyses in every case, possibly using
different distractors. The median optimistic removal was zero on both
scores for that archetype. Exact equality on all nine recorded features
was absent. Rounding the floating features to two decimals produced 35
colliding necessary occurrences in 35 cases. Exact vector uniqueness
does not establish a reliable relevance rule. On 493 proposal cases with
reply edges and explicit negatives, the optimistic cosine bound removed
324,917 of 347,699 irrelevant occurrences at source level and 333,489
using the maximum score of existing reply components. This supports
protecting explicit exchanges. It supplies no general solution to
similar-looking episodes or weak, independent checklist facts.

On the 333 strict cases, BM25 and semantic activated all 333 and anchors
activated 300. Semantic directly admitted all 1,299 available original
sources. Combined expansion added zero unique sources. Standalone BM25
expansion filled its four-source gap. Anchor-only expansion introduced
600 additional sources, but combined admission already included them.
The selected rule dropped only one of the 1,299 combined sources and
packed a median four sources and 2,054 characters. Strict queries already
supplied the operands, instructions or conditions necessary for the task.
The remembered material shared words and subject matter. Neither a
positive cosine nor a matching term says that the question needs an
earlier fact. The only query-wide inputs were score normalization and
the terms used in source overlap. There was no measure of which
information the current question already supplied.

The shared-history pump diagnostic in Checkpoint 3 illustrates the
difference. A standalone comparison query and a historical explanation
query saw the same four records. Both activated. The historical question
needed its stored explanation, while the standalone prompt did not.
The pilot's .60 coverage rule emptied all 24 strict cases and discarded
571 required groups even with reply closure. Aggressive rejection on the
same inputs risks suppressing implicit or weakly phrased historical
needs. More generally, term overlap can represent shared topical
wording. It cannot connect a question's requested attribute to the
right crew or recognize the absence of a needed fact. Source text,
speaker and reply edges can support those distinctions. Thread and
chronology help identify where and when the statement occurred, but
distinct historical episodes may still share a thread or near-identical
wording. The present evidence rejects these filters, with no conclusion
about all possible evidence-selection methods.

### Next experiment recommendation

| Possible direction | Failure addressed and information used | Cost, risk and controlled comparison |
|---|---|---|
| Prioritize source-backed exchanges by the question's requested information | Low-scoring actionable facts lost to topical denials and paperwork. Use the original question clauses, candidate sentences, explicit speaker labels and original reply links to test whether a record offers evidence for the requested attribute. Keep multiple interpretations when scope is ambiguous. | A bounded pass over the retrieved text and replies can run in roughly O(input tokens + reply links) before sorting priorities. Attribute cues can be incomplete, so apply the signal only to order and keep the same candidate inventory. Compare with current ordering under the same 6,000-character assembler and with a reply-only control. |
| Preserve explicit dependencies during ranking | Weak supporting statements in reply chains can disappear in source-only ranking. Use the reply parent and original linked endorsement with their original attributions. | O(sources + explicit links) to identify components. Group size can consume capacity and unrelated adjacency can add noise. Compare existing reply components with independently ranked sources. The 197 similar-name omissions had no usable reply partner, so the scope is limited. |
| Improve first-stage selectivity on lexically distinguishable growth | The permissive semantic floor keeps almost all growth filler. Existing FTS and score distributions can identify a highly selective route on some histories. | Reusing FTS preserves the existing index costs. The fixed-link semantic ablation already lost 15 synthetic groups and annotated units in each external source. A controlled admission study would have to show exact loss identities and measure the same-topic cases separately. |

The most defensible next experiment is **question-requirement-aware
prioritization of original evidence, with the full candidate inventory
retained**. Freeze the comparison against the existing order, the
reply-only control and the oracle opportunity. Start with paired correct
attribute versus topical-only sources, cross-crew distractors, historical
explanations, and self-contained controls. Hold the candidate set, history,
source granularity and serialization budget fixed. Measure newly packed
and newly omitted required groups, original provenance, strict activation,
large-history CPU and RAM. Use grouped developmental evidence and reserve
independent validation. The design would let additional information change
priority without discarding a weakly expressed but potentially necessary
record. Its benefit and cost remain to be measured. It uses no inference
or authority to resolve ambiguous identity or meaning. No follow-on
experiment ran in this milestone.

### Reproduction and closeout

From the repository root using the existing environment:

```powershell
.\.venv\Scripts\python.exe scripts/analyze_iteration8_failures.py
# Rebuild the summary from the completed trace analysis only.
.\.venv\Scripts\python.exe scripts/analyze_iteration8_failures.py --summarize
.\.venv\Scripts\python.exe -m pytest --basetemp .\.pytest_cache\lab-tmp
.\.venv\Scripts\python.exe -m ruff check
.\.venv\Scripts\python.exe -m ruff format --check
.\.venv\Scripts\python.exe -m pip check
git status --short --ignored
git ls-files --cached --ignored --exclude-standard
git ls-files -- datasets/ outputs/ data/
git ls-files --others --exclude-standard -- datasets/
git diff --check
git check-ignore -v -- outputs/iteration8/failure-analysis/audit.json outputs/iteration8/failure-analysis/crowding.jsonl
```

`outputs/iteration8/failure-analysis/audit.json` contains the admission,
ablation and ranking statistics. `findings.json` contains the 34-rule
pilot inventory and omission breakdowns. The three local JSONL reports
contain the excerpts, source identity and detailed decisions. The trace
audit took 212.6 seconds wall and peaked at 238.77 MB working set. This
measurement belongs to the offline analysis process. It is separate from
the historical engine replays and their resource measurements.

All 77 tests, Ruff lint and format, `pip check` and `git diff --check`
passed. Git found zero tracked ignored or benchmark-artifact files and
zero unignored dataset files. The new report paths matched the existing
ignore rules. Git status reported the two known access warnings for old
ignored scratch directories. All 5,406 Set B receipts and ciphertext
hashes matched the sealed inventory. No outcomes were accessed. Two-seed
BM25 with whole-bundle assembly remains the production default. Nothing
was staged, committed or pushed. The analysis milestone is complete.
