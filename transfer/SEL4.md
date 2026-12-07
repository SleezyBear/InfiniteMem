# SEL4 continuation: content witness guard and natural-conversation test

This document records the 2026-12-06 continuation after the first frozen 176,077-parameter
candidate. It is uncommitted experimental work. There is still no accepted production selector.

## What changed

The SEL4 stack keeps the frozen focused scorer and the three provenance-routed complete/stock
head pairs. It adds:

- **Active-conversation speaker preference.** When the question asks for the explicit preference
  of the first or second speaker, the selector looks at the latest conversation, keeps every
  stated preference already in stock, and may add the missing active preference. Every stated
  preference is protected from removal. This is a narrow semantic fallback; it is not evidence of
  general conversational reasoning.
- **Witness guard.** A 34,753-parameter content witness head scores stock originals and candidate
  units from the role/recency view. Stock messages above 0.60 are protected from capacity-forced
  removal. The same content prior ranks candidate edits; a size penalty prefers minimal edits.
- **Consensus stock gate.** A stock is returned unchanged only when both the stock-completeness
  head and a leave-in complete-set score agree; this removed a false-positive archive gate.
- **Natural-conversation path.** A LoCoMo witness/stock pair was trained on 80 questions from
  three development conversations. The selector uses full candidate histories and no dataset id,
  provenance prefix, question label, or evaluator annotation. It was frozen before the seven
  reserved conversations were opened.

The general complete/stock heads trained on fit/development (`general-complete-verifier.npz`,
`general-stock-verifier.npz`) were evaluated and rejected for the synthetic path: a content-only
all-head ensemble preserved 44/46 archive characters instead of 46/46. The provenance router
therefore remains for the synthetic complete/stock heads. This is a documented limitation, not a
generalization claim.

## Exposed regression results

Character budget, 6,000 serialized characters; the archive/previous/fresh/crowded rows are the
runtime SEL4 evaluation. The development and held-out rows are full-candidate replays and are
labelled as such.

| Panel | Before | After | Gains | Losses |
| --- | ---: | ---: | ---: | ---: |
| Archive | 34/46 | **46/46** | 12 | 0 |
| Previous natural repairs | 14/18 | **18/18** | 4 | 0 |
| Fresh omissions | 15/18 | **18/18** | 3 | 0 |
| Crowded failures | 8/8 | **8/8** | 0 | 0 |
| Development, full-candidate replay, 113 cases | 70/113 | **85/113** | 15 | 0 |
| Exposed 76, full-candidate replay | 18/76 | **76/76** | 58 | 0 |

At 8,064 matched tokens the archive is **44/46** (4 gains, 0 losses); previous, fresh-omissions
and crowded are complete with no losses. The two archive cases incomplete at the token allowance
are a capacity/search limitation, not a retrieval miss:

- `0761ec5434741ef52054db0b` ("How long do I walk my dogs on average?"): the token stock uses
  7,985/8,064 tokens. The single missing message scores complete 0.905 but gain -0.209 and
  hazard 1.16, so the current gain/hazard override rejects it. The selector instead accepts a
  ten-message package with complete 0.816 and gain 2.219, then removes five originals; the result
  is still incomplete. The correct single edit fits only after displacing about 65 tokens.
- `26b988d40f9ab6431271bedb` ("What time is my yoga class?"): the token stock uses 8,029/8,064
  tokens. The single missing message scores complete 0.934 with gain -0.746 and hazard -0.87;
  adding it needs about 110 tokens and removes one original, but the final gain check rejects the
  edit.

The safe fix is a strong-single-witness capacity repair that trusts the complete-set score and the
witness prior while protecting every stock witness. It was not applied to the frozen SEL4 run
after the natural-conversation candidate was frozen; it remains the next targeted experiment.

The 76 cases are now exposed development evidence. The 58/0 replay is a strong regression, not
untouched validation.

## Natural-conversation selector

Training used only `conv-26`, `conv-30` and `conv-41` (80 sampled questions). The frozen
development result was 43/80 before and 48/80 after, 5 gains and 0 losses. The seven reserved
LoCoMo conversations (`conv-42`, `conv-43`, `conv-44`, `conv-47`, `conv-48`, `conv-49`,
`conv-50`) were opened once after `locomo-freeze.json` fixed the models, code hashes, thresholds,
sample algorithm, 120-case limit and acceptance criteria.

## Independent result

The frozen candidate was opened once on 120 category-stratified questions from the seven reserved
LoCoMo conversations. The full candidate histories were available to the selector in both arms;
this isolates selection from retrieval misses. `candidate_has_witness` is 120/120 in both arms.

| Arm | Before | After | Gains | Losses | Strict all-evidence after |
| --- | ---: | ---: | ---: | ---: | ---: |
| 6,000 characters | 73/120 | 74/120 | **1** | **0** | 54/120 |
| 8,064 matched tokens | 86/120 | 86/120 | **0** | **0** | 64/120 |

The independent-quality gate required at least 10 gained completions and zero losses in each arm.
**It is not met.** The selector preserves necessary information (zero losses) but does not deliver
substantial independent improvement; one character-budget recovery and no token-budget recovery is
not substantial. The seven conversations are now exposed and cannot be reused as untouched
validation.

The process measured 236.8 MB final working set, **360.7 MB peak**, and 344.2 MB private commit.
The peak is below the 500 MB absolute ceiling but above the 250 MB target; the earlier 25,000-text
compact profile remains 201.3 MB peak. The full-history independent harness is heavier than the
production compact-pool path.

## Remaining blockers

- The independent natural-conversation gate fails on both substantial-improvement and token-arm
  criteria; a new independently held natural population is required after any further change.
- The two archive cases incomplete at the token allowance remain: the correct single evidence edit
  is blocked by the gain/hazard or final-gain screen while the token stock is already at
  7,985/8,064 or 8,029/8,064.
- The synthetic complete/stock path still uses provenance routing. A content-only all-head
  ensemble preserved 44/46 archive characters and 84/113 development, so it was not adopted.
- The full-history independent harness peaks above the 250 MB target; the compact 25,000-text
  path remains below it.

## Reproduction

```powershell
$env:PYTHONPATH = 'scripts;.'
$infmemPython = '.\.venv\Scripts\python.exe'
& $infmemPython -sB -m research.context_development.evaluate previous fresh-omissions crowded archive --frozen-final --focused
& $infmemPython -sB -m research.context_development.evaluate development held-out --frozen-final --focused
& $infmemPython -sB -m research.context_development.evaluate_locomo_independent
```

The first two commands write SEL4 receipts; the last opens the frozen independent sample once.
No answering model is called. No production integration, Git operation, protected Set B access,
paid resource or network change was made.
