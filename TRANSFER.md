# InfiniteMem project transfer

Snapshot captured on December 6, 2026, Pacific time. This repository contains the production research scaffold, 65 numbered experimental stages, Checkpoints 1–4, and the subsequent dedicated context-selection project. Production still uses two-seed BM25 with original whole-bundle assembly. **There is no accepted dedicated selector.** The latest compact model had recovered none of the 12 known archive omissions; the 2026-12-06 completeness-guided candidate now recovers **12/12** and preserves **34/34** at 6,000 characters on that exposed board, and it recovers the four previous natural repairs and all three fresh-omission cases with no exposed-board losses. That is regression performance, not independent validation. The frozen candidate was evaluated once on the 76 reserved cases: 1 gain / 1 loss at 6,000 characters and 3 gains / 0 losses at 8,064 matched tokens. The character independent-quality gate is **not met**, so the project is not complete. The two prepared development jobs were interrupted and subsequently resumed; the transfer package was repaired on 2026-12-06.

A later 2026-12-06 continuation added a content-trained witness guard and a narrow active-conversation speaker-preference repair. On the exposed regression panels the new selector is complete on archive **46/46** (12 gains, 0 losses), previous natural repairs **18/18** (4/0), fresh omissions **18/18** (3/0) and crowded failures **8/8**; the exposed full-candidate development replay is **85/113** (15/0) and the exposed 76 held-out replay is **76/76** (58/0). These are exposed regression results, not new independent validation. A separate natural-conversation selector trained on three LoCoMo development conversations was frozen before the seven reserved conversations were opened. Its independent result is **1 gain / 0 losses** at 6,000 characters and **0 gains / 0 losses** at 8,064 matched tokens on 120 questions; the required substantial-improvement gate of 10 gains per arm is **not met**, with zero losses and a 360.7 MB peak in the full-history harness. The seven conversations are now exposed. The provenance router still remains for the synthetic complete/stock heads: a content-only ensemble lost two archive repairs. The archive matched-token omissions are recovered by the semantic top-12 arm; the archive character arm still uses the SEL4 provenance replacement. See [`SEL4.md`](transfer/SEL4.md).

## Transfer repair, 2026-12-06

The first transfer write was interrupted at 01:28. `transfer/HISTORY.md` was a 17,032-byte NUL
file, and 17 local links pointed at absent indexes or narrative documents. The machine-readable
indexes, inventories, hashes, case index, git snapshots and interruption state were regenerated
from the repository. The missing narrative documents were reconstructed from the original
reports, receipts and ledgers: [`HISTORY.md`](transfer/HISTORY.md), [`MODELS.md`](transfer/MODELS.md),
[`INTERRUPTION.md`](transfer/INTERRUPTION.md), [`CASES.md`](transfer/CASES.md),
[`DATA.md`](transfer/DATA.md) and [`VERIFICATION.md`](transfer/VERIFICATION.md). The reconstruction
states explicitly where a source is unavailable rather than inventing content.

Interrupted feature preparation was resumed from verified artifacts. Token grounding completed;
focused feature preparation completed at 1,317 fit and 278 development parts with zero skipped
cases. Training and evaluation of the focused model are recorded in the interruption and model
documents. New `--prepare-only` and completion-manifest checks prevent an incomplete feature
population from entering training. No fresh or protected evaluation was opened.

## Start here

| Need | Where to look |
| --- | --- |
| Exact history of Iterations 1–65 | [Numbered experiment map](transfer/iterations.md), [machine-readable map](transfer/iterations.json), and [historical findings and gaps](transfer/HISTORY.md). Each linked original report is the authority for its full protocol, variants, tables and negative results. |
| Dedicated-model phases, methods and results | [Dedicated model record](transfer/MODELS.md), [weight and checkpoint metadata](transfer/model-artifacts.json), [feasibility study](docs/CONTEXT_SELECTION_FEASIBILITY.md), and the [continuous-development record](research/context_development/DEVELOPMENT.md). |
| Where the interrupted jobs stopped | [Interruption and recovery](transfer/INTERRUPTION.md), [checkpoint inspection](transfer/interruption-state.json), and [the exact prior development brief](transfer/continuous-development-brief.txt). |
| Individual failures and original-context traces | [Case navigation](transfer/CASES.md), [case lookup index](transfer/case-index.jsonl.gz), and [indexed ledger counts and schemas](transfer/case-index-manifest.json). |
| Research corpora, licenses and boundaries | [Data and evaluation custody](transfer/DATA.md), [external data catalog](docs/DATASETS.md), [published pins](docs/datasets.manifest.json), and [current pin presence](transfer/dataset-presence.json). |
| Any local file including ignored material | [Recursive artifact catalog](transfer/artifacts.csv.gz), [coverage and access errors](transfer/inventory-summary.json), and [content hashes checked during transfer](transfer/verified-file-hashes.json). |
| Git history and local work | [Git history](transfer/git-history.txt), [working-tree status](transfer/git-status.txt), [tracked changes](transfer/git-working-tree-diff.txt), and [staging-area changes](transfer/git-index-diff.txt). |

The catalog records paths, logical sizes, nanosecond modification times, Git visibility and scope. Filter by a directory prefix and then by file names such as `freeze`, `manifest`, `receipt`, `ledger`, `trace`, `progress`, `ablation`, `resource`, `training`, `calibration` and `.npz`. The catalog includes interrupted, replaced, untracked and ignored material alongside finalized results. It excludes its own generated transfer files to avoid self-reference. This working directory contains the actual datasets, model weights and receipts. Copying the Git checkout alone would omit most of them. Transfer restricted run material only through its existing custody procedure.

## Objective and design

InfiniteMem records original user and assistant messages and supplies sufficient, appropriate historical evidence before an application calls an answering model. A correct context identifies the relevant experience, distinguishes earlier and current states, preserves authorship and chronological context, includes necessary support, and allows multiple source-verified ways to answer. Judgments about whether a context is sufficient, whether it is ideal, and whether an LLM actually answered correctly are separate. Historical answer studies establish causality where possible. Dedicated selector work measures delivered context with **zero answering-model calls**.

- Keep the original text, record ID, conversation identity, timestamp, ingestion order, role, assistant model attribution and any explicit reply pointer. Preserve uncertainty and qualifications. Keep adopted assistant suggestions together with the user's endorsement when the distinction matters. Reconstructable SQL indexes, vectors and relationship edges are derived. Original messages remain intact without shortening, deletion, generated summaries or lossy compaction.
- SQLite `MessageStore` owns durable originals, transactions, FTS5 and the pending-answer guard. The original replay admits up to 12 lexical candidates and selects up to two BM25 seeds, expands reply and adjacent neighbors, and offers intact bundles under the serialized allowance. Explicit replies, adjacency and provisional association edges carry different evidentiary weight. Original graph edges use a limited same-conversation lookback and continuation cues. [Storage and guard](src/llm_memory_lab/store.py) · [Retrieval and rendering](src/llm_memory_lab/memory.py) · [Derived indexes](src/llm_memory_lab/derived.py)
- Memory recording, indexing, association updates, retrieval and assembly are synchronous and take place outside answering inference. An uncertain completion leaves the guard pending. The application records confirmed attributed responses. Independent clients with other databases or calling LM Studio directly can violate the same-database exclusion guarantee. [Turn lifecycle](src/llm_memory_lab/lifecycle.py) · [Answering adapter](src/llm_memory_lab/lm_studio.py) · [CLI](src/llm_memory_lab/__main__.py)
- Experimental **Compression** has calibrated lexical, semantic and anchor fusion, its historical admission rule and provenance-aware fallback. Iteration 12's corrected Compression with weak-vote rescue and Tiered fallback was frozen for independent validation. Keep the precise baseline named in each experiment. Compression, the formal Checkpoint 4 candidate, later experimental arms and the production default are distinct. [Admission](src/llm_memory_lab/iteration11_rules.py) · [Packing](src/llm_memory_lab/assembly.py) · [Iteration 12](docs/ITERATION12.md) · [Checkpoint 4 pin](docs/checkpoint4.freeze.json)
- The answering model interprets user intent, reasons over the supplied evidence and answers. The memory engine exposes the original basis for several plausible interpretations and preserves insufficiency when the history cannot resolve them. It does not create personal facts or silently settle ambiguity. The answering model has no memory-writing authority. The repository includes historical Qwen and Gemma harness code for separate, explicitly authorized experiments.

## Mandatory selector acceptance

All of these gates apply. Previously reviewed or exposed cases remain regression evidence. Independent families remain sealed from fitting and model selection. If a final evaluation informs further development, acquire a new independent population before making generalization claims.

| Gate | Required outcome |
| --- | --- |
| Archived repairs | Recover all 12 known omissions at equal context allowance and preserve all 34 sufficient archive contexts. |
| Crowded same-topic errors | Resolve all eight known wrong-conversation failures while keeping the original experience distinct from related experiences. Preserve essential support and attribution as well as the direct answer. |
| Natural repair regressions | Recover all four previously unused natural-conversation repairs and the remaining fresh-conversation omissions. These previously exposed panels are regressions now. |
| Functional coverage | Preserve reasons, corrections, cancellations, historical state, source chronology, support, attribution, implicit references, separate experiences, multiple complementary facts and alternate sufficient originals. Preserve genuine ambiguity and distinguish a missing original from missing information. |
| Independent quality | Demonstrate substantial improvement on genuinely independent natural families with zero observed loss of necessary information or essential support. A model that avoids changing every context does not qualify. Context-only judging is required and annotations never enter live selection. |
| Capacity | Use identical allowances for the model arm and its baseline. The historical test uses 6,000 serialized characters. The verified Qwen experiment budgets 8,064 input tokens plus 128 output tokens within 8,192, with prompt framing and question accounted for. Char-stock plus token headroom is a separate diagnostic. |
| Resource envelope | CPU only, total memory-system peak target 250 MB and absolute ceiling 500 MB in decimal bytes. Report indexing, cold and warm retrieval, updates, private commit and whole-process peak RAM. Stress at least 25,000 distinct real messages including dense history. Keep request and append overhead low. |
| Runtime lifecycle | New information available after indexing without retraining. No memory work during answering inference and no dependence on that model. No generative memory inference. Keep original memories intact and dependencies safe. |

Continue systematic development through recoverable failures. The earlier brief imposes no arbitrary iteration or execution deadline. Prioritize serious information losses over minor unneeded context. Extra information matters when it displaces essentials, misleads the answer or costs too much. No production integration before all gates pass. No unauthorized system, account, security, network, infrastructure or paid-resource changes. No staging, commits or pushes without explicit approval. This transfer does not resume the interrupted work.

## What is established

1. **Finding and delivering are separate.** Compression often admitted the needed original, then fallback restarted from an empty selection and spent the budget on earlier material. An evaluator can fit all 12 known character-budget repairs with previously delivered reviewed background, but all 12 require some displacement. The corresponding equal-token comparison has six remaining omissions that can fit if some incumbents move out. The usefulness of many incumbents is unjudged. [Exact capacity audit](outputs/context-selection-development/same-capacity-recovery-ceiling.json)
2. **Verified links have real value.** Iteration 32 raised both-state delivery from 79/111 to 107/111 and showed 30 paired required-group gains with zero losses on its 157 questions. Automatic similarity searches, parser rules and traversal regularly confuse different events. Retain native reply evidence and clear provenance. Use evaluator-verified links only as controls. [Verified links](docs/ITERATION32.md) · [Graph construction](docs/ITERATION50.md) · [Parser test](docs/ITERATION51.md)
3. **Narrow repairs can work.** Iteration 65 restored the firsthand yoga switch from 7 AM to 6 PM at the historical allowance, with earlier state and chronology preserved. Kyoto and Element Financial benefited from verified reservations. A OneDrive tentative correction added distinct firsthand migration information. Those results support targeted evidence preservation. They do not establish automatic link reliability across histories. [Context-only results](docs/ITERATION65.md)
4. **Strong individual ranking does not establish collective sufficiency.** The token-level development model got 269/270 matched individual comparisons right. The subsequent direct set predictor completed only 8/46 archive contexts against 34/46 stock and lost necessary material in all eight crowded regression cases. Add-only repair preserved the baseline and recovered only one known omission with extra headroom, zero at the original capacity. [Token interactions](docs/CONTEXT_QUESTION_INTERACTION.md) · [Direct sets](docs/CONTEXT_EVIDENCE_SET.md) · [Add-only repair](docs/CONTEXT_REPAIR.md)
5. **The implementation can be profiled within RAM on the real large index.** The isolated packet-cache experiment reused exact indexed wordpieces in a 25,000-distinct-text history and measured 906 ms median and 199.5 MB peak for an earlier selector. The compact-verifier variant measured 1,131 ms median and 201.2 MB peak on five probes before the last assembly optimization; the later isolated sample measured 1,307 ms median and 200.5 MB. Small samples and concurrent research load limit precision. These samples do not qualify the functional model. [Cached profile](outputs/context-selection-development/natural-25000-trained-character-only-cached.json) · [Compact profile](outputs/context-selection-development/natural-25000-compact-character-only-cached.json)

## Current blocker and usable starting point

Keep the constructor, guarded native store, original rendering, exact measurement and batched index access. The 2026-12-06 stack adds a complete-set verifier, a stock-completeness preservation gate, multi-source constructor offers and capacity-forced removals that are verified against the complete-set head. At 6,000 characters the exposed board now reports:

- archive: **12 gains / 0 losses**, 46/46 complete;
- previous natural repairs: **4 gains / 0 losses**, 18/18 complete;
- crowded failures: **0/0**, 8/8 preserved;
- fresh omissions: **3 gains / 0 losses**, 18/18 complete.

The matched-token comparison gains four and loses none on the archive (40/46 to 44/46); the other three panels are complete on that arm. Two archive cases remain incomplete at the token allowance; that is a capacity/search diagnostic, not a character-board loss.

None of these are independent results. The archive is training/regression, and the previous/crowded/fresh-omissions panels are exposed. The frozen candidate was then evaluated once on the 76 reserved cases: at 6,000 characters it gained **1** and lost **1** (18/76 complete before and after); at 8,064 matched tokens it gained **3** and lost **0** (49/76 to 52/76). The character independent-quality gate is **not met**, and one recovery is not substantial. The 76 cases are now exposed and cannot serve as untouched final validation. A further candidate requires a new independently held natural population. Do not claim deployment or final generalization. [Frozen candidate](transfer/FINAL_FREEZE.md) · [Interrupted follow-up](transfer/INTERRUPTION.md)

The SEL4 continuation improved the exposed board to archive 46/46 (12/0), previous 18/18 (4/0), fresh 18/18 (3/0), crowded 8/8, full-candidate development 85/113 (15/0) and the exposed 76 replay 76/76 (58/0). Its separate content-only LoCoMo selector was frozen and evaluated once on 120 questions from seven reserved conversations: **1 gain / 0 losses** at 6,000 characters and **0 gains / 0 losses** at 8,064 matched tokens. The 10-gain-per-arm substantial-improvement gate is **not met**; zero losses is preservation, not progress. Candidate evidence was present in all 120 full-history cases, so the failure is selection. The seven conversations are now exposed, and a new independent population is required. [SEL4 record](transfer/SEL4.md)

SEL5 replaced the trained natural-conversation head with a precomputed MiniLM bi-encoder ranking. On the new HaluMem independent population (15 users, 120 questions, collective evidence mapping, first-20 stock), it gained **18** and lost **0** at both 6,000 characters and 8,064 matched tokens (24/120 to 42/120; candidate evidence 120/120). This clears the 10-gain independent bar on a genuinely new source. It is not full acceptance: the archive matched-token board is **46/46** with the semantic top-12 selector (characters remain 46/46), the exposed LoCoMo selector result remains 1 gain / 0 losses at characters, and the synthetic complete/stock path still uses provenance routing. The independent process used 282.9 MB working set and 322.1 MB peak. [SEL5 record](transfer/SEL5.md)

SEL6 unified the semantic ranking with learned witness/completeness heads and opened a second new population, PersonaMem-v1 32k (five development personas, fifteen independent). On 120 independent questions it gained **74** and lost **0** at 8,064 matched tokens, but only **5** and lost **0** at 6,000 characters; the character arm fails the 10-gain bar. PersonaMem 32k/128k/1M share personas and questions, so only 32k was used; the five-persona development split was 6/0 characters and 46/0 tokens. HaluMem Medium and Long share all 20 users and 3,189 question texts; Long was not used. A corrected HaluMem alternative mapping moves the exposed population to 30/58 characters (29/1) and 30/59 tokens (29/0). The character-budget generalization gate remains unmet. [SEL6 record](transfer/SEL6.md)



## Local reproduction and checks

The working directory is `C:\Users\apple\Desktop\Projects\InfiniteMem`. The host runs Windows 10 build 19045, native PowerShell, 64-bit Python 3.12.10, four physical/logical cores, and 8,454,086,656 bytes of reported RAM. The measured CPU is Intel Core i5-5675R at 3.10 GHz. The semantic runtime is ONNX Runtime CPU with the pinned MiniLM encoder, 384-dimensional original embeddings, compact 32-dimensional projected wordpieces in the later phases, and no GPU requirement. The Pavilion LM Studio model belongs to historical answer trials only. [Installed packages](transfer/installed-packages.txt) · [Python project](pyproject.toml) · [Runtime lock](requirements.lock) · [Semantic lock](requirements-semantic.lock) · [Encoder artifact pin](src/llm_memory_lab/minilm.json)

```powershell
Set-Location 'C:\Users\apple\Desktop\Projects\InfiniteMem'
$env:PYTHONPATH = 'scripts;.'
$env:OPENBLAS_NUM_THREADS = '1'
$infmemPython = '.\.venv\Scripts\python.exe'
& $infmemPython -VV
& $infmemPython -sB -m pip check
& $infmemPython -sB -m ruff check .
& $infmemPython -sB -m pytest -q
```

Run these fixture checks before further work. The application CLI `doctor` contacts the answering server, and `smoke` generates a response. Those commands are outside selector development. Keep any existing `.env` local and private. Configuration names include `LM_STUDIO_BASE_URL`, `LM_STUDIO_MODEL`, `LM_STUDIO_API_KEY`, `LM_STUDIO_TIMEOUT_SECONDS`, `LM_STUDIO_MAX_TOKENS`, `MEMORY_DB_PATH`, and `LM_API_TOKEN` in historical Qwen shells. The transfer contains names only. Existing optional parser and conversion dependency trees are workspace-local. No new dependency or system setup was added by the transfer.

Historical acquisition commands, coverage, conditions and setup are in [README](README.md) and [external evaluation](docs/EXTERNAL_EVALUATION.md). Use metadata and existing pins for formal protected inventories. Use the [recovery instructions](transfer/INTERRUPTION.md) for the unfinished research when authorized. Preserve all stored contexts, receipts and pinned inputs before doing so.

## Coverage verification and limits

The inventory covers tracked and ignored files using filesystem enumeration plus read-only Git status and history. The code and report catalogs are linked by exact paths. The case index uses selected permitted ledgers; remaining historic fixtures, raw archived scores, batch receipts and diagnostics remain indexed at file level. Restricted evaluation data was inventoried by metadata only. No new inference, training, production changes, cleanups, staging, commits or pushes occurred during this transfer.

Use [verification and limits](transfer/VERIFICATION.md) for the final counts, gaps in surviving reports, inaccessible directories, current dataset manifest discrepancies and the exact validation performed. Neither a historical report's assertion that a file existed nor the mere presence of a partial checkpoint establishes that the file is currently present, complete or accepted.

SEL7 replaced the invalid first-k stock baseline with cached genuine Compression stocks and corrected the LoCoMo collective-evidence and HaluMem duplicate-id defects. Against genuine Compression the preservation-first unified selector reaches 10/0 characters and 13/0 matched tokens on the exposed 120-question PersonaMem independent board; strict evidence with thread/session candidate units restores archive to 46/46 both arms and preserve previous, fresh and HaluMem early with zero losses. LoCoMo collective is 5/3 characters and 3/0 tokens and remains unresolved. The complete 25,000-message pipeline measured the single-arm deployment profile at **1,004.1 ms median / 1,112.5 ms P95** versus **800.7 ms / 1,000.8 ms** for Compression stock, a **187.7 ms median overhead (ratio 1.233)** and **370.2 MB peak**. The token-arm deployment path measured 1,828.1 ms median / 2,168.6 ms P95 after caching question-independent token parts; the selector adds 118-181 ms. A separate both-arm harness measured ~6 s by assembling both capacity arms per query. PersonaMem, HaluMem and LoCoMo are exposed; no untouched independent population has been consumed and the project is not complete. [SEL7 record](transfer/SEL7.md)
