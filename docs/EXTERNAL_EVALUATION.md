# External retrieval evaluation

Run these commands from the repository root with the existing virtual environment.
The evaluator checks the size and SHA-256 of each input against
[datasets.manifest.json](datasets.manifest.json). It uses the pinned local MiniLM
CPU encoder for the two semantic policies. BM25 is the default. All five policies
use their Iteration 3 configurations, including the existing two seeds and 6,000
character limit. No answering model is invoked.

## Protocol

| Dataset | Retrieval history | Evidence annotation |
|---|---|---|
| LongMemEval Oracle | One isolated retrieval index per question, using the release's evidence-selected history | Marked turns and supporting session identifiers |
| LongMemEval Small | One isolated retrieval index per question, including the release's distractor history | Marked turns and supporting session identifiers |
| LoCoMo10 | One immutable index per full underlying conversation for retrospective QA | Dialogue turn identifiers |

LongMemEval uses the published date string as session-level metadata on each
turn and keeps the question date on its separate query. It orders dated sessions
by their supplied timestamp, breaks ties by release position, and preserves turn
order. When any session date is unusable the adapter preserves the supplied order
for that history. Confirmed post-question sessions are excluded from retrieval and
listed in the local audit. A question with marked turns in an excluded session is
ineligible for strict turn recall. A documented supporting session remains eligible
if an occurrence was available to the retriever. Each repeated session occurrence
has its own thread and turn identities. Original dates, positions and roles remain
recoverable. Unreported assistant model metadata stays null.

All 500 questions pair on their IDs, exact text and categories. All 500
published question dates differ between Oracle and Small. The adapter uses
the date belonging to each variant, so the paired comparison includes
differences in measured chronological availability.

LoCoMo uses original turn text, numbered session order, and published session dates.
It represents named dialogue peers as `speaker:<name>` in the offline source
schema and leaves their model identity null. Session threads preserve the structural
expansion boundary. QA timestamps are unavailable. No generated captions, observations,
session summaries, event summaries, or evaluation QA records enter the index.
The published category IDs are 1 multi-hop, 2 temporal, 3 open-domain, 4 single-hop,
and 5 adversarial. The pinned evaluator emits the order 4, 1, 2, 3, 5 and the paper
provides the corresponding category counts and names.
[Pinned LoCoMo evaluation source](https://github.com/snap-research/locomo/blob/3eb6f2c585f5e1699204e3c3bdf7adc5c28cb376/task_eval/evaluation_stats.py)
· [LoCoMo paper](https://aclanthology.org/2024.acl-long.747/).

Only operational messages and the current question cross into the shared replay
retrieval and assembly functions. Opaque IDs derive from dataset namespace and
ordinals for the history, session and turn. IDs are scoped to the pinned variant
and run. The engine receives original text, speaker, session thread, and available
dates. Original IDs, expected answers, evidence flags, QA categories, abstention,
partitions and media metadata stay on the adapter and evaluator side. Expected
answers stay in memory only. The current question follows replay's prefix boundary.
It is passed as a query and never inserted as historical evidence. A previous
historical turn containing the same text remains a distinct source. The offline
store prohibits answering and retains the existing derived-index guard.

Partitions use SHA-256 ordering with seed `external-v1-20261129`. LongMemEval
groups IDs by their base after removing the `_abs` suffix, stratifies by category
combination, and assigns approximately one fifth of each stratum to development.
The paired Oracle and Small plan has 101 development and 399 reserved questions.
LoCoMo assigns three entire conversations to development and seven to reserved.
Ten conversations limit the diversity of each split. Smoke selects one question
per partition, category and abstention status for LongMemEval and one per category
per conversation for LoCoMo. It compares shared and independent preparations on the
first evaluated representative history for each requested policy. Reserved aggregates
establish a baseline. Detailed reserved results live under `reserved/` and future
retrieval changes should use the development results only.

## Eligibility and metrics

- Strict turn recall requires a nonempty, fully mapped evidence set. Abstention,
  adversarial, unannotated, malformed, ambiguous, unresolved, and chronologically
  incomplete cases remain visible in the population and context aggregates.
  Strict session recall uses LongMemEval questions with available supporting
  session annotations. Any selected turn in a mapped session counts for that metric.
- Primary turn recall uses fully mapped text cohorts. For LoCoMo, a case with
  no annotated media-bearing turn qualifies as text-supported. Media-associated
  evidence with participant prose and no visual question terms stays in a separate
  “text possible” cohort. Explicit visual questions supported entirely by
  standalone media placeholders are classified as requiring unavailable visual
  information. Other media cases stay uncertain. These conservative rules use
  only question text, source text, and presence of released media metadata.
  No images are downloaded or opened. Media cohorts get distinct coverage rows
  whenever references are fully resolvable. LoCoMo's released metadata provides
  no visual necessity label.
- Turn micro recall divides total recovered annotated turns by total annotated
  turns in eligible questions. Macro recall averages each eligible question's
  recovered fraction. Session micro and macro use the analogous session fractions.
  Any-hit and all-turn coverage use the number of strict eligible questions tested.
  No-hit and partial counts require zero and some-but-fewer-than-all annotated turns,
  respectively. Complete supporting-session coverage requires every annotated
  supporting session to be represented. Each aggregate reports its denominator.
- Candidate paths are reported in rank order by broad lexical, anchor and
  bounded semantic search. Selected seeds, structural sources, association
  sources and final context have separate counts. A missed turn is attributed
  to packing if the assembler omitted it, to selection or expansion if it entered
  any candidate path or bundle, or to discovery otherwise. A turn can appear in
  multiple stage measurements. Development reports add uncapped broad lexical
  ranks and any direct persistent association between a selected seed and missing
  evidence. Semantic ranks are available within the frozen candidate cap.
- Context cost includes original source count, serialized characters and exact
  UTF-8 bytes, the fraction of available turns and raw history characters,
  omitted sources and overflow, and unannotated sources. Unannotated text can
  still be relevant. Exact Gemma-compatible token counts are unavailable.
  The evaluator separately serializes the question plus mapped gold turns as a
  diagnostic after frozen retrieval. Cases exceeding 6,000 characters remain
  eligible unless another rule applies. All-evidence coverage describes annotation
  recovery. Answer quality, abstention success and relevance precision require
  different measurements.

Each completed history has an atomic checkpoint. Shared preparation timings are
charged once per history, and per-policy read timings are reported per question.
Source insert and FTS triggers run in the same transaction. The separate resource
command measures an FTS-only rebuild on the same source and keeps it out of
ordinary ingestion totals. The run-level harness peak includes parsing and
reporting. The isolated engine command loads one already adapted history into a
fresh process and measures the CPU encoder, prepare and retrieval stages with
phase-specific working-set samples and the OS process peaks. OS peaks include
startup and adapted-input loading. Index bytes include SQLite source records,
FTS, and enabled derived tables.

## Commands

```powershell
$python = '.\.venv\Scripts\python.exe'
& $python -m llm_memory_lab iteration3 --output outputs/external-regression-before
& $python -m llm_memory_lab external --dataset longmemeval --variant oracle --policy all --smoke --verify-reuse --output outputs/external/oracle-smoke
& $python -m llm_memory_lab external --dataset longmemeval --variant small --policy all --smoke --verify-reuse --limit-histories 3 --output outputs/external/small-smoke
& $python -m llm_memory_lab external --dataset locomo --variant 10 --policy all --smoke --verify-reuse --output outputs/external/locomo-check
& $python -m llm_memory_lab external --dataset longmemeval --variant oracle --policy all --full --limit-histories 104 --output outputs/external/oracle
& $python -m llm_memory_lab external --dataset longmemeval --variant oracle --policy all --full --resume --limit-histories 0 --reuse-checkpoints outputs/external/oracle-smoke --output outputs/external/oracle
& $python -m llm_memory_lab external --dataset longmemeval --variant small --policy all --full --partition development --limit-histories 1 --output outputs/external/small-dev
& $python -m llm_memory_lab external --dataset longmemeval --variant small --policy all --full --limit-histories 3 --reuse-checkpoints outputs/external/small-smoke --output outputs/external/small
& $python -m llm_memory_lab external --dataset longmemeval --variant small --policy all --full --resume --limit-histories 0 --reuse-checkpoints outputs/external/small-dev --output outputs/external/small
& $python -m llm_memory_lab external --dataset locomo --variant 10 --policy all --full --output outputs/external/locomo
& $python -m llm_memory_lab external-pair --oracle outputs/external/oracle --small outputs/external/small --output outputs/external/paired
& $python -m llm_memory_lab iteration3 --output outputs/external-regression-after
```

Use `--partition development` or `--partition reserved` to restrict a run. The
CLI lists exact policy names. `--limit-histories N` caps newly evaluated histories
per invocation. Repeat the original dataset, mode, policies, partition, and path
with `--resume` to continue. Use `--resume --limit-histories 0` to regenerate a
summary from existing checkpoints and scan the full population for denominators.
`--reuse-checkpoints` may import LongMemEval checkpoints from a compatible run
with the identical dataset pin, partition plan and frozen-policy configuration.
LoCoMo smoke examines only part of each
conversation's QA, so its checkpoints cannot seed a full LoCoMo run.

```powershell
foreach ($policy in ('fts5-bm25-dialogue-v1', 'combined-v1')) {
    & $python -m llm_memory_lab external-resource --run outputs/external/oracle-smoke --policy $policy --output outputs/external/resources/oracle
    & $python -m llm_memory_lab external-resource --run outputs/external/small-dev --policy $policy --output outputs/external/resources/small
    & $python -m llm_memory_lab external-resource --run outputs/external/locomo-check --policy $policy --output outputs/external/resources/locomo
}
& $python -m pytest --basetemp .\.pytest_cache\lab-tmp
& $python -m ruff check
& $python -m ruff format --check
& $python -m pip check
```

Reports, temporary SQLite indices, partitions and run manifests stay under ignored
`outputs/external/`. Each run's `summary.md` provides category and conversation
tables. `summary.json` adds context costs, reasons, budgets, timings and run
coverage. The per-history checkpoints contain local diagnostic detail. Paired
results use the shared question ID within each partition and include only cases
eligible in both variants for the corresponding recall comparison.

## Baseline results

LoCoMo10 evaluated all 1,986 questions under each frozen policy. Strict
text-supported turn results cover 290 of 631 development questions and 544
of 1,355 reserved questions.

| Policy | Dev turn micro | Dev turn macro | Dev all annotated | Reserved turn micro | Reserved turn macro | Reserved all annotated |
|---|---:|---:|---:|---:|---:|---:|
| BM25 | 52.5% | 59.2% | 56.9% | 50.8% | 56.5% | 54.4% |
| Anchors | 42.5% | 47.4% | 45.5% | 41.0% | 46.0% | 43.9% |
| Graph | 42.8% | 47.7% | 45.9% | 41.3% | 46.3% | 44.3% |
| Semantic | 33.1% | 35.5% | 33.4% | 21.0% | 23.0% | 21.5% |
| Combined | 33.1% | 35.5% | 33.4% | 21.2% | 23.1% | 21.7% |

The scan confirmed 272 sessions, 5,882 turns and 860 media-associated questions.
The media procedure placed 837 questions in the text-possible cohort and 23
in the uncertain cohort. No question met the narrow visual-required rule.
Three dialogue references were unresolved, two were malformed, and none were
ambiguous. The 446 adversarial questions remain in the context reports.

The full run took 450 seconds, including 218 seconds of shared embedding
construction. BM25 averaged 4.49 and 6.83 ms for frozen retrieval and
assembly on development and reserved respectively. Combined averaged 25.87
and 36.43 ms. Structured context averaged 2,041 and 2,047 characters for BM25,
and 2,140 and 2,151 for Combined across the same splits. The two over-budget
gold cases belonged to the secondary cohorts. The harness peaked at 283 MB
working set while generating detailed local reports.

LongMemEval's full population audit found 65 post-question session occurrences
in Oracle and 1,475 in Small. These contained 62 and 67 marked evidence turns,
respectively. Small has 13 repeated session occurrences. The audit resequenced
34 Oracle and 211 Small histories by their published dates. All 500 histories
in each release were scanned to compute eligibility for the partial runs.

| Partial baseline | Development evaluated / released | Reserved evaluated / released | Strict turn eligible evaluated | Remaining questions |
|---|---:|---:|---:|---:|
| Oracle | 33 / 101 | 87 / 399 | 72 / 431 | 380 |
| Small | 3 / 101 | 3 / 399 | 5 / 430 | 494 |

| Policy | Oracle dev turn micro | Oracle reserved turn micro | Small dev turn micro | Small reserved turn micro |
|---|---:|---:|---:|---:|
| BM25 | 29.3% | 20.2% | 100% | 100% |
| Anchors | 29.3% | 23.3% | 100% | 100% |
| Graph | 26.8% | 21.5% | 50% | 100% |
| Semantic | 29.3% | 22.1% | 100% | 50% |
| Combined | 26.8% | 21.5% | 50% | 50% |

Oracle's first 104 histories ran for 16 minutes and 24 seconds before stopping.
Sixteen additional histories came from the completed 20-question smoke run.
Small completed three of 20 planned smoke questions in 10 minutes and 27
seconds through the last checkpoint. It then took 478 seconds to evaluate
three more histories and aggregate the full Small population. All five policies
were evaluated on each saved history. CPU embedding construction dominated
preparation, so the remaining LongMemEval work stays resumable. The Small sample
has two strict turn-eligible development questions and three reserved ones.

Three evaluated cases overlap between Oracle and Small. Two were strictly
turn- and session-eligible in both releases, one in each partition. On those
two questions, BM25, Anchors, and Graph recovered zero of the Oracle annotated
turns and all of the Small annotated turns. Semantic and Combined recovered
all the annotated turns in Small and in the Oracle development example.
All five found the supporting session on both examples in both variants. The
small overlap and the date differences limit what this comparison can establish.

| Representative development history | Original turns | Longest turn, characters | BM25 peak working set | Combined peak working set | Combined peak process commit | Combined SQLite |
|---|---:|---:|---:|---:|---:|---:|
| Oracle | 24 | 3,413 | 32.7 MB | 168.4 MB | 244.9 MB | 0.37 MB |
| Small | 485 | 4,543 | 34.5 MB | 171.9 MB | 249.4 MB | 4.62 MB |
| LoCoMo10 | 680 | 397 | 34.6 MB | 121.9 MB | 199.0 MB | 3.60 MB |

These are measured process peaks in separate runs on the local machine. Combined
embedding preparation took 11.25, 142.25, and 28.43 seconds on the three
histories respectively. The isolated FTS-only rebuild took 173, 232, and 195 ms
respectively with the Combined index present. Per-phase timings and the raw byte
measurements are saved in `outputs/external/resources/`.

The next experiment should measure a seed-selection policy on development
questions that retains the top broad BM25 seed and allocates the other seed
to the strongest alternate path. In LoCoMo development, Combined lost 93
annotated turns that BM25 had included and added 23. Of those 93 lost turns,
77 were still present in a Combined candidate path. Keep the existing two
seeds and context budget during that experiment so the effect of seed selection
can be measured directly.
