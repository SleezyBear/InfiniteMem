# Context selector development

This is an isolated research implementation. It imports the established Phase 2 constructor and index, and trains a new selector from original source memories and source-verified competing contexts. The main project report summarizes the measured acceptance gates and known limitations. [Development report](../../docs/CONTEXT_SELECTOR_DEVELOPMENT.md)

## Inputs and data rights

- The Phase 2 indexed model, original corpus manifests and regression receipts define the known case scope. Iteration 41 contributes published development records with reviewed alternatives, after the known-case overlap exclusion. Its reserved records supply no labels or histories.
- ExplainMeetSum supplies human-reviewed evidence aligned to QMSum meeting questions. The builder checks the evidence text and actual speaker against the original turn and keeps the full turn. This experiment treats complementary evidence sentences as a reviewed conservative witness. Evidence marked partial by the dataset stays visible as a separate measure. [Evidence release and license](https://github.com/hkim-etri/ExplainMeetSum) · [Annotation protocol](https://aclanthology.org/2023.acl-long.731/) · [QMSum source](https://github.com/Yale-LILY/QMSum)
- Topical-Chat supplies unfamiliar human–human test conversations. The source locators and speaker identities are checked against the original release. The project uses them locally under the authors’ sharing license. [Original conversations](https://github.com/alexa/Topical-Chat/tree/master/conversations) · [Data license](https://github.com/alexa/Topical-Chat/blob/master/DATALICENSE)

Each file used by the ExplainMeetSum builder has a published URL and SHA-256 in `outputs/context-selection-selector/data/meeting-sources.json`. The two Topical-Chat files are the authors’ `conversations/valid_rare.json` and `conversations/valid_freq.json` releases under `data/topical-valid_rare.json` and `data/topical-valid_freq.json`. The corpus inventory and test freeze record the derived population hashes. Stored author annotations and diagnostic targets are read by training or evaluation only. Runtime selection receives the original question, intact source messages, source metadata and weights.

## Reproduce

Use the existing PowerShell environment and project virtual environment from the workspace root. The independent evaluator validates the freeze when resuming. Only reproduce that evaluation with the same frozen source files, code and models in a separate workspace copy when preserving the original receipt is important.

```powershell
$env:PYTHONPATH = 'scripts;.'
$env:OPENBLAS_NUM_THREADS = '1'
& .\.venv\Scripts\python.exe -sB -m research.context_selector.audit
& .\.venv\Scripts\python.exe -sB -m research.context_selector.data
& .\.venv\Scripts\python.exe -sB -m research.context_selector.train
& .\.venv\Scripts\python.exe -sB -m research.context_selector.refine
& .\.venv\Scripts\python.exe -sB -m research.context_selector.evaluate archive
& .\.venv\Scripts\python.exe -sB -m research.context_selector.evaluate test
& .\.venv\Scripts\python.exe -sB -m research.context_selector.profile --size 25000 --repeats 7
```

`training-choices.jsonl` records the actual proposed original IDs, offline matched alternatives and their complete, gain and loss target flags. `training.json` records thresholds and losses for every validation configuration. The independent and regression receipts preserve the intact selected contexts per comparison. `resources-25000.json` records original indexing, new-source writes, updated context, CPU and working set. Run the resource profile without concurrent benchmarks.
