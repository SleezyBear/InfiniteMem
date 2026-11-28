# InfiniteMem

A local research scaffold for testing LLM memory mechanisms. The offline replay builds and
scores a proposed evidence payload from original SQLite records. The existing answering harness
sends exactly the messages supplied by its caller and records the attributed assistant response.
The [project constraints](docs/PROJECT_CONSTRAINTS.md) govern memory experiments.

## Windows PowerShell setup

This workspace was set up on native Windows in PowerShell 5.1 with 64-bit Python 3.12.10.
Run these commands from the project root on a fresh checkout.

```powershell
python -VV
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
if (-not (Test-Path -LiteralPath .env)) { Copy-Item -LiteralPath .env.example -Destination .env }
```

`requirements.lock` records the runtime and development dependency resolution for the
verified Windows/Python 3.12 environment. The package declares Python 3.11 or later, and the
lock snapshot was verified on 3.12. Build dependencies are resolved separately by pip for
the editable installation. Direct interpreter invocation works without changing PowerShell's
execution policy. Optional activation is available through `.\.venv\Scripts\Activate.ps1`
when the existing execution policy permits it.

## Local model

The verified endpoint is `http://127.0.0.1:1234/v1` and the initial model ID is
`google/gemma-4-e2b`. Keep any existing local settings. Set `LM_STUDIO_MODEL` to the
verified ID in your local `.env` or leave it blank for discovery of a unique visible
Gemma 4 E2B. Shell environment variables override `.env` values. The example lists
the optional API key, timeouts, output limit, and data path. The base URL accepts localhost,
loopback IPs, and private network IPs such as those used by a locally hosted VM.

If the local server or model needs starting, inspect your installed version's help.
A successful model listing reports visible IDs. Check loaded instances separately.
[LM Studio server startup](https://lmstudio.ai/docs/cli/serve/server-start) ·
[Visible model IDs](https://lmstudio.ai/docs/developer/openai-compat/models) ·
[Loaded instances](https://lmstudio.ai/docs/developer/rest/list)

```powershell
lms server status
lms server start --help
# If stopped
lms server start --bind 127.0.0.1
lms ps
# If the installed Gemma 4 E2B is unloaded
lms load google/gemma-4-e2b --yes
```

## Verification

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m ruff check
.\.venv\Scripts\python.exe -m ruff format --check
.\.venv\Scripts\python.exe -m pytest --basetemp .\.pytest_cache\lab-tmp
.\.venv\Scripts\python.exe -m llm_memory_lab doctor
.\.venv\Scripts\python.exe -m llm_memory_lab smoke
```

Pytest uses synthetic inputs and HTTP mocks. The command places test databases in an ignored
project directory so it also works when the Windows pytest temp directory is inaccessible.
Doctor queries a temporary FTS5 table and
probes the local endpoint for visible and loaded model information. Smoke sends one
synthetic prompt through the stateless chat completions endpoint and uses a separate
temporary SQLite database. A `length` finish confirms inference ended with the output
budget exhausted. If that prevents verification, one follow-up with
`smoke --max-tokens 256` can check a larger bounded output budget.
[LM Studio chat completions](https://lmstudio.ai/docs/developer/openai-compat/chat-completions)

The SQLite guard coordinates harness operations that share a database. It commits the user
message and a pending marker before inference, then appends assistant content and diagnostics
in a single transaction after confirmed completion. A timeout, dropped connection, or uncertain
cancellation leaves the marker in place even across process restarts. The smoke command retains
its temporary store in that case. Establish backend idleness in LM Studio before any recovery
or another generation. There is no automated recovery command. Independent clients and harness
instances using different databases can invalidate the assumption that inference and memory
writes do not overlap.

## Offline memory replay

Run from the project root. The replay command uses synthetic transcripts and one temporary
SQLite store per fixture. It works offline, independently of the model settings and API.

```powershell
.\.venv\Scripts\python.exe -m llm_memory_lab replay
.\.venv\Scripts\python.exe -m llm_memory_lab replay --timing
```

The commands write `outputs/replay/replay.json` and `outputs/replay/replay.md`. Use
`--output` to keep runs separate, `--fixtures` to point at another fixture directory,
and `replay --help` for all options. Exit code 0 means the experiment completed.
Missing evidence appears in the CLI and both reports. Invalid inputs and invariant
violations produce an error and a nonzero exit code.

- `transcript` lists ordinary records in ingestion order with distinct source IDs, conversation
  IDs, roles, timestamps, verbatim text, assistant models, and optional `reply_to` IDs.
  `queries` separately names each user question by its transcript ID under `at`. Each
  group has an `id` and `any_of` alternatives. All groups are required. An empty
  `groups` list marks a no-memory question. Optional `irrelevant` IDs identify explicitly
  judged negatives. See the [City A fixture](tests/fixtures/city_opportunity.json).
- Replay indexes the prefix before the current question. Prior questions become ordinary
  history for later queries. Source insertion and FTS updates commit together under the
  existing guard. Batch ingestion accepts an identical source twice and rolls back a batch
  with a conflicting source ID. The index can be rebuilt from the stored originals.
- The baseline splits the question into literal words, drops a small general stop list, and
  joins quoted terms with OR. It ranks across the indexed prefix by ascending SQLite BM25
  with ingestion order as the tie-break. Defaults admit 12 candidates and select up to two.
  BM25 is a ranking signal. An empty lexical result yields empty evidence.
  [SQLite FTS5 ranking](https://www.sqlite.org/fts5.html#the_bm25_function)
- Each seed expands one hop to up to two explicit reply neighbors and one preceding and one
  following same-conversation record. The reply parent gets priority over reply children.
  Adjacency indicates position in dialogue. The trace records limits and each expansion reason.
  Seeds and their expansions enter the 6,000-character serialized context budget as whole
  bundles. A budget overflow records excluded bundles and omitted IDs. The question is always
  kept whole.
- The reports show the exact JSON string proposed for a future generation step with question
  and evidence separate. Counts cover that string in Unicode characters and UTF-8 bytes.
  Model tokens are unavailable. The 8,192-token LM Studio setting is separate configuration.
  Scoring uses the final evidence. Precision, when shown, covers included records with
  explicit relevance labels. Extra unlabelled IDs are listed separately.
- Timing mode uses seeded distractors and histories of 250 and 2,500 initial records. Each
  size uses one initial ingestion/indexing batch, one incremental insertion, one first
  retrieval, and 15 subsequent retrievals with a fresh read connection each time. The JSON
  includes each warm sample. Replay also times ingestion, retrieval, and assembly per query.
  These measurements cover offline SQLite and Python work.

Semantic recall, belief revision, staleness inference, and integration of this payload
with model generation remain future work.

### Controlled anchor experiment

From the project root in PowerShell:

```powershell
.\.venv\Scripts\python.exe -m llm_memory_lab replay --compare --diagnostics --timing --output outputs/anchor-experiment/original
.\.venv\Scripts\python.exe -m llm_memory_lab replay --compare --diagnostics --fixtures tests/fixtures/retrieval/development --output outputs/anchor-experiment/development
.\.venv\Scripts\python.exe -m llm_memory_lab replay --compare --diagnostics --fixtures tests/fixtures/retrieval/challenge --output outputs/anchor-experiment/challenge
```

The original ten questions are still the default fixture suite. The development directory
contains matched controls for renaming, splitting, distractors, conversation ordering,
message distance, and cross-conversation recall. The challenge directory was frozen before
running the experiment and covers other domains, overlapping names, longer unthreaded gaps,
and self-contained questions with lexical hits. Reports record fixture SHA-256 hashes.

- The default `fts5-bm25-dialogue-v1` retains the broad BM25 policy. To run only the
  experiment, use `--policy fts5-bm25-surface-anchor-v1`. Omit it to disable anchors.
- The experiment proposes contiguous capitalized spans from the question. Single words
  need at least three characters and are skipped at the start of the question or after
  sentence-ending punctuation. It looks up at most two distinct spans in question order
  as quoted FTS phrases, with four candidates per phrase in oldest-source order. A
  multiword match requires consecutive FTS tokens. It can occur inside a longer name.
  No corpus vocabulary scan, extra index, or conversation filter is applied.
- One of the existing seed slots goes to the oldest hit from the first matching phrase.
  The remaining slots keep broad BM25 order. If the reserved hit already occupies a
  broad slot, or if no phrase has a hit, broad selection fills the allowance. The
  default comparison holds both policies to two seeds, the existing one-hop expansion,
  and the same 6,000-character budget. Phrase hits establish shared surface text and
  can point to a different episode. Lowercase names, indirect references, and distant
  unthreaded reasons can still be missed.
- Each output has `comparison.md` and `comparison.json` with per-case differences,
  plus detailed `baseline` and `anchors` subreports. `--diagnostics` lets the evaluator
  trace uncapped pre-limit ranks, index membership, and eligible expansion paths after
  assembling the payload. Candidate-generation timings include query construction and
  FTS lookups. They exclude the evaluator's diagnostic scans and report serialization.
- Timing mode reuses the original two seeded workloads. It measures one initial batch,
  the first guarded increment and its retrieval and assembly, 15 warm retrievals on the
  updated store, and 15 directly timed full incremental passes on copies of the original
  prefix. Copying is outside the timers. The total covers the guarded ingest and index
  commit, retrieval through a fresh read connection, and exact payload assembly.
  Both policies use the same schema and index maintenance. The report records database
  file sizes and raw samples. These small offline runs leave model costs unmeasured.
