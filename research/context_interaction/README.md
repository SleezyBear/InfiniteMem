# Question-specific token evidence experiment

The experiment uses the existing pinned MiniLM CPU session, SQLite originals, projected discovery and proposal constructor. It writes a separate SQLite token-packet index and trains small NumPy networks that score query-to-wordpiece interactions and context changes. [Results](../../docs/CONTEXT_QUESTION_INTERACTION.md)

Inputs come from the previous authorized development release and the pinned Topical-Chat source already in `outputs/context-selection-representation/data`. The generator selects new source families and verifies cited text against original turns. It keeps reviewed source and evaluation annotations out of the runtime selector. The prior archive and the previous eight crowded failures are evaluation-only.

Run from the workspace root in PowerShell with the existing virtual environment.

```powershell
$env:PYTHONPATH = 'scripts;.'
$env:OPENBLAS_NUM_THREADS = '1'
& .\.venv\Scripts\python.exe -sB -m research.context_interaction.audit
& .\.venv\Scripts\python.exe -sB -m research.context_interaction.data
& .\.venv\Scripts\python.exe -sB -m research.context_interaction.train
foreach ($panel in 'archive','crowded-regression','test','controls') {
  & .\.venv\Scripts\python.exe -sB -m research.context_interaction.evaluate $panel
  if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
& .\.venv\Scripts\python.exe -sB -m research.context_interaction.profile --size 25000
& .\.venv\Scripts\python.exe -sB -m research.context_interaction.profile --size 2500 --unique
& .\.venv\Scripts\python.exe -sB -m research.context_interaction.diagnostics.decision
& .\.venv\Scripts\python.exe -sB -m research.context_interaction.diagnostics.coverage
& .\.venv\Scripts\python.exe -sB -m research.context_interaction.profile --size 25000 --transient-queries
```

The primary research artifact is `outputs/context-selection-interaction/token-relative.npz`. The other weight files preserve pooled, pointwise and matched-pair comparisons. All use the project's already-cached encoder. The experiment computes token packets from newly indexed originals with the same weights. The side index excludes evaluation data fields. The temporary SQLite and RAM measurements use the ordinary on-device CPU path. Reproduce timings with other benchmarks idle and preserve frozen receipts in a separate workspace copy.
