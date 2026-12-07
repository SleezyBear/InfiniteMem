# MiniLM representation learning for context selection

This experiment retains InfiniteMem's Phase 2 constructor and projected runtime. It exposes the last MiniLM feed-forward inputs, applies a trained low-rank update in a separate readout, and compares intact context proposals. [Report](../../docs/CONTEXT_REPRESENTATION.md)

The existing quantized MiniLM checkpoint and tokenizer supply the encoder. The optional graph exporter uses ONNX 1.20.1 and ml-dtypes 0.5.4 from a workspace-local tool directory. Training and runtime use the existing NumPy and ONNX Runtime environment. The ordinary quantized model and production code retain their original files.

The release URLs and original hashes are recorded in `outputs/context-selection-representation/data/meeting-sources.json` and `data/topical-source.json`. The author files are kept under that experiment directory. The previous version's source-verified corpus and training proposal ledger supply additional development supervision. Run these commands from the workspace root in PowerShell.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:PYTHONPATH = 'outputs/context-selection-representation/tools;.'
& .\.venv\Scripts\python.exe -sB -m research.context_representation.graph
$env:PYTHONPATH = 'scripts;.'
& .\.venv\Scripts\python.exe -sB -m research.context_representation.data
& .\.venv\Scripts\python.exe -sB -m research.context_representation.mine
& .\.venv\Scripts\python.exe -sB -m research.context_representation.controlled
& .\.venv\Scripts\python.exe -sB -m research.context_representation.train
& .\.venv\Scripts\python.exe -sB -m research.context_representation.probes
& .\.venv\Scripts\python.exe -sB -m research.context_representation.evaluate archive
& .\.venv\Scripts\python.exe -sB -m research.context_representation.evaluate test
& .\.venv\Scripts\python.exe -sB -m research.context_representation.evaluate transfer
& .\.venv\Scripts\python.exe -sB -m research.context_representation.evaluate controls
& .\.venv\Scripts\python.exe -sB -m research.context_representation.profile --size 25000
& .\.venv\Scripts\python.exe -sB -m research.context_representation.profile --size 2500 --unique
& .\.venv\Scripts\python.exe -sB -m research.context_representation.diagnostics.auxiliary
```

Use the frozen `minilm-taps.onnx`, `projection.npz` and `adapted.npz` together for the adapted runtime. The author files, frozen evaluation record and model hashes can be used to reproduce the comparison in a disposable workspace copy. The runtime does not load training or adjudication metadata. Reading newly indexed text does not invoke training. The derived readout cache can be rehydrated from the original model and adapter after a process restart.
