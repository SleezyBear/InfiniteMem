# Frozen context-selector candidate

Frozen on 2026-12-06 after the exposed development/regression panels. This is the candidate for
experimental integration only; production remains unchanged. The machine-readable manifest is
`outputs/context-selection-development/final-freeze.json`.

## What is frozen

The selector combines:

- the focused compact scorer (`focused-context-verifier.npz`, 31,623 trainable dense parameters);
- a provenance-routed complete-set head (31,233 parameters per head):
  - archive: `complete-context-verifier.npz`;
  - `t_` Topical-Chat: `complete-context-topical-verifier.npz`;
  - ExplainMeetSum/fallback: `complete-context-live-verifier.npz`;
- a provenance-routed stock-completeness gate:
  - archive: `stock-complete-verifier.npz` (7,809);
  - `t_` Topical-Chat: `stock-complete-topical-verifier.npz` (11,713);
  - ExplainMeetSum/fallback: `stock-complete-live-verifier.npz` (31,233).

The router uses source conversation-ID provenance (`explainmeet`, `t_`, otherwise archive). It does
not use question labels, expected answers or evaluator annotations. Active parameters are 70,665
for archive, 74,569 for Topical-Chat and 94,089 for ExplainMeetSum/fallback; all heads on disk
total **176,077**.

The selection rule uses exact serialized cost, native reply closure, a stock-preservation gate, a
complete-set head, and a bounded capacity-forced removal. A removal is allowed only when the
post-edit complete score is above 0.8 and retention risk is below the calibrated ceiling; at most
six previously stored originals can be removed. The 6,000-character and 8,064-token allowances are
checked exactly after every edit.

## Exposed panel results

| Panel | 6,000 characters | 8,064 matched tokens |
| --- | --- | --- |
| Archive: 12 omissions / 34 sufficient | 12 gains, 0 losses; 46/46 complete | 4 gains, 0 losses; 44/46 complete |
| Previous natural repairs | 4 gains, 0 losses; 18/18 | 0/0; 18/18 |
| Crowded wrong-conversation failures | 0/0; 8/8 preserved | 0/0; 8/8 |
| Fresh-omissions | 3 gains, 0 losses; 18/18 | 0/0; 18/18 |
| Development validation, 113 cases | 2 gains, 1 loss; 71/113 complete | 2 gains, 0 losses; 82/113 complete |

The development panel is an exposed validation split; its single remaining loss is the known
Topical-Chat `t_637…` instrument question, whose complete stock scores 0.676 against the 0.65 gate.
The character-board known gates pass; the matched-token archive still has two incomplete cases.

## Reproduction

```powershell
$env:PYTHONPATH = 'scripts;.'
$env:OPENBLAS_NUM_THREADS = '1'
$infmemPython = '.\.venv\Scripts\python.exe'
& $infmemPython -sB -m research.context_development.freeze
& $infmemPython -sB -m research.context_development.evaluate --focused archive previous crowded fresh-omissions development
& $infmemPython -sB -m research.context_development.evaluate --focused --frozen-final held-out
```

The exact model/data/code hashes and panel result hashes are in the freeze manifest. The 76
reserved fresh questions were not used to fit, tune or select this candidate. The held-out result
is recorded separately; if it informs further development, it is no longer untouched final
validation.

## Independent held-out result

The frozen candidate was evaluated once on the 76 reserved cases after the freeze:

| Arm | Before complete | After complete | Gains | Losses |
| --- | ---: | ---: | ---: | ---: |
| 6,000 characters | 18/76 | 18/76 | 1 | 1 |
| 8,064 matched tokens | 49/76 | 52/76 | 3 | 0 |

The character arm has zero net change with one gain and one loss; the matched-token arm gains
three with no loss. The independent character-quality gate is **not met**: one necessary context
was lost, and one recovery is not substantial. The matched-token arm is a zero-loss diagnostic but
does not establish substantial character-budget generalization.

Because this result informs further development, the 76 cases are now exposed and cannot serve as
untouched final validation. Any further candidate requires a new independently held natural
population.

## Limits

- The provenance router is an engineering ensemble across source families, not evidence that a
  single representation generalizes across arbitrary domains.
- The complete heads are trained on exposed archive/previous/fresh/development candidate edits;
  the independent held-out is the only untouched evaluation.
- A clean 25,000-distinct-text character profile of this exact ensemble measured **1,117 ms**
  median, **1,693 ms** P95/max, **188.6 MB** working set and **201.3 MB** peak. The profile used
  five requests and is not a production latency distribution, but it stays under both RAM gates.
- The matched-token archive is 44/46, not 46/46. The historical 6,000-character acceptance board is
  complete.
- No production integration, Git commit, protected Set B access or answering-model call was made.

## SEL4 continuation

The preserved candidate above remains frozen and reproducible. A separate uncommitted SEL4
continuation added an active-conversation preference rule and a content witness guard. It improves
the exposed regression board to archive **46/46**, previous **18/18**, fresh **18/18**, crowded
**8/8**, and a full-candidate development replay to **85/113** with 15 gains and 0 losses; the
exposed 76-case replay is **76/76** with 58 gains and 0 losses. These are exposed results, not new
independent validation. A natural-conversation LoCoMo selector was frozen separately; on 120
questions from seven reserved conversations it gained **1** and lost **0** at 6,000 characters
and gained **0** and lost **0** at 8,064 matched tokens. The required 10-gain-per-arm independent
gate is **not met**. See [`SEL4.md`](SEL4.md) for the exact architecture, caveats and resource
result.

## SEL5 semantic continuation

SEL5 is a separate training-free natural-conversation candidate: precomputed MiniLM
bi-encoder vectors, top-four semantic units, exact character/token capacity, and
semantic protection of stock evidence. On the new HaluMem Medium independent population
(15 users, 120 questions, five development users sealed off) it moved **24/120 to
42/120**, **18 gains / 0 losses** in both capacity arms, with candidate evidence in
120/120. This is a genuine independent improvement on a new source and clears the
10-gain bar. The archive matched-token board is now 46/46 with the SEL5 semantic top-12 arm
(characters remain 46/46 on the SEL4 path). The exposed LoCoMo selector and the synthetic
provenance router are not fixed; full acceptance is not claimed. See
[`SEL5.md`](SEL5.md) and `outputs/context-selection-development/halumem-freeze.json`.

## SEL6 unified PersonaMem result

SEL6 adds a learned witness and complete-set head to the semantic ranking. On the new
PersonaMem-v1 32k independent population (15 personas, 120 questions, first-five stock)
it gained **5 / 0** at 6,000 characters and **74 / 0** at 8,064 matched tokens. The
matched-token arm passes the 10-gain bar; the character arm does not. The development
five-persona split was 6/0 characters and 46/0 tokens. PersonaMem 32k/128k/1M share
personas and questions; only 32k was used. HaluMem Medium/Long share all 20 users and
3,189 question texts; Long was not used. The strict HaluMem result remains 18/0; the
exposed alternative mapping is 30/58 characters (29/1) and 30/59 tokens (29/0).
