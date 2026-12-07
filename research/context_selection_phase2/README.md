# Context selection feasibility, phase 2

The shared CPU encoder feeds separate heads for evidence, relatedness and set sufficiency. A learned residual query searches for the information missing from each set. The experimental runtime uses its own SQLite store and process-local projected index. The report documents search approximations and separates complete proposals from contexts actually delivered. [Results and feasibility decision](../../docs/CONTEXT_SELECTION_PHASE2.md)

## Inputs

The experiment reuses the local quantized MiniLM encoder and the existing project environment. `training.json` records the exact model signature. The data builder verifies each original source file against the SHA-256 pins in `data.py` before reading it. Place these public releases under `outputs/context-selection-phase2/data` to reproduce the run from a clean workspace.

| Local filename | Public release | License |
| --- | --- | --- |
| `tm1-woz.json` | [Taskmaster-1 spoken Wizard-of-Oz dialogues](https://raw.githubusercontent.com/google-research-datasets/Taskmaster/master/TM-1-2019/woz-dialogs.json) | [Taskmaster-1 CC BY 4.0 terms](https://github.com/google-research-datasets/Taskmaster/blob/master/TM-1-2019/README.md) |
| `tm2-flights.json` | [Taskmaster-2 flight dialogues](https://raw.githubusercontent.com/google-research-datasets/Taskmaster/master/TM-2-2020/data/flights.json) | [Taskmaster-2 CC BY 4.0 terms](https://github.com/google-research-datasets/Taskmaster/blob/master/TM-2-2020/README.md) |
| `topical-rare.json` | [Topical-Chat rare-topic test conversations](https://raw.githubusercontent.com/alexa/Topical-Chat/master/conversations/test_rare.json) | [Topical-Chat data license](https://github.com/alexa/Topical-Chat/blob/master/DATALICENSE) |

The archive replay uses the authorized Iterations 9, 45, 59, 60, 63, 64 and 65 inputs and verifies stock trace and candidate-inventory identity. The author-written controls were already used in phase 1. The independent comparisons use public dialogues from the two distinct test releases. Expected evidence, reviewed alternatives and contrast labels are used in `train.py` and the evaluator, while the selection entry point receives only originals, their native metadata and the question.

## Reproduce

Run these commands in PowerShell from the workspace root, with the existing project virtual environment and model cache. The commands write to `outputs/context-selection-phase2`. Preserve the existing receipts before rerunning a stage if a separate record is needed. Model fitting and replay use a local SQLite embedding cache. The held-out evaluator compares the recorded freeze and rejects changed inputs or implementation.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:PYTHONPATH = 'scripts;.'
& .\.venv\Scripts\python.exe -sB -m research.context_selection_phase2.data
& .\.venv\Scripts\python.exe -sB -m research.context_selection_phase2.train
& .\.venv\Scripts\python.exe -sB -m research.context_selection_phase2.evaluate validation
& .\.venv\Scripts\python.exe -sB -m research.context_selection_phase2.evaluate regression --model full
& .\.venv\Scripts\python.exe -sB -m research.context_selection_phase2.profile --model full --size 25000 --repeats 7
```

Run the live resource profile without concurrent benchmark jobs. It times the complete store, encoder and selector path on authored 25,000-message loads. The independent test also checks the live selection path on the original conversational inputs.

To reproduce the exact held-out run, use a disposable copy of the workspace and the original pinned `full.npz`, `supervision.json`, `training.json` and `holdout-freeze.json`. The freeze includes the profiling script. Its original bytes are preserved alongside the uncorrected measurement receipt. The current profiler fixes the index-build timing field, clears the query cache between workload profiles, and includes a multi-detail question probe. Restore the frozen profiling file in the disposable copy for the held-out replay.

```powershell
Copy-Item -LiteralPath .\outputs\context-selection-phase2\profile-correction\profile.py `
  -Destination .\research\context_selection_phase2\profile.py
$env:OPENBLAS_NUM_THREADS = '1'
$env:PYTHONPATH = 'scripts;.'
& .\.venv\Scripts\python.exe -sB -m research.context_selection_phase2.evaluate test --model full
```
