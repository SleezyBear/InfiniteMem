# Shared-encoder context selection feasibility prototype

Run this isolated research code from the InfiniteMem root in the existing virtual environment. It uses the pinned CPU MiniLM, FTS5 and local NumPy heads. The runtime has no answering API, additional model, production entry point or storage migration.

## Reproduce

Weights are non-pickle NumPy archives. The run directory contains model hashes, training receipts, separated calibration/test outputs, native context receipts and measured process resources. Use the saved weights and unchanged input hashes for replay. Use the saved embedding cache for a reference refit. Rebuilding the cache is possible from the authorized inputs, but different ONNX batch boundaries can affect scores, so a fresh cache is not a promise of byte-identical weights. Live profiling uses a separate memory store with a bounded exact-text reuse cache. The cache does not limit how many candidates can be inspected.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:PYTHONPATH = 'scripts;.'
& .\.venv\Scripts\python.exe -sB -m research.context_selection.train baseline-heads
& .\.venv\Scripts\python.exe -sB -m research.context_selection.train contrast-heads --contrasts --natural-weight 3 --epochs 70 --margin .2
& .\.venv\Scripts\python.exe -sB -m research.context_selection.train relation-heads --contrasts --targeted --natural-weight 3 --epochs 70 --margin .2
& .\.venv\Scripts\python.exe -sB -m research.context_selection.train coverage-heads --contrasts --targeted --coverage --natural-weight 3 --epochs 70 --margin .2
& .\.venv\Scripts\python.exe -sB -m research.context_selection.evaluate coverage-heads calibration
& .\.venv\Scripts\python.exe -sB -m research.context_selection.evaluate coverage-heads test
& .\.venv\Scripts\python.exe -sB -m research.context_selection.evaluate coverage-heads regression
& .\.venv\Scripts\python.exe -sB -m research.context_selection.profile coverage-heads --size 25000 --samples 7
& .\.venv\Scripts\python.exe -sB -m research.context_selection.profile coverage-heads --size 25000 --samples 7 --ingest-batch 1024 --label bulk
```

Topical-Chat acquisition used the authors' `test_freq.json`. Place the [original file](https://raw.githubusercontent.com/alexa/Topical-Chat/master/conversations/test_freq.json) at `outputs/context-selection/data/topical-test-freq.json` and verify SHA-256 `3c65693d59e40a1fb58ead35dcfe85fbcc88ea93a4d74557df620996f72c8f08`. The dataset consists of human–human conversations. The local second-speaker role is a storage mapping and carries provenance `topical_human_speaker_2`. Original text remains intact. Derived evaluation artifacts stay in the ignored output directory.

[Author dataset](https://github.com/alexa/Topical-Chat) · [Data license](https://github.com/alexa/Topical-Chat/blob/master/DATALICENSE)
