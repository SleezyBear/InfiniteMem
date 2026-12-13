# Moving InfiniteMem to another machine

## You do this

1. **Commit and push** (message already saved), from the repo root:
   `git commit -F .git/MOVE_COMMIT_MSG` then `git push origin main`.
2. **Copy four things** to a drive or cloud folder: `outputs\`, `datasets\`, `.model-cache\`
   and the key file `.env.protected` (about 10 GB).
3. **On the new machine**: clone the repo into any folder, paste the four items into it, open
   Claude Code there and say: *"Read HANDOVER.md and continue."*

Everything after that (rebuilding the Python environments for the new path, integrity checks,
the replay parity check and resuming training) is described in `HANDOVER.md` for the agent.
