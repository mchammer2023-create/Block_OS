"""
BlockOS Welcome Main Window
Multi-page wizard for first-run parent setup.
"""

import os
import hashlib
import shutil
import subprocess
from pathlib import Path
from typing import Optional

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QStackedWidget,
    QLabel, QPushButton, QLineEdit, QSpinBox, QCheckBox,
    QMessageBox, QFrame, QSizePolicy, QSpacerItem
)
from PySide6.QtCore import Qt, QSize, Signal, QTimer
from PySide6.QtGui import QFont, QPixmap, QIcon, QPainter, QColor, QLinearGradient

from welcome_config import WelcomeConfig, _


# ============================================================
# Color constants from branding/palette.json
# ============================================================
COLORS = {
    "stone_darker": "#363636",
    "stone_dark": "#505050",
    "stone_base": "#7A7A7A",
    "stone_light": "#A0A0A0",
    "grass_base": "#5EAB2B",
    "grass_light": "#7FD13D",
    "grass_dark": "#4A8722",
    "grass_darker": "#36661A",
    "dirt_base": "#8B6B45",
    "dirt_dark": "#6B4F33",
    "dirt_darker": "#4D3824",
    "redstone_base": "#E03E3E",
    "redstone_light": "#F06060",
    "diamond_base": "#3ECFCF",
    "diamond_light": "#60E8E8",
    "gold_base": "#F0C040",
    "gold_light": "#FFD860",
}

# Base64-encoded 16x16 checkmark SVG for checkbox indicator
CHECK_ICON_B64 = (
    "PHN2ZyB3aWR0aD0iMTYiIGhlaWdodD0iMTYiIHZpZXdCb3g9IjAgMCAxNiAxNiIg"
    "ZmlsbD0ibm9uZSIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj4K"
    "PHBhdGggZD0iTTQgOEw3IDExTDEyIDQiIHN0cm9rZT0id2hpdGUiIHN0cm9rZS13"
    "aWR0aD0iMiIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49"
    "InJvdW5kIi8+Cjwvc3ZnPg=="
)


def get_font(size: int = 10, bold: bool = False) -> QFont:
    """Get Press Start 2P font with fallback."""
    font = QFont("Press Start 2P", size)
    font.setBold(bold)
    if not font.exactMatch():
        font = QFont("Monospace", size)
        font.setBold(bold)
    return font


class BlockOSButton(QPushButton):
    """Custom button with BlockOS styling."""

    def __init__(self, text: str, primary: bool = True, parent=None):
        super().__init__(text, parent)
        self.primary = primary
        self.setFont(get_font(10, True))
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(48)
        self._update_style()

    def _update_style(self):
        if self.primary:
            self.setStyleSheet(f"""
                QPushButton {{
                    background-color: {COLORS['grass_base']};
                    color: white;
                    border: 2px solid {COLORS['grass_light']};
                    border-radius: 6px;
                    padding: 8px 24px;
                }}
                QPushButton:hover {{
                    background-color: {COLORS['grass_light']};
                    border-color: {COLORS['grass_light']};
                }}
                QPushButton:pressed {{
                    background-color: {COLORS['grass_dark']};
                }}
                QPushButton:disabled {{
                    background-color: {COLORS['stone_base']};
                    color: {COLORS['stone_light']};
                    border-color: {COLORS['stone_base']};
                }}
            """)
        else:
            self.setStyleSheet(f"""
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
                QPushButton:pressed {{
                    background-color: {COLORS['gold_light']};
                }}
            """)


class BlockOSLineEdit(QLineEdit):
    """Custom line edit with BlockOS styling."""

    def __init__(self, placeholder: str = "", parent=None):
        super().__init__(parent)
        self.setFont(get_font(12))
        self.setPlaceholderText(placeholder)
        self.setMinimumHeight(44)
        self.setStyleSheet(f"""
            QLineEdit {{
                background-color: {COLORS['stone_dark']};
                color: white;
                border: 2px solid {COLORS['stone_base']};
                border-radius: 4px;
                padding: 8px 12px;
                selection-background-color: {COLORS['grass_base']};
            }}
            QLineEdit:focus {{
                border-color: {COLORS['grass_base']};
            }}
        """)


class BlockOSSpinBox(QSpinBox):
    """Custom spin box with BlockOS styling."""

    def __init__(self, minimum: int = 0, maximum: int = 100, parent=None):
        super().__init__(parent)
        self.setFont(get_font(12))
        self.setMinimum(minimum)
        self.setMaximum(maximum)
        self.setMinimumHeight(44)
        self.setStyleSheet(f"""
            QSpinBox {{
                background-color: {COLORS['stone_dark']};
                color: white;
                border: 2px solid {COLORS['stone_base']};
                border-radius: 4px;
                padding: 8px 12px;
            }}
            QSpinBox:focus {{
                border-color: {COLORS['grass_base']};
            }}
            QSpinBox::up-button, QSpinBox::down-button {{
                background-color: {COLORS['stone_base']};
                border: none;
                width: 24px;
            }}
            QSpinBox::up-button:hover, QSpinBox::down-button:hover {{
                background-color: {COLORS['grass_base']};
            }}
        """)


class BlockOSCheckBox(QCheckBox):
    """Custom checkbox with BlockOS styling."""

    def __init__(self, text: str = "", parent=None):
        super().__init__(text, parent)
        self.setFont(get_font(10))
        self.setStyleSheet(f"""
            QCheckBox {{
                color: white;
                spacing: 10px;
            }}
            QCheckBox::indicator {{
                width: 24px;
                height: 24px;
                border: 2px solid {COLORS['stone_base']};
                border-radius: 4px;
                background-color: {COLORS['stone_dark']};
            }}
            QCheckBox::indicator:checked {{
                background-color: {COLORS['grass_base']};
                border-color: {COLORS['grass_light']};
                image: url(data:image/svg+xml;base64,{CHECK_ICON_B64});
            }}
            QCheckBox::indicator:hover {{
                border-color: {COLORS['grass_base']};
            }}
        """)


class PageWidget(QWidget):
    """Base class for wizard pages."""

    def __init__(self, config: WelcomeConfig, parent=None):
        super().__init__(parent)
        self.config = config
        self.setStyleSheet(f"background-color: {COLORS['stone_darker']};")

    def validate(self) -> bool:
        """Validate page input. Return True if valid."""
        return True

    def save(self):
        """Save page data to config."""
        pass

    def on_show(self):
        """Called when page becomes visible."""
        pass


class WelcomePage(PageWidget):
    """Page 1: Welcome / Language selection."""

    def __init__(self, config: WelcomeConfig, parent=None):
        super().__init__(config, parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(60, 60, 60, 60)
        layout.setSpacing(24)

        # Top spacer
        layout.addSpacerItem(
            QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding)
        )

        # Logo area
        logo_label = QLabel()
        logo_label.setAlignment(Qt.AlignCenter)
        logo_label.setFixedSize(120, 120)
        logo_pixmap = self._create_logo_pixmap(120, 120)
        logo_label.setPixmap(logo_pixmap)
        layout.addWidget(logo_label, alignment=Qt.AlignCenter)

        # Title
        title = QLabel(_("WILLKOMMEN BEI BLOCKOS"))
        title.setFont(get_font(18, True))
        title.setStyleSheet(f"color: {COLORS['gold_base']};")
        title.setAlignment(Qt.AlignCenter)
        title.setWordWrap(True)
        layout.addWidget(title)

        # Subtitle
        subtitle = QLabel(_("KINDER-EDITION"))
        subtitle.setFont(get_font(12, True))
        subtitle.setStyleSheet(f"color: {COLORS['grass_light']};")
        subtitle.setAlignment(Qt.AlignCenter)
        layout.addWidget(subtitle)

        # Description
        desc = QLabel(_(
            "BlockOS ist eine kinderfreundliche,\n"
            "block/pixel-themed Linux-Distribution\n"
            "für ältere PCs. Basierend auf Lubuntu LTS."
        ))
        desc.setFont(get_font(10))
        desc.setStyleSheet(f"color: {COLORS['stone_light']};")
        desc.setAlignment(Qt.AlignCenter)
        desc.setWordWrap(True)
        layout.addWidget(desc)

        layout.addSpacerItem(
            QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding)
        )

        # Language selector
        lang_frame = QFrame()
        lang_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['stone_dark']};
                border: 2px solid {COLORS['stone_base']};
                border-radius: 8px;
                padding: 16px;
            }}
        """)
        lang_layout = QVBoxLayout(lang_frame)

        lang_label = QLabel(_("Sprache / Language:"))
        lang_label.setFont(get_font(10, True))
        lang_label.setStyleSheet(f"color: {COLORS['gold_base']};")
        lang_layout.addWidget(lang_label)

        lang_buttons = QHBoxLayout()
        lang_buttons.setSpacing(16)

        self.de_btn = BlockOSButton("🇩🇪  Deutsch", primary=True)
        self.de_btn.clicked.connect(lambda: self._set_language("de_DE"))
        self.en_btn = BlockOSButton("🇬🇧  English", primary=False)
        self.en_btn.clicked.connect(lambda: self._set_language("en_US"))

        lang_buttons.addStretch()
        lang_buttons.addWidget(self.de_btn)
        lang_buttons.addWidget(self.en_btn)
        lang_buttons.addStretch()
        lang_layout.addLayout(lang_buttons)

        layout.addWidget(lang_frame)

        layout.addSpacerItem(
            QSpacerItem(20, 60, QSizePolicy.Minimum, QSizePolicy.Expanding)
        )

        # Continue button
        self.continue_btn = BlockOSButton(_("WEITER"), primary=True)
        self.continue_btn.setFixedWidth(200)
        layout.addWidget(self.continue_btn, alignment=Qt.AlignCenter)

        self._update_language_buttons()

    def _create_logo_pixmap(self, w: int, h: int) -> QPixmap:
        """Create a BlockOS logo pixmap."""
        pixmap = QPixmap(w, h)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)

        # Grass block
        painter.setBrush(QColor(COLORS['grass_base']))
        painter.setPen(QColor(COLORS['grass_light']))
        painter.drawRect(10, 10, w-20, h-20)

        # Grass top
        painter.setBrush(QColor(COLORS['grass_light']))
        painter.drawRect(10, 10, w-20, 12)

        # Dirt bottom
        painter.setBrush(QColor(COLORS['dirt_base']))
        painter.drawRect(10, h-30, w-20, 20)

        # Stone corners
        painter.setBrush(QColor(COLORS['stone_base']))
        painter.drawRect(10, 10, 8, 8)
        painter.drawRect(w-18, 10, 8, 8)
        painter.drawRect(10, h-18, 8, 8)
        painter.drawRect(w-18, h-18, 8, 8)

        painter.end()
        return pixmap

    def _set_language(self, lang: str):
        self.config.language = lang
        self._update_language_buttons()

    def _update_language_buttons(self):
        current = self.config.language
        if current.startswith("de"):
            self.de_btn.primary = True
            self.en_btn.primary = False
        else:
            self.de_btn.primary = False
            self.en_btn.primary = True
        self.de_btn._update_style()
        self.en_btn._update_style()

    def on_show(self):
        self._update_language_buttons()


class ParentPinPage(PageWidget):
    """Page 2: Parent PIN setup."""

    def __init__(self, config: WelcomeConfig, parent=None):
        super().__init__(config, parent)
        self._pin1 = ""
        self._pin2 = ""
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(60, 60, 60, 60)
        layout.setSpacing(24)

        layout.addSpacerItem(
            QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding)
        )

        # Icon
        icon_label = QLabel("🔐")
        icon_label.setFont(get_font(48))
        icon_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(icon_label)

        # Title
        title = QLabel(_("ELTERN-PIN EINRICHTEN"))
        title.setFont(get_font(16, True))
        title.setStyleSheet(f"color: {COLORS['gold_base']};")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # Description
        desc = QLabel(_(
            "Lege eine 4-stellige PIN fest.\n"
            "Diese schützt alle Einstellungen und\n"
            "das Eltern-Menü vor neugierigen Kinderhänden."
        ))
        desc.setFont(get_font(10))
        desc.setStyleSheet(f"color: {COLORS['stone_light']};")
        desc.setAlignment(Qt.AlignCenter)
        desc.setWordWrap(True)
        layout.addWidget(desc)

        # PIN entry fields
        pin_frame = QFrame()
        pin_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['stone_dark']};
                border: 2px solid {COLORS['stone_base']};
                border-radius: 8px;
                padding: 24px;
            }}
        """)
        pin_layout = QVBoxLayout(pin_frame)
        pin_layout.setSpacing(16)

        # First PIN
        pin1_label = QLabel(_("Neue PIN:"))
        pin1_label.setFont(get_font(10, True))
        pin1_label.setStyleSheet(f"color: {COLORS['gold_base']};")
        pin_layout.addWidget(pin1_label)

        self.pin1_edit = BlockOSLineEdit("●●●●")
        self.pin1_edit.setEchoMode(QLineEdit.Password)
        self.pin1_edit.setMaxLength(4)
        self.pin1_edit.setAlignment(Qt.AlignCenter)
        self.pin1_edit.textChanged.connect(self._on_pin1_changed)
        pin_layout.addWidget(self.pin1_edit)

        # Confirm PIN
        pin2_label = QLabel(_("PIN bestätigen:"))
        pin2_label.setFont(get_font(10, True))
        pin2_label.setStyleSheet(f"color: {COLORS['gold_base']};")
        pin_layout.addWidget(pin2_label)

        self.pin2_edit = BlockOSLineEdit("●●●●")
        self.pin2_edit.setEchoMode(QLineEdit.Password)
        self.pin2_edit.setMaxLength(4)
        self.pin2_edit.setAlignment(Qt.AlignCenter)
        self.pin2_edit.textChanged.connect(self._on_pin2_changed)
        pin_layout.addWidget(self.pin2_edit)

        # Error message
        self.error_label = QLabel("")
        self.error_label.setFont(get_font(9))
        self.error_label.setStyleSheet(f"color: {COLORS['redstone_light']};")
        self.error_label.setAlignment(Qt.AlignCenter)
        self.error_label.setWordWrap(True)
        pin_layout.addWidget(self.error_label)

        layout.addWidget(pin_frame)

        layout.addSpacerItem(
            QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding)
        )

        # Navigation buttons
        nav_layout = QHBoxLayout()
        nav_layout.setSpacing(16)

        self.back_btn = BlockOSButton(_("ZURÜCK"), primary=False)
        self.back_btn.setFixedWidth(160)

        self.next_btn = BlockOSButton(_("WEITER"), primary=True)
        self.next_btn.setFixedWidth(160)
        self.next_btn.setEnabled(False)

        nav_layout.addStretch()
        nav_layout.addWidget(self.back_btn)
        nav_layout.addWidget(self.next_btn)
        nav_layout.addStretch()

        layout.addLayout(nav_layout)

    def _on_pin1_changed(self, text: str):
        self._pin1 = text
        self._validate_pins()

    def _on_pin2_changed(self, text: str):
        self._pin2 = text
        self._validate_pins()

    def _validate_pins(self):
        valid = (len(self._pin1) == 4 and self._pin1.isdigit() and
                 len(self._pin2) == 4 and self._pin2.isdigit() and
                 self._pin1 == self._pin2)

        self.next_btn.setEnabled(valid)

        if len(self._pin2) == 4 and self._pin1 != self._pin2:
            self.error_label.setText(_("PINs stimmen nicht überein!"))
        elif len(self._pin1) == 4 and not self._pin1.isdigit():
            self.error_label.setText(_("Nur Ziffern erlaubt!"))
        else:
            self.error_label.setText("")

    def validate(self) -> bool:
        return (len(self._pin1) == 4 and self._pin1.isdigit() and
                self._pin1 == self._pin2)

    def save(self):
        # Store PIN as hash (not plaintext)
        pin_hash = hashlib.sha256(self._pin1.encode()).hexdigest()
        self.config.parent_pin = pin_hash

    def on_show(self):
        self.pin1_edit.clear()
        self.pin2_edit.clear()
        self._pin1 = ""
        self._pin2 = ""
        self.next_btn.setEnabled(False)
        self.error_label.setText("")
        self.pin1_edit.setFocus()


class KidNamePage(PageWidget):
    """Page 3: Kid's name."""

    def __init__(self, config: WelcomeConfig, parent=None):
        super().__init__(config, parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(60, 60, 60, 60)
        layout.setSpacing(24)

        layout.addSpacerItem(
            QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding)
        )

        # Icon
        icon_label = QLabel("👶")
        icon_label.setFont(get_font(48))
        icon_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(icon_label)

        # Title
        title = QLabel(_("KINDER-NAMEN"))
        title.setFont(get_font(16, True))
        title.setStyleSheet(f"color: {COLORS['gold_base']};")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # Description
        desc = QLabel(_(
            "Wie soll das Kind im System\n"
            "und in der Hotbar angesprochen werden?"
        ))
        desc.setFont(get_font(10))
        desc.setStyleSheet(f"color: {COLORS['stone_light']};")
        desc.setAlignment(Qt.AlignCenter)
        desc.setWordWrap(True)
        layout.addWidget(desc)

        # Name entry
        name_frame = QFrame()
        name_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['stone_dark']};
                border: 2px solid {COLORS['stone_base']};
                border-radius: 8px;
                padding: 24px;
            }}
        """)
        name_layout = QVBoxLayout(name_frame)
        name_layout.setSpacing(16)

        name_label = QLabel(_("Name:"))
        name_label.setFont(get_font(10, True))
        name_label.setStyleSheet(f"color: {COLORS['gold_base']};")
        name_layout.addWidget(name_label)

        self.name_edit = BlockOSLineEdit(_("z. B. Max, Lena, ..."))
        self.name_edit.setAlignment(Qt.AlignCenter)
        self.name_edit.setMaxLength(20)
        self.name_edit.textChanged.connect(self._on_name_changed)
        name_layout.addWidget(self.name_edit)

        layout.addWidget(name_frame)

        layout.addSpacerItem(
            QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding)
        )

        # Navigation buttons
        nav_layout = QHBoxLayout()
        nav_layout.setSpacing(16)

        self.back_btn = BlockOSButton(_("ZURÜCK"), primary=False)
        self.back_btn.setFixedWidth(160)

        self.next_btn = BlockOSButton(_("WEITER"), primary=True)
        self.next_btn.setFixedWidth(160)

        nav_layout.addStretch()
        nav_layout.addWidget(self.back_btn)
        nav_layout.addWidget(self.next_btn)
        nav_layout.addStretch()

        layout.addLayout(nav_layout)

    def _on_name_changed(self, text: str):
        self.next_btn.setEnabled(len(text.strip()) > 0)

    def validate(self) -> bool:
        return len(self.name_edit.text().strip()) > 0

    def save(self):
        self.config.kid_name = self.name_edit.text().strip()

    def on_show(self):
        current = self.config.kid_name
        if current and current != "Kind":
            self.name_edit.setText(current)
        else:
            self.name_edit.clear()
        self.name_edit.setFocus()


class ScreenTimePage(PageWidget):
    """Page 4: Screen time defaults."""

    def __init__(self, config: WelcomeConfig, parent=None):
        super().__init__(config, parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(60, 60, 60, 60)
        layout.setSpacing(24)

        layout.addSpacerItem(
            QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding)
        )

        # Icon
        icon_label = QLabel("⏰")
        icon_label.setFont(get_font(48))
        icon_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(icon_label)

        # Title
        title = QLabel(_("BILDSCHIRMZEIT"))
        title.setFont(get_font(16, True))
        title.setStyleSheet(f"color: {COLORS['gold_base']};")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # Description
        desc = QLabel(_(
            "Tägliches Limit und Schlafenszeit festlegen.\n"
            "Kann später im Eltern-Menü geändert werden."
        ))
        desc.setFont(get_font(10))
        desc.setStyleSheet(f"color: {COLORS['stone_light']};")
        desc.setAlignment(Qt.AlignCenter)
        desc.setWordWrap(True)
        layout.addWidget(desc)

        # Settings frame
        settings_frame = QFrame()
        settings_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['stone_dark']};
                border: 2px solid {COLORS['stone_base']};
                border-radius: 8px;
                padding: 24px;
            }}
        """)
        settings_layout = QVBoxLayout(settings_frame)
        settings_layout.setSpacing(20)

        # Daily limit
        limit_layout = QHBoxLayout()
        limit_layout.setSpacing(16)

        limit_label = QLabel(_("Tägliches Limit (Minuten):"))
        limit_label.setFont(get_font(10, True))
        limit_label.setStyleSheet(f"color: {COLORS['gold_base']};")
        limit_layout.addWidget(limit_label)

        limit_layout.addStretch()

        self.limit_spin = BlockOSSpinBox(30, 480)
        self.limit_spin.setValue(self.config.screen_time_daily_min)
        self.limit_spin.setFixedWidth(120)
        limit_layout.addWidget(self.limit_spin)

        settings_layout.addLayout(limit_layout)

        # Separator
        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet(
            f"color: {COLORS['stone_base']}; background-color: {COLORS['stone_base']};"
        )
        settings_layout.addWidget(sep)

        # Bedtime
        bedtime_layout = QHBoxLayout()
        bedtime_layout.setSpacing(16)

        bedtime_label = QLabel(_("Schlafenszeit (Stunde):"))
        bedtime_label.setFont(get_font(10, True))
        bedtime_label.setStyleSheet(f"color: {COLORS['gold_base']};")
        bedtime_layout.addWidget(bedtime_label)

        bedtime_layout.addStretch()

        self.bedtime_spin = BlockOSSpinBox(18, 23)
        self.bedtime_spin.setValue(self.config.bedtime_hour)
        self.bedtime_spin.setFixedWidth(120)
        bedtime_layout.addWidget(self.bedtime_spin)

        settings_layout.addLayout(bedtime_layout)

        layout.addWidget(settings_frame)

        layout.addSpacerItem(
            QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding)
        )

        # Navigation buttons
        nav_layout = QHBoxLayout()
        nav_layout.setSpacing(16)

        self.back_btn = BlockOSButton(_("ZURÜCK"), primary=False)
        self.back_btn.setFixedWidth(160)

        self.next_btn = BlockOSButton(_("WEITER"), primary=True)
        self.next_btn.setFixedWidth(160)

        nav_layout.addStretch()
        nav_layout.addWidget(self.back_btn)
        nav_layout.addWidget(self.next_btn)
        nav_layout.addStretch()

        layout.addLayout(nav_layout)

    def validate(self) -> bool:
        return True  # Always valid, has defaults

    def save(self):
        self.config.screen_time_daily_min = self.limit_spin.value()
        self.config.bedtime_hour = self.bedtime_spin.value()

    def on_show(self):
        self.limit_spin.setValue(self.config.screen_time_daily_min)
        self.bedtime_spin.setValue(self.config.bedtime_hour)


class RewardsPage(PageWidget):
    """Page 5: Redstone Rewards settings."""

    def __init__(self, config: WelcomeConfig, parent=None):
        super().__init__(config, parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(60, 60, 60, 60)
        layout.setSpacing(24)

        layout.addSpacerItem(
            QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding)
        )

        # Icon
        icon_label = QLabel("⛏️")
        icon_label.setFont(get_font(48))
        icon_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(icon_label)

        # Title
        title = QLabel(_("REDSTONE REWARDS"))
        title.setFont(get_font(16, True))
        title.setStyleSheet(f"color: {COLORS['gold_base']};")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # Description
        desc = QLabel(_(
            "Kinder verdienen Redstone-Staub durch\n"
            "Lernen, Tippen und Programmieren.\n"
            "Staub kann in Bonus-Zeit umgetauscht werden."
        ))
        desc.setFont(get_font(10))
        desc.setStyleSheet(f"color: {COLORS['stone_light']};")
        desc.setAlignment(Qt.AlignCenter)
        desc.setWordWrap(True)
        layout.addWidget(desc)

        # Toggle
        toggle_frame = QFrame()
        toggle_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['stone_dark']};
                border: 2px solid {COLORS['stone_base']};
                border-radius: 8px;
                padding: 24px;
            }}
        """)
        toggle_layout = QVBoxLayout(toggle_frame)

        self.rewards_check = BlockOSCheckBox(_("Redstone Rewards aktivieren"))
        self.rewards_check.setChecked(self.config.rewards_enabled)
        toggle_layout.addWidget(self.rewards_check)

        # Info text
        info = QLabel(_(
            "• GCompris: 1 Staub/Min\n"
            "• Tippen (Klavaro): 1 Staub/Min\n"
            "• Programmieren (Thonny): 1 Staub/Min\n"
            "• Quizzes: 5-10 Staub\n\n"
            "10 Staub = 10 Min Extra-Zeit\n"
            "Tageslimit: 60 Min Bonus"
        ))
        info.setFont(get_font(9))
        info.setStyleSheet(f"color: {COLORS['stone_light']};")
        info.setWordWrap(True)
        toggle_layout.addWidget(info)

        layout.addWidget(toggle_frame)

        layout.addSpacerItem(
            QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding)
        )

        # Navigation buttons
        nav_layout = QHBoxLayout()
        nav_layout.setSpacing(16)

        self.back_btn = BlockOSButton(_("ZURÜCK"), primary=False)
        self.back_btn.setFixedWidth(160)

        self.next_btn = BlockOSButton(_("WEITER"), primary=True)
        self.next_btn.setFixedWidth(160)

        nav_layout.addStretch()
        nav_layout.addWidget(self.back_btn)
        nav_layout.addWidget(self.next_btn)
        nav_layout.addStretch()

        layout.addLayout(nav_layout)

    def validate(self) -> bool:
        return True

    def save(self):
        self.config.rewards_enabled = self.rewards_check.isChecked()

    def on_show(self):
        self.rewards_check.setChecked(self.config.rewards_enabled)


class MinecraftPage(PageWidget):
    """Page 6: Minecraft sign-in guide with Prism Launcher integration."""

    def __init__(self, config: WelcomeConfig, parent=None):
        super().__init__(config, parent)
        self._minecraft_installed = False
        self._minecraft_account_signed_in = False
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(60, 40, 60, 40)
        layout.setSpacing(20)

        layout.addSpacerItem(
            QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding)
        )

        # Icon
        icon_label = QLabel("⛏️")
        icon_label.setFont(get_font(56))
        icon_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(icon_label)

        # Title
        title = QLabel(_("MINECRAFT JAVA EDITION"))
        title.setFont(get_font(18, True))
        title.setStyleSheet(f"color: {COLORS['gold_base']};")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # Description
        desc = QLabel(_(
            "BlockOS bringt Prism Launcher und die\n"
            "Modrinth App mit. Für Minecraft Java Edition\n"
            "benötigt ihr einen Microsoft-Account."
        ))
        desc.setFont(get_font(10))
        desc.setStyleSheet(f"color: {COLORS['stone_light']};")
        desc.setAlignment(Qt.AlignCenter)
        desc.setWordWrap(True)
        layout.addWidget(desc)

        # Status box
        self.status_box = QFrame()
        self.status_box.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['stone_dark']};
                border: 2px solid {COLORS['stone_base']};
                border-radius: 8px;
                padding: 20px;
            }}
        """)
        status_layout = QVBoxLayout(self.status_box)
        status_layout.setSpacing(12)

        self.status_icon = QLabel("⏳")
        self.status_icon.setFont(get_font(32))
        self.status_icon.setAlignment(Qt.AlignCenter)
        status_layout.addWidget(self.status_icon)

        self.status_title = QLabel(_("Prism Launcher prüfen..."))
        self.status_title.setFont(get_font(12, True))
        self.status_title.setStyleSheet(f"color: {COLORS['gold_base']};")
        self.status_title.setAlignment(Qt.AlignCenter)
        status_layout.addWidget(self.status_title)

        self.status_text = QLabel(_("Warte auf Systemprüfung"))
        self.status_text.setFont(get_font(9))
        self.status_text.setStyleSheet(f"color: {COLORS['stone_light']};")
        self.status_text.setAlignment(Qt.AlignCenter)
        self.status_text.setWordWrap(True)
        status_layout.addWidget(self.status_text)

        layout.addWidget(self.status_box)

        # Action buttons frame
        actions_frame = QFrame()
        actions_frame.setStyleSheet(f"""
            QFrame {{
                background-color: transparent;
                border: none;
            }}
        """)
        actions_layout = QVBoxLayout(actions_frame)
        actions_layout.setSpacing(12)

        # Launch Prism button
        self.launch_btn = BlockOSButton(_("PRISM LAUNCHER STARTEN"), primary=True)
        self.launch_btn.setFixedWidth(260)
        self.launch_btn.clicked.connect(self._launch_prism)
        actions_layout.addWidget(self.launch_btn, alignment=Qt.AlignCenter)

        # Sign-in check button
        self.check_btn = BlockOSButton(_("KONTOTEST WDHOLUN"), primary=False)
        self.check_btn.setFixedWidth(260)
        self.check_btn.clicked.connect(self._check_status)
        actions_layout.addWidget(self.check_btn, alignment=Qt.AlignCenter)

        layout.addWidget(actions_frame)

        # Step guide
        guide_frame = QFrame()
        guide_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['stone_dark']};
                border: 2px solid {COLORS['stone_base']};
                border-radius: 8px;
                padding: 16px;
            }}
        """)
        guide_layout = QVBoxLayout(guide_frame)
        guide_layout.setSpacing(8)

        guide_title = QLabel(_("EINRICHTUNGSSCHRITTE"))
        guide_title.setFont(get_font(10, True))
        guide_title.setStyleSheet(f"color: {COLORS['gold_base']};")
        guide_title.setAlignment(Qt.AlignCenter)
        guide_layout.addWidget(guide_title)

        steps = [
            _("1. Prism Launcher öffnen (Hotbar Slot 1)"),
            _("2. 'Microsoft Account' → 'Anmelden' wählen"),
            _("3. Code im Browser eingeben (aka.ms/remoteconnect)"),
            _("4. In Prism: 'Modrinth' → Modpacks suchen"),
            _("5. Empfohlen: Fabric, Sodium, Lithium (Performance)"),
        ]

        for step in steps:
            step_label = QLabel(step)
            step_label.setFont(get_font(9))
            step_label.setStyleSheet(f"color: {COLORS['stone_light']};")
            step_label.setWordWrap(True)
            guide_layout.addWidget(step_label)

        layout.addWidget(guide_frame)

        # Legal note
        note = QLabel(_(
            "⚠ Minecraft wird NICHT mitgeliefert.\n"
            "Eltern kaufen es selbst auf minecraft.net.\n"
            "BlockOS stellt nur den Launcher bereit."
        ))
        note.setFont(get_font(8, True))
        note.setStyleSheet(f"color: {COLORS['redstone_light']};")
        note.setAlignment(Qt.AlignCenter)
        note.setWordWrap(True)
        layout.addWidget(note)

        layout.addSpacerItem(
            QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding)
        )

        # Navigation buttons
        nav_layout = QHBoxLayout()
        nav_layout.setSpacing(16)

        self.back_btn = BlockOSButton(_("ZURÜCK"), primary=False)
        self.back_btn.setFixedWidth(160)

        self.next_btn = BlockOSButton(_("WEITER"), primary=True)
        self.next_btn.setFixedWidth(160)

        nav_layout.addStretch()
        nav_layout.addWidget(self.back_btn)
        nav_layout.addWidget(self.next_btn)
        nav_layout.addStretch()

        layout.addLayout(nav_layout)

        # Initialize status after UI setup
        QTimer.singleShot(100, self._check_status)

    def _check_status(self):
        """Check if Prism Launcher is installed and if Minecraft
        account is signed in."""
        import shutil
        import subprocess

        # Check if Prism Launcher is installed
        prism_path = shutil.which("prismlauncher")
        if prism_path:
            self._minecraft_installed = True
            self.status_icon.setText("✅")
            self.status_title.setText(_("Prism Launcher installiert"))
            self.status_text.setText(_("Prism Launcher wurde gefunden und ist bereit."))
            self.status_box.setStyleSheet(f"""
                QFrame {{
                    background-color: {COLORS['grass_base']};
                    border: 2px solid {COLORS['grass_light']};
                    border-radius: 8px;
                    padding: 20px;
                }}
            """)
            self.status_title.setStyleSheet(f"color: white;")
            self.status_text.setStyleSheet(f"color: {COLORS['stone_light']};")

            # Check for Minecraft account (look for Prism launcher accounts)
            prism_accounts = (
                Path.home()
                / ".var"
                / "app"
                / "org.prismlauncher.PrismLauncher"
                / "data"
                / "PrismLauncher"
                / "accounts.json"
            )
            if prism_accounts.exists():
                try:
                    import json
                    with open(prism_accounts, 'r') as f:
                        accounts = json.load(f)
                    if accounts and len(accounts) > 0:
                        self._minecraft_account_signed_in = True
                        self.status_text.setText(
                            _("Microsoft-Konto angemeldet.")
                        )
                except Exception:
                    pass
        else:
            self._minecraft_installed = False
            self.status_icon.setText("⚠️")
            self.status_title.setText(_("Prism Launcher nicht gefunden"))
            self.status_text.setText(_(
                "Prism Launcher ist nicht installiert.\n"
                "Bitte über das Software-Center installieren."
            ))
            self.status_box.setStyleSheet(f"""
                QFrame {{
                    background-color: {COLORS['redstone_base']};
                    border: 2px solid {COLORS['redstone_light']};
                    border-radius: 8px;
                    padding: 20px;
                }}
            """)
            self.status_title.setStyleSheet(f"color: white;")
            self.status_text.setStyleSheet(f"color: {COLORS['stone_light']};")

    def _launch_prism(self):
        """Launch Prism Launcher."""
        import subprocess
        try:
            subprocess.Popen(["prismlauncher"], start_new_session=True)
        except FileNotFoundError:
            QMessageBox.warning(
                self,
                _("Prism Launcher"),
                _("Prism Launcher konnte nicht gefunden werden."),
            )

    def validate(self) -> bool:
        return True

    def save(self):
        # Mark as seen (actual sign-in happens later)
        self.config.minecraft_configured = True

    def on_show(self):
        self._check_status()


class AppTourPage(PageWidget):
    """Page 7: App tour / overview."""

    def __init__(self, config: WelcomeConfig, parent=None):
        super().__init__(config, parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(60, 40, 60, 40)
        layout.setSpacing(16)

        # Title
        title = QLabel(_("APP-ÜBERSICHT"))
        title.setFont(get_font(16, True))
        title.setStyleSheet(f"color: {COLORS['gold_base']};")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # App grid
        apps = [
            ("📚", _("GCompris"), _("Lernspiele 3-10")),
            ("🎨", _("Tux Paint"), _("Malprogramm")),
            ("⌨️", _("Klavaro"), _("Tastaturtraining")),
            ("📝", _("LibreOffice"), _("Writer, Calc, Impress")),
            ("🐍", _("Thonny"), _("Python für Einsteiger")),
            ("🧱", _("Luanti"), _("Freies Voxel-Spiel")),
            ("🌐", _("Brave Browser"), _("YouTube Kids, SafeSearch")),
            ("⛏️", _("Prism Launcher"), _("Minecraft Java")),
            ("📦", _("Modrinth App"), _("Mods & Modpacks")),
        ]

        grid = QWidget()
        grid_layout = QVBoxLayout(grid)
        grid_layout.setSpacing(8)

        for i in range(0, len(apps), 3):
            row = QHBoxLayout()
            row.setSpacing(16)
            for j in range(3):
                if i + j < len(apps):
                    icon, name, desc = apps[i + j]
                    card = self._create_app_card(icon, name, desc)
                    row.addWidget(card)
            row.addStretch()
            grid_layout.addLayout(row)

        layout.addWidget(grid)

        layout.addSpacerItem(
            QSpacerItem(20, 20, QSizePolicy.Minimum, QSizePolicy.Expanding)
        )

        # Navigation buttons
        nav_layout = QHBoxLayout()
        nav_layout.setSpacing(16)

        self.back_btn = BlockOSButton(_("ZURÜCK"), primary=False)
        self.back_btn.setFixedWidth(160)

        self.finish_btn = BlockOSButton(_("FERTIGSTELLEN"), primary=True)
        self.finish_btn.setFixedWidth(200)

        nav_layout.addStretch()
        nav_layout.addWidget(self.back_btn)
        nav_layout.addWidget(self.finish_btn)
        nav_layout.addStretch()

        layout.addLayout(nav_layout)

    def _create_app_card(self, icon: str, name: str, desc: str) -> QFrame:
        card = QFrame()
        card.setFixedSize(200, 100)
        card.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['stone_dark']};
                border: 2px solid {COLORS['stone_base']};
                border-radius: 8px;
            }}
        """)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 12, 16, 12)
        card_layout.setSpacing(4)

        icon_label = QLabel(icon)
        icon_label.setFont(get_font(24))
        icon_label.setAlignment(Qt.AlignCenter)
        card_layout.addWidget(icon_label)

        name_label = QLabel(name)
        name_label.setFont(get_font(9, True))
        name_label.setStyleSheet(f"color: {COLORS['gold_base']};")
        name_label.setAlignment(Qt.AlignCenter)
        card_layout.addWidget(name_label)

        desc_label = QLabel(desc)
        desc_label.setFont(get_font(7))
        desc_label.setStyleSheet(f"color: {COLORS['stone_light']};")
        desc_label.setAlignment(Qt.AlignCenter)
        desc_label.setWordWrap(True)
        card_layout.addWidget(desc_label)

        return card

    def validate(self) -> bool:
        return True

    def save(self):
        pass

    def on_show(self):
        pass


class CompletePage(PageWidget):
    """Page 8: Setup complete."""

    def __init__(self, config: WelcomeConfig, parent=None):
        super().__init__(config, parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(60, 60, 60, 60)
        layout.setSpacing(24)

        layout.addSpacerItem(
            QSpacerItem(20, 60, QSizePolicy.Minimum, QSizePolicy.Expanding)
        )

        # Success icon
        icon_label = QLabel("✅")
        icon_label.setFont(get_font(64))
        icon_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(icon_label)

        # Title
        title = QLabel(_("ALLES FERTIG!"))
        title.setFont(get_font(20, True))
        title.setStyleSheet(f"color: {COLORS['grass_light']};")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # Description
        kid_name = self.config.kid_name
        desc = QLabel(_(
            f"{kid_name} kann jetzt loslegen!\n\n"
            "Die Hotbar am unteren Bildschirmrand\n"
            "zeigt alle Apps. Drücke E für das\n"
            "volle Inventar.\n\n"
            "Eltern-Einstellungen: Slot 9 (PIN)."
        ))
        desc.setFont(get_font(10))
        desc.setStyleSheet(f"color: {COLORS['stone_light']};")
        desc.setAlignment(Qt.AlignCenter)
        desc.setWordWrap(True)
        layout.addWidget(desc)

        layout.addSpacerItem(
            QSpacerItem(20, 60, QSizePolicy.Minimum, QSizePolicy.Expanding)
        )

        # Start button
        self.start_btn = BlockOSButton(_("BLOCKOS STARTEN"), primary=True)
        self.start_btn.setFixedWidth(280)
        layout.addWidget(self.start_btn, alignment=Qt.AlignCenter)

    def validate(self) -> bool:
        return True

    def save(self):
        self.config.save()
        # Apply settings to system services via pkexec (requires root)
        try:
            import subprocess
            result = subprocess.run(
                ["pkexec", "/usr/bin/blockos-welcome-integrate"],
                capture_output=True,
                text=True,
                timeout=30
            )
            if result.returncode != 0:
                print(f"Integration failed: {result.stderr}")
            else:
                print("Integration completed successfully")
        except subprocess.TimeoutExpired:
            print("Integration timed out")
        except Exception as e:
            print(f"Integration warning: {e}")

    def on_show(self):
        pass


class WelcomeWindow(QMainWindow):
    """Main welcome wizard window."""

    def __init__(self, config: WelcomeConfig):
        super().__init__()
        self.config = config
        self.current_page = 0
        self.pages = []
        self._setup_ui()
        self._create_pages()
        self._connect_signals()
        self._show_page(0)

    def _setup_ui(self):
        self.setWindowTitle(_("BlockOS Willkommen"))
        self.setFixedSize(800, 600)
        self.setStyleSheet(f"background-color: {COLORS['stone_darker']};")

        # Central widget
        central = QWidget()
        self.setCentralWidget(central)

        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Stacked widget for pages
        self.stack = QStackedWidget()
        layout.addWidget(self.stack)

    def _create_pages(self):
        page_classes = [
            WelcomePage,
            ParentPinPage,
            KidNamePage,
            ScreenTimePage,
            RewardsPage,
            MinecraftPage,
            AppTourPage,
            CompletePage,
        ]

        for page_class in page_classes:
            page = page_class(self.config)
            self.pages.append(page)
            self.stack.addWidget(page)

    def _connect_signals(self):
        for i, page in enumerate(self.pages):
            if hasattr(page, 'next_btn'):
                page.next_btn.clicked.connect(
                    lambda checked, idx=i: self._next_page(idx)
                )
            if hasattr(page, 'back_btn'):
                page.back_btn.clicked.connect(
                    lambda checked, idx=i: self._prev_page(idx)
                )
            if hasattr(page, 'finish_btn'):
                page.finish_btn.clicked.connect(self._finish)
            if hasattr(page, 'start_btn'):
                page.start_btn.clicked.connect(self._finish)
            if hasattr(page, 'continue_btn'):
                page.continue_btn.clicked.connect(
                    lambda checked, idx=i: self._next_page(idx)
                )

    def _show_page(self, index: int):
        if 0 <= index < len(self.pages):
            self.current_page = index
            self.stack.setCurrentIndex(index)
            self.pages[index].on_show()

    def _next_page(self, from_index: int):
        page = self.pages[from_index]
        if page.validate():
            page.save()
            self._show_page(from_index + 1)
        else:
            # Shake animation or show error
            pass

    def _prev_page(self, from_index: int):
        if from_index > 0:
            self._show_page(from_index - 1)

    def _finish(self):
        # Save final page
        self.pages[self.current_page].save()
        self.close()

    def closeEvent(self, event):
        # Ensure config is saved on close
        self.config.save()
        super().closeEvent(event)