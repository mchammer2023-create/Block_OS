# BlockOS: Claude Code instructions

Kid-friendly, block/pixel-themed Linux distro on Lubuntu LTS for older PCs.
Repo: mchammer2023-create/Block_OS. Full plan: `PLAN.md` (read only the task you are working on).

## Current task
All Phase 8 and Phase 9 tasks complete; ISO build flash-kernel fix complete — lite and full editions build successfully

## Hard rules
- NEVER read, print, copy or commit anything in `credentials/`. Never put tokens in files.
- Do not bundle Minecraft Java/Bedrock, and do not use Mojang names, logos, textures or sounds.
  Ship Prism Launcher + Modrinth App + OpenJDK only.
- **German first:** default locale `de_DE.UTF-8`, German keyboard, Europe/Berlin. All user-facing text is written
  in German first, then English, via gettext (`.po`). Code, comments and commits stay in English.
- **Autologin always on** for user `kid` (live + installed): no login screen, no screen lock. `kid` has no sudo;
  a separate parent admin account is created in the installer; settings sit behind the Parent PIN.
- **Brave is installed by default** in Lite and Full (official apt repo, managed policies, default browser).
- Only CC0/OFL/original assets; add each to `LICENSES.md`.
- Everything must be scripted and re-runnable. No manual changes inside VMs.
- One task ID at a time. Small commits (`feat:`, `fix:`, `docs:`). Push to `main` only after the acceptance check passes.

## Stack
- ISO: live-build (or Cubic scripts) on Lubuntu LTS, 64-bit, LXQt, Calamares installer.
- Apps: Python 3 + PySide6 (hotbar, rewards UI, welcome). Rewards daemon: Python + SQLite + systemd.
- Packaging: .deb via `packages/`, metapackage `blockos-kids`.
- Testing: QEMU (`scripts/test-qemu.sh`), pytest, shellcheck, ruff.

## Conventions
- Colors come from `branding/palette.json` only.
- Config under `/etc/blockos/*.yaml`, user overrides under `~/.config/blockos/`.
- Kid user `kid` has no sudo. Privileged actions go through root services + polkit.
- Keep files small and single-purpose (the LLM context is limited).

## Workflow per task
1. Read the task in `PLAN.md`. 2. Implement. 3. Run its acceptance check. 4. Run lint/tests.
5. Update "Current task" above. 6. Commit and push.
