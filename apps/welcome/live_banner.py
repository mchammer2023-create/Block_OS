"""
BlockOS Live-Session Banner
Shows a welcome banner in live mode:
"You're trying BlockOS. Nothing is changed on this PC."
Only visible when booted from the BlockOS live ISO (casper).
"""

import os
import sys
import subprocess
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QSpacerItem, QSizePolicy, QMessageBox
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QPainter, QColor, QPixmap


# ============================================================
# Colors from branding/palette.json
# ============================================================
COLORS = {
    "stone_darker": "#363636",
    "stone_dark": "#505050",
    "stone_base": "#7A7A7A",
    "stone_light": "#A0A0A0",
    "grass_base": "#5EAB2B",
    "grass_light": "#7FD13D",
    "grass_dark": "#4A8722",
    "dirt_base": "#8B6B45",
    "redstone_base": "#E03E3E",
    "redstone_light": "#F06060",
    "diamond_base": "#3ECFCF",
    "gold_base": "#F0C040",
}


def get_font(size: int = 10, bold: bool = False) -> QFont:
    """Get Press Start 2P font with fallback."""
    font = QFont("Press Start 2P", size)
    font.setBold(bold)
    if not font.exactMatch():
        font = QFont("Monospace", size)
        font.setBold(bold)
    return font


# ============================================================
# Internationalization (gettext) - German is source language
# ============================================================
import gettext
LOCALE_DIR = Path(__file__).parent / "locale"


def setup_i18n(lang=None):
    """Initialize gettext for the given language. Returns the _() function."""
    if lang is None:
        lang = os.environ.get('LANG', 'de_DE.UTF-8').split('.')[0]

    lang_map = {
        'de_DE': 'de', 'de_AT': 'de', 'de_CH': 'de',
        'en_US': 'en', 'en_GB': 'en', 'en_CA': 'en',
    }
    lang_code = lang_map.get(lang, lang.split('_')[0].lower())

    try:
        translation = gettext.translation('blockos-live-banner', localedir=LOCALE_DIR,
                                          languages=[lang_code])
        translation.install()
    except FileNotFoundError:
        translation = gettext.NullTranslations()
        translation.install()

    return translation.gettext


_ = gettext.gettext


# ============================================================
# Live-session detection
# ============================================================
def is_live_session() -> bool:
    """Detect if we are running in a BlockOS live (casper) session."""
    # casper live: /casper directory exists (mounted ISO)
    if Path("/casper").exists():
        return True
    # Generic live-boot: check /proc/cmdline
    try:
        cmdline = Path("/proc/cmdline").read_text(errors="ignore")
        if "boot=casper" in cmdline or "boot=live" in cmdline:
            return True
    except Exception:
        pass
    return False


# ============================================================
# Live banner window
# ============================================================
class LiveBannerWindow(QMainWindow):
    """Live-session welcome banner shown on the kid desktop."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle(_("BlockOS Live-Modus"))
        self.setFixedSize(620, 420)
        self.setWindowFlags(Qt.WindowStaysOnTopHint)
        self.setStyleSheet(f"background-color: {COLORS['stone_darker']};")
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(24)

        central = QWidget()
        central.setLayout(layout)
        self.setCentralWidget(central)

        # Logo
        logo_label = QLabel()
        logo_label.setAlignment(Qt.AlignCenter)
        logo_pixmap = self._create_logo_pixmap(110, 110)
        logo_label.setPixmap(logo_pixmap)
        layout.addWidget(logo_label, alignment=Qt.AlignCenter)

        # Title
        title = QLabel(_("BLOCKOS LIVE-MODUS"))
        title.setFont(get_font(16, True))
        title.setStyleSheet(f"color: {COLORS['gold_base']};")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # Message
        msg = QLabel(_(
            "Du probierst BlockOS aus.\n"
            "Dieser PC wird nicht verändert.\n\n"
            "Du kannst BlockOS ausprobieren,\n"
            "ohne etwas auf diesem Computer zu ändern.\n"
            "Alle Dateien werden nur im RAM gespeichert\n"
            "und sind nach dem Neustart weg."
        ))
        msg.setFont(get_font(11))
        msg.setStyleSheet(f"color: {COLORS['stone_light']};")
        msg.setAlignment(Qt.AlignCenter)
        msg.setWordWrap(True)
        layout.addWidget(msg)

        layout.addSpacerItem(
            QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding)
        )

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(16)

        self.install_btn = QPushButton(_("BLOCKOS INSTALLIEREN"))
        self.install_btn.setFont(get_font(10, True))
        self.install_btn.setCursor(Qt.PointingHandCursor)
        self.install_btn.setMinimumHeight(44)
        self.install_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['grass_base']};
                color: white;
                border: 2px solid {COLORS['grass_light']};
                border-radius: 6px;
                padding: 8px 24px;
            }}
            QPushButton:hover {{
                background-color: {COLORS['grass_light']};
            }}
            QPushButton:pressed {{
                background-color: {COLORS['grass_dark']};
            }}
        """)
        self.install_btn.clicked.connect(self._install)

        self.close_btn = QPushButton(_("SCHLIESSEN"))
        self.close_btn.setFont(get_font(10, True))
        self.close_btn.setCursor(Qt.PointingHandCursor)
        self.close_btn.setMinimumHeight(44)
        self.close_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {COLORS['gold_base']};
                border: 2px solid {COLORS['gold_base']};
                border-radius: 6px;
                padding: 8px 24px;
            }}
            QPushButton:hover {{
                background-color: {COLORS['gold_base']};
                color: {COLORS['stone_darker']};
            }}
        """)
        self.close_btn.clicked.connect(self.close)

        btn_layout.addStretch()
        btn_layout.addWidget(self.install_btn)
        btn_layout.addWidget(self.close_btn)
        btn_layout.addStretch()

        layout.addLayout(btn_layout)

    def _create_logo_pixmap(self, w: int, h: int) -> QPixmap:
        """Create a BlockOS logo pixmap (grass block)."""
        pixmap = QPixmap(w, h)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)

        # Grass block
        painter.setBrush(QColor(COLORS['grass_base']))
        painter.setPen(QColor(COLORS['grass_light']))
        painter.drawRect(8, 8, w - 16, h - 16)

        # Grass top
        painter.setBrush(QColor(COLORS['grass_light']))
        painter.drawRect(8, 8, w - 16, 10)

        # Dirt bottom
        painter.setBrush(QColor(COLORS['dirt_base']))
        painter.drawRect(8, h - 26, w - 16, 18)

        painter.end()
        return pixmap

    def _install(self):
        """Launch the Calamares installer."""
        try:
            subprocess.Popen(["calamares"], start_new_session=True)
        except FileNotFoundError:
            QMessageBox.critical(
                self,
                _("Installer nicht gefunden"),
                _("Calamares Installer konnte nicht gestartet werden."),
            )
        self.close()


def main():
    """Entry point: only show in live session, exit silently otherwise."""
    if not is_live_session():
        return 0

    app = QApplication(sys.argv)
    # Apply gettext to the app
    _ = setup_i18n()
    window = LiveBannerWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
