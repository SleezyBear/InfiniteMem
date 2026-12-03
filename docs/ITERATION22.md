# Iteration 22 — A specialized CPU relevance model

## Model and scope

The experiment uses the official quantized AVX2 ONNX export of
[ms-marco-MiniLM-L2-v2](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L2-v2/tree/f5f4b747a632df48bdc5572fc23e8fd991714edb)
at revision `f5f4b747a632df48bdc5572fc23e8fd991714edb`.
The downloaded 15,794,398-byte ONNX file matches the publisher's LFS SHA-256.
The tokenizer and two required configuration files are pinned with their
hashes in `scripts/iteration22_model.json`. Only those four files are in
`.model-cache/ms-marco-minilm-l2-v2/`. The runner uses installed ONNX Runtime,
Tokenizers and NumPy and explicitly requires the CPU execution provider.
Its only model output is the raw relevance logit. Each request runs serially
with respect to the other model and there is no conversational generation.

| File | SHA-256 |
| --- | --- |
| `onnx/model_quint8_avx2.onnx` | `2c7f4c682cf9320acb3748c619b2e21d24ef460e2f96b98b0ab6b190c5eb2ca9` |
| `tokenizer.json` | `d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66` |
| `tokenizer_config.json` | `a5c2e5a7b1a29a0702cd28c08a399b5ecc110c263009d17f7e3b415f25905fd8` |
| `config.json` | `5b2b17aef12bb54b691340551cc97665e9bca06f3e114bb60732995a5d045e2e` |

The frozen roster has 100 Set A questions in each of two family-disjoint
folds. It includes 120 original RUMBA, LUFY and ConvoMem questions and 80
questions from the existing synthetic registry, including 24 strict
no-memory controls. The natural sample includes all 24 independently
source-reviewed questions from [Iteration 21](ITERATION21.md). The archived
records identify 18 natural cases chosen because necessary information was
available in Compression's pool and omitted at delivery, plus 25 chosen
because no required group was in the highest fused tier. Stratification
uses archived data only. Additional cases cover replies, associations,
high overlap, corrections and capacity. The sample favors difficult
conditions and does not estimate their prevalence in normal traffic.
The frozen case roster contains **18,543 individual passages**, with
8,633 in development and 9,910 in internal validation. Coverage includes
the full expanded Compression pool for every sampled question.

## Method

Archived raw scoring channels reconstruct the frozen seed order and
expansion. The experiment verifies the exact seed and pool counts,
registry evidence hits in the pool, and archived Compression pack metrics
for each case. Neither model ranking nor labelled data changes discovery.
Only the small live performance profile re-encodes original histories.
No generative model is called.

- **Individual scores** assess each complete original turn as a pair with
  the question, using speaker text and the standard BERT separators.
- **Exchange scores** assess each distinct original seed exchange (its
  frozen structural neighbors and complete in-pool reply components).
  Sources admitted only through other links can still be scored in their
  reply component or alone. The experiment assigns each member its best
  exchange score for the offline ordering comparison. This allows a
  low-scoring individual antecedent to share a useful exchange score.
- **Truncation audit** uses the official 512-token position limit. The
  normal pass preserves the query within that physical input limit and
  uses the beginning of the original turn or exchange. For clipped
  individual turns the audit scores every later nonoverlapping input
  window as a separate pair. The stored message and all offline delivery
  text remain whole. The audit repeats the first window within the
  truncated subset to detect quantization variation from batch composition.
- **Offline assembly** leaves the initial pack intact when it fits. On
  overflow only, a model can order the same candidates in the existing
  reply-aware fallback. The original budget, complete messages and reply
  constraints apply. Required groups, new broken dependencies and
  manually known negative sources are scored after preparation.
- **Assessment** compares exact positives against explicitly irrelevant
  sources that all methods can score. Unknown sources stay unjudged.
  RUMBA registry groups describe sessions. Only exact source-reviewed
  turns from those sessions enter message-level precision comparisons.
  The candidate rejection and query abstention diagnostics use the
  highest floor that would preserve all measured development
  positives and supporting turns. They never filter an actual pack.

## Performance pilot

The pilot used two development histories with their entire reconstructed
Compression pools. Its two sessions were resident together. Initial
embedding-model construction took 2,039 ms. The quantized cross-encoder
verified and loaded in **134 ms**, changing current working set from
123.8 to 146.6 MB (**22.8 MB** extra). The first actual scorer invocation
took **112 ms**. The total process peak including the dense case was
**390.5 MB**. This passed the 500 MB ceiling and exceeded the 250 MB
preferred target.

| Actual pool | One passage after first use, median / P95 / max | Individual pass, batch of eight | Individual pass, serial | Exchanges, batch of eight |
| --- | ---: | ---: | ---: | ---: |
| 140 candidates | 4.90 / 17.62 / 42.96 ms | 1,244 ms | 667 ms | 1,739 ms across 88 exchanges |
| 887 candidates | 3.16 / 19.49 / 66.57 ms | 13,998 ms | 5,452 ms | 21,341 ms across 656 exchanges |

Batch-eight passage scoring used approximately **1.75–1.84 CPU cores**
in the pilot. Batching variable lengths padded the shorter pairs and
was slower than serial for both actual pools. Changing batching shifted
individual logits by up to **0.889**. The single highest candidate agreed
on both pilot questions, which is too small a sample to assert score or
ranking equivalence. The full relevance comparison fixes batch layout
by original chronology and reports the serial timings separately.

## Reproduction

Run from the workspace root with the pinned cache and existing Set A archive.
The saved pilot is part of the protocol. Preserve it for an existing run.

```powershell
if (-not (Test-Path outputs/iteration22/pilot.json)) {
  & .\.venv\Scripts\python.exe -sB scripts/iteration22_perf.py
}
& .\.venv\Scripts\python.exe -sB scripts/iteration22_cohort.py
& .\.venv\Scripts\python.exe -sB scripts/iteration22.py dev
& .\.venv\Scripts\python.exe -sB scripts/iteration22.py validation
& .\.venv\Scripts\python.exe -sB scripts/iteration22_indexed.py
& .\.venv\Scripts\python.exe -sB scripts/iteration22_report.py
```

The locally installed runtime was Windows x64, Python 3.12.10, ONNX Runtime
1.32.0, Tokenizers 0.23.3, NumPy 2.5.5 and psutil 7.2.2. The host reported four
logical CPUs, and both models used the existing two-thread CPU setting.
CPU measurements use process CPU time divided by elapsed time, so 100%
represents one fully used logical CPU. Very short Windows samples can round
to zero.

Run artifacts live in `outputs/iteration22/`. The roster and exact execution
protocol are retained alongside per-question receipts, the performance pilot,
the indexed-history profiles and the aggregate. The runner accepts existing
per-question receipts only for the identical protocol. It checks the 500 MB
process high-water mark after each measured model batch and after live
indexing and retrieval operations.

## Representative failures and successes

- **Indirect numerical answer.** Asked how many cats Ella has, the answer
  turn says “four in total” and names them. The individual model assigned
  it a logit of -10.31. Scoring it with the question about her cats raised
  the score to 6.58 and put a direct answer at the top. The context
  establishes what the number refers to.
- **Precise fact versus same-person distractor.** Asked what Keiko studies,
  the model preferred material about physics to her original statement
  that she studies law. The individual logits on those two judged turns
  were -0.005 and -11.73. The exchange comparison still favored the
  physics material. Sharing a person and an academic topic was insufficient
  to establish the requested fact.
- **A useful exchange can contain extras.** For the lead follow-up word
  count, the individual model put the original recommendation at the
  top. The strongest exchange tied the correct quantity with a neighboring
  suggestion about personalizing the email, which did not answer the
  question. The tied passage score cannot attribute relevance to each
  sentence inside a useful exchange.
- **Repeating the topic is not answering it.** In a general question about
  staying motivated in sales, the model scored a turn repeating the question
  at 7.89 and the user's previous small-wins example at -10.72. The question
  could also be answered in general without that historical example. High
  logits alone conflate topical resemblance with a reason to use memory.

## Relevance results

The full runs scored **18,543** individual passages and **11,606**
unique exchanges across 200 questions. Compression's unchanged pool contained
401 registered evidence groups and its original assembly delivered 356.

Within-query separation measures whether a reviewed required source scores
higher than an explicitly irrelevant source, with half credit for a tie.
Each comparable question has equal weight in the following table.
Only **15 development** and **14 validation** questions had both labels
on sources scored by all methods. There were 1,460 comparable pairs in
development and 132 in validation. The remainder of the cohort still
contributes registered group and assembly measurements.

| Score | Required vs irrelevant, dev | Required vs irrelevant, validation | Separate-experience discrimination, validation | Supporting vs irrelevant, validation |
| --- | ---: | ---: | ---: | ---: |
| Compression fused | 66.8% | 61.8% | 44.4% | 70.6% |
| Original raw cosine | 65.2% | 65.1% | 87.5% | 68.3% |
| Cross-encoder, individual | 57.8% | 55.8% | 50.0% | 63.8% |
| Cross-encoder, connected exchange | 77.9% | 74.0% | 66.7% | 73.8% |

The held-out separate-experience column covers just 14 pairs in three
questions. On those pairs raw cosine was stronger than the exchange
score. The model still confuses related but different situations. On
the 24 source-reviewed original questions, the fused and exchange
methods each had a direct answer in their highest tier on **15/24**,
versus **13/24** for individual assessments and **11/24** for raw cosine.
The exchange tier included a judged topical distractor on **9/24**,
versus **6/24** for fused. Related members of a strong exchange can
inherit a high score even if they do not contain the answer.

On validation, five of 24 comparable supporting turns scored below
the median explicitly irrelevant source under individual scoring, and
four did so under exchange scoring. One of the two comparable explicit
dependency parents fell below that median under individual scoring.
Neither dependency parent fell below it under exchange scoring. Many
sources lack a negative judgment. These counts measure the known cases
and do not assign all unlabelled turns to either class.

### Offline delivery changes

| Condition | Development groups gained / lost | Validation groups gained / lost | Total groups delivered | Supporting sources gained / lost | Newly broken annotated dependencies |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unchanged Compression | — | — | 356 | — | 0 |
| Individual score ordering | 15 / 14 | 7 / 6 | 358 | 14 / 10 | 0 |
| Exchange score ordering | 12 / 6 | 7 / 2 | 367 | 23 / 4 | 0 |
| Individual, best observed input window | 14 / 14 | 7 / 6 | 357 | 14 / 10 | 0 |

The exchange case produced 19 gains and eight losses. It also increased
the total explicitly irrelevant source count from 187 to 192 and raw
irrelevant text from 25,696 to 26,505 characters. Individual ordering
included 193 explicitly irrelevant sources and 28,516 irrelevant
characters. Original links and full-message packing were retained.

All four assemblies included memory on **24/24** strict no-memory
questions. They delivered the same 72 explicitly irrelevant source
occurrences on those questions. The development-only query floors
would abstain on **0/12** strict validation questions. The exchange
query-level floor also abstained on **one required validation question**.

The individual low-score floor flagged 702 validation candidates. Only
one of the 94 labelled irrelevant sources was flagged. It also flagged
a known necessary source and a dependency parent and would have lost one
registered group. The exchange floor flagged 143 candidates, with zero
labelled irrelevant hits and zero measured group losses. Neither test
establishes a useful safe way to suppress unnecessary memories.

## Truncation

The 512-token input limit affected **541/18,543** individual source
passages across 39 questions, and **1,606/11,606** exchanges. No question
was clipped. Among the reviewed labels, zero individual necessary
sources and one individual supporting source were clipped. In exchange
prompts, 779 member occurrences began after the available token window,
including two exact necessary and two supporting occurrences.

Scoring 915 additional individual windows changed the top tier on two
queries. In 101 cases a later input window beat both first-window
measurements. It included no individually labelled necessary source.
Compared with the first-window individual assembly, the extra-window
audit recovered zero registered groups and lost one in development.
It made no registered group changes in validation. The audit does not
establish that unseen tails are harmless on other inputs. Original
source text was never altered.

## Latency and resources

### Full-pool assessment

| CPU model pass | Development median / P95 / max | Validation median / P95 / max | Combined median / P95 / max |
| --- | ---: | ---: | ---: |
| Individual, batches of eight | 171 ms / 12.09 s / 16.40 s | 184 ms / 12.08 s / 16.63 s | 181 ms / 12.09 s / 16.63 s |
| Exchanges, batches of eight | 246 ms / 11.90 s / 17.65 s | 298 ms / 12.84 s / 17.51 s | 261 ms / 12.24 s / 17.65 s |

These are additional assessment times on original pools. They include
tokenization and inference. Indexing, model loading, alternate-window
audits and context assembly are separate. The conditions were run
within one process at a time. Across the timed work, individual scoring
used **1.78 logical cores** and exchange scoring used **1.78**. The large
P95 reflects the dense and long-text histories, and the stratified
question distribution matters. Both relevance folds completed. Their
wall times including archive and audit work were 531.5 and 511.1 seconds.

### Already indexed histories

The profiler used the median and largest archived Compression pools
at each of the three registered synthetic history sizes. Every case
scored its complete live pool and passed baseline parity. Four warm
repeats per case yield eight observations per row. With eight observations
the nearest-rank P95 equals the observed maximum.

| History messages | Actual pool sizes | Initial indexing range | Warm Compression median / P95 / max | Warm with model, batch eight median / P95 / max | Warm with model, serial median / P95 / max |
| --- | ---: | ---: | ---: | ---: | ---: |
| 250 | 4, 12 | 71–90 ms | 3.5 / 4.4 / 4.4 ms | 34.3 / 54.9 / 54.9 ms | 35.2 / 54.4 / 54.4 ms |
| 2,500 | 4, 12 | 196–381 ms | 15.0 / 36.9 / 36.9 ms | 44.9 / 81.4 / 81.4 ms | 47.3 / 70.8 / 70.8 ms |
| 25,000 | 3, 12 | 7.92–9.29 s | 258.2 / 414.4 / 414.4 ms | 291.8 / 320.3 / 320.3 ms | 284.0 / 317.9 / 317.9 ms |

Median paired batch-eight additions were **30.8, 19.8 and 19.3 ms**
at the three sizes. Their P95s were 50.5, 64.9 and 68.4 ms. Baseline and
augmented trials can have different background timing, particularly
at 25,000 messages. The median assessment stage itself was **29–31 ms**
across these sizes. The first baseline retrieval after indexing ranged
from 8.8 to 279.3 ms across cases; first augmented assessment ranged
from 9.5 to 51.7 ms after the scorer had been loaded. These are distinct
from the approximately 112 ms very first scorer call in the pilot.
The comparable live load with the embedding model already resident
was 423 ms. Cross-encoder initialization across all measured processes
ranged from 134 to 915 ms.

These synthetic growth queries had small actual pools. The dense
natural pilot probes are the relevant observed upper-cost examples:
**5.45 seconds** serial and **14.0 seconds** batched for 887 original
candidates. These figures explain why the small-pool profile alone
would understate costs. Indexed peak RAM was **182.5 MB** with both
models, and the dense-pool pilot raised peak RAM to **390.5 MB**.
Both pass the 500 MB ceiling. The preferred 250 MB target was exceeded
in dense assessment. The resident model increment immediately after
loading was **22.8 MB** with the embedder already loaded.

## Decision

Scoring connected exchanges was the useful part of this experiment.
It improved measured separation on both folds and recovered evidence
that Compression had omitted. Individual scoring did worse on the
main separation measure. The exchange model still lost previously
delivered groups, included more known irrelevant context and showed
no reliable answer to the no-memory question. The current full-pool
approach costs too much on dense histories to justify interactive use.

A further offline study is worthwhile only if it targets questions
with genuine cross-turn references in naturally small Compression
pools. Compare models on those entire connected exchanges and retain
the existing evidence and dependency measures. Broad reranking or
low-score filtering has no support from this experiment.

## Verification

The full local test suite passed **147 tests**. Ruff lint and formatting
checks passed, and pip reported no broken requirements. The final audit
verified all four model hashes, all 200 case receipts and their complete
candidate counts, six live indexed profiles, fold separation and the RAM
ceiling. All experimental outputs are confined to Set A.
