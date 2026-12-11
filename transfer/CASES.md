# Case navigation

This file is the human entry point to the permitted regression and development cases. The
machine-readable index is [`case-index.jsonl.gz`](case-index.jsonl.gz); its counts, schemas and
unavailable legacy files are in [`case-index-manifest.json`](case-index-manifest.json). The index
contains stable case/question IDs and locators only. It does not contain protected evaluation
payloads.

## Frozen continuation receipts

The current exposed board ledger is
[`takeover-qualification-fixtures.json`](../outputs/context-selection-development/takeover-qualification-fixtures.json).
For case-level live comparisons, use
[LoCoMo](../outputs/context-selection-development/takeover-final-context-live-locomo-exposed.json),
[PersonaMem](../outputs/context-selection-development/takeover-refined-qualification-live-personamem.json),
[Previous](../outputs/context-selection-development/takeover-final-context-live-previous.json),
[Fresh](../outputs/context-selection-development/takeover-final-context-live-fresh.json),
[Crowded](../outputs/context-selection-development/takeover-final-context-live-crowded.json),
or [early HaluMem](../outputs/context-selection-development/takeover-final-context-live-halumem-early.json).
Each comparison records complete context, selected original IDs, missing support, and the
paired Compression originals for the case and allowance.

The 120-question prospective QAConv source decisions are in
[`takeover-qaconv-source-reviews.json`](../outputs/context-selection-development/takeover-qaconv-source-reviews.json).
Each record supplies whole-original witness alternatives or a rejection reason.
The [population receipt](../outputs/context-selection-development/takeover-qaconv-independent.population.json)
binds those decisions to the frozen candidate and the exact author release. The local
case materialization carries the underlying transcripts and follows their source terms.
The [completed prospective receipt](../outputs/context-selection-development/takeover-qaconv-independent.json)
records all matched policy decisions and the failed gate. Future QAConv replays are exposed.

## The 46-question archive board

The dedicated-selector acceptance board is 46 questions:

- **12 known omissions** — the historical stock context is incomplete but a source-verified
  complete alternative exists.
- **34 previously sufficient contexts** — the historical stock context is complete and must be
  preserved.

At the 6,000-character allowance, all 12 omissions have a complete alternative that fits if an
unjudged incumbent is replaced. All 34 sufficient contexts are the preservation board. At the
8,064-token comparison, six of the 12 omissions remain after the matched token baseline; all six
can fit if an incumbent moves. The exact feasibility ledger is
`outputs/context-selection-development/same-capacity-recovery-ceiling.json`.

### The 12 known omissions

| ID | Question | Missing source-verified original | Firsthand? |
| --- | --- | --- | --- |
| `0761ec5434741ef52054db0b` | How long do I walk my dogs on average? | A 90-minute walk, needed with the 30- and 60-minute records. | No |
| `6a2b268e6be2a7df34b388ef` | Calendar structure for a lead-scoring overhaul | “Blocking off 7 AM to 10 AM every day for ‘deep work’”; no meetings in that interval. | No |
| `fec3fd37b7211649706431cd` | What A-levels did Mia take? | “Geography, English, Psychology and Japanese.” | No |
| `066a5c4375cbca104f744d9b` | What hairstyle does Dev have? | “I just got a perm recently … short to mid length curly hair as a man.” | No |
| `848b1f94827274e7305aba46` | What dish do I always make for my daughter’s birthday? | The festive charlotte tradition and the daughter’s dislike of berries. | No |
| `1bbb5d5d0339d7ad5b5bfcf2` | What is Dev’s favorite vacation destination? | “So far my favourite trip was to Italy.” | No |
| `78aff8ecc72e051ebf7ce80f` | Which social platform should I prioritize for lead gen? | Q3 memo: logged LinkedIn leads count double. | No |
| `62a22bf9041be501379bae3f` | Crowd-pleasing dish for a potluck BBQ | The pescatarian constraint: no land animals, fish and vegetables only. | No |
| `df6097c9fa16e97028e8c9c8` | When is the best time to visit SFMOMA? | The weekday-afternoon crowd comparison. | No |
| `26b988d40f9ab6431271bedb` | What time is my yoga class? | Studio-confirmed switch from 7 AM to 6 PM. | No |
| `712d55d268ae034edddf7e3c` | Which city in Japan are you planning to visit? | The later change from the original destination to Kyoto. | No |
| `a382ceff2aeecb2af3e0a873` | How should I structure the client uptime call? | The firsthand “Acknowledge, Align, Assure” method from Streamlytics. | No |

The three additional cases in `compact-failure-probe.json` with `loss: true` are preservation
failures, not omissions: Watanabe’s Jiro ramen, Zoe’s triple espresso, and the Friday 1:1 meeting.
They are useful negative evidence because the compact model removed the source that established
the answer.

The selected originals and exact score traces are in
`outputs/context-selection-development/compact-failure-probe.json` and
`outputs/context-selection-development/archive-8585f66cea6e-bounded-results.json`.

## The 8 crowded wrong-conversation failures

These are the cases where Compression selected an intact episode from a different conversation on
the same article/topic. They are required regressions. The source-reviewed audit and the exact
donor turns are in:

- `outputs/context-selection-representation/crowded-failure-audit.json`
- `outputs/iteration62/interference-audit.json`
- `outputs/iteration62/tentative-replay.json`
- `outputs/context-selection-repair/crowded-results.json`

The most cited examples are the speaker’s rotary-phone recollection, their reasons for preferring
rural driving, the two facts about Queen and Brian May’s guitar, the wrong daughter’s school, the
wrong school allotment gate, and the repeated sociology assignment. A selector must preserve the
actual experience and must not treat “same article” or “same speaker label” as event identity.

## The 4 previously unused natural repairs and the fresh omissions

These are exposed regressions now:

- `outputs/context-selection-repair/prior-natural`-style results are recorded in
  `outputs/context-selection-repair/previous-results.json` (note: the named
  `previous-results.json` is unavailable; the surviving receipts are
  `archive-results.json`, `crowded-results.json`, `fresh-results.json` and `source-review.json`).
- `outputs/iteration65/results.json` records the six exact packing omissions and the yoga repair.
- `outputs/context-selection-phase2/full-regression.json` records the 58-case archive regression.

The four previously unused natural repairs are regression targets, not fresh evidence. The
fresh-omissions panels used during development are also exposed:
`outputs/context-selection-development/fresh-omissions-*`, `previous-*`, `crowded-*` and
`development-*`.

## The 109 sufficient and 36 confirmed failures from Iteration 59

Iteration 59 diagnosed all 258 historically audited questions:

- **36 confirmed context failures** — 18 direct, 3 update, 3 support/constraint, 3 unknown
  discovery, 7 interference, 2 multichange/provenance.
- **109 sufficient and appropriate stock contexts** — preservation controls.
- **86 flagged answers** — not all of which are context failures.

The exact per-question diagnoses are in `outputs/iteration59/case-diagnostics.json`; the
human-readable confirmed cases are in `outputs/iteration59/confirmed-cases.md`. The 36-case cohort
and the 109 controls are the broader board used by the later repair and correction experiments.

## The 76 reserved fresh questions and protected held-out panels

The continuous-development roster contains **76 fresh questions reserved for final evaluation**.
They are separate from fitting and development families and sessions. The files
`outputs/context-selection-development/held-out.json` and `held-out-mixed.json` are reserved
evaluation material. They must remain closed while the known repair and preservation gates fail.

Protected Set B, the Checkpoint 4 vault, and any restricted evaluation population are outside the
development path. Do not decode, index, summarize or use them for model selection. The transfer
catalog records them as metadata only.

## Using the case index

The JSONL index has one row per case/question ID. A row contains `file`, `id`, `locator` and small
index fields such as `classification`, `category`, `review`, `ordinal`, `disposition` and `status`.
It deliberately omits source text and expected answers.

```powershell
# List the files represented in the index and their row counts
Get-Content transfer\case-index-manifest.json -Raw | ConvertFrom-Json

# Find a case by ID (PowerShell; gzip stream)
$rows = [System.IO.Compression.GZipStream]::new(
  [System.IO.File]::OpenRead('transfer/case-index.jsonl.gz'),
  [System.IO.Compression.CompressionMode]::Decompress)
$reader = [System.IO.StreamReader]::new($rows)
while (($line = $reader.ReadLine())) {
  if ($line -like '*0761ec5434741ef52054db0b*') { $line }
}
$reader.Dispose(); $rows.Dispose()
```

The index manifest currently reports **70 files and 3,071 rows**. It names three unavailable legacy
files:

- `outputs/context-selection-repair/previous-results.json`
- `outputs/iteration36/case-ledger.json`
- `outputs/iteration36/results.json`

The first is a named legacy result; the surviving repair receipts are still indexed. The two
Iteration 36 files are absent from the checkout; the surviving assembly audit is
`outputs/iteration36/assembly-audit.json`. These gaps are recorded in
[`VERIFICATION.md`](VERIFICATION.md).

## Case-source map

| Panel | Purpose | Primary paths |
| --- | --- | --- |
| 46-question archive | 12 recoveries + 34 preservation | `outputs/context-selection-phase2/full-regression.json`, `outputs/context-selection-development/same-capacity-recovery-ceiling.json` |
| 8 crowded failures | Event identity and preservation | `outputs/context-selection-representation/crowded-failure-audit.json`, `outputs/iteration62/interference-audit.json` |
| 4 unused natural repairs | Recovery regression | `outputs/context-selection-repair/`, `outputs/iteration65/results.json` |
| 36 confirmed + 109 sufficient | Broader context adequacy | `outputs/iteration59/case-diagnostics.json` |
| 18 fresh natural conversations | Previously exposed development panel | `outputs/context-selection-interaction/test-results.json`, `outputs/context-selection-repair/fresh-results.json` |
| 16 crowded natural conversations | Previously exposed event-identity panel | `outputs/context-selection-representation/test-results.json` |
| 76 reserved fresh questions | Closed final evaluation | `outputs/context-selection-development/held-out*.json` |
| Protected Set B / Checkpoint 4 | Closed custody | metadata only; do not open |

Evaluator annotations, witness IDs and expected answers are for supervision and scoring only. They
must never enter the runtime selector. The runtime receives the question, intact originals and
source metadata.
