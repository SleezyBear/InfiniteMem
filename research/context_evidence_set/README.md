# Direct evidence-set prediction

This CPU-only research runner uses the existing MiniLM encoder and its token interaction, constructor routing, native reply closure, Compression baseline, and 6,000-character assembly allowance. It writes its own artifacts under `outputs/context-selection-evidence-set`. The evaluator sees reviewed original IDs only after selection has returned.

From the repository root in PowerShell, with the existing environment and preceding phase artifacts available:

```powershell
$env:PYTHONPATH = 'scripts;.'
$env:OPENBLAS_NUM_THREADS = '1'
$python = '.\.venv\Scripts\python.exe'
& $python -sB -m research.context_evidence_set.data
& $python -sB -m research.context_evidence_set.audit
& $python -sB -m research.context_evidence_set.train
& $python -sB -m research.context_evidence_set.evaluate archive prior-natural crowded structured test
& $python -sB -m research.context_evidence_set.profile --size 25000 --repeats 7
& $python -sB -m research.context_evidence_set.profile --size 2500 --repeats 7 --unique
```

For replay of an existing evaluation, use the saved models and skip data assembly and training. The runner checks its freeze and resumes per-case result checkpoints. Run the resource commands in separate Python processes, with other benchmark workloads finished, for interpretable measurement. A fresh scientific reproduction should use a separate copy of the experiment outputs directory and keep the original freeze and results.

`archive` uses the previous exact authorized archive inventory. The live panels route new questions over existing originals. `prior-natural` and `crowded` are exposed regression panels. `test` is the fresh human–human Topical-Chat panel, and `structured` contains separately registered authored scenarios. The previous training and validation sources are identified in `populations.json`. Two earlier development fits and their validation receipts are retained separately.

The least restrictive ablation uses only the individual membership head. The other comparisons remove relation and remaining-coverage inputs, force training on one reviewed reference, or remove remaining-coverage features alone. The primary model predicts successive original-message actions and a learned stop action. Observed source replies are enforced by the assembler, including when a low-scoring original is required. Inferred relationships provide evidence to the action model and have no authority to alter the index or assert a new fact.
