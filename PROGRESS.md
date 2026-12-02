# BlockOS Progress

Rule for the automation loop: do the FIRST line that still has `[ ]`. When done, change it to `[x]`.
Details of each task are in PLAN.md.

## Phase 0: Setup
- [x] T0.1 Create repo structure, .gitignore (credentials/, *.iso, build/cache/, *.env), LICENSES.md
- [x] T0.2 Write README.md (German first, English second) and push

## Phase 1: Base ISO
- [x] T1.1 scripts/make-iso.sh (live-build on Lubuntu LTS), package lists in build/packages.d/, scripts/test-qemu.sh
- [x] T1.2 User kid (no sudo), permanent autologin, hostname blockos, de_DE default, German keyboard, language packs
- [x] T1.3 Old-PC tuning: zram/zswap, disable unneeded services, no snap, light compositor settings
- [x] T1.4 Build flag --edition lite|full

## Phase 2: Software
- [x] T2.1 Metapackage skeleton blockos-kids (packages/blockos-kids) with Lite and Full dependency lists
- [x] T2.2 Office and creative apps (LibreOffice, Tux Paint, KolourPaint, Audacity, Kdenlive in Full)
- [x] T2.3 Learning apps (GCompris, Tux Math, Klavaro, KTouch, Kalzium, Stellarium, Marble, GeoGebra, Kiwix in Full)
- [x] T2.4 Coding apps (Thonny, TurboWarp via Flatpak, Luanti)
- [x] T2.5 Minecraft side: Prism Launcher, Modrinth App, OpenJDK 17+21 (NO Minecraft bundled)
- [x] T2.6 Brave from official apt repo, default browser, managed policies, YouTube Kids shortcut, Lite memory flags
- [x] T2.7 Parental: timekpr-next, family-safe DNS, SafeSearch

## Phase 3: Block look and feel
- [x] T3.1 branding/palette.json, OFL pixel font, original/CC0 wallpapers, record in LICENSES.md
- [x] T3.2 LXQt + Qt theme
- [x] T3.3 Pixel icon theme and block cursor theme
- [x] T3.4 GRUB theme
- [x] T3.5 Plymouth splash (block-building progress bar)
- [x] T3.6 Login/greeter theme and original UI sounds

## Phase 4: Installer
- [x] T4.1 Calamares branding (colors, font, logo)
- [x] T4.2 Calamares config: German default, parent admin account, forced hidden autologin for kid
- [x] T4.3 Slideshow with tips (German first, English second)

## Phase 5: Welcome app
- [x] T5.1 Welcome app skeleton (PySide6, gettext, German source language)
- [x] T5.2 Parent PIN, kid name, screen-time defaults
- [x] T5.3 Minecraft sign-in guide (Prism/Microsoft account) and app tour

## Phase 6: Hotbar launcher
- [x] T6.1 Static bar with 9 placeholder slots
- [x] T6.2 Keyboard/mouse selection and launching .desktop apps
- [x] T6.3 YAML config and inventory grid (E key)
- [x] T6.4 Auto-hide, Rewards counter, Parent slot with PIN
- [ ] T6.5 Package blockos-hotbar .deb, autostart, hide default panel for kid

## Phase 7: Redstone Rewards
- [ ] T7.1 DB schema and rewardsd core with unit tests
- [ ] T7.2 Focus-time tracker (active window + idle), fake-window test mode
- [ ] T7.3 Quiz engine, question bank format, 100 starter questions (German first)
- [ ] T7.4 timekpr-next integration helper (polkit) and convert-to-time
- [ ] T7.5 Redstone Shop UI and hotbar counter
- [ ] T7.6 Parent admin UI

## Phase 8: Try without installing (USB mode)
- [ ] T8.1 GRUB live entries (BIOS + UEFI): try, persistence, toram, safe graphics, install
- [ ] T8.2 scripts/make-persistent.sh with loopback-image test
- [ ] T8.3 Live-session welcome banner and Install BlockOS shortcut
- [ ] T8.4 docs/usb.md (Ventoy, Etcher, dd)

## Phase 9: Automation and release
- [ ] T9.1 GitHub Actions: lint (shellcheck, ruff) and tests
- [ ] T9.2 GitHub Actions: build Lite and Full ISOs, checksums
- [ ] T9.3 ISO hosting/splitting for the 2 GB release limit, release notes
- [ ] T9.4 Docs: README screenshots, docs/hardware.md, name check note

## Optional (NOT run by the loop, no checkboxes)
- Bedrock via mcpelauncher (opt-in)
- Offline learning packs, more languages
