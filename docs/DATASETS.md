# External benchmark datasets

Initial acquisition date **2026-11-28**. NoLiMa was added **2026-11-29**.
The [manifest](datasets.manifest.json) records each
artifact's source revision, pinned download URL, byte size, checksum and status.
Official artifacts are stored under the ignored `datasets/` directory. Validation
reports and transfer staging live under `datasets/.cache/`.

## Reproduce the acquisition

Run from the repository root in PowerShell. The downloader uses the existing Python
environment and Windows curl. It verifies the pinned bytes before promoting a download,
checks storage headroom, and leaves any existing file with a mismatched checksum in
place for inspection.

```powershell
git check-ignore -v datasets/longmemeval/longmemeval_s_cleaned.json datasets/locomo/locomo10.json datasets/.cache/example
.\.venv\Scripts\python.exe scripts/download_datasets.py
.\.venv\Scripts\python.exe scripts/download_datasets.py --verify-only
# Optional subset
.\.venv\Scripts\python.exe scripts/download_datasets.py --only longmemeval --only locomo
.\.venv\Scripts\python.exe scripts/download_datasets.py --only nolima --verify-only
.\.venv\Scripts\python.exe scripts/validate_nolima.py
```

The reproduction command targets files marked `downloaded` in the manifest.
The status of a deferred or incomplete artifact is recorded separately.

## Acquired and validated inventory

Byte counts include the data and its pinned release documentation. The manifest
lists exact sizes and revisions per file. “Scanned” means all released records in
the acquired configuration were read, with the structural and reference checks
described below. The checks do not judge the correctness of benchmark answers.

| Dataset directory | Configurations acquired | Verified bytes | Counts and validation status |
|---|---|---:|---|
| `datasets/longmemeval/` | Cleaned Oracle, Small, Medium | 3,029,873,710 | Scanned 500 questions per variant with identical IDs and question text. There are 948 / 23,867 / 237,655 session occurrences, respectively. |
| `datasets/locomo/` | LoCoMo10 | 2,831,730 | Scanned 10 conversations, 272 sessions and 1,986 questions. Media review and three unresolved reference IDs are flagged. |
| `datasets/locomo-conv/` | Source, rewrites, composed, response jobs, supplementary evidence | 16,794,745 | Scanned 10 conversations, 1,986 base QA rows, 1,069 composed clusters and 6,581 response jobs. Reference anomalies are listed below. |
| `datasets/locomo-plus/` | Cue/trigger release with reused LoCoMo source | 311,618 | Scanned 401 records. The unified artifact is unpublished. |
| `datasets/lufy/` | Turns and QA | 1,316,861 | Scanned 4,254 turns, 497 QA rows and 68 conversations. Twenty-eight evidence references need source mapping. |
| `datasets/memuse/` | Benchmark, negatives, corpus and users | 20,336,541 | Scanned 72 positives, 72 negatives, 316 probes, 1,872 sessions and 40 user rows. |
| `datasets/realtalk/` | Release README and repository license | 18,231 | Documentation only pending confirmation of dataset-specific usage terms. |
| `datasets/halumem/` | Medium and Long | 140,059,335 | Scanned 20 users and 3,467 QA rows per variant. Timestamp order anomalies are listed below. |
| `datasets/personamem/` | Paired questions and contexts at 32k, 128k and 1M | 251,916,328 | Scanned 589 / 2,727 / 2,674 QA rows and 37 / 110 / 33 shared contexts. Seventeen 128k endpoints are out of range. |
| `datasets/rumba/` | English | 538,831,278 | Scanned 1,543 QA rows across 85 dialogues. All scoped evidence IDs resolved. |
| `datasets/lmeb/` | 11 selected families with instructions | 966,919,097 | Scanned 159 complete retrieval configurations, 150,033 query rows and 1,855,224 corpus rows. There are 109 unresolved qrel document references. |
| `datasets/nolima/` | Six needle sets, ten shuffled haystacks, source-book archive and release terms | 18,384,758 | Verified 21 files, 54 variant rows, 270 test/question mappings, 2,700 possible character answers, and five underlying needle families. |
| `datasets/convomem/` | Original evidence and filler for 40 personas, all six evidence categories, persona metadata | 518,478,182 | Verified 329 files. The one- and two-evidence source cohorts contain 22,887 items and support 500 partitioned question families per set. |

The authors' compressed LongMemEval archive remains in `datasets/.cache/archives/`
and occupies another **847,332,968 bytes**. Its archive paths were inspected before
extraction and Medium's extracted bytes matched the pinned Hub checksum. The
manifest records the archive hash and the pinned URLs for reproducing the JSON files.
[Author-linked archive](https://drive.google.com/file/d/1zo5C2sKsN3-2TUZt7kiRd2wsZLmyd-4y/view)

The initial 470 manifest files total **4,969,209,474 bytes**. Including the archive, cache
and validation reports, the directory contains **5,818,242,841 logical bytes**.
The acquisition volume had **990,138,236,928 bytes** free after validation.

## Evaluation suitability

| Code | Future use |
|---|---|
| A | Offline evidence retrieval using released evidence IDs or relevance judgments |
| B | Retrieval after mapping annotator facts, cues, or summaries to original evidence |
| C | End-to-end answer or natural memory-use evaluation |
| D | Memory integrity, knowledge updates, preferences, or staleness |
| E | Context precision and unnecessary retrieval |
| F | Large-history or resource evaluation |

### LongMemEval — A, C, D, F

The cleaned Oracle, Small and Medium releases use dated user/assistant sessions, question
IDs and dates, answers, turn-level `has_answer` flags and `answer_session_ids`. Use Oracle
to diagnose evidence mapping, Small for the main external conversation benchmark and
Medium for longer-history loads. The three share questions, so scores across history
lengths are paired observations. All 948 answer-session references resolve per variant.
The released order contains descending timestamp pairs in each variant, including
Small and Medium. Small and Medium also reuse some session IDs inside haystacks.
Use the original dates and retain occurrence identity when evaluating chronology.
The `_abs` identifier marks abstention cases. An abstention case can still benefit from
retrieving surrounding evidence. Scope support IDs to the individual haystack.
[Official release, MIT](https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned) ·
[Author repository](https://github.com/xiaowu0162/LongMemEval) ·
[Wu et al., ICLR 2025](https://arxiv.org/abs/2410.10813)

### LoCoMo — A, C, F

The ten conversations have named speakers, dated sessions and scoped dialogue IDs.
The 1,986 QA rows include 1,982 with recognizable dialogue evidence IDs and 1,542 with
the conventional `answer` field. Three parsed evidence IDs fail to resolve in their
conversation. There are 272 dated sessions and 5,882 turns. Text, captions and released
image references were kept with the data. The local `locomo.media-audit.json` flags
860 QA rows touching image-bearing evidence. It identifies cases to inspect for
visual dependence, including 20 with explicit visual terms in the question.
Captions or other turns may suffice for some of them, and the
release provides no annotation of whether the image is indispensable. Treat unresolved
references and unavailable images explicitly in future evaluation.
[Official release](https://github.com/snap-research/LoCoMo) ·
[CC BY-NC 4.0 terms](https://github.com/snap-research/LoCoMo/blob/3eb6f2c585f5e1699204e3c3bdf7adc5c28cb376/LICENSE.txt) ·
[Maharana et al., ACL 2024](https://arxiv.org/abs/2402.17753)

### LoCoMo-Conv — A, C, E

The release supplies 1,986 dialog rewrites, 1,986 implicit rewrites, 1,540
counterfactual rewrites and 1,069 composed queries. The response evaluation list
contains those four styles, for 6,581 jobs. The separate supplementary annotations
contain 1,477 keys. All 2,138 composed source-QA indices resolve. There are three
unresolved parsed evidence IDs in the rewrites and 18 unresolved composed evidence
references. The source copy has a distinct hash from LoCoMo. All ten conversation
objects and all 1,986 question texts matched LoCoMo in the structural comparison.
Retain both releases and use `expected_memory_use`, gold dialogue IDs, supportive
memory and source QA indices as evaluator metadata. Credit both sources. The authors
identify LoCoMo as the base, with CC BY-NC 4.0 terms. The extension repository's
attribution section does not state a separate license for the added annotations.
[Pinned source README](https://github.com/MiuLab/LoCoMo-Conv/blob/1925e924c36e632283ea91f2212157829f4e0e45/README.md) ·
[Official release and Chang and Chen, Findings of EMNLP 2026 citation](https://github.com/MiuLab/LoCoMo-Conv)

### LoCoMo-Plus — B, C, D

The public cue/trigger release contains 401 records. Each has cue dialogue, a later
trigger query and a time-gap annotation. Use it to study implicit use of past goals,
states, values and causal constraints. Its cue records have neither direct evidence
IDs into LoCoMo nor a conventional answer field. The bundled LoCoMo source has the
same upstream Git blob checksum as the verified LoCoMo download, so it reuses that
copy. The maintainers document their unified evaluation JSON as generated and
gitignored. No completed unified JSON was found in the official pinned inventory.
The underlying LoCoMo terms are CC BY-NC 4.0. The extension has no explicit
standalone data license in the pinned repository.
[Official release](https://github.com/xjtuleeyf/Locomo-Plus) ·
[Li et al.](https://arxiv.org/abs/2602.10715)

### LUFY — A, B, C

The official `turns` and `qa` files contain 4,254 turns, 497 questions and 68
conversations from 17 users. All QA conversation keys resolve. There are 490
nonempty evidence lists. Of 569 evidence references, 28 fail to resolve inside the
question's conversation even though those bare IDs occur elsewhere. Bare turn IDs
repeat across conversations and cannot repair a scoped reference by themselves.
The 23 turn rows without a date and the seven questions with empty evidence remain
in the release. Empty evidence alone does not establish that no memory is needed.
[Official release, CC BY 4.0](https://huggingface.co/datasets/RuiSumida/LUFY) ·
[Author repository](https://github.com/ryuichi-sumida/LUFY) ·
[Sumida et al.](https://arxiv.org/abs/2409.12524)

### MemUse — B, C, E

The four configs contain 72 positive cases, 72 matched negatives, 316 fact probes,
1,872 sessions and 40 user rows. All 72 negative-to-positive references and all 144
trigger-session keys resolve. The corpus contains 30 empty sessions as released.
Use the matched negatives to test unnecessary context. Positive annotations are gold
facts and probing questions. A retrieval-only evaluation will need fact-to-verbatim
evidence mapping and treatment of alternative valid supports. The published
natural-integration metric evaluates answers. The data are pseudonymized human
conversations under CC BY-NC 4.0. The evaluation code has separate MIT terms.
Keep these files local. Tracked files contain aggregate counts only.
[Official dataset and terms](https://huggingface.co/datasets/RuiSumida/memuse) ·
[Author repository](https://github.com/ryuichi-sumida/memuse) ·
[Sumida et al., EMNLP 2026](https://arxiv.org/abs/2608.24189)

### REALTALK — deferred, potential B and C

The pinned repository lists ten evaluation-ready conversation JSON files totaling
3,295,494 bytes. Only its README and repository license were acquired. The original
paper describes the real dialogue release and its memory probing task. The repository
has an Apache-2.0 license, but its README and paper do not separately state terms
for the participant conversations. The LMEB dataset license inventory independently
records the same gap. Obtain explicit confirmation of transcript usage terms before
acquiring the participant data. Raw exports, split LoCoMo copies and generated
questions were excluded.
[Official release](https://github.com/danny911kr/REALTALK) ·
[Lee et al.](https://arxiv.org/abs/2502.13270) ·
[LMEB dataset license inventory](https://huggingface.co/datasets/KaLM-Embedding/LMEB#dataset-licenses)

### HaluMem — B, C, D, F

The Medium and Long JSONL versions contain original user/assistant dialogue,
per-session dates, persona identifiers, derived memory points, update flags and
questions with memory-content evidence. The Long version adds interference and
longer histories. Evidence is principally attached to annotated memory content, so
raw conversation retrieval needs source mapping. Keep personas, summaries and
hallucination labels outside memory inputs. Use CC BY-NC-ND 4.0 terms for the data.
Both releases contain 20 matching user IDs, 3,467 QA rows each and 3,189 shared
distinct question texts. Medium has 1,387 sessions and Long has 2,417. The serialized
session order has 5 descending timestamp pairs in Medium and 779 in Long. Their
original order and dates were kept.
[Official release](https://huggingface.co/datasets/IAAR-Shanghai/HaluMem) ·
[HaluMem paper](https://arxiv.org/abs/2511.03506)

### PersonaMem-v1 — B, C, D, F

The 32k, 128k and 1M question CSVs pair with shared-context JSONLs from the same
revision. The context ID and end index identify the history prefix. Answers,
options and preference labels are evaluator metadata. The release provides
preferences and their evolution but no direct source-turn evidence for all items.
Keep the contexts shared rather than duplicating them per question.
The 128k release has 17 context end indices outside the paired message list.
Exact question text overlaps across size variants despite distinct question IDs.
[Official release, MIT](https://huggingface.co/datasets/bowen-upenn/PersonaMem-v1) ·
[Jiang et al., PersonaMem-v1](https://arxiv.org/abs/2504.14225)

### RUMBA — A, C, F

The English JSONL stores dated, role-attributed multi-session conversations with
question dates, answers, unique QA IDs and session-index evidence. The same dialogue
may appear in many rows. Keep the official representation and count dialogues
separately from QA rows. All 1,543 QA rows have dates and evidence. There are 4,031
dated sessions when counting one history per dialogue. The Russian release exists
and is outside this English-only
acquisition. Its published file size is 981,600,338 bytes.
[Official release, MIT](https://huggingface.co/datasets/sashaaro/RUMBA) ·
[Shevtsova et al.](https://arxiv.org/abs/2607.21447)

### NoLiMa — A, F

The Hugging Face release is pinned to `378115b1f136b6ba78f90f78682bc55f70ec3ddd`.
The official mapping code was read as text at GitHub revision
`cb14780b249fecf2851127b2101a062c1b2c6430`. The needle data and official
evaluation code are under the Adobe Research License for noncommercial academic
research and teaching. The haystack books have separate per-book terms,
including CC BY, CC BY-NC, CC BY-NC-SA, and US public-domain material.
Keep the acquired files local. [Pinned data and Adobe Research License](https://huggingface.co/datasets/amodaresi/NoLiMa/tree/378115b1f136b6ba78f90f78682bc55f70ec3ddd) ·
[Pinned code](https://github.com/adobe-research/NoLiMa/tree/cb14780b249fecf2851127b2101a062c1b2c6430) ·
[Per-book attributions](https://huggingface.co/datasets/amodaresi/NoLiMa/blob/378115b1f136b6ba78f90f78682bc55f70ec3ddd/haystack/LICENSES.md) ·
[Modarressi et al., ICML 2025](https://proceedings.mlr.press/v267/modarressi25a.html)

The acquisition used the pinned release's blob IDs and its LFS archive checksum,
then recorded SHA-256 and byte size for each artifact. The existing downloader
verified all 21 files. The structural validator checks one-based test arguments,
per-test question and distractor substitutions, the character-selected answer,
base needle identity across variants, and haystack length-class/file identifiers.
The pinned distractor filename uses uppercase `D`. The 10,023,582-byte archive
contains three stages of text for ten licensed books and nine EPUBs. Archive
directory entries and attribution names were checked without extracting it.
Available space before acquisition was 989,747,781,632 bytes.

The five underlying needle families include inverse forms and multiple question
modalities. The shuffled haystacks draw on one book pool. Iteration 8 holds this
whole source component in Set B and reports it separately as document retrieval.

### ConvoMem — A, C, F

The Hub release is `e3e9b39115b02346824c70d349350de738f8be41`. The
dataset card and release metadata identify CC BY-NC 4.0. The official
repository at `624f582ecf0d336ae1d4539d19186089800774b1` has a separate
Apache 2.0 license for the evaluation code. The manifest records each
verified SHA-256 and byte count. Download and verify with
`scripts/download_datasets.py --only convomem` and its `--verify-only`
option. The file sample ranks the 100 published filler persona IDs with
SHA-256 of `iteration8-convomem-v1:<persona-id>` and keeps the first 40.
It includes the corresponding one- and two-evidence releases, filler,
and supporting release metadata. Original files stay under the ignored
`datasets/convomem/` directory. Premixes and higher evidence-count shards
were outside this acquisition. [Pinned data and terms](https://huggingface.co/datasets/Salesforce/ConvoMem/tree/e3e9b39115b02346824c70d349350de738f8be41) ·
[Pinned code license](https://github.com/SalesforceAIResearch/ConvoMem/blob/624f582ecf0d336ae1d4539d19186089800774b1/LICENSE.txt) ·
[ConvoMem paper](https://arxiv.org/abs/2511.10523)

The released `category` item field marks personal or professional life.
The six evidence categories come from the source directory paths. The
adapter accepts exact speaker and text matches with a unique original
message and checks the set of matched conversations against
`containsEvidence`. It holds abstention and unresolved annotations
outside the primary turn denominator. It retains original message text,
speaker role, reported assistant model, conversation ordering, and the
absence of release timestamps. Evidence flags and expected answers remain
evaluator-side. Two released filler conversations from the same persona are
inserted reproducibly while preserving the relative order of original source
conversations.

The older LMEB copy provides candidate document IDs, qrels, flattened
corpus text and query IDs. Use it only for its own retrieval task. Both
artifacts share the same underlying benchmark source. The conversational
adapter uses the original release files for exact message mapping and
persona isolation. [Iteration 8 continuation](ITERATION8.md#checkpoint-1-continuation)

### LMEB — supplementary A, D, F

The selected task families cover dialogue (ConvoMem, LoCoMo, LongMemEval, MemBench),
episodic history (EPBench, KnowMeBench), procedural and policy memory (MemGovern,
Proced_mem_bench, ReMe) and long semantic document history (LooGLE, MLDR). The task
instructions and selected corpora, queries, qrels and candidate files are kept
together. The task-family licenses are in the manifest. LMEB scores retrieval on
adapted corpora. Its LoCoMo and LongMemEval tasks overlap the original benchmark
populations. REALTALK and TMD were excluded because LMEB's dataset license table does
not specify terms for them. General scientific, financial, and document QA families
and tool-selection/agent-planning families were outside the selected memory scope.
Models, figures and evaluation infrastructure were excluded.
The manifest lists the excluded task families and their published sizes.
The 109 unresolved qrel document references occur in LoCoMo (3), MemBench (43)
and KnowMeBench (63). All checked qrel query IDs resolve. The counts include
released query occurrences across configurations.
[Official release and task licenses](https://huggingface.co/datasets/KaLM-Embedding/LMEB#dataset-licenses) ·
[Author repository](https://github.com/KaLM-Embedding/LMEB) ·
[Zhao et al.](https://arxiv.org/abs/2603.12572)

## Future evaluation isolation

Keep source dialogue, evaluation questions, gold answers, evidence IDs, and benchmark
metadata in separate inputs. Only original history at the appropriate prefix belongs
in InfiniteMem's memory path. Review source-reference anomalies and multimodal flags
before scoring. Gold evidence can represent alternatives, and unlabelled dialogue
may be relevant. Abstention cases and explicit no-memory negatives measure different
behaviors. The LoCoMo family and its LMEB adaptation share source conversations.
No external data was put into the live memory database.

For future offline retrieval work, start with scoped support from LongMemEval,
LoCoMo, LoCoMo-Conv, LUFY and RUMBA, or with LMEB qrels as a separate retrieval track.
Use the unresolved-reference and media counts when defining coverage. LoCoMo-Plus,
MemUse positives, HaluMem and PersonaMem need additional grounding maps for
original-source retrieval. PersonaMem response choice, LoCoMo-Plus cue use and MemUse
natural integration are answer-level evaluation tasks. MemUse's matched negatives
offer the clearest local set for measuring unnecessary recall.
