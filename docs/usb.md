# BlockOS auf USB-Stick flashen / Flashing BlockOS to USB

## Ventoy (empfohlen)

Ventoy erlaubt es, die ISO-Datei einfach auf den USB-Stick zu kopieren,
ohne sie zu flashen. Mehrere ISOs können nebeneinander liegen.

1. Ventoy von https://www.ventoy.net herunterladen und installieren
2. Den USB-Stick mit Ventoy vorbereiten (Ventoy2Disk)
3. Die BlockOS ISO-Datei auf den USB-Stick kopieren
4. Vom USB-Stick booten und BlockOS im GRUB-Menü auswählen

Ventoy unterstützt Persistence out of the Box: eine casper-rw Datei auf
dem Stick aktiviert den gespeicherten Live-Modus.

## Etcher / BalenaEtcher

1. BalenaEtcher von https://www.balena.io/etcher herunterladen und installieren
2. BlockOS ISO auswählen
3. USB-Stick auswählen
4. Auf "Flash" klicken
5. Vom USB-Stick booten

Hinweis: Etcher schreibt die ISO als Abbilder auf den Stick.
Persistence ist mit dem make-persistent.sh Skript einzurichten.

## dd (Kommandozeile)

WARNUNG: dd löscht alle Daten auf dem Zielfestplatten/USB-Stick.
Prüfen Sie zweimal, welches Gerät Sie verwenden.

```bash
# 1. USB-Stick identifizieren
lsblk

# 2. ISO auf den USB-Stick schreiben (BEISPIEL: /dev/sdb)
sudo dd if=blockos-lite-amd64.iso of=/dev/sdb bs=4M status=progress conv=fdatasync

# 3. Synchronisieren
sync
```

Ersetzen Sie `/dev/sdb` durch Ihr tatsächliches USB-Gerät. Niemals
`/dev/sda` oder eine Systempartition verwenden.

## Persistence (gespeicherter Live-Modus)

Nach dem Flashen können Sie Persistence einrichten, sodass Dateien
im Live-Modus über Neustarts erhalten bleiben:

```bash
sudo ./scripts/make-persistent.sh --device /dev/sdb --size 4G
```

Das Skript verweigert das Schreiben auf nicht-Wechseldatenträger
und fragt zur Sicherheit nach Bestätigung.

Details: `scripts/make-persistent.sh --help`

## Booten

1. USB-Stick einstecken
2. PC neu starten und ins Boot-Menü gelangen (oft F12, F10, Esc oder F2)
3. USB-Stick als Boot-Gerät auswählen
4. Im BlockOS GRUB-Menü: "Try BlockOS (live)" wählen

---

## Flashing BlockOS to USB

### Ventoy (recommended)

Ventoy allows you to simply copy the ISO file to the USB stick without
flashing it. Multiple ISOs can coexist.

1. Download and install Ventoy from https://www.ventoy.net
2. Prepare the USB stick with Ventoy (Ventoy2Disk)
3. Copy the BlockOS ISO file to the USB stick
4. Boot from the USB stick and select BlockOS in the GRUB menu

Ventoy supports Persistence out of the Box: a casper-rw file on the stick
enables the saved live mode.

### Etcher / BalenaEtcher

1. Download and install BalenaEtcher from https://www.balena.io/etcher
2. Select the BlockOS ISO
3. Select the USB stick
4. Click "Flash"
5. Boot from the USB stick

Note: Etcher writes the ISO as an image to the stick. Persistence is set up
with the make-persistent.sh script.

### dd (command line)

WARNING: dd erases all data on the target disk/USB stick.
Double-check which device you are using.

```bash
# 1. Identify the USB stick
lsblk

# 2. Write ISO to the USB stick (EXAMPLE: /dev/sdb)
sudo dd if=blockos-lite-amd64.iso of=/dev/sdb bs=4M status=progress conv=fdatasync

# 3. Sync
sync
```

Replace `/dev/sdb` with your actual USB device. Never use `/dev/sda`
or a system partition.

### Persistence (saved live mode)

After flashing, you can set up persistence so that files in live mode
survive reboots:

```bash
sudo ./scripts/make-persistent.sh --device /dev/sdb --size 4G
```

The script refuses to write to non-removable media and asks for confirmation.

Details: `scripts/make-persistent.sh --help`

### Booting

1. Plug in the USB stick
2. Restart the PC and enter the boot menu (often F12, F10, Esc or F2)
3. Select the USB stick as boot device
4. In the BlockOS GRUB menu: choose "Try BlockOS (live)"
