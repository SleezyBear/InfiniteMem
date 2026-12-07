# Non-destructive evidence repair

The experimental entry point is `Runtime.request` in `runtime.py`. The label-free `compare` function in `evaluate.py` accepts the routed original messages, indexed token-interaction cards, the two Compression contexts and the frozen models. It returns supplementary originals and exact Qwen request counts. For the serving-shaped path, pass `matched=False` to the runtime, `variants=False` to `compare`, and use `CompactCapacity` from `tools/compact_tokenizer.py`. This uses only character-budget Compression and token-budget repair. The evaluator attaches the witness labels in a separate step.

Use the existing virtual environment and verified Qwen GGUF metadata. This code reads the tokenizer metadata and never opens an answering connection. From the repository root in PowerShell:

```powershell
$env:PYTHONPATH = 'scripts;.'
$env:OPENBLAS_NUM_THREADS = '1'
$python = '.\.venv\Scripts\python.exe'
& $python -sB -m research.context_repair.data
foreach ($panel in 'archive','prior-natural','crowded','exposed','fresh') {
    & $python -sB -m research.context_repair.evaluate $panel
    if ($LASTEXITCODE -ne 0) { break }
}
& $python -sB -m research.context_repair.profile --size 25000 --repeats 7 --compact-tokenizer
& $python -sB -m research.context_repair.profile --size 2500 --repeats 7 --unique --compact-tokenizer
```

The output directory is `outputs/context-selection-repair`. Evaluation saves one atomic receipt for each completed case and validates its freeze on resume. The archive arms reuse existing Iteration 64 token-packed results when available and reproduce the remaining matched-capacity baselines from scoped archived scores. Live panels use the existing CPU index and both cost measures. Use a separate clean Python process for each size profile and avoid concurrent benchmark work when measuring latency.

The historical arm keeps the 6,000-character limit. The headroom arm keeps that same Compression context and fits additions within 8,064 verified input tokens. The matched arm starts from Compression packed with that same token allowance. The action-only comparator relaxes contribution corroboration while keeping the stock originals and the frozen learned stop decision. Labels can measure a best feasible addition separately from all operational arms.

If the complete stock request alone exceeds the verified token allowance, the add-only path raises a capacity error. That request cannot satisfy the preservation and capacity guarantees simultaneously.
