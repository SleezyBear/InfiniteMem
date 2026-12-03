# Checkpoint 4 local evaluation

Checkpoint 4 runs from the existing project virtual environment under the current Windows
account. It verifies the frozen candidate, comparators, calibration, dependencies, model,
population and opaque inventory before evaluating. The existing verifier checks historical
ciphertext integrity without decrypting it, and the final report retains both seal identities.

The registered scope is 6,457 cases, 5,406 batches, four policies and 25,828 outcomes.
It includes all 51 large-history families and separate NoLiMa reporting. The frozen
22-case profile schedules 88 serial cold measurements. Its roster SHA-256 is
c09344ef964e4cc7f5665b7cfb0cf1f68c4c7c33d5f4d96724d9065ab4c1df1a.
The existing comparator, judge and reducer preserve the frozen evidence, dependency,
large-history, latency and RAM gates. [Freeze](checkpoint4.freeze.json)

## Run after explicit user authorization

From the project root in ordinary PowerShell

```powershell
& .\.venv\Scripts\python.exe -sB .\scripts\checkpoint4_run.py run
```

Resume the existing run after an interruption

```powershell
& .\.venv\Scripts\python.exe -sB .\scripts\checkpoint4_run.py resume
```

Batch and profile counts show progress. The final report is
`outputs\checkpoint4\independent\aggregate.json`. Keep the directory intact.
The runner validates run provenance and completed checkpoints before use and skips
committed work on resume. An observed engine RAM ceiling breach stops the run and
preserves the stopped state. After finalization, resume can recover an interrupted
publication from the committed final record. Failed gates use the original denominators.

## Data flow

The evaluator reads annotations when constructing cases. The retrieval subprocess receives
original messages, original questions and a fixed storage mode. The panel shares the frozen
semantic scan and uses only the registered conversational prefixes. Cold profile processes
run one policy at a time and the evaluator verifies delivery parity against the panel.
The judge joins annotations after the four deliveries are fixed. No generative model is involved.

The same-account subprocesses allow engine RAM to be measured separately from aggregation.
The runner makes no network connections and needs no account provisioning, administrative
rights, network changes, certificates or checkpoint encryption. Generated checkpoints
are ordinary JSON in the ignored output tree. They contain case-level metrics and are
readable by processes with normal access to that directory. The final report exposes
aggregate metrics.

The former custody proposal, checksum map and run manifest template are historical records.
[Windows provisioning audit](CHECKPOINT4_PROVISIONING_AUDIT.md)
