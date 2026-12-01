#!/usr/bin/env bash
# BlockOS automation loop: runs Claude Code once per task until PROGRESS.md is complete.
# Run this inside a disposable VM or container, never on your main PC.
set -u

REPO_URL="https://github.com/mchammer2023-create/Block_OS.git"
MAX_RUNS="${MAX_RUNS:-150}"
SLEEP_SECONDS="${SLEEP_SECONDS:-20}"   # helps with free-tier rate limits

command -v claude >/dev/null || { echo "Claude Code (claude) not found. Install it first."; exit 1; }
command -v git    >/dev/null || { echo "git not found."; exit 1; }

[ -d .git ] || git init -b main
git remote get-url origin >/dev/null 2>&1 || git remote add origin "$REPO_URL"
if command -v gh >/dev/null; then
  gh auth status >/dev/null 2>&1 || echo "WARNING: run 'gh auth login' first, or pushes will fail."
  gh auth setup-git >/dev/null 2>&1 || true
fi

# Safety: make sure secrets can never be committed
grep -qx 'credentials/' .gitignore 2>/dev/null || echo 'credentials/' >> .gitignore

PROMPT='Read CLAUDE.md, then open PROGRESS.md and find the FIRST task line that still has [ ].
Read only the parts of PLAN.md that this task needs. Do ONLY that one task.
Run its acceptance check plus lint/tests where they exist.
If everything passes: change that line to [x] in PROGRESS.md, update the "Current task" line in CLAUDE.md,
then git add, commit (conventional message) and push to origin main.
If it fails twice, write what went wrong and what you tried into BLOCKED.md and stop.
Never read, print or commit anything in credentials/. Never put tokens into files.
If you need a decision from the owner, write the question into BLOCKED.md and stop.'

run=0
while [ "$run" -lt "$MAX_RUNS" ]; do
  run=$((run + 1))
  if ! grep -q '^- \[ \]' PROGRESS.md; then echo "All tasks done."; break; fi
  echo "=== Run $run: next task: $(grep -m1 '^- \[ \]' PROGRESS.md) ==="
  claude -p "$PROMPT" --permission-mode acceptEdits --max-turns 40
  if [ -f BLOCKED.md ]; then
    echo "Blocked. Read BLOCKED.md, fix or decide, delete BLOCKED.md, then run ./run-all.sh again."
    break
  fi
  sleep "$SLEEP_SECONDS"
done
echo "Stopped after $run run(s). Check: git log --oneline"
