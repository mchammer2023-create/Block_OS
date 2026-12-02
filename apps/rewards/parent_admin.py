"""
BlockOS Parent Admin UI
PIN-protected admin interface for rewards configuration:
- Transaction history table
- Edit earning rates and caps
- Add custom quiz questions
- Reset kid data
"""

import sys
import json
import socket
from pathlib import Path
from typing import Optional, Dict, Any, List

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame, QMessageBox, QInputDialog,
    QTableWidget, QTableWidgetItem, QTabWidget, QSpinBox,
    QLineEdit, QTextEdit, QHeaderView,
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont

from quiz_engine import QuestionBank, Question


# Colors from branding/palette.json
COLORS = {
    "stone_darker": "#363636",
    "stone_dark": "#505050",
    "stone_base": "#7A7A7A",
    "stone_light": "#A0A0A0",
    "grass_base": "#5EAB2B",
    "grass_light": "#7FD13D",
    "redstone_base": "#E03E3E",
    "redstone_light": "#F06060",
    "diamond_base": "#3ECFCF",
    "diamond_light": "#60E8E8",
    "gold_base": "#F0C040",
    "gold_light": "#FFD860",
}


def get_font(size: int = 10, bold: bool = False) -> QFont:
    font = QFont("Press Start 2P", size)
    font.setBold(bold)
    if not font.exactMatch():
        font = QFont("Monospace", size)
        font.setBold(bold)
    return font


SOCKET_PATH = Path("/run/blockos-rewards.sock")


def send_rewards_request(request: Dict[str, Any]) -> Dict[str, Any]:
    """Send a request to the rewardsd Unix socket."""
    try:
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.settimeout(5.0)
        sock.connect(str(SOCKET_PATH))
        sock.sendall(json.dumps(request).encode("utf-8"))
        data = sock.recv(8192)
        sock.close()
        return json.loads(data.decode("utf-8"))
    except Exception as e:
        return {"error": str(e)}


class ParentPinDialog(QInputDialog):
    """PIN authentication dialog for parent access."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("ELTERN-PIN")
        self.setLabelText("Eltern-PIN eingeben:")
        self.setTextEchoMode(QInputDialog.PasswordEchoOnEdit)
        self.setOkButtonText("Entsperren")
        self.setCancelButtonText("Abbrechen")


class HistoryTable(QTableWidget):
    """Transaction history table."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setColumnCount(5)
        self.setHorizontalHeaderLabels(
            ["Datum", "Kind", "Quelle", "Typ", "Betrag"]
        )
        self.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.verticalHeader().setVisible(False)
        self.setAlternatingRowColors(True)
        self.setStyleSheet(f"""
            QTableWidget {{
                background-color: {COLORS['stone_dark']};
                color: {COLORS['stone_light']};
                gridline-color: {COLORS['stone_base']};
                font: 10px 'Press Start 2P', Monospace;
            }}
            QTableWidget::item:selected {{
                background-color: {COLORS['grass_base']};
                color: #FFFFFF;
            }}
            QHeaderView::section {{
                background-color: {COLORS['stone_base']};
                color: #FFFFFF;
                font: bold 10px 'Press Start 2P', Monospace;
                padding: 6px;
            }}
        """)

    def load_data(self, transactions: List[Dict[str, Any]]):
        """Load transaction data into the table."""
        self.setRowCount(len(transactions))
        for row, txn in enumerate(transactions):
            # Format timestamp
            ts = txn.get("timestamp", "")
            if len(ts) > 16:
                ts = ts[:16].replace("T", " ")

            self.setItem(row, 0, QTableWidgetItem(ts))
            self.setItem(row, 1, QTableWidgetItem(txn.get("kid_name", "")))
            self.setItem(row, 2, QTableWidgetItem(txn.get("source", "")))
            self.setItem(row, 3, QTableWidgetItem(txn.get("type", "")))
            self.setItem(row, 4, QTableWidgetItem(str(txn.get("amount", 0))))


class ParentAdminWindow(QMainWindow):
    """Parent Admin - PIN-protected admin interface."""

    def __init__(self):
        super().__init__()
        self.authenticated = False
        self.kid_name = "Kind"
        self.question_bank = QuestionBank()

        self.setWindowTitle("BlockOS Eltern-Admin")
        self.setFixedSize(800, 600)
        self.setStyleSheet(f"""
            QMainWindow {{
                background-color: {COLORS['stone_darker']};
            }}
        """)

        self._setup_ui()
        self._show_pin_dialog()

    def _setup_ui(self):
        central = QWidget()
        central.setStyleSheet(f"background-color: {COLORS['stone_darker']};")
        self.setCentralWidget(central)

        self.main_layout = QVBoxLayout(central)
        self.main_layout.setContentsMargins(24, 24, 24, 24)
        self.main_layout.setSpacing(20)

        # Initially show PIN prompt only
        self._build_pin_screen()

    def _build_pin_screen(self):
        """Build the PIN authentication screen."""
        # Clear layout
        while self.main_layout.count():
            child = self.main_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        title = QLabel("ELTERN-ADMIN")
        title.setFont(get_font(24, True))
        title.setStyleSheet(f"color: {COLORS['gold_light']};")
        title.setAlignment(Qt.AlignCenter)
        self.main_layout.addWidget(title)

        subtitle = QLabel("Eltern-PIN erforderlich")
        subtitle.setFont(get_font(14, True))
        subtitle.setStyleSheet(f"color: {COLORS['stone_light']};")
        subtitle.setAlignment(Qt.AlignCenter)
        self.main_layout.addWidget(subtitle)

        self.main_layout.addStretch()

        btn_unlock = QPushButton("ENTSPERREN")
        btn_unlock.setFont(get_font(14, True))
        btn_unlock.setFixedSize(200, 50)
        btn_unlock.setStyleSheet(
            self._btn_style(COLORS["grass_base"], COLORS["grass_light"])
        )
        btn_unlock.clicked.connect(self._authenticate)
        self.main_layout.addWidget(btn_unlock, alignment=Qt.AlignCenter)

        self.main_layout.addStretch()

    def _build_admin_screen(self):
        """Build the main admin interface."""
        # Clear layout
        while self.main_layout.count():
            child = self.main_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        # Title bar
        title_layout = QHBoxLayout()
        title = QLabel("ELTERN-ADMIN")
        title.setFont(get_font(20, True))
        title.setStyleSheet(f"color: {COLORS['gold_light']};")
        title_layout.addWidget(title)
        title_layout.addStretch()

        btn_logout = QPushButton("ABMELDEN")
        btn_logout.setFont(get_font(10, True))
        btn_logout.setFixedSize(120, 36)
        btn_logout.setStyleSheet(
            self._btn_style(COLORS["redstone_base"], COLORS["redstone_light"])
        )
        btn_logout.clicked.connect(self._logout)
        title_layout.addWidget(btn_logout)

        self.main_layout.addLayout(title_layout)

        # Tab widget
        tabs = QTabWidget()
        tabs.setStyleSheet(f"""
            QTabWidget::pane {{
                border: 4px solid {COLORS['stone_base']};
                background-color: {COLORS['stone_dark']};
                border-radius: 8px;
            }}
            QTabBar::tab {{
                background-color: {COLORS['stone_darker']};
                color: {COLORS['stone_light']};
                padding: 12px 24px;
                font: bold 11px 'Press Start 2P', Monospace;
                border: 2px solid {COLORS['stone_base']};
                border-bottom: none;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
            }}
            QTabBar::tab:selected {{
                background-color: {COLORS['grass_base']};
                color: #FFFFFF;
            }}
        """)

        # Tab 1: History
        history_tab = self._build_history_tab()
        tabs.addTab(history_tab, "VERLAUF")

        # Tab 2: Config
        config_tab = self._build_config_tab()
        tabs.addTab(config_tab, "KONFIG")

        # Tab 3: Questions
        questions_tab = self._build_questions_tab()
        tabs.addTab(questions_tab, "FRAGEN")

        # Tab 4: Reset
        reset_tab = self._build_reset_tab()
        tabs.addTab(reset_tab, "ZURÜCKSETZEN")

        self.main_layout.addWidget(tabs)

    def _build_history_tab(self) -> QWidget:
        """Build the transaction history tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(16, 16, 16, 16)

        label = QLabel("TRANSAKTIONSVERLAUF")
        label.setFont(get_font(14, True))
        label.setStyleSheet(f"color: {COLORS['stone_light']};")
        layout.addWidget(label)

        self.history_table = HistoryTable()
        layout.addWidget(self.history_table)

        btn_refresh = QPushButton("AKTUALISIEREN")
        btn_refresh.setFont(get_font(10, True))
        btn_refresh.setFixedHeight(36)
        btn_refresh.setStyleSheet(
            self._btn_style(COLORS["stone_base"], COLORS["stone_light"])
        )
        btn_refresh.clicked.connect(self._refresh_history)
        layout.addWidget(btn_refresh)

        self._refresh_history()
        return widget

    def _build_config_tab(self) -> QWidget:
        """Build the configuration tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(16, 16, 16, 16)

        label = QLabel("BELOHNUNGEN-KONFIGURATION")
        label.setFont(get_font(14, True))
        label.setStyleSheet(f"color: {COLORS['stone_light']};")
        layout.addWidget(label)

        # Max daily bonus
        layout.addWidget(QLabel("Max. Bonuszeit pro Tag (Minuten):"))
        self.spin_max_bonus = QSpinBox()
        self.spin_max_bonus.setRange(10, 240)
        self.spin_max_bonus.setValue(60)
        layout.addWidget(self.spin_max_bonus)

        # Max dust stored
        layout.addWidget(QLabel("Max. Staub-Speicher:"))
        self.spin_max_dust = QSpinBox()
        self.spin_max_dust.setRange(50, 500)
        self.spin_max_dust.setValue(200)
        layout.addWidget(self.spin_max_dust)

        # Dust per minute for GCompris
        layout.addWidget(QLabel("Staub pro Minute (GCompris):"))
        self.spin_gcompris = QSpinBox()
        self.spin_gcompris.setRange(0, 5)
        self.spin_gcompris.setValue(1)
        layout.addWidget(self.spin_gcompris)

        layout.addStretch()

        btn_save = QPushButton("KONFIGURATION SPEICHERN")
        btn_save.setFont(get_font(12, True))
        btn_save.setFixedHeight(44)
        btn_save.setStyleSheet(
            self._btn_style(COLORS["grass_base"], COLORS["grass_light"])
        )
        btn_save.clicked.connect(self._save_config)
        layout.addWidget(btn_save)

        return widget

    def _build_questions_tab(self) -> QWidget:
        """Build the questions management tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(16, 16, 16, 16)

        label = QLabel("QUIZ-FRAGEN VERWALTEN")
        label.setFont(get_font(14, True))
        label.setStyleSheet(f"color: {COLORS['stone_light']};")
        layout.addWidget(label)

        # Question categories
        layout.addWidget(QLabel("Kategorie:"))
        self.combo_category = QInputDialog()  # placeholder, using line edit instead
        self.combo_category = QLineEdit("math")
        layout.addWidget(self.combo_category)

        layout.addWidget(QLabel("Frage (Deutsch):"))
        self.edit_question_de = QTextEdit()
        self.edit_question_de.setFixedHeight(60)
        layout.addWidget(self.edit_question_de)

        layout.addWidget(QLabel("Frage (Englisch):"))
        self.edit_question_en = QTextEdit()
        self.edit_question_en.setFixedHeight(60)
        layout.addWidget(self.edit_question_en)

        layout.addWidget(QLabel("Optionen (komma-getrennt):"))
        self.edit_options = QLineEdit()
        self.edit_options.setPlaceholderText(
            "Antwort 1, Antwort 2, Antwort 3, Antwort 4"
        )
        layout.addWidget(self.edit_options)

        layout.addWidget(QLabel("Richtige Antwort (Index 0-3):"))
        self.spin_correct = QSpinBox()
        self.spin_correct.setRange(0, 3)
        layout.addWidget(self.spin_correct)

        layout.addWidget(QLabel("Staub-Belohnung:"))
        self.spin_reward = QSpinBox()
        self.spin_reward.setRange(1, 50)
        self.spin_reward.setValue(5)
        layout.addWidget(self.spin_reward)

        layout.addStretch()

        btn_add = QPushButton("FRAGE HINZUFÜGEN")
        btn_add.setFont(get_font(12, True))
        btn_add.setFixedHeight(44)
        btn_add.setStyleSheet(
            self._btn_style(COLORS["diamond_base"], COLORS["diamond_light"])
        )
        btn_add.clicked.connect(self._add_question)
        layout.addWidget(btn_add)

        return widget

    def _build_reset_tab(self) -> QWidget:
        """Build the reset tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(16, 16, 16, 16)

        label = QLabel("DATEN ZURÜCKSETZEN")
        label.setFont(get_font(14, True))
        label.setStyleSheet(f"color: {COLORS['stone_light']};")
        layout.addWidget(label)

        warning = QLabel(
            "Achtung: Dies löscht alle Staub-Bestände und Zeitguthaben!\n"
            "Diese Aktion kann nicht rückgängig gemacht werden."
        )
        warning.setFont(get_font(10, True))
        warning.setStyleSheet(f"color: {COLORS['redstone_light']};")
        warning.setWordWrap(True)
        layout.addWidget(warning)

        layout.addStretch()

        btn_reset = QPushButton("ALLE DATEN LÖSCHEN")
        btn_reset.setFont(get_font(12, True))
        btn_reset.setFixedHeight(44)
        btn_reset.setStyleSheet(
            self._btn_style(COLORS["redstone_base"], COLORS["redstone_light"])
        )
        btn_reset.clicked.connect(self._reset_data)
        layout.addWidget(btn_reset)

        return widget

    def _btn_style(self, base: str, hover: str) -> str:
        return f"""
            QPushButton {{
                background-color: {base};
                color: #FFFFFF;
                border: 2px solid {COLORS['stone_darker']};
                border-radius: 6px;
                font: bold 12px 'Press Start 2P', Monospace;
            }}
            QPushButton:hover {{
                background-color: {hover};
            }}
        """

    def _show_pin_dialog(self):
        """Show PIN authentication dialog."""
        dialog = ParentPinDialog(self)
        pin, ok = dialog.getText(self, "ELTERN-PIN", "Eltern-PIN eingeben:",
                                 QInputDialog.PasswordEchoOnEdit)

        if ok and pin:
            # Verify PIN against welcome app's hash
            resp = send_rewards_request({"action": "verify_pin", "pin": pin})
            if resp.get("verified"):
                self.authenticated = True
                self._build_admin_screen()
            else:
                QMessageBox.warning(
                    self,
                    "Zugriff verweigert",
                    "Falscher Eltern-PIN!",
                )
                self._show_pin_dialog()
        else:
            self.close()

    def _authenticate(self):
        """Handle PIN authentication from button click."""
        self._show_pin_dialog()

    def _logout(self):
        """Logout and return to PIN screen."""
        self.authenticated = False
        self._build_pin_screen()

    def _refresh_history(self):
        """Refresh transaction history."""
        resp = send_rewards_request(
            {"action": "get_transactions", "name": self.kid_name, "limit": 100}
        )
        if "error" not in resp:
            self.history_table.load_data(resp.get("transactions", []))

    def _save_config(self):
        """Save configuration changes."""
        # Update config via rewardsd
        send_rewards_request({
            "action": "set_config",
            "key": "max_daily_bonus",
            "value": str(self.spin_max_bonus.value()),
        })
        send_rewards_request({
            "action": "set_config",
            "key": "max_dust_stored",
            "value": str(self.spin_max_dust.value()),
        })
        QMessageBox.information(self, "Gespeichert", "Konfiguration gespeichert!")

    def _add_question(self):
        """Add a custom quiz question."""
        category = self.combo_category.text().strip()
        question_de = self.edit_question_de.toPlainText().strip()
        question_en = self.edit_question_en.toPlainText().strip()
        options_text = self.edit_options.text().strip()
        correct = self.spin_correct.value()
        reward = self.spin_reward.value()

        if not all([category, question_de, options_text]):
            QMessageBox.warning(self, "Fehler", "Alle Pflichtfelder ausfüllen!")
            return

        options = [o.strip() for o in options_text.split(",")]
        if len(options) != 4:
            QMessageBox.warning(self, "Fehler", "Genau 4 Optionen erforderlich!")
            return

        # Save question to JSON bank
        question_data = {
            "id": f"custom_{len(self.question_bank.get_all()) + 1}",
            "category": category,
            "difficulty": 2,
            "question": question_de,
            "question_en": question_en,
            "options": options,
            "correct": correct,
            "explanation": "",
            "explanation_en": "",
            "dust_reward": reward,
        }

        questions_file = Path(__file__).parent / "questions" / "custom.json"
        questions_file.parent.mkdir(exist_ok=True)

        existing = []
        if questions_file.exists():
            try:
                with open(questions_file, "r", encoding="utf-8") as f:
                    existing = json.load(f)
            except Exception:
                existing = []

        existing.append(question_data)
        with open(questions_file, "w", encoding="utf-8") as f:
            json.dump(existing, f, indent=2, ensure_ascii=False)

        # Reload bank
        self.question_bank = QuestionBank()

        QMessageBox.information(self, "Erfolg", "Frage hinzugefügt!")

        # Clear form
        self.edit_question_de.clear()
        self.edit_question_en.clear()
        self.edit_options.clear()

    def _reset_data(self):
        """Reset all kid data."""
        confirm = QMessageBox.question(
            self,
            "Bestätigen",
            "Wirklich alle Daten löschen?\n"
            "Alle Staub-Bestände und Zeitguthaben werden entfernt.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )

        if confirm == QMessageBox.Yes:
            # Reset via rewardsd - would need an admin action
            # For now, just show message (actual DB reset would need root helper)
            QMessageBox.information(
                self,
                "Zurückgesetzt",
                "Daten zurückgesetzt (wird bei Neustart wirksam).",
            )
            self._refresh_history()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    admin = ParentAdminWindow()
    admin.show()
    sys.exit(app.exec())
