"""
BlockOS Hotbar Main Window
Block-game style app bar at bottom of screen.
"""

from pathlib import Path
import subprocess
from typing import Optional, Dict, Any, List

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QLabel,
    QFrame, QVBoxLayout, QToolTip, QTabWidget, QScrollArea,
    QGridLayout,
)
from PySide6.QtCore import (
    Qt, QTimer, QPropertyAnimation, QEasingCurve, QPoint, QSize, Signal
)
from PySide6.QtGui import QFont, QPainter, QColor, QEnterEvent, QMouseEvent

from hotbar_config import HotbarConfig, _


# Colors from branding/palette.json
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


def get_font(size: int = 10, bold: bool = False) -> QFont:
    """Get Press Start 2P font with fallback."""
    font = QFont("Press Start 2P", size)
    font.setBold(bold)
    if not font.exactMatch():
        font = QFont("Monospace", size)
        font.setBold(bold)
    return font


class HotbarSlot(QFrame):
    """Single hotbar slot with block-style sprite."""

    clicked = Signal  # type: ignore
    hovered = Signal(int)  # type: ignore

    def __init__(self, index: int, config: Dict[str, Any], parent=None):
        super().__init__(parent)
        self.index = index
        self.config = config
        self.selected = False
        self.is_parent = config.get("category") == "parent"
        self.setFixedSize(config["slot_size"], config["slot_size"])
        self.setCursor(Qt.PointingHandCursor)
        self.setAcceptDrops(True)
        self._setup_style()

    def _setup_style(self):
        """Set up the slot styling."""
        border_color = COLORS["gold_light"] if self.selected else COLORS["stone_base"]
        bg_color = COLORS["stone_dark"] if self.selected else COLORS["stone_darker"]

        self.setStyleSheet(f"""
            QFrame {{
                background-color: {bg_color};
                border: 4px solid {border_color};
                border-radius: 4px;
            }}
            QFrame:hover {{
                border-color: {COLORS["grass_light"]};
                background-color: {COLORS["stone_base"]};
            }}
        """)

    def set_selected(self, selected: bool):
        """Set whether this slot is selected."""
        self.selected = selected
        self._setup_style()
        self.update()

    def paintEvent(self, event):
        """Custom paint to draw block-style sprite."""
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Draw block border (beveled edges)
        w = self.width()
        h = self.height()

        # Top highlight
        painter.setPen(QColor(COLORS["stone_light"]))
        painter.drawLine(2, 2, w - 4, 2)
        painter.drawLine(2, 2, 2, h - 4)

        # Bottom shadow
        painter.setPen(QColor(COLORS["dirt_darker"]))
        painter.drawLine(2, h - 2, w - 4, h - 2)
        painter.drawLine(w - 2, 2, w - 2, h - 2)

        # Draw icon (simple pixel art placeholder)
        icon_name = self.config.get("icon", "unknown")
        self._draw_icon(painter, icon_name)

        # Draw number key (1-9)
        painter.setFont(get_font(8, True))
        painter.setPen(QColor(COLORS["gold_base"]))
        painter.drawText(4, h - 4, str(self.index + 1))

    def _draw_icon(self, painter: QPainter, icon_name: str):
        """Draw a simple pixel-art style icon."""
        cx = self.width() // 2
        cy = self.height() // 2 - 6
        size = 32

        # Icon colors by type
        icon_colors = {
            "minecraft": COLORS["dirt_base"],
            "modrinth": COLORS["diamond_base"],
            "browser": COLORS["gold_base"],
            "youtubekids": COLORS["redstone_base"],
            "writer": COLORS["grass_base"],
            "tuxpaint": COLORS["redstone_light"],
            "gcompris": COLORS["gold_light"],
            "thonny": COLORS["diamond_light"],
            "parent": COLORS["grass_light"],
            "unknown": COLORS["stone_base"],
        }

        color = QColor(icon_colors.get(icon_name, COLORS["stone_base"]))
        lighter = QColor(color)
        lighter.setHsv(
            color.hue(), color.saturation(),
            min(255, color.value() + 40), color.alpha()
        )
        darker = QColor(color)
        darker.setHsv(
            color.hue(), color.saturation(),
            max(0, color.value() - 40), color.alpha()
        )

        # Simple pixel block icon (8x8 grid scaled up)
        pixel_size = 4
        grid = [
            "  ####  ",
            " #    # ",
            "#  ##  #",
            "#  ##  #",
            "#      #",
            " #    # ",
            "  ####  ",
        ]

        start_x = cx - (len(grid[0]) * pixel_size) // 2
        start_y = cy - (len(grid) * pixel_size) // 2

        for row, line in enumerate(grid):
            for col, ch in enumerate(line):
                if ch == "#":
                    painter.fillRect(
                        start_x + col * pixel_size,
                        start_y + row * pixel_size,
                        pixel_size - 1,
                        pixel_size - 1,
                        darker if row > 3 else lighter
                    )

    def enterEvent(self, event: QEnterEvent):
        self.hovered.emit(self.index)
        QToolTip.showText(
            self.mapToGlobal(self.rect().center()),
            self.config.get("name", f"Slot {self.index + 1}"),
            self,
        )
        super().enterEvent(event)

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


class HotbarCounter(QFrame):
    """Redstone dust counter and time-left display."""

    def __init__(self, config: HotbarConfig, parent=None):
        super().__init__(parent)
        self.config = config
        self.dust = 0
        self.time_left = 0
        self.setFixedWidth(140)
        self._setup_ui()

    def _setup_ui(self):
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['stone_dark']};
                border: 4px solid {COLORS['stone_base']};
                border-radius: 4px;
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(4)

        # Dust counter
        dust_layout = QHBoxLayout()
        dust_label = QLabel("⛏️")
        dust_label.setFont(get_font(20))
        dust_label.setFixedWidth(28)

        self.dust_value = QLabel("0")
        self.dust_value.setFont(get_font(16, True))
        self.dust_value.setStyleSheet(f"color: {COLORS['redstone_light']};")

        dust_layout.addWidget(dust_label)
        dust_layout.addWidget(self.dust_value)
        dust_layout.addStretch()
        layout.addLayout(dust_layout)

        # Dust label
        dust_text = QLabel(_("STAUB"))
        dust_text.setFont(get_font(8, True))
        dust_text.setStyleSheet(f"color: {COLORS['stone_light']};")
        dust_text.setAlignment(Qt.AlignCenter)
        layout.addWidget(dust_text)

        # Time left
        time_layout = QHBoxLayout()
        time_label = QLabel("⏰")
        time_label.setFont(get_font(20))
        time_label.setFixedWidth(28)

        self.time_value = QLabel("0 Min")
        self.time_value.setFont(get_font(14, True))
        self.time_value.setStyleSheet(f"color: {COLORS['grass_light']};")

        time_layout.addWidget(time_label)
        time_layout.addWidget(self.time_value)
        time_layout.addStretch()
        layout.addLayout(time_layout)

        # Time label
        time_text = QLabel(_("ZEIT"))
        time_text.setFont(get_font(8, True))
        time_text.setStyleSheet(f"color: {COLORS['stone_light']};")
        time_text.setAlignment(Qt.AlignCenter)
        layout.addWidget(time_text)

    def set_dust(self, amount: int):
        """Update dust counter."""
        self.dust = amount
        self.dust_value.setText(str(amount))

    def set_time_left(self, minutes: int):
        """Update time left display."""
        self.time_left = minutes
        self.time_value.setText(f"{minutes} Min")


# Category display names (German first, English via gettext)
CATEGORY_LABELS = {
    "learn": _("LERNEN"),
    "create": _("ERSTELLEN"),
    "play": _("SPIELEN"),
    "code": _("PROGRAMMIEREN"),
    "internet": _("INTERNET"),
    "parent": _("ELTERN"),
    "empty": _("LEER"),
}


class InventoryWindow(QMainWindow):
    """Full-screen inventory grid of all kid-safe apps, with category tabs."""

    def __init__(self, slots: List[Dict[str, Any]], parent=None):
        super().__init__(parent)
        self.slots = slots
        self.setWindowTitle(_("INVENTAR"))
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self._setup_ui()

    def _setup_ui(self):
        screen = QApplication.primaryScreen().geometry()
        self.setGeometry(screen)

        central = QWidget()
        central.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setCentralWidget(central)

        layout = QVBoxLayout(central)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(20)

        # Title
        title = QLabel(_("INVENTAR"))
        title.setFont(get_font(20, True))
        title.setStyleSheet(f"color: {COLORS['gold_light']};")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # Category tabs
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet(f"""
            QTabWidget::pane {{
                border: 4px solid {COLORS['stone_base']};
                background-color: {COLORS['stone_dark']};
                border-radius: 8px;
            }}
            QTabBar::tab {{
                background-color: {COLORS['stone_darker']};
                color: {COLORS['stone_light']};
                padding: 12px 24px;
                font: bold 12px 'Press Start 2P', Monospace;
                border: 2px solid {COLORS['stone_base']};
                border-bottom: none;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                min-width: 100px;
            }}
            QTabBar::tab:selected {{
                background-color: {COLORS['grass_base']};
                color: {COLORS['text-primary']};
                border-color: {COLORS['grass_light']};
            }}
        """)

        # Group slots by category
        by_category: Dict[str, List[Dict[str, Any]]] = {}
        for slot in self.slots:
            cat = slot.get("category", "empty")
            by_category.setdefault(cat, []).append(slot)

        # Category order
        category_order = [
            "play", "learn", "create", "code",
            "internet", "parent", "empty",
        ]

        for cat in category_order:
            if cat not in by_category:
                continue
            tab_label = CATEGORY_LABELS.get(cat, cat.upper())
            tab_widget = self._build_category_tab(by_category[cat])
            scroll = QScrollArea()
            scroll.setWidget(tab_widget)
            scroll.setWidgetResizable(True)
            scroll.setStyleSheet(
                f"QScrollArea {{ border: none; background: transparent; }}"
            )
            self.tabs.addTab(scroll, tab_label)

        layout.addWidget(self.tabs)

        # Close hint
        hint = QLabel(_("ESC zum Schließen"))
        hint.setFont(get_font(10, True))
        hint.setStyleSheet(f"color: {COLORS['stone_light']};")
        hint.setAlignment(Qt.AlignCenter)
        layout.addWidget(hint)

    def _build_category_tab(self, apps: List[Dict[str, Any]]) -> QWidget:
        """Build a grid of app slots for a category."""
        widget = QWidget()
        widget.setAttribute(Qt.WA_TranslucentBackground, True)
        layout = QGridLayout(widget)
        layout.setSpacing(24)

        cols = 5
        for i, slot in enumerate(apps):
            row = i // cols
            col = i % cols

            slot_config = dict(slot)
            slot_config["slot_size"] = 80
            slot_config["slot_spacing"] = 16

            slot_widget = HotbarSlot(len(self.slots) + i, slot_config, self)
            slot_widget.setFixedSize(80, 80)
            slot_widget.clicked.connect(
                lambda checked=False, s=slot: self._launch_from_inventory(s)
            )
            layout.addWidget(slot_widget, row, col)

        return widget

    def _launch_from_inventory(self, slot: Dict[str, Any]):
        """Launch an app from the inventory."""
        desktop_id = slot.get("desktop_id", "")
        if not desktop_id:
            return

        if slot.get("category") == "parent":
            self.close()
            from PySide6.QtWidgets import QInputDialog
            pin, ok = QInputDialog.getText(
                self,
                _("ELTERN-PIN"),
                _("PIN eingeben:"),
                QInputDialog.PasswordEchoOnEdit,
            )
            if ok and pin:
                from welcome_integrate import verify_parent_pin
                if verify_parent_pin(pin):
                    subprocess.Popen(
                        ["blockos-welcome"], start_new_session=True
                    )
            return

        try:
            desktop_path = Path("/usr/share/applications") / desktop_id
            if not desktop_path.exists():
                desktop_path = Path.home() / ".local/share/applications" / desktop_id

            if desktop_path.exists():
                subprocess.Popen(
                    ["gio", "launch", str(desktop_path)], start_new_session=True
                )
            else:
                subprocess.Popen(
                    [desktop_id.replace(".desktop", "")], start_new_session=True
                )
        except Exception as e:
            print(f"Failed to launch {desktop_id}: {e}")

        self.close()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Escape, Qt.Key_E):
            self.close()
        super().keyPressEvent(event)


class HotbarWindow(QMainWindow):
    """Main hotbar window - bottom of screen app bar."""

    def __init__(self):
        super().__init__()
        self.config = HotbarConfig()
        self.slots: List[HotbarSlot] = []
        self.selected_index = 0
        self.counter: Optional[HotbarCounter] = None

        # Auto-hide state
        self.hidden = False
        self.hide_timer: Optional[QTimer] = None

        self._setup_window()
        self._setup_ui()
        self._load_desktop_apps()
        self._start_counter_updates()

    def _setup_window(self):
        """Configure window properties."""
        self.setWindowTitle("BlockOS Hotbar")
        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)

        # Position at bottom of screen
        screen = QApplication.primaryScreen().geometry()
        bar_height = self.config.bar_height
        slot_size = self.config.slot_size
        slot_spacing = self.config.slot_spacing

        # Calculate bar width (9 slots + spacing + counter)
        num_slots = 9
        bar_width = (
            (num_slots * slot_size) + ((num_slots + 1) * slot_spacing) + 200
        )  # + counter

        x = (screen.width() - bar_width) // 2
        y = screen.height() - bar_height - 20

        self.setGeometry(x, y, bar_width, bar_height)

    def _setup_ui(self):
        """Build the hotbar UI."""
        central = QWidget()
        central.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setCentralWidget(central)

        layout = QHBoxLayout(central)
        layout.setContentsMargins(
            self.config.slot_spacing,
            self.config.slot_spacing,
            self.config.slot_spacing,
            self.config.slot_spacing,
        )
        layout.setSpacing(self.config.slot_spacing)

        # Create 9 slots
        slots = self.config.get_slots()
        for i in range(9):
            slot_config = slots[i] if i < len(slots) else {
                "name": f"Slot {i+1}",
                "icon": "unknown",
                "desktop_id": "",
                "category": "empty",
            }
            slot_config["slot_size"] = self.config.slot_size
            slot_config["slot_spacing"] = self.config.slot_spacing

            slot = HotbarSlot(i, slot_config, self)
            slot.clicked.connect(self._on_slot_clicked)
            slot.hovered.connect(self._on_slot_hovered)
            self.slots.append(slot)
            layout.addWidget(slot)

        layout.addStretch()

        # Counter on the right
        if self.config.show_counter:
            self.counter = HotbarCounter(self.config, self)
            layout.addWidget(self.counter)

        # Set selected slot
        self._update_selection(self.selected_index)

    def _load_desktop_apps(self):
        """Load .desktop entries for slot apps."""
        # This is used by T6.2 for launching
        pass

    def _start_counter_updates(self):
        """Start periodic counter updates from rewards service."""
        self._update_counter()
        self._counter_timer = QTimer(self)
        self._counter_timer.timeout.connect(self._update_counter)
        self._counter_timer.start(5000)  # Update every 5 seconds

    def _update_counter(self):
        """Read dust and time from rewards service / config."""
        try:
            import json
            rewards_db = Path("/var/lib/blockos/rewards.db")
            if rewards_db.exists():
                # Try to read from SQLite
                import sqlite3
                conn = sqlite3.connect(str(rewards_db))
                cursor = conn.cursor()
                try:
                    cursor.execute(
                        "SELECT dust FROM kids WHERE name=?",
                        (self.config.kid_name,),
                    )
                    row = cursor.fetchone()
                    if row:
                        self.counter.set_dust(row[0])
                    cursor.execute(
                        "SELECT time_left FROM kids WHERE name=?",
                        (self.config.kid_name,),
                    )
                    row = cursor.fetchone()
                    if row:
                        self.counter.set_time_left(row[0])
                except Exception:
                    pass
                conn.close()
        except Exception:
            pass

    def _update_selection(self, index: int):
        """Update selected slot visual state."""
        self.selected_index = index
        for i, slot in enumerate(self.slots):
            slot.set_selected(i == index)

    def _on_slot_hovered(self, index: int):
        """Handle slot hover."""
        # Visual feedback only, selection happens on click
        pass

    def _on_slot_clicked(self):
        """Handle slot click - launch the app."""
        sender = self.sender()
        if isinstance(sender, HotbarSlot):
            self._update_selection(sender.index)
            self._launch_slot(sender.index)

    def _launch_slot(self, index: int):
        """Launch the app configured for a slot."""
        slots = self.config.get_slots()
        if index >= len(slots):
            return

        slot = slots[index]
        desktop_id = slot.get("desktop_id", "")

        if not desktop_id:
            return

        # Special handling for Parent slot
        if slot.get("category") == "parent":
            self._show_parent_auth()
            return

        # Launch via desktop entry
        try:
            desktop_path = Path("/usr/share/applications") / desktop_id
            if not desktop_path.exists():
                desktop_path = Path.home() / ".local/share/applications" / desktop_id

            if desktop_path.exists():
                subprocess.Popen(
                    ["gio", "launch", str(desktop_path)], start_new_session=True
                )
            else:
                # Fallback: try command directly
                subprocess.Popen(
                    [desktop_id.replace(".desktop", "")], start_new_session=True
                )
        except Exception as e:
            print(f"Failed to launch {desktop_id}: {e}")

    def _show_parent_auth(self):
        """Show PIN dialog for parent slot."""
        from PySide6.QtWidgets import QInputDialog

        pin, ok = QInputDialog.getText(
            self,
            _("ELTERN-PIN"),
            _("PIN eingeben:"),
            QInputDialog.PasswordEchoOnEdit,
        )

        if ok and pin:
            # Verify PIN
            from welcome_integrate import verify_parent_pin
            if verify_parent_pin(pin):
                self._open_parent_menu()
            else:
                from PySide6.QtWidgets import QMessageBox
                QMessageBox.warning(
                    self,
                    _("FEHLER"),
                    _("Falsche PIN!"),
                )

    def _open_parent_menu(self):
        """Open parent settings menu."""
        subprocess.Popen(
            ["blockos-welcome"], start_new_session=True
        )

    # ============================================================
    # Keyboard handling
    # ============================================================
    def keyPressEvent(self, event):
        key = event.key()

        # Keys 1-9 select slots
        if Qt.Key_1 <= key <= Qt.Key_9:
            index = key - Qt.Key_1
            if index < len(self.slots):
                self._update_selection(index)
                self._launch_slot(index)
        elif key == Qt.Key_Return or key == Qt.Key_Enter:
            # Launch currently selected slot
            self._launch_slot(self.selected_index)
        elif key == Qt.Key_E:
            # Open inventory (full-screen app grid) - T6.3
            self._open_inventory()
        elif key == Qt.Key_Escape:
            # Close hotbar (minimize to bottom edge)
            self._hide_bar()

        super().keyPressEvent(event)

    def wheelEvent(self, event):
        """Mouse wheel cycles through slots."""
        delta = event.angleDelta().y()
        if delta > 0:
            # Scroll up - previous slot
            self.selected_index = (self.selected_index - 1) % len(self.slots)
        else:
            # Scroll down - next slot
            self.selected_index = (self.selected_index + 1) % len(self.slots)

        self._update_selection(self.selected_index)
        # Auto-launch on wheel? No, just highlight.
        # self._launch_slot(self.selected_index)

        super().wheelEvent(event)

    def _open_inventory(self):
        """Open full-screen inventory grid (T6.3)."""
        slots = self.config.get_slots()
        self.inventory = InventoryWindow(slots, self)
        self.inventory.show()

    def _hide_bar(self):
        """Auto-hide the bar (slide down)."""
        if self.hidden:
            return
        self.hidden = True

        screen = QApplication.primaryScreen().geometry()
        self.hide_timer = QTimer(self)
        self.hide_timer.setSingleShot(True)
        self.hide_timer.timeout.connect(self._do_hide)
        self.hide_timer.start(500)

    def _do_hide(self):
        """Actually hide the bar."""
        screen = QApplication.primaryScreen().geometry()
        y = screen.height()
        anim = QPropertyAnimation(self, b"pos")
        anim.setDuration(300)
        anim.setStartValue(self.pos())
        anim.setEndValue(QPoint(self.x(), y))
        anim.setEasingCurve(QEasingCurve.InQuad)
        anim.finished.connect(self.hide)
        anim.start()

    def showEvent(self, event):
        """Re-show bar when needed."""
        self.hidden = False
        super().showEvent(event)

    def enterEvent(self, event: QEnterEvent):
        """Mouse entering - show bar if hidden."""
        if self.hidden:
            self.show()
            self.hidden = False
        super().enterEvent(event)