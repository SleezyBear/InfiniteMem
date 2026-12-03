# Checkpoint 4 resource profiling correction

Only the cold resource profiling adapter changed. The original run remains bound to
its existing manifest and checkpoint identity. The separately recorded original and
corrected adapter SHA-256 values are required for this specific run to resume.
[Adapter hashes](checkpoint4.profile-correction.json)

The panel indexed the first unfinished RUMBA query in two chronological additions of
322 and 88 messages. The old cold profiler indexed all 410 in a single call.
The positions where an indexing group ended changed even though the history and
question were identical. A disposable multi-question conversation reproduced a
difference in semantic scores and delivered evidence with the single-call method.
Using the original indexing additions restored exact parity.

The corrected profiler supplies the panel's chronological additions and the panel's
store selection size. Each policy still gets a separate fresh process. The timer
covers encoder and index preparation, ingestion of all permitted messages, and
retrieval through evidence delivery. The worker receives the target question and
original permitted messages, with their indexing boundaries. The evidence fingerprint
comparison and the RAM ceiling are retained. No frozen retrieval code is changed.

The three already profiled cases used the same preparation before and after this fix.
The two ConvoMem cases each had one ingestion call, and the LUFY case used a single
42-message ingestion in both paths. The 12 existing measurements are retained. The
5,406 completed benchmark batch files remain bound to their original manifest. Resume
validates them and continues from measurement 13. A final report produced with the
correction records both the original adapter and the corrected profiling adapter.

Run the existing resume entry point from the project root

```powershell
& .\.venv\Scripts\python.exe -sB .\scripts\checkpoint4_run.py resume
```
