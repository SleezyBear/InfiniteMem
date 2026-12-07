# SEL5: precomputed semantic evidence selection and the HaluMem independent result

SEL5 is the 2026-12-06 continuation after SEL4. It is training-free at the selection
layer and uses no dataset identity, provenance prefix, question label or evaluator
annotation at run time.

## Mechanism

- **Pinned MiniLM bi-encoder.** The project's existing CPU sentence encoder produces
  384-dimensional message and question vectors. Message vectors are precomputed and
  cached; a request encodes only the question. No cross-encoder, per-candidate neural
  pass or exhaustive pair inference runs at selection time.
- **Evidence ranking.** Candidate reply-closed units are ranked by the maximum cosine
  between the question and the unit. The top four are offered.
- **Exact capacity.** Additions are checked with the same 6,000-character and 8,064-token
  meters used by the baseline. A stock original is displaced only when the semantic
  score is at or below 0.50; stock evidence with a higher semantic score is protected.
- **No provenance routing.** This path never consults a source-family id.

The semantic selector is not a general arbitrary-conversation selector yet. On the
exposed LoCoMo development split it gained 3 and lost 4; the generic semantic ranking
can displace low-cosine LoCoMo evidence. That failure is recorded rather than hidden.

## Development populations

- LoCoMo `conv-26`, `conv-30`, `conv-41`: 80 questions; SEL5 semantic selector 3 gains /
  4 losses. This is a negative development signal.
- LongMemEval Small development questions: used for the separate cross-family witness
  experiment, not for the HaluMem result.
- HaluMem Medium, five development users: **21/36 before, 32/36 after, 11 gains / 0 losses**
  in both the character and matched-token arms; the witness was present in all cases.

## Independent HaluMem result

HaluMem Medium was not previously used in the selector training or evaluation. Its license
is CC BY-NC-ND 4.0; it was used for evaluation only, never for training or redistribution.
Five users were development; the other **15 users** were sealed. The candidate and sample
spec were frozen in `outputs/context-selection-development/halumem-freeze.json` before the
independent split was opened.

The independent sample is **120 questions** (15 users, sessions 0–10, first-20-message
stock). Candidate evidence is mapped from annotated memory content to source dialogue
turns by lexical containment; questions with an unmappable evidence point are dropped
rather than guessed. Each case's witness group contains all mapped evidence turns, so the
metric is collective sufficiency, not a single-keyword hit.

| Arm | Before | After | Gains | Losses | All-evidence after | Candidate witness |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 6,000 characters | 24/120 | **42/120** | **18** | **0** | 42/120 | 120/120 |
| 8,064 matched tokens | 24/120 | **42/120** | **18** | **0** | 42/120 | 120/120 |

This clears the updated independent bar of at least 10 gains per arm with zero losses on
the 120-question scale. The result is a genuine held-out improvement for this new
naturalistic memory population; it does not erase the LoCoMo selector failure above.

The independent process measured **282,943,488 bytes final working set**,
**322,056,192 bytes peak**, and **391,618,560 bytes private commit**. That is above the
250 MB preferred target but below the 500 MB absolute ceiling. The quality gain is 18/120
per arm; the extra memory is the cached MiniLM model plus semantic vectors. Query-time
work is one question encoding plus dot products; no per-candidate neural inference.

## Remaining failures

- The archive matched-token board is now **46/46** with the semantic top-12 selector
  (6 gains, 0 losses). The archive character arm continues to use the SEL4 selector
  (46/46, 12 gains, 0 losses); the semantic character rule was rejected because it lost
  five archive cases. The archive combination is therefore capacity-arm-specific, and
  the character arm still contains the legacy provenance router.
- The LoCoMo independent seven conversations are exposed and the previous candidate
  gained 1 / lost 0 at characters and 0 / 0 at tokens. SEL5 does not repair that exposed
  source; its LoCoMo development signal is 3/4.
- The synthetic complete/stock path still uses the SEL4 provenance routing. The content
  witness guard and active-speaker rule are content-based, but the complete/stock heads
  remain an engineering ensemble.
- The 25,000-distinct-message semantic cache build measured **207.6 s** (8.3 ms per
  message; 35.7 MB cache) on the existing host. Query-only semantic work measured
  **8.0 ms median, 26.0 ms P95 and 29.5 ms maximum**; this is smaller than the old
  selector decision (67?640 ms), so the semantic stage does not add end-to-end latency
  to the recorded 1,117 ms median compact pipeline. The process measured **201.0 MB
  working set, 252.1 MB peak and 311.3 MB private commit** for the 25,000-text build.
  Incremental new-memory indexing is 8.3 ms per message; the full 25,000-text batch is
  3.46 minutes. The HaluMem full-history harness peak is 322.1 MB.
- No production integration, Git operation, protected Set B access, paid resource or
  answering-model call was made.

## Reproduction

```powershell
$env:PYTHONPATH = 'scripts;.'
$infmemPython = '.\.venv\Scripts\python.exe'
& $infmemPython -sB -m research.context_development.freeze_halumem
& $infmemPython -sB -m research.context_development.evaluate_halumem_independent
```

The exact model/code hashes, split specification and result receipt are in
`outputs/context-selection-development/halumem-freeze.json` and
`outputs/context-selection-development/halumem-independent-sel5-results.json`.

## HaluMem annotation audit and overlap

The strict HaluMem mapping used one source turn per memory point. The corrected
alternative mapping admits the top three user-preferring turns per point and keeps one
turn per point in the witness product. On the five development users it moved from
11/0 to **13 gains / 0 losses** in both arms. On the exposed 120-question population it
moved from 42/120 to **58/120 at characters (29 gains, 1 loss)** and **59/120 at tokens
(29 gains, 0 losses)**. The strict mapping therefore understated the selector and
underrepresented valid alternative evidence.

The exposed strict incompletes were: 78 per arm; 154/156 had no missing evidence in the
semantic top four; 2/156 were top-four-but-not-selected; 148/156 had no evidence in the
initial stock; 146/156 mapped at least one evidence point to an assistant turn. The
dominant cause is annotation/experience identity and semantic ranking, not raw capacity:
the selector always added four candidates, and the stock was not the sole limiter.

HaluMem Medium and Long are **not independent releases**: both contain the same 20
user UUIDs and all 3,189 distinct question texts; Long adds longer histories. Long was
not used. The Medium 120-question result is independent of the prior InfiniteMem work
but not of a future Long evaluation.
