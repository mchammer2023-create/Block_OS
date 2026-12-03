# BlockOS

> **BlockOS** ist eine kindgerechte, block-/pixel-artige Linux-Distribution für ältere PCs, basierend auf **Lubuntu LTS** (64-Bit).
> Sie bringt eine „Minecraft-Optik“ ohne Mojang-Assets: Prism Launcher + Modrinth App + OpenJDK, ein Hotbar-Launcher, ein Belohnungssystem (Redstone Rewards) und einen Elterneinrichtungs-Wizard – alles skriptbar, reproduzierbar und auf 2–4 GB RAM lauffähig.

> **BlockOS** is a kid-friendly, block/pixel-themed Linux distribution for older PCs, based on **Lubuntu LTS** (64-bit).
> It delivers a “Minecraft look” without Mojang assets: Prism Launcher + Modrinth App + OpenJDK, a hotbar launcher, a reward system (Redstone Rewards), and a parental setup wizard – all scripted, reproducible, and runnable on 2–4 GB RAM.

---

## 🎯 Was ist BlockOS? / What is BlockOS?

**Deutsch:**
BlockOS verwandelt alte Laptops/Desktops (ca. 2012+, 2–4 GB RAM) in einen sicheren, kindgerechten Arbeits- und Spielplatz.
- **Kein Login-Bildschirm:** Der Benutzer `kid` meldet sich automatisch an (Live-System & Installation).
- **Kein sudo für Kinder:** Ein separates Eltern-Admin-Konto wird bei der Installation angelegt; alle Einstellungen liegen hinter einer Parent-PIN.
- **Sicheres Surfen:** **Brave** (offizielles apt-Repo) ist Standardbrowser mit verwalteten Policies (SafeSearch, YouTube Kids-Verknüpfung, Inkognito deaktiviert).
- **Lernen & Kreativität:** LibreOffice, Tux Paint, GCompris, Tux Math, Klavaro, Stellarium, Kiwix (Wikipedia offline), Thonny, TurboWarp, Luanti.
- **Minecraft-Seite:** Prism Launcher + Modrinth App + OpenJDK 17/21 – **kein Minecraft gebündelt**, Eltern melden sich mit eigenem Microsoft-Konto an.
- **Block-Optik:** Eigenes Farbschema (`branding/palette.json`), OFL-Pixel-Schrift, originale/CC0-Wallpaper, Pixel-Icons, GRUB/Plymouth-Themes.
- **Hotbar-Launcher:** 9-Slot-Leiste (Tasten 1–9, Mausrad, `E` für Inventar-Grid), Parent-Slot (PIN), Redstone-Staub-Zähler, Auto-Hide.
- **Redstone Rewards:** Kinder verdienen „Redstone Dust“ durch Fokuszeit in Lern-Apps und Quizfragen; Dust wird in Bonus-Bildschirmzeit umgewandelt (Eltern-Config, Tageslimits, Anti-Cheat).
- **Zwei Editionen:** `--edition lite` (2 GB RAM, Kern-Apps) und `--edition full` (4 GB RAM, + Kdenlive, Kiwix, GeoGebra, …).
- **Live-USB mit Persistenz:** „Ausprobieren“, „Mit gespeicherten Dateien“, „In RAM laden“, „Sichere Grafik“, „Installieren“.

**English:**
BlockOS turns older laptops/desktops (~2012+, 2–4 GB RAM) into a safe, kid-friendly workspace and playground.
- **No login screen:** The `kid` user logs in automatically (live session & installed system).
- **No sudo for kids:** A separate parent admin account is created during install; all settings sit behind a Parent PIN.
- **Safe browsing:** **Brave** (official apt repo) is the default browser with managed policies (SafeSearch, YouTube Kids shortcut, incognito disabled).
- **Learning & creativity:** LibreOffice, Tux Paint, GCompris, Tux Math, Klavaro, Stellarium, Kiwix (offline Wikipedia), Thonny, TurboWarp, Luanti.
- **Minecraft side:** Prism Launcher + Modrinth App + OpenJDK 17/21 – **no Minecraft bundled**; parents sign in with their own Microsoft account.
- **Block look:** Custom palette (`branding/palette.json`), OFL pixel font, original/CC0 wallpapers, pixel icons, GRUB/Plymouth themes.
- **Hotbar launcher:** 9-slot bar (keys 1–9, mouse wheel, `E` for inventory grid), Parent slot (PIN), Redstone dust counter, auto-hide.
- **Redstone Rewards:** Kids earn “Redstone Dust” via focus time in educational apps and quizzes; dust converts to bonus screen time (parent-configurable, daily caps, anti-cheat basics).
- **Two editions:** `--edition lite` (2 GB RAM, core apps) and `--edition full` (4 GB RAM, + Kdenlive, Kiwix, GeoGebra, …).
- **Live USB with persistence:** “Try”, “Try with saved files”, “Load to RAM”, “Safe graphics”, “Install”.

---

## 🚀 Schnellstart / Quick Start

### Voraussetzungen / Prerequisites
- Ubuntu 24.04 LTS (oder Derivat) als Build-Host – **kein Windows, kein macOS**.
- `live-build`, `qemu-system-x86`, `git`, `gh` (GitHub CLI).
- Mindestens 30 GB freier Speicher, 8 GB+ RAM empfohlen für den Build.

### Build (lokal)
```bash
# Repo klonen
git clone https://github.com/mchammer2023-create/Block_OS.git
cd Block_OS

# Abhängigkeiten installieren (einmalig)
sudo apt update && sudo apt install -y live-build qemu-system-x86 xorriso grub-pc-bin grub-efi-amd64-bin mtools dosfstools squashfs-tools

# Lite-Edition bauen (Standard)
sudo ./scripts/make-iso.sh --edition lite

# Full-Edition bauen
sudo ./scripts/make-iso.sh --edition full
```
Das fertige ISO liegt in `build/out/blockos-<edition>-<datum>.iso`.

### Test in QEMU
```bash
# Lite-ISO testen (BIOS)
./scripts/test-qemu.sh build/out/blockos-lite-*.iso

# UEFI-Test (benötigt OVMF)
./scripts/test-qemu.sh --uefi build/out/blockos-lite-*.iso
```

### Auf USB-Stick schreiben
```bash
# Mit dd (Vorsicht: ZIELGERÄT PRÜFEN!)
sudo dd if=build/out/blockos-lite-*.iso of=/dev/sdX bs=4M status=progress conv=fsync

# Oder mit Ventoy / Etcher / BalenaEtcher (GUI, sicherer)
```

---

## 📁 Projektstruktur / Project Structure

```
Block_OS/
├── CLAUDE.md           # Anweisungen für Claude Code (dieses Repo)
├── PLAN.md             # Vollständiger Projektplan (Phasen T0–T10)
├── PROGRESS.md         # Fortschritts-Checklisten (Automation Loop)
├── LICENSES.md         # Asset-Lizenzen (CC0/OFL/Original only)
├── README.md           # Diese Datei
├── .gitignore          # credentials/, *.iso, build/cache/, *.env
├── build/
│   ├── packages.d/     # Paketlisten pro Edition (lite/full/common)
│   ├── hooks/          # live-build Hooks (Chroot-Anpassungen)
│   └── out/            # Fertige ISOs (git-ignored)
├── branding/
│   ├── palette.json    # Farbschema (Stein, Gras, Erde, Redstone, Diamant, Gold)
│   ├── fonts/          # OFL Pixel-Schrift
│   ├── wallpapers/     # CC0/Original Wallpapers
│   ├── icons/          # Pixel-Icon-Theme
│   ├── cursors/        # Block-Cursor-Theme
│   ├── plymouth/       # Splash-Theme (Block-Bau-Fortschrittsbalken)
│   ├── grub/           # GRUB-Theme
│   └── calamares/      # Installer-Branding
├── apps/
│   ├── hotbar/         # Hotbar-Launcher (Python + PySide6)
│   ├── rewards/        # Redstone Rewards Daemon + UI
│   └── welcome/        # First-Run Welcome App (Parent PIN, Kid Name, Tour)
├── packages/
│   ├── blockos-kids/   # Metapaket (Abhängigkeiten: lite/full)
│   ├── blockos-hotbar/ # Hotbar .deb
│   └── blockos-rewards/# Rewards .deb
├── scripts/
│   ├── make-iso.sh     # ISO-Build (live-build)
│   ├── test-qemu.sh    # QEMU-Test (BIOS + UEFI)
│   └── make-persistent.sh # Persistenz-Partition/Image auf USB
├── docs/
│   └── usb.md          # USB-Flash-Anleitung (Ventoy, Etcher, dd)
└── .github/workflows/  # CI: lint, build, release
```

---

## 🛠 Entwicklung / Development

### Aufgaben-Verfolgung / Task Tracking
Die Arbeit erfolgt **ein Task nach dem anderen** gemäß `PROGRESS.md` (erste ungecheckte Zeile).
Jeder Task hat:
1. Implementierung laut `PLAN.md`
2. Akzeptanz-Check (meist QEMU-Boot + manuelle Prüfung)
3. Lint (`shellcheck`, `ruff`)
4. Commit (`feat:`, `fix:`, `docs:`) + Push auf `main`

### Lint & Tests
```bash
# Shell-Skripte
shellcheck scripts/*.sh build/hooks/*.sh

# Python (Hotbar, Rewards, Welcome)
ruff check apps/
pytest apps/rewards/tests/  # wenn vorhanden
```

### Conventional Commits
```
feat: add hotbar launcher skeleton (T6.1)
fix: correct autologin config for kid user (T1.2)
docs: update README with build instructions (T0.2)
```

---

## 🎨 Design-System / Design System

**Farben / Colors** – einzige Quelle: `branding/palette.json`

| Name | Hex | Verwendung |
|------|-----|------------|
| Stone (Stein) | `#7A7A7A` | UI-Hintergründe, Panels |
| Grass (Gras) | `#5EAB2A` | Akzente, Erfolg, Start-Buttons |
| Dirt (Erde) | `#8B6B42` | Sekundäre Hintergründe, Slots |
| Redstone | `#E83E3E` | Hotbar-Selektor, Belohnungen, Warnungen |
| Diamond (Diamant) | `#00FFFF` | Highlights, Links, Fokus-Ringe |
| Gold | `#FFD700` | Sterne, Erfolge, Parent-Slot |

**Schrift / Font:** OFL-lizenzierte Pixel-Schrift (z. B. `Press Start 2P` oder `Minecraftia` – in `branding/fonts/`).

**Assets:** Nur CC0, OFL oder selbst erstellt. Jedes Asset wird in `LICENSES.md` erfasst.

---

## 🔐 Sicherheit & Datenschutz / Security & Privacy

- **Keine Telemetrie**, keine Cloud-Anbindung (außer freiwillige Updates via `apt`/`Flatpak`).
- **Brave Policies:** Erwachseneninhalte blockiert, SafeSearch erzwungen, Sync/Anmeldung deaktiviert, Inkognito deaktiviert, Erweiterungen blockiert.
- **DNS:** CleanBrowsing Family (systemd-resolved / NetworkManager).
- **Zeitlimits:** `timekpr-next` (systemdienst, nicht sudo für `kid`).
- **Parent PIN:** Alle Admin-Funktionen (Welcome, Rewards, Hotbar-Config) erfordern PIN.
- **Minecraft:** Keine Mojang-Assets, kein Account im ISO. Eltern richten Prism/Modrinth **nach** der Installation mit **ihrem eigenen** Microsoft-Konto ein.

---

## 📦 Editionen / Editions

| Feature | Lite (2 GB RAM) | Full (4 GB RAM) |
|---------|-----------------|-----------------|
| Basis | Lubuntu LTS Core | Lubuntu LTS Core |
| Brave | ✓ (Memory-Saver Flags) | ✓ |
| LibreOffice | ✓ | ✓ |
| Tux Paint / KolourPaint | ✓ | ✓ |
| GCompris / Tux Math / Klavaro / KTouch | ✓ | ✓ |
| Stellarium / Marble / Kalzium | ✓ | ✓ |
| Thonny / TurboWarp / Luanti | ✓ | ✓ |
| Prism Launcher / Modrinth / OpenJDK 17+21 | ✓ | ✓ |
| Audacity | – | ✓ |
| Kdenlive | – | ✓ |
| Kiwix + Wikipedia (DE/EN) | – | ✓ |
| GeoGebra | – | ✓ |
| Wallpaper/Theme | ✓ | ✓ |

Build-Flag: `./scripts/make-iso.sh --edition lite|full`

---

## 🧪 Testen / Testing

```bash
# 1. ISO bauen
sudo ./scripts/make-iso.sh --edition lite

# 2. BIOS-Boot testen (3× Reboot prüfen)
./scripts/test-qemu.sh build/out/blockos-lite-*.iso

# 3. UEFI-Boot testen
./scripts/test-qemu.sh --uefi build/out/blockos-lite-*.iso

# 4. Persistenz testen (Loopback-Image)
./scripts/make-persistent.sh --test-loopback

# 5. Lint
shellcheck scripts/*.sh
ruff check apps/
```

**Akzeptanzkriterien pro Phase** stehen in `PLAN.md` bei jedem Task.

---

## 🤝 Beitragen / Contributing

1. Issue öffnen (Bug, Feature, Docs).
2. Forken, Branch `feat/…` oder `fix/…` anlegen.
3. **Eine Task-ID** pro PR (z. B. `T3.2`).
4. `shellcheck` / `ruff` / Tests grün.
5. Commit-Nachricht: `feat: … (T3.2)` / `fix: … (T1.2)` / `docs: … (T0.2)`.
6. PR gegen `main` öffnen – Review erfolgt durch Maintainer.

**Wichtig:** Keine Mojang-Namen, -Logos, -Texturen, -Sounds. Nur CC0/OFL/Original.

---

## 📄 Lizenz / License

- **Code & Skripte:** MIT License (siehe `LICENSE` / `LICENSES.md`).
- **Assets (Fonts, Icons, Wallpaper, Sounds):** CC0 / OFL / Original – einzeln in `LICENSES.md` aufgeführt.
- **Dokumentation:** CC-BY-4.0.

**BlockOS** ist ein unabhängiges Projekt und **nicht mit Mojang/Microsoft verbunden**.

---

## 🔗 Links

- **Repo:** https://github.com/mchammer2023-create/Block_OS
- **Issues:** https://github.com/mchammer2023-create/Block_OS/issues
- **Releases:** https://github.com/mchammer2023-create/Block_OS/releases
- **Lubuntu LTS:** https://lubuntu.me/downloads/
- **live-build Doku:** https://live-team.pages.debian.net/live-manual/
- **Calamares:** https://calamares.io/

---

## 📛 Name check / Namensprüfung

**Deutsch:**
Der Name "BlockOS" wird von anderen kleinen Projekten verwendet. Vor einer öffentlichen Veröffentlichung sollte eine Markenrechtsprüfung erfolgen, um Konflikte zu vermeiden.

**English:**
The name "BlockOS" is used by other small projects. A trademark check should be done before public release to avoid conflicts.

---

## 📋 Status / Status

Siehe `PROGRESS.md` für die aktuelle Task-Liste.

**Aktueller Task:** Siehe `PROGRESS.md` (Phase 9: Automation und Release).

---

*Letzte Aktualisierung: 2026-11-30*  
*Last updated: 2026-11-30*