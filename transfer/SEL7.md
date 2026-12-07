# SEL7: genuine Compression, corrected evidence, unified selector

SEL7 continues after the evaluation-baseline audit. It replaces first-k stock comparisons
with cached genuine Compression stock contexts, corrects evidence-group semantics, and
evaluates one content-only selector across conversation populations. No independent
acceptance is claimed.

## Evidence and evaluation integrity

- **Genuine Compression.** Every case stores the exact character and matched-token stock
  IDs delivered by the unchanged runtime plus the exact routed candidate pool.
- **LoCoMo collective evidence.** The original builder stored all annotated evidence ids
  in one group, which `witnesses()` treats as alternatives. The corrected builder gives
  each evidence id its own group, so all annotated evidence is required. Prior LoCoMo
  totals are invalid for comparison.
- **HaluMem duplicate ids.** Repeated question prefixes produced duplicate case ids (the
  independent 120 file had 114 unique ids). The builder now includes the session index
  and question ordinal. The early development file was regenerated with unique ids.
- **Thread-aware candidates, strict evidence.** Adjacent question/answer turns are used
  as candidate units, but evidence groups are **not** merged by adjacency. Adjacency
  alone does not establish informational equivalence, and a supporting question may be
  indispensable to its answer. Strict annotated groups remain the acceptance metric;
  earlier merged-group results are historical diagnostics only.
- **LoCoMo audit.** Of 423 multi-evidence questions, 246 contain at least one evidence
  turn with no answer-token overlap and 100 have none at all. Answer-token overlap is
  not treated as a necessity test. The strict annotated board remains acceptance; an
  answer-grounded facet board is kept only as an audit artifact (`locomo-*-facets.json`).
- **Capacity.** Character cost uses the original serialization shell and exact message
  costs; token cost uses the pinned Qwen tokenizer meter. Stocks are verified to be
  subsets of the cached candidate pools.

## Unified selector

`research/context_development/unified.py` is content-only:

- precomputed MiniLM semantic ranking;
- a learned witness head and complete-set head;
- a removal-risk head;
- a sufficiency gate built from stock structure and witness summaries;
- conversation-thread candidate units (a message plus an adjacent question/answer);
- exact capacity checks and reply-closure removal;
- a stock-witness preservation guard and a witness-preservation check.

A collective pair verifier was trained on genuine stock perturbations and on-policy
proposal pairs. It preserves the synthetic boards but over-rejects archive and PersonaMem
gains, so it is retained as a diagnostic and is not deployed by default. A separate
`collective.py` receipt records the experiment.

## Results against genuine Compression

Final preservation-first candidate, strict annotated evidence semantics:

| Population | Arm | Before | After | Gains | Losses |
| --- | --- | ---: | ---: | ---: | ---: |
| PersonaMem 120 exposed independent | characters | 60 | 70 | **10** | **0** |
| PersonaMem 120 exposed independent | matched tokens | 87 | 100 | **13** | **0** |
| Archive 46 | characters | 34 | 46 | 12 | 0 |
| Archive 46 | matched tokens | 40 | 46 | 6 | 0 |
| Previous 18 | characters | 14 | 16 | 2 | 0 |
| Previous 18 | matched tokens | 18 | 18 | 0 | 0 |
| Fresh 18 | characters | 15 | 16 | 1 | 0 |
| Fresh 18 | matched tokens | 18 | 18 | 0 | 0 |
| HaluMem early 36 | characters | 32 | 35 | 3 | 0 |
| HaluMem early 36 | matched tokens | 35 | 36 | 1 | 0 |
| LoCoMo 120 exposed collective | characters | 53 | 55 | 5 | 3 |
| LoCoMo 120 exposed collective | matched tokens | 64 | 67 | 3 | 0 |

PersonaMem, archive, previous, fresh and HaluMem are now preserved with zero losses.
The answer-grounded facet board was also run over all 120 exposed cases: 5 gains / 3
losses at characters and 4/0 at tokens. Answer-item grouping is not used as a gate; the
strict annotated board remains authoritative.

LoCoMo remains the unresolved population: the character arm has three losses and five
gains; the token arm has three gains without losses. Both are below the ten-gain bar.

## Comparisons

- On PersonaMem development, semantic-only selection alone was 38 gains / 4 losses at
  characters and 44/0 at tokens against the earlier stock; the trained heads remove the
  losses and add token gains. The final genuine-Compression independent board is 10/0
  and 13/0.
- Archive is 46/46 both arms; the old SEL4 archive selector also reached 46/46.
- The collective verifier and threshold/gate sweeps are preserved as negative results;
  they did not produce a uniform zero-loss selector.

## Performance

Deployment-path measurement on the pinned 25,000-distinct-message history, 30 distinct
queries, character budget only (`matched=False`), identical runtime and caches:

- Compression stock: **743.5 ms median**, 1,019.4 ms P95, 1,682.1 ms maximum.
- Unified selector: **927.4 ms median**, 1,147.9 ms P95, 1,230.2 ms maximum.
- Paired overhead: **165.3 ms median**, 195.7 ms P95, 213.3 ms maximum; ratio
  1.227 median, 1.291 P95.
- Selector stage: **179.0 ms median**, 209.9 ms P95, 334.8 ms maximum.
- Memory: **324.7 MB working set, 369.8 MB peak, 431.6 MB private commit**.
- Update append: 399.2 ms.

A separate paired run that assembled **both** the character and token arms for every
query measured 5,785 ms stock / 5,982 ms unified median. That six-second figure is an
evaluation-harness path, not a single-arm deployment request: the token-arm packing and
card construction dominate it. The character deployment path is ~1.0 s; the selector
adds ~190 ms (23% median overhead). The remaining latency task is to reduce that
selector overhead and to profile/optimize the token-arm path if it becomes the deployed
arm. Five-query character profiling measured 970.7 ms median / 1,811 ms P95.


### Token-arm deployment path

With the token budget as the sole deployment arm, 30 distinct queries:

- Compression token stock: **1,767.9 ms median**, 2,490.3 ms P95, 7,797.2 ms cold max.
- Unified selector: **1,828.1 ms median**, 2,168.6 ms P95, 2,202.2 ms max.
- Paired overhead: **117.7 ms median**, 180.0 ms P95; ratio 1.071 / 1.127.
- Selector stage: **181.0 ms median / 214.9 ms P95**.
- Memory: **322.8 MB working / 372.8 MB peak / 433.4 MB private**.

A process-level cache for question-independent per-message token parts reduced the warm
token path from 5.2 s to 1.8 s; the first cold request still pays 7.8 s for 25k part
encodings. The selector adds ~118-181 ms. Persisting/warming the part cache during
indexing is the remaining token-path optimization.

## Verification

`pytest` 206 passed, `ruff check .` passed, `pip check` passed. No answering-model calls,
protected Set B access, production integration, paid resources, or Git operations.

## Remaining blockers

1. LoCoMo characters have two losses and six gains; the strict collective board remains
   unresolved despite thread semantics, thread candidates, session candidates and
   collective verifier work.
2. LUFY and ConvoMem are exposed: LUFY has prior iteration8 external-run artifacts and
   ConvoMem has prior iteration8 code and 7,971 indexed artifacts. Neither is independent.
   No untouched independent population has been consumed. MemUse (CC-BY-NC-4.0, 40 users)
   is a pending candidate with no prior artifact outputs; REALTALK is Apache-2.0 but its
   data files are not acquired. Neither has been opened.
3. The 250 MB preferred memory target is exceeded; 370 MB peak is within the 500 MB
   ceiling. The selector adds ~190 ms to the 1.0 s character deployment path; this is
   not yet acceptable latency and remains an optimization blocker.
4. LUFY and ConvoMem are **exposed**: LUFY has prior iteration8 external-run artifacts and
   ConvoMem has prior iteration8 code and 7,971 indexed artifacts. Neither is independent.

## Artifacts

- Fixtures: `outputs/context-selection-development/fixtures/*.jsonl`.
- Final results: `personamem-independent-candidate2.json`, `archive-threadsem.json`,
  `previous-threadsem.json`, `fresh-threadsem.json`, `halumem-early-candidate3.json`,
  `locomo-independent-candidate3.json`.
- Latency: `natural-25000-unified-paired.json`.
- Code: `research/context_development/unified.py`, `train_unified.py`, `fixtures.py`,
  `fixture_eval.py`, `evaluate_synthetic_unified.py`, `collective.py`,
  `locomo_facets.py`, `profile_paired_25k.py`.
