# BlockOS: Project Plan

A kid-friendly, block/pixel-styled Linux distribution for older PCs, based on Lubuntu (Ubuntu LTS).
Repo: https://github.com/mchammer2023-create/Block_OS

**How to use this plan with Claude Code (free LLMs):** work on ONE task ID at a time (e.g. `T1.2`), run its
acceptance check, commit, then move on. Never ask for a whole phase at once.

---

## 0. Ground rules

1. **Do not read, print, or commit anything in `credentials/`.** Authenticate with `gh auth login` or a
   fine-grained token kept outside the repo. `credentials/` is in `.gitignore` and denied in Claude Code settings.
2. **Do not bundle Minecraft Java/Bedrock.** Ship Prism Launcher + Modrinth App + OpenJDK. A parent
   setup step signs in with their own Microsoft account. Bedrock (`mcpelauncher`) is an optional later add-on.
3. **No Mojang/Minecraft name, logo, textures, sounds.** Use original pixel art, CC0 or OFL assets only.
   Record every asset in `LICENSES.md`.
4. **Base:** latest Lubuntu LTS (verify version at build time), 64-bit only. Target hardware: ~2012+, 4 GB RAM
   (Lite edition: 2 GB RAM).
5. Everything scripted and re-runnable. No manual edits inside a VM. Test in QEMU before each commit to `main`.
6. Small commits, conventional messages (`feat:`, `fix:`, `docs:`).
7. **German first.** Default language is German (`de_DE.UTF-8`, German keyboard, timezone `Europe/Berlin`).
   ALL user-facing text (installer, Welcome app, hotbar, Rewards, quizzes, docs for kids/parents) is written in
   German first, then translated to English. Use gettext (`.po` files) from the start; `de` is the source language
   in the UI, `en` is the first translation. Code, comments and commit messages stay in English.
8. **Always automatic login.** The `kid` user logs in automatically on every boot (live session AND installed
   system). No login screen, no lock screen, no password prompt for `kid`; screen lock and "lock on suspend" are
   disabled. The autologin option in the installer is forced on and hidden (kids and parents can't switch it off
   by accident). Safety comes from other layers: `kid` has no sudo, a separate **parent admin account** with a
   password is created during install, and all settings sit behind the Parent PIN.
9. **Brave is installed by default** in both editions (see Phase 2).

## 1. Repo layout

```
Block_OS/
  CLAUDE.md  PLAN.md  LICENSES.md  README.md  .gitignore
  build/            live-build config, package lists, hooks
  branding/         theme, icons, cursors, fonts, wallpapers, plymouth, grub, calamares
  apps/
    hotbar/         launcher (Python + PySide6)
    rewards/        Redstone Rewards daemon + UI
    welcome/        first-run parent setup
  packages/         deb packaging (blockos-kids metapackage, blockos-hotbar, blockos-rewards ...)
  scripts/          make-iso.sh, test-qemu.sh, make-persistent.sh
  docs/
  .github/workflows/
```

## 2. Phases and tasks

### Phase 0: Setup
- **T0.1** Create the structure above, `.gitignore` (`credentials/`, `*.iso`, `build/cache/`, `*.env`), `LICENSES.md`.
  *Check:* `git status` shows no secrets; tree matches section 1.
- **T0.2** Write `README.md` (what/why/how to build) and push to Block_OS.

### Phase 1: Base ISO
- **T1.1** `scripts/make-iso.sh` using `live-build` (or Cubic scripted) to remaster Lubuntu. Package lists in `build/packages.d/`.
  *Check:* ISO builds; boots in QEMU (`scripts/test-qemu.sh`) to a desktop.
- **T1.2** Default user `kid` (no sudo) with **permanent autologin** (LightDM/SDDM `autologin-user=kid`, no
  timeout, screen locker and idle lock removed), hostname `blockos`, default locale `de_DE.UTF-8` with `en_US`
  available, German keyboard, language packs for LibreOffice, Brave and GCompris pre-installed.
  *Check:* a fresh QEMU boot reaches the kid desktop with zero input, in German; reboot 3 times to confirm.
- **T1.3** Old-PC tuning: zram/zswap on, disable unneeded services, no snap (use apt/Flatpak), lightweight compositor settings.
- **T1.4** Two editions via a build flag: `--edition lite|full`.

### Phase 2: Software (all free)
Packages go into a metapackage `blockos-kids` (so install and removal are clean).
- **Office/creative:** LibreOffice, Tux Paint, KolourPaint, Audacity, Kdenlive (Full only).
- **Learning:** GCompris, Tux Math, Klavaro, KTouch, Kalzium, Stellarium, Marble, GeoGebra, Kiwix + offline Wikipedia (Full only).
- **Coding:** Thonny, TurboWarp (Flatpak), Luanti (free voxel game).
- **Minecraft side:** Prism Launcher, Modrinth App, OpenJDK 17 + 21.
- **Browser (both editions): Brave, installed by default** from its official apt repo and set as the default
  browser, plus a "YouTube Kids" (German: `youtubekids.com`) web-app shortcut. Brave managed policies: block
  adult content, SafeSearch forced, no sign-in/sync prompts, German UI, private/incognito mode disabled,
  extensions install blocked. On the Lite edition (2 GB RAM) apply memory-saving flags and disable Brave
  Rewards/News/Wallet/VPN/AI features to keep it usable. If Brave is too slow on the weakest PCs, document
  that as a known limit rather than swapping the browser.
- **Parental:** timekpr-next (screen time), family-safe DNS (CleanBrowsing family), SafeSearch policies.

### Phase 3: Block look and feel
- Custom LXQt + Qt theme, block cursor theme, pixel icon pack, wallpapers.
- GRUB theme, Plymouth splash (block-building progress bar), themed login screen (SDDM/LightDM).
- OFL pixel font as system font. Original click/notification sounds.
- Provide `branding/palette.json` (stone gray, grass green, dirt brown, redstone red, diamond cyan, gold) as the single source of colors.

### Phase 4: Themed installer (Calamares)
- Custom branding (colors, font, slideshow with tips), simplified steps, kid-readable text.
- **German is the default installer language** (pre-selected, German keyboard and Europe/Berlin timezone
  pre-filled); English is selectable on the first screen.
- Users module: create the **parent admin account** (name + password, has sudo) and automatically create
  `kid` with **autologin forced on** (`doAutologin: true`, option hidden). Parents never see a login screen setup.
- Slideshow tips and all strings in German first.

### Phase 5: First-run Welcome app (parent setup)
- Parent PIN, kid name, Minecraft sign-in guide (Prism/Microsoft account), screen-time defaults, Rewards settings, app tour.

### Phase 6: Hotbar launcher (see section 3)
### Phase 7: Redstone Rewards (see section 4)
### Phase 8: Try without installing / USB mode (see section 5)

### Phase 9: Automation and release
- GitHub Actions: lint, build Lite and Full ISOs, checksums.
- GitHub release assets max 2 GB each: split the ISO or host on SourceForge/Internet Archive and link from the release.
- Docs site / README screenshots, reproducible-build notes.

### Phase 10: Optional
- Bedrock via `mcpelauncher` (needs the parent's own Google Play account; legal grey area, keep opt-in).
- Offline learning packs, more languages.

---

## 3. Feature: Hotbar launcher (`apps/hotbar`)

**Goal:** a bottom-of-screen bar with 9 slots that looks like a block-game hotbar and replaces the normal panel for the kid.

**Tech:** Python 3 + PySide6 (Qt). Runs on X11 (Lubuntu default). Frameless, always-on-top, transparent window, pixel-art slot sprites.

**Behavior**
- 9 slots. Keys `1-9` launch the slot; mouse wheel moves the highlight; click or Enter launches. Selected slot has a bright border and a tooltip with the app name.
- `E` (or an "Inventory" slot) opens a full-screen grid of all installed kid-safe apps, with categories as tabs (Learn, Create, Play, Code, Internet).
- Slot 9 is "Parent": asks for the PIN, then opens Settings / Welcome / Rewards admin.
- Auto-hide when a window is maximized (hover at the screen bottom to show again). Lite edition: no animations.
- Shows a small **Redstone dust counter** and **time-left indicator** on the right (data from the Rewards service).
- Launches via `.desktop` entries (`gio launch` / `Gio.DesktopAppInfo`), so no hard-coded paths.

**Config:** `/etc/blockos/hotbar.yaml` (system default) and `~/.config/blockos/hotbar.yaml` (user, parent-editable).
Each slot: `name`, `icon`, `desktop_id`, `category`.

**Default slots:** 1 Minecraft (Prism) / 2 Modrinth / 3 Browser / 4 YouTube Kids / 5 Writer / 6 Paint (Tux Paint) / 7 GCompris / 8 Code (Thonny/TurboWarp) / 9 Parent.

**Tasks**
- **T6.1** Static bar renders 9 placeholder slots (screenshot test with QEMU or `xvfb`).
- **T6.2** Keyboard/mouse selection and launching `.desktop` apps.
- **T6.3** YAML config + inventory grid (E key).
- **T6.4** Auto-hide, Rewards counter, Parent slot with PIN.
- **T6.5** Package as `blockos-hotbar` .deb, autostart, hide default LXQt panel for `kid`.
- *Acceptance:* unit tests for config parsing; manual QEMU test of every key.

---

## 4. Feature: Redstone Rewards (`apps/rewards`)

**Goal:** kids earn **Redstone Dust** by doing educational activities. Dust converts into bonus screen time, within parent-set limits.

**Components**
1. `blockos-rewardsd`: root-owned systemd service, SQLite DB in `/var/lib/blockos/rewards.db` (kid user cannot edit it). The kid session talks to it over a D-Bus or Unix socket API.
2. **Earning sources** (config in `/etc/blockos/rewards.yaml`):
   - **Focus time:** time spent with a whitelisted educational app *focused and active* (active-window check via X11 + idle detection, no earning while idle). Example: GCompris 1 dust/min, Typing 1 dust/min, Thonny 1 dust/min.
   - **Built-in quick quizzes:** math, spelling, typing and geography questions from JSON question banks in `apps/rewards/questions/`. Each correct answer = dust. Parents can add their own questions.
   - **Parent bonus:** parent can grant dust manually after PIN.
3. **Spending:** conversion (default **10 dust = 10 min** extra time). Applied through timekpr-next's admin interface via a small root helper (polkit rule, not sudo for the kid).
4. **Limits (parent-configurable):** max bonus per day (default 60 min), max dust stored (default 200), earning caps per source per day, quiet hours (no bonus time after bedtime).
5. **Anti-cheat basics:** idle detection, per-source daily caps, DB and config owned by root, kid account has no sudo, quiz answers not stored client-side.
6. **UI:** a small Qt window "Redstone Shop" (also shown in the hotbar counter): current dust, today's earnings, a button "Convert to time", and the quiz launcher. Original pixel art of dust/redstone-style items (not Mojang assets).
7. **Parent view (PIN):** history table, change rates/caps, add questions, reset.

**Tasks**
- **T7.1** DB schema + `rewardsd` core with unit tests (earn, spend, caps, daily reset).
- **T7.2** Focus-time tracker (active window + idle) with a fake-window test mode.
- **T7.3** Quiz engine + question bank format + 100 starter questions (German first, English translation second).
- **T7.4** timekpr-next integration helper (polkit) and "Convert to time".
- **T7.5** Redstone Shop UI + hotbar counter.
- **T7.6** Parent admin UI.
- *Acceptance:* tests pass; in QEMU, earning 10 dust adds exactly 10 minutes and the daily cap is enforced.

---

## 5. Feature: "Try without installing" USB mode (Phase 8)

**Goal:** any old PC can boot BlockOS from USB, run it live, optionally keep files, and install later.

**Boot menu (GRUB, BIOS + UEFI hybrid ISO)**
1. **Try BlockOS** (live, default)
2. **Try BlockOS with saved files** (persistence)
3. **Try BlockOS, load into RAM** (`toram`, for slow USB sticks, needs about 4 GB+ RAM; Lite edition fits easier)
4. **Safe graphics** (`nomodeset`) for very old GPUs
5. **Install BlockOS** (Calamares)
6. Memory test / boot from first disk

**Persistence**
- Ubuntu's `casper` supports persistence through a partition or file labeled `casper-rw` plus the `persistent` boot option.
- `scripts/make-persistent.sh`: creates a persistence partition (or file) on the USB stick with the right label, and is safe by default (refuses to touch non-removable disks, shows a confirmation).
- In live mode, a desktop icon **"Save my files on this USB"** runs a small GUI wrapper for that script.
- Note for docs: Minecraft sign-in tokens are kept in the persistent storage, so parents should only enable it on trusted sticks.

**Live-mode behavior**
- Auto-login as `kid`, with a welcome banner: "You're trying BlockOS. Nothing is changed on this PC."
- A big **Install BlockOS** icon on the desktop + hotbar.
- Rewards/screen-time features are disabled in live mode by default (no persistent DB), with a clear message.
- Network optional; offline apps still work.

**Tasks**
- **T8.1** GRUB entries above (BIOS and UEFI), test each in QEMU (`-bios OVMF.fd` for UEFI).
- **T8.2** `make-persistent.sh` + test using a loopback image.
- **T8.3** Live-session welcome + install shortcut.
- **T8.4** `docs/usb.md`: how to flash with Ventoy, Etcher, or `dd`.
- *Acceptance:* a file created in live mode survives reboot in option 2 only.

---

## 6. Free-LLM working method
- Keep `CLAUDE.md` under about 60 lines. Update the "Current task" line after each commit.
- Give the model only the files it needs. Prefer single-file edits.
- After each task: run tests, run `shellcheck`/`ruff`, commit, push.
- If a model gets stuck twice on the same task, split the task into smaller tasks in this file.

## 7. Decisions made by the owner
- First release is **German first**, English second (gettext, German as the UI source language).
- **Brave is installed by default** in both Lite and Full.
- **Autologin is always on** for the `kid` user (live and installed).
- Repo: `mchammer2023-create/Block_OS`, distro name **BlockOS**.

## 8. Still open
- Name check: "BlockOS" is used by other small projects. Do a quick web search before public release.
- Brave on 2 GB machines may be slow; test on a real old PC during Phase 2 and record results in `docs/hardware.md`.

---

## 9. Task ID reference
The authoritative list of task IDs (including T2.x, T3.x, T4.x, T5.x, T9.x which are described in the
phase bullets above) is `PROGRESS.md`. Work on the first unchecked task there. Tasks T6.x, T7.x, T8.x are
detailed in sections 3, 4 and 5.
