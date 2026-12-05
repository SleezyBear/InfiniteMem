# Iteration 48 — Extractive answer-support selection

All 95 pilot cases completed. Independent extraction lost 27 required groups with individual messages and 33 with exchanges. Complementary selection gained two registered groups and lost none with messages, while exchanges gained seven and lost one. The family-separated audit found only one genuine exchange recovery among two apparent session matches. Expansion stopped after four additional receipts, preserved separately. No configuration was integrated. The [consolidated analysis](../outputs/iteration48/final-analysis.md) contains paired metrics, human–assistant results, original messages, and resource measurements.

This is an offline comparison against unchanged Compression on the permitted Iteration 47 Set A scope. It replays the archived word, semantic and anchor scores. It verifies the recovered source count, registered evidence and exact Compression delivery against the earlier receipts. The 40 protected Set A cases stay outside the roster. No Set B results, new embeddings or generative model calls enter the experiment.

## Model and qualification

The model is the CPU INT8 export of `csarron/mobilebert-uncased-squad-v2`, pinned to ONNX Community revision `a8d7291835b8b6481505577f2aa98db0d3a4f601`. The cached ONNX file is authenticated against its published SHA-256. The config and tokenizer are checked against their published blob identities. The protocol records SHA-256 for all three files. Only those artifacts were downloaded. [Pinned INT8 artifact](https://huggingface.co/onnx-community/mobilebert-uncased-squad-v2-ONNX/blob/a8d7291835b8b6481505577f2aa98db0d3a4f601/onnx/model_int8.onnx) · [Source checkpoint](https://huggingface.co/csarron/mobilebert-uncased-squad-v2)

The decoder checks the CPU provider, input tensors, question and passage boundaries, both output logits and offset fidelity. It compares the best valid passage span with the CLS null score. The signed difference is a logit margin. Passage encoding uses the source model's 320-token setup with overlapping windows, and span decoding permits up to 30 tokens. These limits govern the QA model input and output only. Assembly uses original complete messages. Qualification includes a direct answer, Unicode, a corrected value, an unrelated no-answer fixture, a related but insufficient passage and an answer at the end of a long passage.

## Frozen comparison

- **A — Compression.** Replay unchanged 6,000-character assembly.
- **B — Independent.** Try all original-message or connected-exchange offers with a positive span margin in descending margin order. Keep explicit reply components intact. A lack of extractable spans can yield empty context in this diagnostic arm.
- **C — Complementary.** If the top positive span is absent from Compression and its offer fits, try it before the usual seed, structural and graph fallback options. Keep Compression when the strongest evidence is already present, the model abstains, the top span ties across sources, the offer cannot fit or Compression had no packing omission. This arm leaves all original offers eligible for the remaining space.

The exchange arm uses the existing bundle-based exchange construction, including available explicit replies. Model offsets identify which original body intersects a proposed answer. Every delivered item is the whole original with existing metadata and chronology. The evaluator uses annotations for archive parity and outcome scoring. Model and packing calls receive no annotations.

The pilot combines previously reviewed diagnostic questions, deterministic family-separated development and validation draws from the existing folds, and authored controls. Its sampling is frozen before benchmark inference. Each expansion candidate must gain at least two required groups across two family components in the family-separated validation cohort without losing any delivered required group, reviewed direct original, essential support or useful background. It must add no verified dependency breaks and stay within the 500 MB ceiling. The 250 MB target is reported separately.

## Reproduction and results

From the repository root, `python -X utf8 -sB scripts/iteration48_report.py` revalidates the saved receipts and regenerates the [final analysis](../outputs/iteration48/final-analysis.md) and [structured results](../outputs/iteration48/summary.json) without inference. The archived runner `scripts/iteration48.py` was used to produce the pilot. Its original numerical gate would resume expansion, so use the report command for the completed pilot. The isolated `scripts/iteration48_resources.py` probe measures both models resident while running only the extractive model. Experimental files and results are isolated from Compression and the previous iterations.

The final check verified the 95 pilot receipt hashes and the four expansion receipts. Ruff, the dependency check and 166 tests passed. The two existing real-embedding fixture cases were deselected.
