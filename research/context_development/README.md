# Context selector development

The research package develops same-budget selection on intact original messages. Production retrieval has no entry point into this package. It uses the existing guarded CPU index and candidate frontier. The verifier estimates the gain from an addition conditioned on the selected originals, the evidence loss from removing an original and its native descendants, and the chance of adding a known competing experience. Exact budget checks and native reply closure constrain each edit. Labels are used for supervision and evaluation.

The data registration combines previously reviewed development families and a new source-checked Topical-Chat attribution panel. The final independent roster is separate from development. The known archive, the former natural repair panels and the crowded failure set are regressions. The natural scale index uses distinct original natural-conversation turns from other source families. Resource results must distinguish profiling performed alongside indexing or training from a clean warm run.

The first fit uses explicit before/after gain and preservation supervision. The contrast fit adds paired comparisons in which the question and candidate stay identical while the retained context changes whether the candidate contributes evidence. Its auxiliary source head is distilled from the pinned ConvMemory v2 checkpoint. Released ConvMemory comparisons are source ranking diagnostics. They cannot establish complete context selection.

Use the existing virtual environment and the project root. The pinned public ConvMemory v2 files and standalone conversion packages live in `.model-cache/convmemory-v2`. The exporter checks the source SHA-256 and constructs the BERT graph from numeric checkpoint tensors. ONNX Runtime executes the graph on CPU.

```powershell
$env:PYTHONPATH = 'scripts;.'
$env:OPENBLAS_NUM_THREADS = '1'
$python = '.\.venv\Scripts\python.exe'
& $python -sB -m research.context_development.data
& $python -sB -m research.context_development.train
& $python -sB -m research.context_development.evaluate archive previous crowded fresh-omissions development
& $python -sB -m research.context_development.teacher development
& $python -sB -m research.context_development.teacher fit
& $python -sB -m research.context_development.train --contrast
& $python -sB -m research.context_development.evaluate --contrast archive previous crowded fresh-omissions development
& $python -sB -m research.context_development.supervision
& $python -sB -m research.context_development.contextual --native
& $python -sB -m research.context_development.compact
& $python -sB -m research.context_development.evaluate --compact archive previous crowded fresh-omissions development
& $python -sB -m research.context_development.compact_audit
& $python -sB -m research.context_development.preference_reasons
& $python -sB -m research.context_development.state_supervision --expanded --verify-final-state
& $python -sB -m research.context_development.compact --focused --prepare-only --include-archive
& $python -sB -m research.context_development.compact --focused --reuse-prepared --hidden 64
& $python -sB -m research.context_development.evaluate --focused archive previous crowded fresh-omissions development
& $python -sB -m research.context_development.evaluate --focused --multi-add archive previous crowded fresh-omissions development
& $python -sB -m research.context_development.completeness --negatives 400 --epochs 240
& $python -sB -m research.context_development.token_grounding --prepare-only
& $python -sB -m research.context_development.token_grounding --reuse-prepared
& $python -sB -m research.context_development.ceiling
& $python -sB -m research.context_development.scale --prepare
& $python -sB -m research.context_development.scale
& $python -sB -m research.context_development.scale --characters --trained --cached-packets
& $python -sB -m research.context_development.scale --characters --focused --cached-packets
```

Dataset, feature, epoch and evaluation receipts persist under `outputs/context-selection-development`. Running the same command resumes its compatible work. Retain the prior weights and receipts when changing supervision or architecture. A new model can use the same persisted natural profile index to measure retrieval without indexing an identical corpus again.

`--include-archive` adds the 46 exposed archive cases (the 12 known omissions and 34 sufficient
contexts) as source-grounded regression supervision. This is deliberately not independent
evidence; the reserved fresh and protected panels stay closed. The compact evaluator also passes
the Phase 2 constructor's multi-source proposals as options, so a complete package can be scored
as one edit. `--multi-add` grows a context through several accepted edits before stopping.
`completeness.py` trains the complete-set and stock-completeness heads on actual archive candidate
edits and stock contexts. Those heads are regression artifacts; evaluate them separately on any
new independent population.

`--prepare-only` materializes or resumes feature parts without training. It writes a completion
manifest (`focused-prepared.json`, `compact-prepared.json` or `token-grounding-prepared.json`) with
the exact written part names, skipped cases, split counts and a digest over every part.
`--reuse-prepared` refuses to train when the manifest is missing, when a part is missing or extra,
when a staged `.next.npz` file is present, or when a part's bytes changed. Use
`--allow-unverified-prepared` only for a legacy artifact whose original population cannot be
reconstructed. This prevents an interrupted preparation from silently training on a partial
fit-only population.

The source-checked supplements are reproducible from the pinned CCPE-M and Schema-Guided Dialogue releases. Their original notices and hashes are under `ccpe-source`, `sgd-source` and the corresponding inventory pins. Run `preference_reasons` and `state_supervision` after placing those exact public files at the recorded paths. The recipe writes separate fit and development inventories. Their prepared annotations do not change any earlier fit.
