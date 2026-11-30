# START HERE: running BlockOS with Claude Code

1. Use a disposable Ubuntu VM or container (the loop runs shell commands and builds ISOs).
2. Install Claude Code and point it at your free LLM provider as you normally do.
3. Log in to GitHub yourself once: `gh auth login`  (do NOT let Claude read the credentials folder).
   Keep your `credentials/` folder OUTSIDE the repo or leave it ignored by git; if the credentials were ever
   pasted in a chat or committed, rotate them.
4. Get the repo and add these files:
   ```
   git clone https://github.com/mchammer2023-create/Block_OS.git
   cd Block_OS
   unzip -o ../Block_OS_starter.zip -d .      # adjust the path; includes the hidden .claude folder
   ```
5. Start the loop:
   ```
   ./run-all.sh
   ```
   Options: `MAX_RUNS=50 SLEEP_SECONDS=60 ./run-all.sh`
6. If it stops with `BLOCKED.md`: read it, fix or decide, delete `BLOCKED.md`, run `./run-all.sh` again.
7. Every few tasks check `git log --oneline` and test the ISO yourself.

Prefer interactive? Open `claude` in the repo and type:
`Read CLAUDE.md and PROGRESS.md and do the first unchecked task only.`
