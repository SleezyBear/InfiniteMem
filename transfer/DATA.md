# Data and evaluation custody

The workspace contains downloaded benchmark data under the ignored `datasets/` directory, model
artifacts under `.model-cache/`, and derived research artifacts under `outputs/`. This file records
what is present, what the recorded licenses allow, and which material is outside the development
boundary. It is a custody summary, not legal advice.

## Present dataset inventory

`transfer/dataset-presence.json` was generated from `docs/datasets.manifest.json`. All **820**
manifest files were present at the recorded size; no manifest file was missing or size-mismatched.
The manifest records 13 dataset families:

| Dataset | Recorded license | Bytes | Intended use | Training note |
| --- | --- | ---: | --- | --- |
| LongMemEval | MIT | 3,029,873,710 | Long-history retrieval and date/update stress | Permissive; check the release's own attribution. |
| LoCoMo | CC BY-NC 4.0 | 2,831,730 | Conversational retrieval and evidence delivery | Non-commercial; do not assume commercial derivative rights. |
| LoCoMo-Conv | Underlying LoCoMo CC BY-NC 4.0; extension terms not stated | 16,794,745 | Conversation retrieval | Treat as non-commercial and unresolved for derivatives. |
| LoCoMo-Plus | Underlying LoCoMo CC BY-NC 4.0; extension terms not stated | 311,618 | Cue/retrieval supplement | Treat as non-commercial and unresolved. |
| LUFY | CC BY 4.0 | 1,316,861 | Human–assistant development questions | Permissive with attribution. |
| MemUse | CC BY-NC 4.0 | 20,336,541 | Matched negatives and preference retrieval | Non-commercial. |
| REALTALK | Dataset-specific terms unconfirmed; repository license Apache-2.0 | 18,231 | Deferred | Documentation only; do not train until terms are confirmed. |
| HaluMem | CC BY-NC-ND 4.0 | 140,059,335 | Hallucination/context stress | NoDerivatives is a real restriction; do not build redistributed derivative data from it without review. |
| PersonaMem-v1 | MIT | 251,916,328 | Persona and preference retrieval | Permissive; check release attribution. |
| RUMBA | MIT | 538,831,278 | Session navigation and retrieval | Permissive; check release attribution. |
| LMEB | Mixed; task-family licenses in the manifest | 966,919,097 | Supplementary retrieval | Family-by-family review required. REALTALK/TMD terms are unresolved. |
| NoLiMa | Adobe Research License; separate per-book terms | 18,384,758 | Needle/haystack stress | Non-commercial academic research; per-book terms include CC BY, CC BY-NC, CC BY-NC-SA and public domain. Keep local. |
| ConvoMem | CC BY-NC 4.0 data; Apache 2.0 evaluation code | 518,478,182 | Memory-state and change annotations | Non-commercial data; code license is separate. |

The exact file hashes, source revisions and statuses are in
`docs/datasets.manifest.json` and `transfer/dataset-presence.json`. No protected payload was opened
to produce the presence record; it checks path, size and manifest metadata only.

## Dedicated-model supervision sources

The selector work uses additional released material. The local pins and reports are:

| Source | Terms recorded locally | Use |
| --- | --- | --- |
| Taskmaster-1 and Taskmaster-2 | CC BY 4.0 | Spoken task dialogues; source-verified slots and matched contrasts. |
| Topical-Chat | Authors' `DATALICENSE` (check before redistribution) | Human–human open-topic conversations; source locators and speakers are verified. |
| ExplainMeetSum / QMSum | Release and annotation protocol linked in `research/context_selector/README.md`; local metadata records file URLs and SHA-256, not a separate license field | Meeting evidence; the builder checks evidence text and speaker against the original turn. Confirm redistribution terms before shipping derived text. |
| CCPE-M | CC BY 4.0 (pin in `outputs/context-selection-development/ccpe-reasons-pin.json`) | Attributed reasons and antecedents; 10 fit / 4 development cases. |
| Schema-Guided Dialogue | CC BY-SA 4.0 (pin in `outputs/context-selection-development/sgd-states-expanded-verified-pin.json`) | Historical/current state and task slots; 797 fit / 148 development expanded cases. |
| ConvMemory v2 Evidence Reranker | MIT (upstream revision `1dc4b55…`) | Offline teacher and comparator only; 22.7M parameters, 22.9 MB INT8 graph. |

The local inventory includes only the selected files needed for the reported work. It does not
establish that every file in a downloaded release is cleared for model training. In particular:

- **Non-commercial (NC)** data may be used for this local research program, but it cannot support a
  claim of commercial deployment or a commercially distributable derivative without separate review.
- **NoDerivatives (ND)** data (HaluMem) must not be transformed into a redistributed training set
  without review.
- **Unconfirmed terms** (REALTALK and parts of LMEB) are not training sources.
- **Mixed-ancestry benchmarks** (LoCoMo and its derivatives) must be treated as one ancestry group
  for independence claims. A public benchmark score does not establish independence from
  InfiniteMem's protected families.

## Generated and derived material

The following are derived from the source data and are not original records:

- SQLite stores under `outputs/` and any `data/` or `MEMORY_DB_PATH` database;
- FTS5 indexes, source graphs, association edges and semantic vectors;
- projected token packets, compact feature parts, NPZ weights, receipts and ledgers;
- case indexes, transfer inventories and hashes.

The derived indexes are rebuildable from the original messages. The original messages remain the
authority. No summarization, lossy compaction or generated replacement of source history is used.

## Protected and reserved populations

Keep closed:

- **Set B** and the Checkpoint 4 vault/ciphertext inventory. The transfer records metadata only and
  does not decrypt or decode it.
- The **76 fresh questions** reserved for final evaluation in the continuous-development roster.
- `outputs/context-selection-development/held-out.json` and `held-out-mixed.json`.
- Any `reserved`, `sealed`, `held-out`, `private` or `set-b` material identified by the transfer
  classifier.

Development may use the exposed archive, the 36 confirmed failures, the 109 sufficient contexts,
the eight crowded failures, the previously unused natural repairs, and the permitted development
splits. Once a candidate is frozen, evaluate an authorized independent population once. If that
result informs further development, it is no longer untouched final validation; obtain a new
independent natural-conversation population under compatible terms.

## Storage and reproduction

The working tree contains the datasets; a Git checkout alone does not. The transfer catalog lists
paths and hashes, not payloads. Reproduction commands are in:

- [`../README.md`](../README.md) for the scaffold and semantic setup;
- [`../docs/EXTERNAL_EVALUATION.md`](../docs/EXTERNAL_EVALUATION.md) for external retrieval;
- [`../docs/DATASETS.md`](../docs/DATASETS.md) for acquisition and validation;
- [`../research/context_development/README.md`](../research/context_development/README.md) for the
  continuous-development stages;
- [`../research/context_selection_phase2/README.md`](../research/context_selection_phase2/README.md),
  [`../research/context_selector/README.md`](../research/context_selector/README.md) and the other
  research READMEs for phase-specific inputs.

## Unresolved data risks

1. The exact derivative-rights position for LoCoMo-Conv, LoCoMo-Plus, HaluMem and parts of LMEB is
   not established by the local metadata.
2. ExplainMeetSum's local metadata records the release and file hashes but not a separate license
   field; confirm before redistributing derived meeting text.
3. The public encoder's pretraining exposure to the evaluation conversations is unknown.
4. The natural supervision for corrections, cancellations, endorsement, ambiguity and long-distance
   support remains sparse. Authored templates cannot establish natural generalization.
5. The 25,000-message resource profiles often reuse 384 distinct filler texts. They do not replace a
   25,000-unique-text measurement.
