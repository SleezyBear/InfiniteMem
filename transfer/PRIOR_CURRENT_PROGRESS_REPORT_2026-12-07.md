# InfiniteMem — Current Progress Report

**Audit date:** 2026-12-07 (Pacific time)  
**Repository:** `C:\Users\apple\Desktop\Projects\InfiniteMem`  
**Audited handoff commit:** `692d5c8c032a07e92e551e7afc33d8d1cec12d8f` — `handing off` — 2026-12-07 06:59:08 -0800  
**Current HEAD:** `692d5c8c032a07e92e551e7afc33d8d1cec12d8f` (`main`, `origin/main`)  
**Status:** **Not complete. No selector is accepted for production. Production remains unchanged.**

**Revision 2 (2026-12-07 10:33):** Re-inspection of the filesystem after the first report found additional post-REALTALK work that was only partly documented. The report now separates the strongest validated candidate (A), the latest saved implementation (B), and the interrupted work (C) in §11. The strongest validated candidate, the REALTALK result, and the acceptance verdict are unchanged. The original report named the main late artifacts but omitted or under-described the scope-repair integration status, the exact-transition model and its missing evaluation, the current-code reference run, and the final discovery diagnostics; see §11.5.

---

## 0. Executive summary

1. The commit named **`handing off`** is `692d5c8c032a07e92e551e7afc33d8d1cec12d8f` (2026-12-07 06:59:08 -0800). It is still HEAD. All work after it is uncommitted: 13 modified tracked files, 21 pre-existing untracked source/test/doc files (plus this report), 0 staged changes, no later commit.
2. The **strongest exposed-board candidate** is the attribution-aware `personal-repack` selector built on the four SEL7 heads plus two retention heads:
   - model hash `55b254043c288b342bb7a078933ccdb8e11140c7c2b77a08f5ac451586854617`;
   - **zero losses on all seven exposed boards**, with archive `46/46`, LoCoMo `58/120`, PersonaMem `70/120` characters and `100/120` matched tokens;
   - **not accepted**: the prospective REALTALK test scored `37/120` characters with **4 gains / 1 loss** and `43/120` tokens with **3 gains / 0 losses**. The required 10-gain, zero-loss independent gate is not met.
3. The **handoff SEL7 model** remains the safer independent comparator on REALTALK (`4/0` characters, `3/0` tokens), but it has three exposed LoCoMo character losses and also misses the 10-gain bar. No model passes all mandatory gates.
4. The **newest** branch, `novel-exchange` (model `f69d…`), is **not** the strongest: it improves PersonaMem tokens to `14/0` but drops to `4/0` on LoCoMo characters and `7/0` on PersonaMem characters, and its discovery expansion produced no delivered character benefit.
5. A strict gate audit finds an overclaim that is not obvious in the narrative docs: the **natural repair regressions gate is not met**. The final candidate recovers only `2` of `4` incomplete previous cases and `1` of `3` incomplete fresh cases. The other four cases have a witness in the pool, cost `5,828–5,988` characters (inside the 6,000 budget), and remain incomplete. This is a selection failure, not capacity.
6. **Resource gate is partial:** character peak working set is `198.5 MB` (under the 250 MB target), but token peak is `317.7 MB` (over the 250 MB target, under the 500 MB ceiling). The final selector adds **`327.5 ms` median / `839.9 ms` P95** on characters and **`521.0 ms` / `1,016.2 ms`** on tokens, far above the provisional `50 ms / 100 ms` warm-overhead design budget.
7. Integrity is good: all inspected model artifacts load; pinned model hashes match; **218 tests pass**, Ruff is clean, and `pip check` is clean. The prospective REALTALK freeze hash `007b…` matches, its 120 cases are unique, and the release file hashes match the recorded source revision.
8. There are documentation/accounting defects. Most importantly, the reported `109,628` “learned” SEL7 head parameters are **stored arrays including normalization buffers**; the correct trainable count is **`106,252`**. The reported `196,314` matched-token head count is a hybrid and overstates trainable parameters by `3,376`; the correct trainable token-stack count is **`192,938`**. Several transfer docs are stale and still say no independent population was consumed.
9. No untouched independent population remains. PersonaMem, HaluMem, LoCoMo, archive, previous, fresh, crowded, LUFY and ConvoMem are exposed; MemUse has prior Iteration 41 development exposure; REALTALK was opened once and is now exposed. The project is not complete and no production rollout is justified.
10. **Latest saved Codex work after the validated candidate:** the scope-aware occurrence repair exists only as a standalone `event_occurrences.py` module plus an exposed replay receipt, and is **not integrated** into `personal-repack`; a current-code reference run (`takeover-personal-learning-reference.json`, 09:19) confirms the candidate on development boards; an unpaired novel-exchange evaluation (`takeover-novel-exchange.json`, 09:17, model `f69d…`) is complete but rejected; and a newer exact-transition exchange model (`takeover-exact-transition-fit.npz`, `7555…`, 09:26) is **fitted but never evaluated**. The exact-transition model was trained on 5,578 REALTALK-exposed rows, so it cannot supply independent REALTALK evidence. This is the interrupted continuation point; see §11.

---

## 1. Handoff and working-tree state

### 1.1 The `handing off` commit

| Field | Value |
| --- | --- |
| Full hash | `692d5c8c032a07e92e551e7afc33d8d1cec12d8f` |
| Short hash | `692d5c8` |
| Subject | `handing off` |
| Author date | 2026-12-07 06:59:08 -0800 |
| Branch | `main`, tracking `origin/main` |
| Commits reachable from HEAD | 24 |
| Commit size | 219 files changed, 928,153 insertions, 0 deletions |
| Later commits | None |

The commit contains the Iteration 56–65 reports, the SEL7 transfer record, the context-selection development record, and the associated research/test files. It is the handoff boundary, not an acceptance point.

### 1.2 Post-handoff work is uncommitted

`git status` at audit time:

- **13 modified tracked files:** `TRANSFER.md`, `research/context_development/DEVELOPMENT.md`, `engine.py`, `fixture_eval.py`, `fixtures.py`, `profile_paired_25k.py`, `semantic_features.py`, `unified.py`, `research/context_repair/runtime.py`, `scripts/iteration64_packing.py`, `transfer/DATA.md`, `transfer/EVALUATION_AUDIT.md`, `transfer/MODELS.md`.
- **21 pre-existing untracked files** (143,719 bytes total; this report adds one more untracked file): new research modules (`attribution.py`, `audit_delivery.py`, `bge.py`, `discovery.py`, `evaluate_discovery.py`, `evaluate_evidence_state.py`, `event_occurrences.py`, `evidence_state.py`, `live_selector.py`, `marginal.py`, `novel_exchange.py`, `retention.py`, `source_binding_discovery.py`, `temporal.py`, `validate_realtalk.py`), `research/context_repair/tools/token_parts.py`, four new tests, and `transfer/SELECTOR_INTEGRATION.md`.
- **0 staged files.** No commit, push, reset, or staging operation was performed by this audit.

No tracked file under `src/llm_memory_lab/` changed. The production memory path is untouched. The `outputs/` tree and local model caches are Git-ignored; the post-handoff receipts, heads, diagnostic caches, logs and the public REALTALK release live there and are not part of the commit.

### 1.3 Freshness and running state

- No Python, pytest, or Ruff process was running at audit time.
- No `.tmp`, `.partial`, `.lock`, or `.lck` files were found under `outputs/context-selection-development`.
- Two zero-byte files exist: `takeover-realtalk-independent.tokens.sqlite3` and `takeover-realtalk-independent.pooled.sqlite3`. They were created by `touch` as cache placeholders. They are not truncated result files; the REALTALK result JSON and its 960 records are complete and parse.
- The final REALTALK evaluation finished at 09:12:33; the last post-handoff artifact is `takeover-realtalk-speaker-separation.json` at 09:27:15. No job was left running.
- This audit performed no training, formal benchmark evaluation, inference, or answering-model calls. It read receipts, fixtures, model headers and the public REALTALK release; it did not open protected Set B or Checkpoint 4 payloads.

### 1.4 Documentation is stale in several places

These are audit findings, not repairs; no documentation was changed except this report.

| Document | Stale claim | Current fact |
| --- | --- | --- |
| `transfer/VERIFICATION.md` | HEAD `49c4017`, no tracked modifications, 206 tests, no independent population consumed | HEAD `692d5c8`, 13 modified + 21 pre-existing untracked (+ this report), 218 tests, REALTALK consumed |
| `transfer/SEL7.md` | “No untouched independent population has been consumed”; “LoCoMo … two losses and six gains” in the blocker list | REALTALK was consumed; the table and receipts show LoCoMo `5 gains / 3 losses` before the repack, `5/0` after |
| `TRANSFER.md` | Top says REALTALK failed; bottom says “no untouched independent population has been consumed” | Both cannot be true; REALTALK is exposed |
| `outputs/context-selection-development/unified-final-receipt.json` | Caveat says no independent population consumed; `unified` row is `4/0` PersonaMem | REALTALK consumed; the final SEL7 capacity-adaptive row is `unified-capacity` at `10/0` / `13/0` |
| `transfer/SELECTOR_INTEGRATION.md` | `196,314` “fitted head parameters”; `22,761,690` unique | Includes `3,376` normalization buffers; trainable is `192,938` / `22,758,314` |
| `transfer/MODELS.md` | First paragraph says normalization is not trainable; December 7 paragraph says `196,314` learned | Internal contradiction; see §2.3 |
| `outputs/context-selection-development/independent-candidates.json` | REALTALK `candidate-data-not-acquired` | Release acquired, evaluated, and now exposed |
| `TRANSFER.md` bottom latency paragraph | `1,004.1 ms` median / `187.7 ms` overhead / `370.2 MB` peak | Does not match the SEL7 receipt (`743.5/927.4`, `165.3 ms`, `369.8 MB`) or the final qualified run (`711.7/1,087.3`, `327.5 ms`, `198.5 MB`) |

---

## 2. Strongest verified model

### 2.1 Verdict

There is **no fully accepted model**. Two candidates matter:

| Role | Candidate | Quality evidence | Independent evidence | Verdict |
| --- | --- | --- | --- | --- |
| Strongest exposed-board quality | Attribution-aware `personal-repack`, hash `55b2…` | Zero losses on all seven exposed boards; archive `46/46`; LoCoMo `58/120` char; PersonaMem `70/120` char, `100/120` token | REALTALK `37/120` char, `43/120` token; **4/1 char, 3/0 token** | Not accepted; strongest exposed candidate, one independent loss |
| Safest independent comparator | Handoff SEL7 capacity-adaptive unified, four heads `5af5…/dbab…/bd07…/57ec…` | Archive `46/46`; PersonaMem `70/120`, `100/120`; LoCoMo `55/120` char with 3 losses | REALTALK `38/120` char, `43/120` token; **4/0 char, 3/0 token** | Not accepted; zero independent loss but below 10 gains and 3 exposed LoCoMo losses |

The **newest** branch (`novel-exchange`, `f69d…`) is not the strongest. It is a useful diagnostic, not a replacement.

### 2.2 Architecture and backbone

The selector is content-only: it does not use dataset identity or a dataset-specific router. It does use conversation structure (reply links, adjacency and sessions) to form candidate units.

- **Backbone:** pinned all-MiniLM-L6-v2 CPU ONNX graph, 384-dimensional embeddings, `22,565,376` frozen encoder weights, `23,046,789` bytes. The published package has `22,713,216` learned weights including a pooler absent from the pinned graph. No backbone fine-tuning.
- **Candidate units:** individual originals, adjacent question/answer thread units, and bounded conversation-session units. Adjacent Q/A groups are candidate units only; they are not merged into equivalent evidence.
- **Heads:**
  - witness head: candidate contains needed evidence;
  - complete-set head: candidate plus stock is sufficient;
  - removal-risk head: risk that an incumbent original is load-bearing;
  - stock-sufficiency gate: stock already sufficient;
  - three auxiliary stock-completeness heads (archive, topical, live/general), max-combined;
  - historical matched-token witness guard (token arm only);
  - two retention heads for attribution/removal repacking.
- **Search/selection:** candidate limit 128; exact character or Qwen-token capacity; native reply closure; stock-preservation guard; witness-preservation check; post-edit gain check; no dataset-specific routing.
- **Configuration (final candidate):** `option_units` thread/session candidates; `stock_guard=0.4`; witness margin `0.025`; old-completeness guard on; capacity-adaptive gate `0.75` characters / `1.10` tokens; complete/protect thresholds `0.50`; max edits `8`; max removals `6`; `safe_gate=0.0`; collective verifier disabled; expansion not deployed.
- **Optional disabled artifact:** `unified-collective.npz`, `3,289` trainable / `3,559` stored scalars, `14,276` bytes. `Heads.load()` may load it, but its forward pass is disabled (`collective_default=false`).
- **Routing status:** the deployed path does **not** use the old provenance router. `compact.stock_complete_score(edits, stock, None)` runs all three stock heads and takes the max. `compact.domain_of()` exists but is not called on this path. The old provenance router remains historical.

### 2.3 Parameter accounting — corrected

`Network.fit` updates `first`, `bias`, `last`, and `final`; `mean` and `scale` are computed normalization buffers and are not trainable. `transfer/MODELS.md` states this convention explicitly. The reported SEL7/`196,314` figures mix stored arrays and trainable weights.

| Component | Stored numeric arrays | Trainable / frozen weights | Normalization buffers | File bytes |
| --- | ---: | ---: | ---: | ---: |
| Four SEL7 heads (`witness`, `complete`, `remove`, `stock`) | 109,628 | **106,252** | 3,376 | 405,342 |
| Three auxiliary stock-completeness heads | 53,671 | **50,755** | 2,916 | 199,184 |
| Historical matched-token witness | 35,835 | **34,753** | 1,082 | 133,321 |
| Two retention heads (`personal`, `unbound`) | 1,268 | **1,178** | 90 | 7,114 |
| **Token stack (all above)** | **200,402** | **192,938** | **7,464** | **744,961** |
| **Character stack (excludes historical witness)** | **164,567** | **158,185** | **6,382** | **611,640** |
| Optional collective head (disabled) | 3,559 | 3,289 | 270 | 14,276 |
| Frozen MiniLM encoder | — | 22,565,376 frozen | — | 23,046,789 |

- **Project-reported:** four heads `109,628`; matched-token heads `196,314`; unique matched-token stack `22,761,690`.
- **Correct trainable heads:** four SEL7 heads `106,252`; token stack `192,938`; character stack `158,185`.
- **Total unique parameters in the token configuration:** `22,758,314` = `22,565,376` frozen encoder + `192,938` trainable heads.
- **Total stored numeric arrays:** `22,765,778` = `22,565,376` encoder + `200,402` stored head arrays.
- The reported `196,314` is `106,252` trainable SEL7 heads + `3,376` SEL7 normalization buffers + `50,755` + `34,753` + `1,178`. It is neither the trainable total nor the stored total.
- **Active per request (final candidate):** character `158,185` trainable head weights; token `192,938`. The character path does not invoke the historical matched-token witness. The optional collective head is loaded but inactive.

### 2.4 Training data and objectives

**Four SEL7 heads**

- Trained by `research/context_development/train_unified.py` on genuine Compression stock contexts and candidate options; the code supports PersonaMem development, HaluMem early, LoCoMo development and archive.
- Head seeds are fixed in code: witness `901`, complete `902`, remove `903`, stock gate `904`.
- Hidden sizes `64` (heads) and `8` (gate); `180` epochs for heads and `240` for the gate by default.
- Objective: sigmoid binary cross-entropy with a pairwise ranking term (`0.6 * sigmoid(logit_right - logit_left) / len(left)`), light L2 (`0.003`) on the last weights; learning rate `0.22 / (1 + epoch/45)`.
- **Reproducibility gap:** the exact final training roster and row counts for these four heads are not recorded in a machine-readable training receipt; only the resulting hashes and the code defaults are preserved. The `takeover-` receipts cover the retention heads, not the four SEL7 heads.

**Retention heads**

| Head | Method | Rows | Pairs | Epochs | Seed | Hash |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| Unbound retention | `retention` | 9,676 | 6,852 | 180 | 708 | `cffd7adb…` |
| Attributed retention | `personal`, on-policy, limit 71 | 15,006 | 15,222 | 180 | 708 | `55b25404…` |

- Training inputs: LoCoMo development (80; attributed uses the first 71), PersonaMem development (60), HaluMem early unique (36), and the 71-case verified-fit fixture. Genuine Compression perturbations and source-verified evidence; no REALTALK, no answering-model calls.
- Objective: the same BCE + pairwise objective, with retention labels from stock perturbations and on-policy proposals; the attributed head uses the first-person/role attribution features.
- Reproduction receipts `takeover-reproduce-personal.json` and `takeover-reproduce-fallback.json` re-fit with current code and matched the registered weights byte-for-byte.

### 2.5 Model hashes and sizes

| Artifact | SHA-256 | Bytes |
| --- | --- | ---: |
| `unified-witness.npz` | `5af5cc8e7459a75b65364e7d2c49a73ee8f30bae98e8158f36e8e4409cf40bce` | 134,552 |
| `unified-complete.npz` | `dbab25978e87ddcee020c4eb1e1bb7ae17345322268c2dd3354671f6a91c2ca8` | 134,544 |
| `unified-remove.npz` | `bd0724fe42c6807e6d1267731de8fa483cf8942e9347711107fd3be2d0c93c0c` | 133,546 |
| `unified-stock.npz` | `57ecff1fb1c1505abdffec607d731c00601012594796bd6162a5d8a045a5fd1e` | 2,700 |
| `takeover-personal-retention-fit.npz` | `55b254043c288b342bb7a078933ccdb8e11140c7c2b77a08f5ac451586854617` | 3,990 |
| `takeover-retention-fit.npz` | `cffd7adbf759aad923fd2867393ae6cd945240006ab2792c263fe1c0f163f9ea` | 3,124 |
| `unified-collective.npz` (disabled) | `eb409f4a6cdc71587e17469f69c6647c6c46fa988d702ccb00ed6c5e7b4f2e8a` | 14,276 |
| MiniLM ONNX encoder | `b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21` | 23,046,789 |

All head files together: `744,961` bytes. Model plus heads: `23,791,750` bytes. The four SEL7 heads are `405,342` bytes; the character stack head files are `611,640` bytes.

---

## 3. Evidence and evaluation integrity

### 3.1 Genuine Compression stock

The SEL7/attribution boards use the exact character and matched-token stock IDs delivered by the unchanged Compression runtime, plus the exact routed candidate pool. They do not use first-k truncations. The earlier SEL5/SEL6 first-five/first-twenty stock results are invalid for acceptance and are retained only as development diagnostics.

### 3.2 Evidence semantics

| Population | Case count | Semantics |
| --- | ---: | --- |
| Archive | 46 | strict annotated groups; all required |
| PersonaMem 120 | 120 | one group of alternative user turns; any-of intended |
| LoCoMo 120 | 120 | each annotated evidence ID its own group; all required |
| HaluMem early | 36 | one group per evidence item; alternatives within each item; all items required |
| Previous | 18 | strict synthetic groups |
| Fresh | 18 | strict synthetic groups |
| Crowded | 8 | strict synthetic groups |
| REALTALK | 120 | each registered evidence ID its own group; all required; 78 multi-evidence, 42 single, up to 22 groups |

Adjacent Q/A evidence is **not** merged. A supporting question may be indispensable to its answer; thread units are candidates, not evidence equivalence. The earlier adjacency-merge results are historical diagnostics only.

### 3.3 Unique IDs and population counts

| Population | Rows | Unique IDs | Notes |
| --- | ---: | ---: | --- |
| Archive | 46 | 46 | 92 case-arm records |
| PersonaMem 120 | 120 | 120 | 240 case-arm records |
| LoCoMo 120 | 120 | 120 | 240 case-arm records |
| HaluMem early unique | 36 | 36 | 72 case-arm records |
| Previous | 18 | 18 | 36 case-arm records |
| Fresh | 18 | 18 | 36 case-arm records |
| Crowded | 8 | 8 | 16 case-arm records |
| REALTALK | 120 | 120 | 960 records (120 × 2 arms × 4 policies) |

- The old `halumem-development-early.jsonl` has 36 rows but only **34** unique IDs; the regenerated `halumem-development-early-unique.jsonl` has 36/36. The final board uses the unique file.
- The historical HaluMem independent 120-case file has only **114** unique IDs. Prior totals that double-counted six cases are invalid and are not used for acceptance.
- No duplicate `(case, arm, policy)` records, duplicate selected IDs, or duplicate stock IDs were found in the final qualified receipts or the REALTALK receipt.
- REALTALK has 40 questions in each of categories 1, 2, and 3, over all ten conversations.

### 3.4 Capacity verification

All final records were checked against the exact allowances: `6,000` serialized characters and `8,064` matched Qwen input tokens (plus the 128-token output reservation).

| Board | Max character cost | Max token cost | Over-cap records |
| --- | ---: | ---: | ---: |
| Archive | 6,000 | 8,064 | 0 |
| LoCoMo | 6,000 | 8,064 | 0 |
| PersonaMem | 6,000 | 8,064 | 0 |
| Previous | 5,998 | 8,064 | 0 |
| Fresh | 5,991 | 8,064 | 0 |
| Crowded | 6,000 | 8,062 | 0 |
| HaluMem early | 5,999 | 8,054 | 0 |
| REALTALK | 6,000 | 8,064 | 0 |

- The final records contain no character or token over-cap selections.
- One REALTALK witness requires `9,161` characters and is infeasible at the character allowance; it remains in the fixed denominator. At token capacity its witness is `3,299` tokens and fits. Full-history witnesses fit `119/120` characters and `120/120` tokens.
- The 8,064-token serialized outputs were checked with the full tokenizer; the maximum is exactly 8,064.

### 3.5 Candidate availability

`candidate_has_witness` counts in the final receipts:

| Population | Routed witness available |
| --- | ---: |
| Archive | 46/46 |
| LoCoMo | 87/120 |
| PersonaMem | 116/120 |
| Previous | 18/18 |
| Fresh | 18/18 |
| Crowded | 8/8 |
| HaluMem early | 36/36 |
| REALTALK | 79/120 |

Full-history witnesses fit `120/120` on LoCoMo and PersonaMem, `119/120` characters and `120/120` tokens on REALTALK.

### 3.6 Training/evaluation separation

- REALTALK freeze created at **08:59:41**; the official release was downloaded at **08:59:57–09:00:05**; cases were materialized at **09:01:56**; the result was written at **09:12:33**. The freeze precedes acquisition.
- Freeze SHA-256: `007b74d3597e70d52ce893677d047be81d5bec0e8b969c7af531b04c4a4ae287`.
- Case file SHA-256: `808905d3ff6f15377ccea00cb8841e4e722817a6c4a6b17a8ba911453a6600b2`.
- All 10 release source hashes match the recorded `48b3ab884a34baf659243d3188df478dd401a70a` revision.
- The reader amendment at 09:01:53 changed only the released `clean_text` field mapping and formatting around original evidence IDs. It did not alter the candidate, sampling, evidence obligations, or acceptance thresholds. `cases_materialized_before_amendment: 0`, `cases_scored_before_amendment: 0`.
- The amendment SHA-256 is `6b4d5ca3c7cf1ce7fcfc1de2901829a1269db9acd511a27421849453f46ce522`; the old reader hash `ded1…` and the amended reader hash `6349…` are both recorded.
- REALTALK was not in the retention-head fitting inputs. The four SEL7 heads predate the release. No answering model was called.
- After the failed result, REALTALK is **exposed**; any replay is development evidence, including the scope-specific event restoration.
- The later exact-transition model (`takeover-exact-transition-fit.npz`, hash `7555…`) was trained on 5,578 transition rows derived from the exposed REALTALK receipt (of 15,891 total rows). It is **not independent of REALTALK**; any REALTALK exchange evaluation of that model is training/exposed evidence.

### 3.7 Lineage and exposure

| Population | Status | Evidence |
| --- | --- | --- |
| Archive | exposed training/regression | 46-case board |
| PersonaMem 120 | exposed | used in development and prior claims |
| HaluMem early 36 | exposed development | unique-ID regeneration |
| HaluMem independent 120 | exposed; prior totals invalid | 114 unique IDs; first-20 stock |
| LoCoMo 120 | exposed | seven reserved conversations opened in SEL4; all ten now exposed |
| Previous / fresh / crowded | exposed regressions | prior natural panels |
| REALTALK 120 | prospective independent, evaluated once, now exposed | freeze 08:59; result 09:12; failed |
| LUFY | exposed | iteration 8 external-run artifacts and 56 artifact-index hits |
| ConvoMem | exposed | iteration 8 code and 7,971 artifact-index hits |
| MemUse | partially exposed candidate, not opened for this candidate | three participants used in Iteration 41; 72 positive instances; lineage check required |

**No untouched independent population remains.** A new independent natural family would have to be acquired and frozen before use. LUFY and ConvoMem cannot be called independent. MemUse cannot be treated as untouched without a separate lineage check and user-held-out split. The exact-transition model adds a second, narrower exposure: it was trained on 5,578 REALTALK transition rows, so it is not an independent REALTALK model even though the final `personal-repack` candidate was not trained on REALTALK.

### 3.8 Prior methodological errors and corrections

| Error | Impact | Correction |
| --- | --- | --- |
| First-five / first-twenty stock | SEL5/SEL6 PersonaMem and HaluMem “wins” were not against Compression | genuine cached Compression stock |
| LoCoMo any-of grouping | prior LoCoMo totals counted one evidence ID as sufficient | each evidence ID its own required group |
| HaluMem duplicate IDs | independent 120 had 114 unique IDs; six double-counted | session index + question ordinal; unique early file |
| Adjacent Q/A merge | unjustified evidence equivalence; supporting question may be necessary | strict annotated groups; adjacency only a candidate unit |
| Token profiler `"token"` bug | assembled both arms and gave character stock to token selector | token-only stock; full serialized output check |
| Fixture oracle projection | an incomplete alternative could be projected onto the available pool | full approved alternative required |
| Unmapped vs mapped cache | early character/token memory numbers were much higher or inconsistent | final qualified mapped-cache measurements |
| Parameter-count mix | `109,628` / `196,314` called trainable though they include buffers | corrected to `106,252` / `192,938` |
| Stale transfer docs | `VERIFICATION.md`, `SEL7.md`, receipt caveats, `independent-candidates.json` contradict current exposure/state | flagged in §1.4; not rewritten |

---

## 4. Results against genuine Compression

All rows use the same cached stock and routed pool; gains/losses are paired case-level counts. “Before” is the genuine Compression stock completion count. “After” is the completion count. The semantic-only and SEL7 columns are comparators, not accepted models.

### 4.1 Main comparison

| Population | Cases | Arm | Before | Semantic g/l (after) | SEL7 g/l (after) | Final g/l (after) |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| Archive | 46 | characters | 34 | 2/1 (35) | 12/0 (46) | **12/0 (46)** |
| Archive | 46 | matched tokens | 40 | 4/0 (44) | 6/0 (46) | **6/0 (46)** |
| LoCoMo | 120 | characters | 53 | 1/2 (52) | 5/3 (55) | **5/0 (58)** |
| LoCoMo | 120 | matched tokens | 64 | 1/0 (65) | 3/0 (67) | **3/0 (67)** |
| PersonaMem | 120 | characters | 60 | 17/2 (75) | 10/0 (70) | **10/0 (70)** |
| PersonaMem | 120 | matched tokens | 87 | 12/0 (99) | 13/0 (100) | **13/0 (100)** |
| Previous | 18 | characters | 14 | 3/1 (16) | 2/0 (16) | **2/0 (16)** |
| Previous | 18 | matched tokens | 18 | 0/0 (18) | 0/0 (18) | **0/0 (18)** |
| Fresh | 18 | characters | 15 | 1/0 (16) | 1/0 (16) | **1/0 (16)** |
| Fresh | 18 | matched tokens | 18 | 0/0 (18) | 0/0 (18) | **0/0 (18)** |
| Crowded | 8 | characters | 8 | 0/0 (8) | 0/0 (8) | **0/0 (8)** |
| Crowded | 8 | matched tokens | 8 | 0/0 (8) | 0/0 (8) | **0/0 (8)** |
| HaluMem early | 36 | characters | 32 | 2/1 (33) | 3/0 (35) | **3/0 (35)** |
| HaluMem early | 36 | matched tokens | 35 | 1/0 (36) | 1/0 (36) | **1/0 (36)** |
| REALTALK | 120 | characters | 34 | 4/0 (38) | 4/0 (38) | **4/1 (37)** |
| REALTALK | 120 | matched tokens | 40 | 6/0 (46) | 3/0 (43) | **3/0 (43)** |

**Aggregate exposed boards (seven boards, excluding REALTALK):**

- Semantic-only: `44 gains / 7 losses`.
- Handoff SEL7: `56 gains / 3 losses`.
- Final attribution candidate: **`56 gains / 0 losses`**.

The final candidate matches SEL7’s exposed gains and removes its three LoCoMo character losses. It does so by adding the attribution-aware repacking pass. The cost is latency and one independent REALTALK loss.

### 4.2 Per-case gains and losses

**Final candidate gains, exposed boards**

- Archive characters (12): `0761ec54…`, `6a2b268e…`, `fec3fd37…`, `066a5c43…`, `848b1f94…`, `1bbb5d5d…`, `78aff8ec…`, `62a22bf9…`, `df6097c9…`, `26b988d4…`, `712d55d2…`, `a382ceff…`.
- Archive tokens (6): `0761ec54…`, `6a2b268e…`, `066a5c43…`, `78aff8ec…`, `26b988d4…`, `a382ceff…`.
- LoCoMo characters (5): `locomo:conv-48:q236`, `locomo:conv-48:q212`, `locomo:conv-47:q30`, `locomo:conv-42:q12`, `locomo:conv-43:q66`.
- LoCoMo tokens (3): `locomo:conv-48:q103`, `locomo:conv-48:q236`, `locomo:conv-47:q30`.
- PersonaMem characters (10): `4e673ae2…`, `1665b30d…`, `2406adc4…`, `b28658ae…`, `e01a1ac3…`, `95562a0a…`, `384780f3…`, `bdc22325…`, `da4a4328…`, `74abe13d…`.
- PersonaMem tokens (13): `4e673ae2…`, `d23ab70b…`, `a407573b…`, `b845a96d…`, `1665b30d…`, `9ac098cd…`, `b28658ae…`, `e01a1ac3…`, `95562a0a…`, `384780f3…`, `66ce550d…`, `d5df0faf…`, `b4a5fcbd…`.
- Previous characters (2): `t_33e39313…`, `t_fc34bbcb…`.
- Fresh characters (1): `t_0da99f05…`.
- HaluMem characters (3): `bde53a03…`, `9ca7c5ff…`, `6106afc1…`.
- HaluMem tokens (1): `6106afc1…`.

**Final candidate losses**

- Exposed boards: **none**.
- REALTALK characters: `realtalk:Chat_3_Kevin_Paola:q:45`; essential source `realtalk:Chat_3_Kevin_Paola:session_13:2`.
  - Cause: the attribution repack removed a parallel first-person experience when the question identified an ordinal speaker. The removed original was a firsthand occurrence in a counting question; related activities from a different episode were retained.
  - **Scope-repair detail (Revision 2):** the standalone `research/context_development/event_occurrences.py` implements `event_scope()` and `restore_event_records()`. The separate exposed replay `takeover-event-restoration-exposed.json` restores `session_13:2` for this case. Its changed record is `before_complete=True`, `complete=True`, `gains=False`, `losses=False`, `restored_event_records=1`: the repair returns the case to the stock-complete state after the frozen `personal-repack` candidate had made it incomplete. The summary’s `1 recovery / 0 losses` is therefore **relative to the frozen candidate**, not a new stock-baseline gain.
  - The repair module is **not imported by** `evaluate_evidence_state.py`, `live_selector.py`, or `unified.py`; it is imported only by `tests/test_context_realtalk.py` (`event_scope`) and `source_binding_discovery.py` (`ATTRIBUTED_TURN`). It is **not part of the `personal-repack` candidate**. It is exposed evidence only and does not change the frozen independent REALTALK result (`4 gains / 1 loss` characters, `3 / 0` tokens).

**SEL7 losses (before the final repack)**

- `locomo:conv-42:q111` — essential source `locomo:conv-42:D8:19`.
- `locomo:conv-50:q72` — essential source `locomo:conv-50:D2:10`.
- `locomo:conv-49:q157` — essential source `locomo:conv-49:D1:16`.

The attribution repack restores all three.

**Strict natural-repair misses (final candidate, zero losses but incomplete)**

| Board | Case | Cost | Witness available | Essential gain |
| --- | --- | ---: | --- | --- |
| Previous | `t_ffb1e7ba-6d8b-48ca-8763-1d59bc7bce93` | 5,979 | yes | none |
| Previous | `t_64b6d9ba-07bc-4ead-bab8-762af6212594` | 5,988 | yes | none |
| Fresh | `t_a1affd94-adde-4021-a9d4-e7d84b779bd5` | 5,828 | yes | none |
| Fresh | `t_b7858a8e-d700-45f0-b57b-9641f659ca4e` | 5,955 | yes | none |
| HaluMem early | `halumem:52e6d9cd…:5:What type of music might` | 5,948 | yes | one required item |

These are in-pool selection failures, not capacity failures. The four previous/fresh cases are the direct reason the “natural repair regressions” gate fails.

**Semantic-only losses**

Semantic-only selection has higher recovery on some boards but is unsafe:

- Archive character loss: `5053a2f4…`.
- LoCoMo character losses: `locomo:conv-50:q72`, `locomo:conv-49:q157`.
- PersonaMem character losses: `personamem:d0ac9ffe…`, `personamem:9f8abbfe…`.
- Previous character loss: `t_642a588a…`.
- HaluMem character loss: `halumem:52e6d9cd…`.

The trained heads are what remove these losses.

### 4.3 Failure attribution and headroom

| Population | Arm | Candidate witness | Incomplete | Main cause |
| --- | --- | ---: | ---: | --- |
| LoCoMo | characters | 87/120 | 62 | 33 outside routed pool; 26 in-pool selection; 2 necessary option below addition score; 1 outside shortlist |
| LoCoMo | matched tokens | 87/120 | 53 | 33 outside routed pool; 20 in-pool selection |
| PersonaMem | characters | 116/120 | 50 | 4 outside routed pool; 42 in-pool selection; 4 stock gate |
| PersonaMem | matched tokens | 116/120 | 20 | 4 outside routed pool; 16 in-pool selection |
| REALTALK | characters | 79/120 | 83 | 41 outside routed pool; 42 in-pool selection |
| REALTALK | matched tokens | 79/120 | 77 | 41 outside routed pool; 36 in-pool selection |

**Oracle/headroom facts**

- LoCoMo full-history witnesses fit `120/120` under both allowances; routed pool `87/120`.
- PersonaMem full-history witnesses fit `120/120`; routed pool `116/120`.
- REALTALK full-history witnesses fit `119/120` characters and `120/120` tokens; routed pool `79/120`.
- Discovered-original expansion raises LoCoMo routed coverage to `100/120` and PersonaMem to `120/120`, but delivered complete counts do not improve over the routed candidate. The expansion is not deployed.
- If every incumbent Compression original must be preserved, full-history add-only repair yields **zero** further LoCoMo recoveries and **one** PersonaMem character recovery. If selector-added originals may be replaced while incumbents are kept, the oracle bounds rise to `24` character / `28` token LoCoMo recoveries and `17` / `11` PersonaMem recoveries. These are bounds, not delivered contexts.
- On REALTALK, an annotation-informed oracle choosing among the four delivered policies would gain only `6` character and `7` token contexts. Threshold tuning alone cannot cross the ten-gain bar; new successful proposals are required.
- Later REALTALK discovery diagnostics reached semantic/grounded `92/120`, direct `90`, conditioned `89`, and speaker-conditioned/separate-facets `92`; full-history coverage is `120/120` (`119` feasible characters). These are candidate-availability counts, not delivered completeness; see §5.4.5.

### 4.4 Why LoCoMo and REALTALK remain hard

- **LoCoMo strict evidence** mixes answer-bearing turns, redundant alternatives and conversational support. Of 423 multi-evidence questions, 246 contain at least one evidence turn with no answer-token overlap and 100 have none at all. Some questions require world knowledge absent from the history (e.g., Rio de Janeiro → Brazil). The strict all-of board is preserved; the answer-grounded facet board (`locomo-*-facets.json`, `5/3` characters, `4/0` tokens) is diagnostic only and is not acceptance.
- **REALTALK** is a new natural source with signed participant releases. The candidate’s routed pool covers 79/120; 41 omissions in each arm lack a routed witness. The single character loss is an attribution/removal error, not a capacity error. The population is now exposed; no independent claim can be recovered from it.

---

## 5. Experiment ledger — substantive branches, including failures

### 5.1 Adopted path

| Branch | Objective / method | Data / fit | Result | Cost | Verdict | Artifact |
| --- | --- | --- | --- | --- | --- | --- |
| SEL7 unified heads | Content-only witness/complete/remove/stock selection on genuine Compression stock; MiniLM + exact capacity | Development boards; seeds 901–904; 180/240 epochs; hidden 64/8; exact final roster not receipted | Archive `46/46`, PersonaMem `10/0` char / `13/0` token, LoCoMo `5/3` char / `3/0` token | 165 ms char overhead in the handoff profile; 369.8 MB peak | Adopted as handoff comparator | `unified-*.npz`, `unified-final-receipt.json`, `SEL7.md` |
| Unbound retention | Per-original removal risk; genuine stock perturbations | 9,676 rows / 6,852 pairs; seed 708; 180 epochs | Archive `45/46` (11/0), LoCoMo `4/1`, PersonaMem `9/0` | No separate profile | Used as removal model, not sole selector | `takeover-retention-fit.npz`, `takeover-retention-routed.json` |
| Attributed retention / `personal-repack` | Remove competing parallel first-person accounts; preserve correct attribution; exact repacking | 15,006 rows / 15,222 pairs; on-policy limit 71; seed 708; 180 epochs | **Archive `46/46`, LoCoMo `5/0`, PersonaMem `10/0` / `13/0`, previous `2/0`, fresh `1/0`, crowded `0/0`, HaluMem `3/0` / `1/0`** | +327.5 ms char / +521.0 ms token median; 198.5 / 317.7 MB peak | **Strongest exposed candidate; not accepted** | `takeover-personal-repack.json`, `takeover-personal-qualified-main.json`, `takeover-personal-retention-fit.npz` |

### 5.2 Rejected or diagnostic branches

| Branch | Objective / method | Data / fit | Result | Verdict |
| --- | --- | --- | --- | --- |
| Structured perturbation beam | Rank exact-capacity contexts with complete/incomplete states | 766 rows / 475 pairs; seed 14,087; 180 epochs | PersonaMem `32 gains / 6 losses` char, LoCoMo `4/8`, archive `8/7` char and `4/6` token | Rejected: losses |
| Native adjacency | Use verified native adjacency as candidate policy | Replay | Archive preserved; LoCoMo still `5/3`; no loss reduction | Rejected as no improvement |
| Retention-only | Remove low-risk incumbents | 9,676 / 6,852 | Archive `45/46`; LoCoMo `4/1`; PersonaMem `9/0` | Rejected: one archive recovery short; one LoCoMo loss |
| Marginal contribution (first) | Per-original marginal utility | 50 rows / 33 pairs; seed 17,523 | Archive `45/46` (11/0); LoCoMo `6/3`; PersonaMem `10/0` | Rejected: LoCoMo losses |
| Marginal reviewed | Reviewed same-topic competitors | 963 rows / 1,069 pairs; seed 17,523 | Archive `12/0`; LoCoMo `6/4` char, `4/0` token; PersonaMem `10/0` char, `19/0` token | Rejected: four LoCoMo character losses; best token count but unsafe |
| Balanced marginal | Balance recovery/preservation | Replay | Archive `43/46`; LoCoMo `4/3`; PersonaMem `10/0`; fresh `1/1` | Rejected: one fresh loss; archive recovery lower |
| Anchored postcheck | Anchor retention to the selected context | 14,120 / 14,949; seed 708 | Archive `45/46`; LoCoMo `4/1`; PersonaMem `9/0` | Rejected: one LoCoMo loss; archive recovery lower |
| Attributed postcheck | Attribution-aware postcheck | 15,006 / 15,222; seed 708 | Archive `45/46`; LoCoMo `5/1` | Rejected: one LoCoMo loss; archive recovery lower |
| Attributed repack | Repack with attribution | Same fit | Archive `45/46`; LoCoMo `5/0` | Rejected: one archive recovery short |
| Full compatible retention | Larger compatible fit | 45,105 rows / 74,760 pairs; seed 708 | Archive `44/46`; LoCoMo `2/1`; PersonaMem `0/0`; previous/fresh token losses | Rejected: LoCoMo/previous/fresh losses |
| Discovery expansion | Direct/date/conditioned expansion of routed pool | MiniLM; 64 additional originals | LoCoMo coverage `87→96→97→100`; PersonaMem `116→120`; delivered complete count unchanged | Not deployed: no delivery benefit |
| BGE encoder control | Qdrant BGE-small ONNX | CPU normalized CLS | `71/80` direct, `71/80` re-encoded vs MiniLM `72/80` | Rejected: no gain |
| Novel exchange | Expansion + marginal exchange | 970 rows / 1,076 pairs; conditioned; model `f69d…` | LoCoMo `4/0` char, `1/0` token; PersonaMem `7/0` char, `14/0` token | Not adopted: lower character gains, no delivered expansion benefit |
| Collective verifier | Pair verifier over stock/proposal pairs | Diagnostic; `3,289` params | Preserves synthetic boards but over-rejects archive/PersonaMem gains | Disabled diagnostic |
| Speaker separation | Separate speaker content in REALTALK | Coverage 79 routed, 91 semantic facets, 95 separated, 59 applied | No delivered independent improvement | Diagnostic only |
| Event restoration | Restore firsthand occurrence scope | Post-hoc replay | REALTALK `1` character recovery, `0` losses; other boards unchanged | Exposed repair only; cannot revive independent claim |
| Exact transition | Transition fit | 15,891 samples / 543 positives / 592 pairs; weight `7555…` | Fit exists; no board result in the receipt | Incomplete branch; not adopted |
| Token-indexed early path | Index exact token parts | 25k messages; 8.4–9.0 s backfill | `1,704 ms` unified median; **447.1 MB peak / 515.0 MB private** | Rejected: over 500 MB private ceiling |
| Shared-token path | Shared capacity reopen | 25k | `4,909 ms` unified; `19.6 s` max; 341.5 MB peak | Rejected: latency |
| 8 MiB token cache | Bounded wordpiece cache | 25k | `2,336 ms` unified; `5,435 ms` cold; 406.0 MB peak | Superseded by mapped cache |
| Mapped token path | Memory-mapped semantic cache + token sidecar | 25k | `2,649 ms` unified median, `5,875 ms` P95 under concurrent load; 313.8 MB peak | Precursor to final qualified `1,854 / 2,486`, 317.7 MB |
| Rebuilt character path | Rebuild index from originals | 25k; 592.2 s | `3,686 ms` unified; `97.2 s` cold; 343.9 MB peak | Rejected: cold/rebuild path |
| Mapped character path | Mapped semantic cache | 25k | `1,341 ms` unified; 193.9 MB peak | Precursor to final `1,087 ms`, 198.5 MB |
| Attribution character path | Both retention heads | 25k | `1,451 ms` unified; 201.0 MB peak | Precursor to qualified `1,087 ms` |
| All10 unified training | Larger per-family collection | 200 characters/200 tokens per family, 20 families | Killed at evaluation: `sqlite3.OperationalError: database is locked` | Interrupted; no final artifact |
| Fast-feature training | Cheaper features | CV folds | Fold-level PersonaMem gains unstable (0–3); recorded as reverted/not adopted | Rejected |

### 5.3 Interrupted and incomplete work

- `outputs/context-selection-development/train-unified-all10.log` ends with `sqlite3.OperationalError: database is locked` at `train_unified.py:299` while opening `TokenMemory`. No final `unified-*.npz` was written from that run.
- `outputs/context-selection-development/train-unified-fast.log` completed cross-validation reporting but did not replace the final heads; the recorded conclusion is that fast features were reverted.
- `takeover-exact-transition-fit.json` records a completed fit and four boards, but no per-board result table; treat as incomplete.
- The stale `tmp*` directories under `outputs/context-selection-development` are Dec 6 scratch caches (0–663 KB). They are not used by the final candidate and should not be deleted without a separate cleanup decision.
- The two zero-byte REALTALK sqlite files are empty cache placeholders, not truncated results.

### 5.4 Latest post-candidate work (Revision 2)

The filesystem has no artifact newer than `takeover-realtalk-speaker-separation.json` at **09:27:15**. The work after the validated 09:09 candidate is summarized here; it is **not** part of candidate A.

| Time | Artifact | What it is |
| --- | --- | --- |
| 09:14:59 | `research/context_development/event_occurrences.py` | scope-aware occurrence repair module |
| 09:15:35 | `takeover-event-restoration-exposed.json` | post-hoc exposed replay of the occurrence repair |
| 09:17:34 | `takeover-novel-exchange.json` | completed unpaired exchange evaluation, model `f69d…` |
| 09:19:02 | `research/context_development/novel_exchange.py` | exchange/transition search and training code |
| 09:19:27 | `takeover-personal-learning-reference.json` | current-code reference run of candidate A on development boards |
| 09:20–09:26 | `takeover-exact-transition-fit.*` | transition features and exact-transition model fit |
| 09:20:56 | `takeover-realtalk-existing-delivery-ceiling.json` | oracle union of delivered REALTALK policies |
| 09:22:31 | `takeover-realtalk-exposed-discovery.json` | REALTALK discovery coverage |
| 09:23:37 | `takeover-explicit-binding-facet-discovery.json` | explicit-binding/facet discovery coverage |
| 09:24:32 | `research/context_development/source_binding_discovery.py` | speaker-bound discovery module, not integrated |
| 09:26:16 | `takeover-exact-transition-fit.npz` / `.json` | newest model, fitted but not evaluated |
| 09:27:15 | `takeover-realtalk-speaker-separation.json` | final saved coverage diagnostic |

#### 5.4.1 Scope-aware occurrence repair

- `event_occurrences.py` (SHA-256 `24425b47816340a0066539e350b5ff9e8c56b22be58fd4399d9c534b9a912b04`) defines `event_scope()` for occurrence questions (`how many times` / `how often`) and `restore_event_records()` to retain explicit firsthand records of the requested activity before generic same-topic additions.
- The module is **not imported by** `evaluate_evidence_state.py`, `live_selector.py`, or `unified.py`. The only imports are `tests/test_context_realtalk.py` (`event_scope`) and `source_binding_discovery.py` (`ATTRIBUTED_TURN`). It is not on the `personal-repack` inference path and is not included in the frozen candidate.
- `takeover-event-restoration-exposed.json` (SHA-256 `38512e8da9fb81f23ecc9d749ff229f0ff08bd795682f8ef5812de94f1e0a34f`) is a separate post-hoc replay, not a candidate evaluation. Three boards have zero occurrence-scope questions; REALTALK has four. One record changes:
  - `realtalk:Chat_3_Kevin_Paola:q:45`, characters, `event-restoration`, cost `5,752`;
  - `before_complete=True`, `complete=True`, `gains=False`, `losses=False`, `restored_event_records=1`;
  - the frozen `personal-repack` record for the same case is `complete=False`, `losses=True`, `essential_source_losses=[realtalk:Chat_3_Kevin_Paola:session_13:2]`, cost `5,679`.
- Therefore the repair returns the case to the stock-complete state after the candidate had lost it. The `1 recovery / 0 losses` summary is **relative to the frozen candidate**, not a stock-baseline gain. It is exposed evidence only and does not change the independent result (`4 gains / 1 loss` characters, `3 / 0` tokens). It must not be represented as an independent success.

#### 5.4.2 Current-code reference of candidate A

`takeover-personal-learning-reference.json` (09:19:27, 12,373,456 B, SHA-256 `92ca75dbb2289a2fb5fc9fdc7bee9a7a14ecc4acc05c72ba8f7c597e82276a99`) re-evaluates `personal-repack` on three development boards with current code:

- model `55b25404…`; method `personal-repack`; code hashes: `evaluate_evidence_state.py` `b714…`, `evidence_state.py` `952d…`, `retention.py` `18b1…`, `marginal.py` `2ed9…`, `discovery.py` `3ff0…`, `unified.py` `d8dd…`, `attribution.py` `1ae8…`.
- LoCoMo development `37→46` characters (`9/0`) and `53→62` tokens (`9/0`).
- PersonaMem development `40→49` characters (`9/0`) and `52→57` tokens (`5/0`).
- HaluMem early `32→35` characters (`3/0`) and `35→36` tokens (`1/0`).
- Zero losses on these development boards; **not independent**.
- This run is the `reference_sha256` (`92ca…`) used by the exact-transition feature preparation. It also demonstrates that the current `retention.py` (`18b1…`) reproduces candidate A’s development results; the older `takeover-personal-qualified-main.json` pin of `0fe178…` is stale.

#### 5.4.3 Completed unpaired exchange evaluation

`takeover-novel-exchange.json` (09:17:34, 25,587,493 B, SHA-256 `850661dccb651d891d8f136b05c60dedaed3223636a37a7e54c126d46be0af2a`) is a **complete** evaluation of the unpaired `exchange` path using model `f69d661c…` (`takeover-marginal-expanded-fit.npz`).

- Fit: 970 rows / 1,076 pairs; seed 17,523; 180 epochs; expansion `conditioned`; model stored `1,037` scalars / trainable `961` / buffers `76` / `5,008 B`.
- LoCoMo exposed: characters `53→57` (`4/0`); tokens `64→65` (`1/0`).
- PersonaMem exposed: characters `60→67` (`7/0`); tokens `87→101` (`14/0`).
- This is complete and rejected as a general replacement: it has lower character recovery than candidate A (`5/0` LoCoMo, `10/0` PersonaMem) and no REALTALK evaluation. It is **not** the exact-transition model.

#### 5.4.4 Exact-transition “before-and-after” exchange model

This is the work described in Codex’s final update as “testing exchanges scored on actual before-and-after contexts.”

- `takeover-exact-transition-fit.npz` (09:26:16, 12,181 B, SHA-256 `7555aa71a3ae32693c39f2d070662ab65bee49a2ea0a0ac8defd22b19f176096`) has `114` input features, hidden `24`, seed `302`, `160` epochs; stored `3,013` scalars, trainable `2,785`, buffers `228`.
- `takeover-exact-transition-fit.json` (09:26:16, 413 B, SHA-256 `12b76a212303c2c722c89edf1972f13e8950fbbb639fbd05579000d760fc197c`) records **15,891 samples / 543 positives / 592 pairs**, boards `locomo-development`, `personamem-development`, `halumem-early`, `realtalk-exposed`, and reference SHA-256 `92ca…`.
- Feature rows: LoCoMo `6,704` (`55b9…`), PersonaMem `2,846` (`b7f9…`), HaluMem `763` (`2879…`), REALTALK exposed `5,578` (`40fa…`); total `15,891`.
- **No evaluation receipt exists for model `7555…`.** A scan of all `takeover-*.json` finds the hash only in the fit receipt; `takeover-novel-exchange.json` uses `f69d…`, not `7555…`. The paired `novel_exchange.py --paired` path was not run to completion, or its output was not saved.
- The model was trained on **5,578 REALTALK-exposed transition rows**. It is therefore not independent of REALTALK. Any REALTALK exchange evaluation is training/exposed evidence, not independent validation.
- Provenance caveat: `takeover-exact-transition-fit.realtalk-exposed.features.json` records the REALTALK semantic cache as `unbuilt` and the token/pooled sidecars with the empty-file SHA-256 `e3b0…`, even though the feature matrix `5,578 × 114` exists. The feature matrix hash is `40fa…`; the ledger’s provenance record should be revalidated before the model is reused for a formal comparison.

#### 5.4.5 Latest discovery and delivery-ceiling diagnostics

- `takeover-realtalk-existing-delivery-ceiling.json` (311 B, SHA-256 `ab5180a6…`): Compression `34` characters → oracle union of delivered policies `40` (`6` oracle gains); tokens `40→47` (`7` gains). This confirms that choosing among the four already-delivered policies cannot reach the ten-gain bar.
- `takeover-realtalk-exposed-discovery.json` (180,469 B, SHA-256 `539f75d1…`): routed `79`; full-history strict coverage `120` (`119` feasible characters, `120` tokens); semantic `92`, direct `90`, conditioned `89`, grounded `92`. Discovery raises candidate availability but does not by itself deliver complete contexts.
- `takeover-explicit-binding-facet-discovery.json` (111,340 B, SHA-256 `2cecab48…`) coverage:

| Board | Cases | Routed | Semantic | Direct | Conditioned | Grounded | Speaker-conditioned | Separate facets |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LoCoMo development | 80 | 65 | 72 | 71 | 70 | 71 | 70 | 72 |
| LoCoMo exposed | 120 | 87 | 96 | 94 | 100 | 97 | 100 | 96 |
| REALTALK exposed | 120 | 79 | 92 | 90 | 89 | 92 | 92 | 92 |

- `source_binding_discovery.py` (4,064 B, SHA-256 `60cfb35f…`) implements `BoundHistory` with speaker-conditioned, facet-cover and separate-speaker-content discovery. It is **not imported by any evaluator or the selector**; the coverage receipt was produced by an ad hoc driver that is not present in the repository.
- `takeover-realtalk-speaker-separation.json` (24,936 B, SHA-256 `baecfa41…`) at 09:27:15 records routed `79`, semantic facets `91`, separated speaker content `95`, speaker separation applied `59`. `takeover-realtalk-separated-speaker-encodings.npz` (22,971,588 B, SHA-256 `eaa71ff7…`) stores encodings. There is no delivered-context evaluation for these separations.
- None of these diagnostics changed candidate A’s delivered results or the acceptance verdict.

#### 5.4.6 Exact interruption point

The last filesystem artifact is `takeover-realtalk-speaker-separation.json` at **09:27:15**. The exact process exit is not recorded, but the artifact boundaries establish the state:

- the exact-transition model `7555…` is fitted and saved;
- its four feature ledgers and matrices are saved;
- no paired evaluation of `7555…` exists;
- the scope-repair module and exposed replay are saved but not integrated;
- the final discovery diagnostics are saved but have no delivery evaluation.

The safest resume point is therefore **not retraining**: evaluate the saved `7555…` model with the paired exchange path, on a board set that does not include REALTALK, and then compare it with candidate A. See §11.4 for commands.

---

## 6. Performance and resources

### 6.1 Final qualified deployment path (30 distinct queries, 25,000-message history)

| Metric | Characters | Matched tokens |
| --- | ---: | ---: |
| Compression stock median / P95 / max | 711.7 / 1,133.0 / 1,677.5 ms | 1,290.7 / 1,673.6 / 1,832.1 ms |
| Unified median / P95 / max | 1,087.3 / 1,643.9 / 2,300.6 ms | 1,853.7 / 2,485.9 / 3,929.1 ms |
| Paired delta median / P95 / max | **327.5 / 839.9 / 1,516.7 ms** | **521.0 / 1,016.2 / 2,723.1 ms** |
| Paired ratio median / P95 / max | 1.492 / 2.452 / 2.935 | 1.438 / 1.804 / 3.258 |
| Selector stage median / P95 / max | 193.6 / 390.0 / 431.3 ms | 378.1 / 500.8 / 596.4 ms |
| Cold first request | 2,300.6 ms | 3,929.1 ms |
| Warm unified median / P95 / max | 1,074.0 / 1,559.4 / 1,643.9 ms | 1,841.1 / 2,481.2 / 2,485.9 ms |
| Append / next request | 326.9 / 941.7 ms | 529.0 / 1,958.3 ms |
| Working set / peak / private | 188.8 / **198.5** / 185.2 MB | 302.0 / **317.7** / 297.7 MB |
| Page faults | 542,022 | 584,130 |

Definitions: cold is the first candidate request after runtime/tokenizer initialization; warm excludes the first request. MB is decimal bytes. The character path is a single-arm request (`matched=False`); the token path is a single-arm request (`matched='token'`) with the exact Qwen meter and 8 MiB wordpiece cache.

### 6.2 Handoff comparison

| Metric | Handoff SEL7 characters | Final characters | Handoff SEL7 tokens | Final tokens |
| --- | ---: | ---: | ---: | ---: |
| Stock median | 743.5 ms | 711.7 ms | 1,767.9 ms | 1,290.7 ms |
| Unified median | 927.4 ms | 1,087.3 ms | 1,828.1 ms | 1,853.7 ms |
| Delta median | 165.3 ms | 327.5 ms | 117.7 ms | 521.0 ms |
| Delta P95 | 195.7 ms | 839.9 ms | 180.0 ms | 1,016.2 ms |
| Selector median | 179.0 ms | 193.6 ms | 181.0 ms | 378.1 ms |
| Peak working set | 369.8 MB | 198.5 MB | 377.8 MB | 317.7 MB |
| Private commit | 431.6 MB | 185.2 MB | 437.3 MB | 297.7 MB |
| Cold first request | 2,301 ms | 2,300.6 ms | 7,797.2 ms | 3,929.1 ms |

The mapped semantic cache and token sidecar cut memory and cold-token time substantially. The stronger attribution policy adds roughly `162 ms` character and `403 ms` token to the **paired overhead** relative to SEL7; the selector stage itself changes by only `+14.6 ms` characters but `+197.1 ms` tokens. The stock path improved, so the paired overhead rose even where absolute unified time is similar.

### 6.3 Indexing, discovery, assembly, and update

| Cost | Measurement |
| --- | ---: |
| From-originals index rebuild (25,000 distinct) | 592.2 s |
| Source + derived index storage | 128,888,832 B |
| Token sidecar storage | 28,327,936 B |
| Token backfill (final) | 9,045 ms; +2,043,904 B |
| Semantic cache build (25,002 texts) | 207.6 s; 39,203,548 B mapped (37,833,336 B source NPZ) |
| Runtime open | 322 ms characters / 281 ms tokens |
| Token capacity open | 1,587 ms |
| Discovery query-only semantic stage (SEL5 diagnostic) | 8.0 ms median / 26.0 ms P95 / 29.5 ms max |
| Selector stage | 193.6 ms characters / 378.1 ms tokens |
| Residual assembly/repack (delta minus selector) | ~133.9 ms characters / ~142.9 ms tokens |
| Append | 326.9 ms characters / 529.0 ms tokens |
| Next request after append | 941.7 ms / 1,958.3 ms |

The deployed path does **not** run the discovery expansion. The expansion counts are candidate-reachability diagnostics; its end-to-end latency and delivered-context benefit are not established.

### 6.4 Storage footprint

**Deployment artifacts**

- MiniLM ONNX: `23,046,789 B`.
- Head files: `744,961 B`.
- Model + heads: `23,791,750 B`.
- Index + token sidecar + mapped semantic: `196,420,316 B`.
- Approximate deployment total: `220,212,066 B` (220.2 MB) with the mapped cache; `218,841,854 B` if the source semantic NPZ is used instead of the mapped directory.

**Development footprint**

- `outputs/context-selection-development`: `6,448,918,949 B` (6.45 GB), including `diagnostics` `1,537,583,164 B` (1.54 GB).
- `outputs` total (accessible paths): `9,917,417,448 B` (9.92 GB). Several historical `pytest-tmp` directories are permission-denied and excluded, matching the transfer inventory.

### 6.5 Resource verdict

- **Character memory:** `198.5 MB` peak, under the 250 MB target. **Pass.**
- **Token memory:** `317.7 MB` peak, above the 250 MB target but under the 500 MB ceiling. **Partial.**
- **Private commit:** `185.2 MB` characters, `297.7 MB` tokens. **Within 500 MB.**
- **Latency:** `+327.5 ms` median / `+839.9 ms` P95 characters; `+521.0 ms` / `+1,016.2 ms` tokens. The provisional design budget is `≤50 ms` median and `≤100 ms` P95 added warm delay. **Fail.**
- **Update:** append `326.9 / 529.0 ms`, next-request visibility verified. This is not a latency pass; it is a correctness observation.
- **Early token path:** the 447.1 MB peak / 515.0 MB private measurement exceeded the 500 MB ceiling; the mapped-cache path fixed that regression.

---

## 7. Requirement-by-requirement acceptance

Mandatory selector acceptance is defined in `TRANSFER.md` §“Mandatory selector acceptance” and `docs/CONTEXT_SELECTION_FEASIBILITY.md`. All gates must pass on the same frozen artifact; previously exposed cases are regression evidence only.

| # | Gate | Required outcome | Evidence | Verdict |
| ---: | --- | --- | --- | --- |
| 1 | Archived repairs | Recover all 12 known omissions at equal allowance and preserve all 34 sufficient archive contexts | Archive characters `34→46` (`12/0`); tokens `40→46` (`6/0`) | **PASS on exposed regression**; not independent |
| 2 | Crowded same-topic errors | Resolve all 8 known wrong-conversation failures while preserving distinct experiences and support | Crowded `8/8`, `0/0` both arms | **PASS on exposed regression** |
| 3 | Natural repair regressions | Recover all four previous natural repairs and the remaining fresh omissions | Previous `14→16` (`2/0`); fresh `15→16` (`1/0`); four cases with witness remain incomplete at 5,828–5,988 characters | **FAIL** |
| 4 | Functional coverage | Preserve reasons, corrections, historical state, chronology, support, attribution, implicit references, separate experiences, ambiguity | Zero losses on seven exposed boards, but REALTALK character loss omits a firsthand occurrence; HaluMem one char incomplete; no full functional audit | **FAIL / partial** |
| 5 | Independent quality | Substantial improvement on genuinely independent natural families with zero loss; 10 gains per arm | REALTALK `4/1` characters, `3/0` tokens; no arm reaches 10 gains | **FAIL** |
| 6 | Capacity | Identical allowances; exact character 6,000 / token 8,064; no over-cap | All final records within caps; one REALTALK witness infeasible at 9,161 chars and retained in denominator | **PASS** |
| 7 | Resource envelope | CPU only; 250 MB target / 500 MB ceiling; report index, cold/warm, updates, private commit; low overhead | Char peak 198.5 MB (pass); token peak 317.7 MB (over target, under ceiling); delta +327.5/+521.0 ms median and +839.9/+1,016.2 P95 (fail) | **FAIL / partial** |
| 8 | Runtime lifecycle | New information after indexing without retraining; no memory work during answering; originals intact; dependencies safe | Append visibility verified; no answering calls; original IDs intact; production unchanged | **PASS on research path**; not production-integrated |

**Overall verdict: NOT ACCEPTED.** Gates 3, 4, 5, and 7 fail or are only partially met. Gate 1/2 pass only on exposed regression boards. Gate 6 passes. Gate 8 passes on the research path but has not been integrated into production.

The key overclaim to correct in the narrative is that “all non-LoCoMo boards have zero losses” is true but insufficient: zero losses is preservation, not recovery. The natural-repair gate requires the missing recoveries, and four remain.

**Revision 2:** the late scope repair, exact-transition fit, and discovery diagnostics do **not** change this verdict. The scope repair is exposed, not integrated, and its changed record is `gains=False`; the exact-transition model is unevaluated and was trained on REALTALK-exposed rows; the latest discovery coverage is not delivered-context completeness. Candidate A remains `4/1` on independent REALTALK. The project is still **NOT ACCEPTED**.

---

## 8. Interrupted state, checkpoint integrity, and recovery commands

### 8.1 Checkpoint integrity

- All inspected model NPZ files loaded with `allow_pickle=False`; no header/CRC errors.
- Model hashes match the final receipt and the REALTALK freeze:
  - `unified-witness` `5af5…`, `unified-complete` `dbab…`, `unified-remove` `bd07…`, `unified-stock` `57ec…`.
  - `takeover-personal-retention-fit` `55b2…`, `takeover-retention-fit` `cffd…`.
  - Optional collective `eb409…` (disabled).
- The final candidate receipt `takeover-personal-qualified-main.json` has SHA-256 `3892…`; the regressions receipt `9736…`; the current-code development reference `takeover-personal-learning-reference.json` has SHA-256 `92ca…`.
- REALTALK freeze `007b…`; cases `8089…`; schema amendment `6b4d…`; result `d1ce…`.
- Newest post-candidate model: `takeover-exact-transition-fit.npz` SHA-256 `7555…`; 3,013 stored / 2,785 trainable / 228 buffer scalars; 12,181 B; **no evaluation**. The completed unpaired exchange model `f69d…` has 1,037 stored / 961 trainable / 76 buffers / 5,008 B.
- New post-candidate modules: `event_occurrences.py` `24425b…`; `novel_exchange.py` `a4207…`; `source_binding_discovery.py` `60cfb…`.
- Provenance caveat: `takeover-exact-transition-fit.realtalk-exposed.features.json` records the REALTALK semantic cache as `unbuilt` and both token/pooled sidecars with the empty-file SHA-256; the `5,578 × 114` feature matrix exists and its hash is `40fa…`, but the ledger provenance should be revalidated before reuse.
- Freeze pin check: **89 of 90 pins match**. The single mismatch is `research/context_development/validate_realtalk.py`: the freeze pins the pre-amendment `ded1…`, the current file is `6349…`. The amendment is separately hashed and records zero cases materialized/scored before the change.
- Code-hash drift in older receipts:
  - `unified-final-receipt.json` records `unified.py` `f2bd…`, `fixture_eval.py` `11de…`, `fixtures.py` `7559…`, `semantic_features.py` `d147…`, `profile_paired_25k.py` `bcbe…`; the checkout has `d8dd…`, `dbbb…`, `3e16…`, `9fa2…`, `c055…`. The model hashes still match.
  - `takeover-personal-qualified-main.json` records `retention.py` `0fe178…`; the checkout has `18b190…`. The freeze’s development replay with current code matches all seven exposed boards, and `takeover-reproduce-personal.json` re-fit the model byte-for-byte. The result is not changed; the code pin is stale.
- All `takeover-*.json` files scanned for the experiment ledger parsed successfully; no truncated JSON. A compact scan is at `outputs/context-selection-development/diagnostics/takeover-summary-scan.txt` (supplementary audit index).
- `pytest`: **218 passed in 83.32 s** with `--basetemp .\.pytest_cache\lab-tmp`.
- `ruff check .`: **All checks passed**.
- `pip check`: **No broken requirements found**.
- No active Python/pytest/Ruff process; no `.tmp`/`.lock` artifacts.
- Two zero-byte REALTALK sqlite files are empty cache placeholders, not result files.

### 8.2 What is complete vs incomplete

**Complete**

- Final four SEL7 heads and two retention heads; hashes fixed.
- Seven exposed-board receipts; REALTALK prospective receipt; REALTALK freeze/amendment/population.
- Mapped semantic cache, token sidecar, index rebuild receipt.
- Final character and token deployment profiles.
- Test/lint/dependency checks.

**Incomplete or unresolved**

- Natural repair gate: four in-pool cases still incomplete.
- Independent quality: REALTALK failed; no untouched independent population.
- LoCoMo/REALTALK discovery and new-proposal machinery.
- Latency and token-memory targets.
- Exact-transition branch has a fit (`7555…`) but **no board result**; it was trained on REALTALK-exposed rows.
- Scope-aware occurrence repair exists only as a standalone module plus an exposed replay; it is not integrated into candidate A.
- Latest explicit-binding/facet and speaker-separation discovery has coverage receipts but no delivered-context evaluation.
- Documentation and parameter-count corrections.

### 8.3 Exact commands (recorded, not executed by this audit)

Run from the repository root. These commands may train, evaluate, or write artifacts; they were **not** executed by this audit. Use new output names so existing receipts are preserved.

**Replay the final candidate on the exposed boards**

```powershell
Set-Location 'C:\Users\apple\Desktop\Projects\InfiniteMem'
$env:PYTHONPATH = 'scripts;.'
$env:OPENBLAS_NUM_THREADS = '1'
& .\.venv\Scripts\python.exe -sB -m research.context_development.evaluate_evidence_state `
  --method personal-repack `
  --model outputs\context-selection-development\takeover-personal-retention-fit.npz `
  --removal-model outputs\context-selection-development\takeover-retention-fit.npz `
  --board archive locomo-exposed personamem-exposed previous fresh crowded halumem-early `
  --output outputs\context-selection-development\takeover-personal-repack-audit-rerun.json
```

**Retrain the fallback retention head**

```powershell
& .\.venv\Scripts\python.exe -sB -m research.context_development.evaluate_evidence_state `
  --method retention `
  --board locomo-development personamem-development halumem-early `
  --output outputs\context-selection-development\takeover-retention-audit-rerun.json
```

**Retrain the attributed retention head**

```powershell
& .\.venv\Scripts\python.exe -sB -m research.context_development.evaluate_evidence_state `
  --method personal --on-policy --limit 71 `
  --board locomo-development personamem-development halumem-early verified-fit `
  --verified-fit-fixture outputs\context-selection-development\fixtures\takeover-verified-fit-71.jsonl `
  --output outputs\context-selection-development\takeover-personal-audit-rerun.json
```

**Replay REALTALK (exposed; no independent claim possible)**

```powershell
& .\.venv\Scripts\python.exe -sB -m research.context_development.validate_realtalk evaluate `
  --freeze outputs\context-selection-development\takeover-realtalk-freeze.json `
  --release outputs\context-selection-development\realtalk-release-48b3ab8 `
  --schema-amendment outputs\context-selection-development\takeover-realtalk-schema-amendment.json `
  --output outputs\context-selection-development\takeover-realtalk-exposed-audit-rerun.json
```

**Profile the final character path**

```powershell
& .\.venv\Scripts\python.exe -sB -m research.context_development.profile_paired_25k `
  --queries 30 --single-arm --unified-first --packet-cache-mib 8 `
  --mapped-semantic outputs\context-selection-development\scale\takeover-mapped-semantic `
  --first-person-attribution `
  --attributed-model outputs\context-selection-development\takeover-personal-retention-fit.npz `
  --unbound-model outputs\context-selection-development\takeover-retention-fit.npz `
  --arm characters `
  --result outputs\context-selection-development\takeover-qualified-character-audit-rerun.json
```

For the token path, replace `--arm characters` with `--arm token --index-token-parts --cached-tokenizer` and use a new `--result`.

**Read-only integrity checks**

```powershell
Get-FileHash outputs\context-selection-development\unified-*.npz, `
  outputs\context-selection-development\takeover-personal-retention-fit.npz, `
  outputs\context-selection-development\takeover-retention-fit.npz -Algorithm SHA256

& .\.venv\Scripts\python.exe -sB -m pytest -q --basetemp .\.pytest_cache\lab-tmp
& .\.venv\Scripts\python.exe -sB -m ruff check .
& .\.venv\Scripts\python.exe -sB -m pip check
```

Do not use the REALTALK replay as a new independent result; the population is exposed. If a new independent population is required, freeze the candidate and sampling method **before** acquisition, as the REALTALK freeze did.

---

## 9. Unresolved problems and recommended next actions

No further work was executed. Revision 2 updates the continuation order: the immediate next operation is the saved exact-transition paired replay in §11.4/§11.6, followed by the natural-repair fixes below. The following is the prioritized audit view.

1. **Fix the natural-repair selection misses first.** Four cases have a witness, fit under 6,000 characters, and still fail: previous `t_ffb1e7ba…`, `t_64b6d9ba…`; fresh `t_a1affd94…`, `t_b7858a8e…`. These are the clearest recoverable failures and the direct reason gate 3 fails. Do not open a new population until these are understood.
2. **Do not tune on REALTALK.** It is exposed. The frozen result is `4/1` characters and `3/0` tokens. The post-hoc event restoration (`1` recovery, `0` losses) is exposed evidence only. A new independent population would require a new licensed source and a new freeze.
3. **Separate discovery from selection.** LoCoMo has `33/120` omissions outside the routed pool and `26/120` in-pool character selection failures; REALTALK has `41/120` outside the routed pool. Expansion raises coverage to `100/120` and `120/120` but does not improve delivered contexts. New proposal mechanisms, not threshold tuning, are needed.
4. **Address latency and token memory.** The final candidate adds `327.5 ms` character / `521.0 ms` token median. The provisional budget is `50/100 ms`. The token peak is `317.7 MB`, above the 250 MB target. The selector stage (`193.6/378.1 ms`) and attribution repack are the main costs.
5. **Correct the parameter and documentation record.** Use `106,252` trainable SEL7 head weights, `192,938` trainable token-stack weights, and `22,758,314` with the encoder. Update the stale claims in `VERIFICATION.md`, `SEL7.md`, the receipt caveats, `SELECTOR_INTEGRATION.md`, `MODELS.md`, and `independent-candidates.json`. Do not rewrite historical receipts; add a reconciliation note.
6. **Preserve the historical evidence.** Do not delete the rejected variants, the interrupted logs, or the stale receipts. They document why the final candidate was chosen and where the remaining failures are.
7. **Do not integrate into production.** Production remains two-seed BM25 with whole-bundle assembly. No production code changed. The mandatory independent quality, functional coverage, natural-repair, and latency/resource gates are not met.

---

## 10. Artifact index

### 10.1 Final candidate and comparisons

| Artifact | SHA-256 | Purpose |
| --- | --- | --- |
| `outputs/context-selection-development/takeover-personal-qualified-main.json` | `389244200b904c89c7b15f734a5ab853e5f6d2ad4268f9081c40484ad468d319` | archive / LoCoMo / PersonaMem final boards |
| `outputs/context-selection-development/takeover-personal-qualified-regressions.json` | `97366b8fb3694c0b3a281e9b9b3cdb6d77e98e23bf652b76fe309f59af12e38d` | previous / fresh / crowded / HaluMem boards |
| `outputs/context-selection-development/takeover-personal-repack.json` | `d4b661857a6864959a17de13d4ca7c5db0acab85c2876a482a63f90d16e2e1c8` | earlier final replay |
| `outputs/context-selection-development/takeover-personal-repack-regressions.json` | `b9fb52f559dcacee73ec24db00192b4f179ee800ccaaf522336b2929505c2d26` | regression replay |
| `outputs/context-selection-development/takeover-character-attribution-25k.json` | `8415b6bd835a92c5e23d078af3d9974b32bfd9ecdbf556fe9ee054f3d6cafc1c` | character attribution profile |
| `outputs/context-selection-development/takeover-token-attribution-25k.json` | `3c9aea2b654c0a9abec7f74320504fb77345bf606a00d6b4129f6f274d508aec` | token attribution profile |
| `outputs/context-selection-development/takeover-qualified-character-25k.json` | `6a1c4a4199ba47c74f6481b250a6a1e6760df5d40e9a95cefb73a1d170c62577` | final character deployment profile |
| `outputs/context-selection-development/takeover-qualified-token-25k.json` | `a909f55c97918474298ea6ce43d739d8caba2375ede53fa5fe3b9e34170a0898` | final token deployment profile |
| `outputs/context-selection-development/takeover-delivery-funnel.json` | `7cbda3c356e114f85f3065e2eea5a5720ef8e09f87c0ebc40eb03ec9a2ed079a` | omission/failure attribution |
| `outputs/context-selection-development/unified-final-receipt.json` | `9578248e8690134cecc616650c7d22927e35255b6985c2fd8f4a74aca9aa18ce` | handoff SEL7 model/config/result receipt |

### 10.2 Prospective REALTALK artifacts

| Artifact | SHA-256 / value |
| --- | --- |
| `takeover-realtalk-freeze.json` | `007b74d3597e70d52ce893677d047be81d5bec0e8b969c7af531b04c4a4ae287` |
| `takeover-realtalk-independent.cases.json` | `808905d3ff6f15377ccea00cb8841e4e722817a6c4a6b17a8ba911453a6600b2` |
| `takeover-realtalk-schema-amendment.json` | `6b4d5ca3c7cf1ce7fcfc1de2901829a1269db9acd511a27421849453f46ce522` |
| `takeover-realtalk-independent.json` | `d1cedc2c6f75f501601cab666b7ea761ccd23d3f0a767a444c909100825cd46e` |
| `takeover-realtalk-independent.population.json` | 120 selected; 649 eligible; release revision `48b3ab88…` |
| `takeover-event-restoration-exposed.json` | exposed `1` recovery / `0` losses |
| `takeover-realtalk-speaker-separation.json` | coverage 79/91/95/59 |

### 10.3 Other experiment receipts

- Discovery: `takeover-discovery-locomo-development.json`, `takeover-discovery-locomo-exposed.json`, `takeover-discovery-bge-development.json`, `takeover-discovery-grounded-*.json`, `takeover-personal-discovery-augmentation.json`.
- Structured/native: `takeover-evidence-state-conditioned.json`, `takeover-evidence-state-routed.json`, `takeover-evidence-state-archive.json`, `takeover-native-units.json`, `takeover-native-conditioned.json`.
- Retention/marginal: `takeover-retention-routed.json`, `takeover-marginal-routed.json`, `takeover-marginal-reviewed-routed.json`, `takeover-balanced-marginal.json`, `takeover-anchored-postcheck.json`, `takeover-attributed-repack.json`, `takeover-full-compatible-retention-replay.json`.
- Novel exchange: `takeover-novel-exchange.json` (`f69d…` model).
- Exact transition: `takeover-exact-transition-fit.json`, `takeover-exact-transition-fit.npz`, `takeover-exact-transition-fit.*.features.json/.npz`.
- Post-REALTALK exchange/discovery: `takeover-personal-learning-reference.json`, `takeover-realtalk-existing-delivery-ceiling.json`, `takeover-realtalk-exposed-discovery.json`, `takeover-explicit-binding-facet-discovery.json`, `takeover-realtalk-speaker-separation.json`, `takeover-realtalk-separated-speaker-encodings.npz`.
- Token/character profiling: `takeover-token-indexed-25k.json`, `takeover-token-shared-25k.json`, `takeover-token-indexed-8mib.json`, `takeover-token-mapped-25k.json`, `takeover-character-rebuilt-25k.json`, `takeover-character-mapped-25k.json`.
- Interrupted training: `train-unified-all10.log`, `train-unified-fast.log`.
- Audit scan: `outputs/context-selection-development/diagnostics/takeover-summary-scan.txt` (supplementary, generated by this audit).

### 10.4 Core code and fixtures

- Selector: `research/context_development/unified.py`, `live_selector.py`, `attribution.py`, `retention.py`, `evidence_state.py`, `marginal.py`, `discovery.py`, `train_unified.py`, `evaluate_evidence_state.py`, `validate_realtalk.py`.
- Runtime/index: `research/context_repair/runtime.py`, `research/context_repair/tools/token_parts.py`, `scripts/iteration64_packing.py`.
- Fixtures: `outputs/context-selection-development/fixtures/locomo-independent.jsonl` (120 unique), `personamem-independent.jsonl` (120), `halumem-development-early-unique.jsonl` (36), `previous.jsonl` (18), `fresh.jsonl` (18), `crowded-cases.jsonl` (8), `takeover-verified-fit-71.jsonl` (71).
- Transfer docs: `transfer/SELECTOR_INTEGRATION.md`, `transfer/SEL7.md`, `transfer/VERIFICATION.md`, `transfer/EVALUATION_AUDIT.md`, `transfer/MODELS.md`, `transfer/DATA.md`, `research/context_development/DEVELOPMENT.md`.

---

## 11. Revision 2 — latest interrupted Codex work

### 11.1 Three development states

| State | Definition | Implementation and weights | Evidence | Status |
| --- | --- | --- | --- | --- |
| **A. Strongest fully validated candidate** | The frozen attribution-aware `personal-repack` candidate evaluated before the late exchange work | Model `55b25404…`; fallback `cffd7adb…`; four SEL7 heads `5af5…/dbab…/bd07…/57ec…`; current code `evaluate_evidence_state` `b714…`, `retention` `18b1…`, `attribution` `1ae8…`, `unified` `d8dd…`, `live_selector` `49de…`; freeze `007b…` | Seven exposed boards `56 gains / 0 losses`; archive `46/46`; LoCoMo `58/120` char; PersonaMem `70/120` char / `100/120` token; REALTALK independent `4/1` char / `3/0` token | **Not accepted**; current-code reference `92ca…` confirms development boards; freeze replay matches seven exposed boards |
| **B. Latest saved implementation** | Code and artifacts saved after A, not comprehensively evaluated or integrated | `event_occurrences.py` `24425b…`; `novel_exchange.py` `a4207…`; `source_binding_discovery.py` `60cfb…`; exact-transition model `7555…`; unpaired exchange model `f69d…`; discovery diagnostics | Scope repair exposed `1/0` relative to candidate; unpaired exchange complete on two boards; exact transition fitted but **no evaluation**; discovery coverage only | **Experimental**; not candidate A; not a new accepted candidate |
| **C. Interrupted work** | Work with a saved partial state but no completed evaluation | Exact-transition model `7555…` and its four feature caches; scope-repair module and exposed replay; `source_binding_discovery` coverage | No paired `7555…` evaluation; no delivered evaluation of scope repair or speaker-separated discovery; exact-transition feature ledger has a REALTALK provenance gap | **Resume at evaluation, not training**; see §11.4 |

### 11.2 Latest verified results

- **A is unchanged.** The frozen `personal-repack` candidate remains `56 gains / 0 losses` across the seven exposed boards and `4 gains / 1 loss` characters / `3 gains / 0 losses` tokens on REALTALK. The exposed scope repair does not change those numbers.
- **Current-code reference:** `takeover-personal-learning-reference.json` (`92ca…`) re-evaluates A on development boards with current code: LoCoMo development `9/0` char and `9/0` token; PersonaMem development `9/0` char and `5/0` token; HaluMem early `3/0` char and `1/0` token. Zero losses; exposed development, not independent.
- **Scope repair:** `takeover-event-restoration-exposed.json` (`38512e…`) changes only `realtalk:Chat_3_Kevin_Paola:q:45`; the changed record is `before_complete=True`, `complete=True`, `gains=False`, `losses=False`, `restored_event_records=1`. The frozen candidate had `complete=False`, `losses=True`, essential loss `session_13:2`. The `1/0` summary is relative to the candidate, not a stock-baseline gain. The repair is not integrated into the candidate.
- **Completed unpaired exchange:** `takeover-novel-exchange.json` (`8506…`) with model `f69d…` is complete for LoCoMo/PersonaMem: LoCoMo `4/0` char, `1/0` token; PersonaMem `7/0` char, `14/0` token. It is rejected as a general replacement because character recovery is below A.
- **Exact-transition model:** `takeover-exact-transition-fit.npz` (`7555…`) is fitted on `15,891` samples / `543` positives / `592` pairs, with `2,785` trainable / `3,013` stored / `228` buffer scalars. It is the newest model. **No evaluation exists.** It was trained on `5,578` REALTALK-exposed rows, so REALTALK is training data for this model.
- **Latest discovery:** REALTALK routed `79/120`; semantic/grounded `92/120`; direct `90`; conditioned `89`. LoCoMo exposed routed `87`; semantic `96`; grounded `97`; conditioned/speaker-conditioned `100`. The oracle union of the four delivered REALTALK policies is `40/120` characters (`6` gains) and `47/120` tokens (`7` gains). These are coverage/oracle diagnostics; no delivered completeness improvement was saved.

### 11.3 Acceptance status

**Still NOT ACCEPTED.** Revision 2 adds no accepted result:

- Gate 3 (natural repair regressions) still fails: `2/4` previous, `1/3` fresh, with four in-pool/in-budget cases incomplete.
- Gate 4 (functional coverage) remains fail/partial: the REALTALK character loss is real in the frozen candidate; the scope repair is exposed and not integrated.
- Gate 5 (independent quality) still fails: `4/1` characters, `3/0` tokens; below ten gains; one loss.
- Gate 7 (resource) still fails/partial: `198.5 MB` character peak passes the 250 MB target; `317.7 MB` token peak is over target; latency is `+327.5 ms` character / `+521.0 ms` token median.
- Gate 1/2 remain exposed-regression passes; gate 6 passes; gate 8 passes on the research path only.

The exact-transition model cannot repair gate 5 even if it scores well: it was trained on REALTALK-exposed rows, and any REALTALK result is training/exposed evidence. A new independent population would be required for a new independent claim.

### 11.4 Exact resume commands (recorded, not executed)

These commands use the saved exact-transition model; **do not retrain**. Use new output names.

**Paired exact-transition replay on exposed LoCoMo/PersonaMem (recommended first step)**

```powershell
Set-Location 'C:\Users\apple\Desktop\Projects\InfiniteMem'
$env:PYTHONPATH = 'scripts;.'
$env:OPENBLAS_NUM_THREADS = '1'
& .\.venv\Scripts\python.exe -sB -m research.context_development.novel_exchange `
  --reference outputs\context-selection-development\takeover-personal-qualified-main.json `
  --model outputs\context-selection-development\takeover-exact-transition-fit.npz `
  --paired `
  --board locomo-exposed personamem-exposed `
  --output outputs\context-selection-development\takeover-exact-transition-exposed-replay.json
```

This compares the new transition model with the same exposed stock/pool records. It is development evidence, not independent validation.

**Paired replay on the model’s fit boards (training performance; REALTALK is exposed/training data)**

```powershell
& .\.venv\Scripts\python.exe -sB -m research.context_development.novel_exchange `
  --reference outputs\context-selection-development\takeover-personal-learning-reference.json `
  --model outputs\context-selection-development\takeover-exact-transition-fit.npz `
  --paired `
  --board locomo-development personamem-development halumem-early `
  --exposed-realtalk outputs\context-selection-development\takeover-realtalk-independent.json `
  --output outputs\context-selection-development\takeover-exact-transition-fit-replay.json
```

This is **training/exposed** because the exact-transition model was fitted on these boards, including the 5,578 REALTALK rows. Do not report it as independent.

**Scope-repair replay**

There is **no saved CLI** for `restore_event_records`. The function signature is:

```python
restore_event_records(view, stock, selected, count, limit) -> (selected, metadata)
```

It requires a `MarginalView`-like `view` with `frame`, `replacements()` and `similarity`. The existing exposed receipt cannot be reproduced from a checked-in driver. Resuming this branch requires a small evaluation driver (a new experiment), which this audit did not create or run.

**Discovery/speaker-separation replay**

There is **no saved CLI** for `BoundHistory.speaker_conditioned`, `cover_facets`, or `separate_speaker_from_content`. The coverage receipt was generated by an ad hoc driver not present in the repository. A new driver is required before this branch can be evaluated for delivered completeness.

### 11.5 Did the original report omit latest work?

**Yes, materially, although it did name most of the late artifacts.** The first report included `takeover-event-restoration-exposed.json`, `takeover-novel-exchange.json`, `takeover-exact-transition-fit.json/.npz`, and `takeover-realtalk-speaker-separation.json` in the experiment ledger and artifact index. It did not include:

1. the actual scope-repair implementation `event_occurrences.py` and the fact that it is **not integrated** into `personal-repack`;
2. the exact changed event record (`before_complete=True`, `gains=False`) and the distinction between a recovery relative to the frozen candidate and a stock-baseline gain;
3. the exact-transition model identity (`7555…`), its `2,785` trainable parameters, its `15,891/543/592` fit, and the fact that it has **no evaluation**;
4. the fact that the exact-transition model was trained on `5,578` REALTALK-exposed rows, making REALTALK training data for that model;
5. the `takeover-personal-learning-reference.json` current-code reference and its development-board results;
6. the `takeover-realtalk-existing-delivery-ceiling.json` oracle, the `takeover-realtalk-exposed-discovery.json` coverage, and the `takeover-explicit-binding-facet-discovery.json` coverage;
7. the non-integration of `source_binding_discovery.py` and the absence of a saved driver for its coverage receipt;
8. the exact interruption point after `takeover-realtalk-speaker-separation.json` at 09:27:15 and the missing paired `7555…` evaluation;
9. the explicit A/B/C separation now in §11.1.

The first report’s sentence that the scope repair “recovered this one case” was too loose; §4.2 and §5.4 now state that the record is stock-complete, `gains=False`, and the recovery is relative to the frozen candidate.

### 11.6 Precise recommended continuation point

1. **Resume at the paired exact-transition evaluation, not at training.** The model `7555…` and all four feature matrices are saved. Run the exposed LoCoMo/PersonaMem replay in §11.4, then compare with A on the same stock/pool and exact allowances.
2. **Do not use REALTALK as independent validation.** REALTALK is exposed and was used in the exact-transition fit. If the exchange code is tested there, label it training/exposed.
3. **Do not integrate the scope repair merely to claim 4/0.** It is a post-hoc repair, is not part of A, and its record is `gains=False`. If it is to become a candidate, it needs a frozen integration and a new evaluation; the existing receipt is exposed evidence only.
4. **Do not promote the discovery diagnostics without delivered-context evaluation.** The latest coverage (`92/120` REALTALK, `100/120` LoCoMo) does not by itself recover complete contexts; `source_binding_discovery.py` has no saved delivery driver.
5. **Then return to the natural-repair misses**: previous `t_ffb1e7ba…`, `t_64b6d9ba…`; fresh `t_a1affd94…`, `t_b7858a8e…`. These remain the clearest recoverable gate-3 failures.
6. **Only after those are resolved and the candidate is frozen should a new independent population be acquired.** No untouched independent population remains.

---

## 12. Bottom line

- **The `handing off` commit is `692d5c8c032a07e92e551e7afc33d8d1cec12d8f`; all later work is uncommitted.**
- **The strongest exposed-board model is the attribution-aware `personal-repack` candidate (`55b2…`), but it is not accepted.**
- **The prospective independent REALTALK test failed: 4 gains / 1 loss characters, 3 gains / 0 losses tokens.**
- **The latest saved work does not change A or acceptance:** the scope repair is not integrated, and its exposed `1/0` is relative to the frozen candidate (`gains=False`); the exact-transition model `7555…` is fitted but unevaluated and was trained on REALTALK-exposed rows; the unpaired exchange `f69d…` is complete but rejected.
- **Resume at the paired exact-transition replay**, not retraining; see §11.4. REALTALK cannot supply a new independent claim.
- **The original report was materially incomplete on these late-work details**; Revision 2 (§11) corrects the record.
- **The natural repair regressions gate also fails: 2/4 previous and 1/3 fresh recoveries; four in-pool, in-budget cases remain incomplete.**
- **Latency and token-memory targets fail; character memory passes.**
- **Tests and artifact integrity pass: 218 tests, Ruff clean, pip clean; model hashes match and 89/90 freeze pins match, the one mismatch being the documented REALTALK reader amendment.**
- **No untouched independent population remains.**
- **Production is unchanged and should remain unchanged until the mandatory gates genuinely pass.**
