"""
BlockOS Redstone Shop UI
Qt window showing dust balance, earnings, convert-to-time, and quiz launcher.
"""

import sys
import json
import socket
from pathlib import Path
from typing import Optional, Dict, Any

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame, QMessageBox, QInputDialog,
)
from PySide6.QtCore import Qt, QTimer, QSize
from PySide6.QtGui import QFont

from quiz_engine import QuestionBank, QuizSession


# Colors from branding/palette.json
COLORS = {
    "stone_darker": "#363636",
    "stone_dark": "#505050",
    "stone_base": "#7A7A7A",
    "stone_light": "#A0A0A0",
    "grass_base": "#5EAB2B",
    "grass_light": "#7FD13D",
    "grass_dark": "#4A8722",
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
        data = sock.recv(4096)
        sock.close()
        return json.loads(data.decode("utf-8"))
    except Exception as e:
        return {"error": str(e)}


class DustCounter(QFrame):
    """Big dust counter display."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(200, 120)
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['stone_dark']};
                border: 4px solid {COLORS['stone_base']};
                border-radius: 8px;
            }}
        """)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(8)

        icon = QLabel("⛏️")
        icon.setFont(get_font(32))
        icon.setAlignment(Qt.AlignCenter)
        layout.addWidget(icon)

        self.value = QLabel("0")
        self.value.setFont(get_font(36, True))
        self.value.setStyleSheet(f"color: {COLORS['redstone_light']};")
        self.value.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.value)

        label = QLabel("REDSTONE STAUB")
        label.setFont(get_font(10, True))
        label.setStyleSheet(f"color: {COLORS['stone_light']};")
        label.setAlignment(Qt.AlignCenter)
        layout.addWidget(label)

    def set_dust(self, amount: int):
        self.value.setText(str(amount))


class TimeLeftDisplay(QFrame):
    """Time left display."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(200, 120)
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['stone_dark']};
                border: 4px solid {COLORS['stone_base']};
                border-radius: 8px;
            }}
        """)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(8)

        icon = QLabel("⏰")
        icon.setFont(get_font(32))
        icon.setAlignment(Qt.AlignCenter)
        layout.addWidget(icon)

        self.value = QLabel("0 Min")
        self.value.setFont(get_font(24, True))
        self.value.setStyleSheet(f"color: {COLORS['grass_light']};")
        self.value.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.value)

        label = QLabel("BONUS-ZEIT")
        label.setFont(get_font(10, True))
        label.setStyleSheet(f"color: {COLORS['stone_light']};")
        label.setAlignment(Qt.AlignCenter)
        layout.addWidget(label)

    def set_time(self, minutes: int):
        self.value.setText(f"{minutes} Min")


class RedstoneShopWindow(QMainWindow):
    """Redstone Shop - dust balance, convert to time, quiz launcher."""

    def __init__(self, kid_name: str = "Kind"):
        super().__init__()
        self.kid_name = kid_name
        self.dust = 0
        self.time_left = 0
        self.question_bank = QuestionBank()

        self.setWindowTitle("Redstone Shop")
        self.setFixedSize(500, 400)
        self.setStyleSheet(f"""
            QMainWindow {{
                background-color: {COLORS['stone_darker']};
            }}
        """)

        self._setup_ui()
        self._refresh()

        # Auto-refresh every 5 seconds
        self._refresh_timer = QTimer(self)
        self._refresh_timer.timeout.connect(self._refresh)
        self._refresh_timer.start(5000)

    def _setup_ui(self):
        central = QWidget()
        central.setStyleSheet(f"background-color: {COLORS['stone_darker']};")
        self.setCentralWidget(central)

        layout = QVBoxLayout(central)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)

        # Title
        title = QLabel("REDSTONE SHOP")
        title.setFont(get_font(20, True))
        title.setStyleSheet(f"color: {COLORS['gold_light']};")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # Kid name
        kid_label = QLabel(self.kid_name)
        kid_label.setFont(get_font(14, True))
        kid_label.setStyleSheet(f"color: {COLORS['stone_light']};")
        kid_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(kid_label)

        # Dust counter and time left side by side
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(16)

        self.dust_counter = DustCounter()
        self.time_display = TimeLeftDisplay()

        stats_layout.addWidget(self.dust_counter)
        stats_layout.addWidget(self.time_display)
        layout.addLayout(stats_layout)

        # Buttons
        btn_layout = QVBoxLayout()
        btn_layout.setSpacing(12)

        self.btn_quiz = QPushButton("QUIZ STARTEN")
        self.btn_quiz.setFont(get_font(12, True))
        self.btn_quiz.setFixedHeight(44)
        self.btn_quiz.setStyleSheet(
            self._btn_style(COLORS["grass_base"], COLORS["grass_light"])
        )
        self.btn_quiz.clicked.connect(self._start_quiz)
        btn_layout.addWidget(self.btn_quiz)

        self.btn_convert = QPushButton("STAUB IN ZEIT UMTAUSCHEN")
        self.btn_convert.setFont(get_font(12, True))
        self.btn_convert.setFixedHeight(44)
        self.btn_convert.setStyleSheet(
            self._btn_style(COLORS["redstone_base"], COLORS["redstone_light"])
        )
        self.btn_convert.clicked.connect(self._convert_to_time)
        btn_layout.addWidget(self.btn_convert)

        self.btn_close = QPushButton("SCHLIESSEN")
        self.btn_close.setFont(get_font(12, True))
        self.btn_close.setFixedHeight(44)
        self.btn_close.setStyleSheet(
            self._btn_style(COLORS["stone_base"], COLORS["stone_light"])
        )
        self.btn_close.clicked.connect(self.close)
        btn_layout.addWidget(self.btn_close)

        layout.addLayout(btn_layout)
        layout.addStretch()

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
            QPushButton:pressed {{
                background-color: {base};
            }}
        """

    def _refresh(self):
        """Refresh dust and time from rewardsd."""
        resp = send_rewards_request({"action": "get_dust", "name": self.kid_name})
        if "error" not in resp:
            self.dust = resp.get("dust", 0)
            self.dust_counter.set_dust(self.dust)

        resp = send_rewards_request({"action": "get_time_left", "name": self.kid_name})
        if "error" not in resp:
            self.time_left = resp.get("time_left", 0)
            self.time_display.set_time(self.time_left)

    def _start_quiz(self):
        """Start a quiz session."""
        dialog = QuizDialog(self.question_bank, self.kid_name, self)
        if dialog.exec():
            # Quiz completed, refresh dust
            self._refresh()

    def _convert_to_time(self):
        """Convert dust to time."""
        if self.dust < 10:
            QMessageBox.warning(
                self,
                "Nicht genug Staub",
                "Du brauchst mindestens 10 Redstone Staub für 1 Minute Bonuszeit.",
            )
            return

        max_convert = self.dust // 10
        amount, ok = QInputDialog.getInt(
            self,
            "Staub eintauschen",
            f"Wie viel Staub? (max {max_convert}, 10 Staub = 1 Min):",
            min(10, max_convert),
            10,
            max_convert,
            10,
        )

        if ok and amount > 0:
            resp = send_rewards_request({
                "action": "convert_to_time",
                "name": self.kid_name,
                "dust_amount": amount,
            })
            if "error" not in resp:
                minutes = resp.get("minutes_added", 0)
                QMessageBox.information(
                    self,
                    "Erfolg!",
                    f"{minutes} Minuten Bonuszeit hinzugefügt!",
                )
                self._refresh()
            else:
                QMessageBox.warning(
                    self,
                    "Fehler",
                    f"Umtausch fehlgeschlagen: {resp['error']}",
                )


class QuizDialog(QMessageBox):
    """Simple quiz dialog using QMessageBox for each question."""

    def __init__(self, bank: QuestionBank, kid_name: str, parent=None):
        super().__init__(parent)
        self.bank = bank
        self.kid_name = kid_name
        self.session = QuizSession(bank)
        self.session.start(count=5)
        self.setWindowTitle("Quiz")
        self._show_question()

    def _show_question(self):
        """Show the current question."""
        q = self.session.current_question()
        if not q:
            self._show_results()
            return

        self.setWindowTitle("Quiz")
        self.setText(q.get_question_text())
        self.setIcon(QMessageBox.Question)

        # Remove default buttons
        self.setStandardButtons(QMessageBox.NoButton)

        # Add option buttons
        for i, option in enumerate(q.options):
            btn = self.addButton(option, QMessageBox.ActionRole)
            btn.clicked.connect(lambda checked, idx=i: self._answer(idx))

        # Adjust exec flow
        self._pending = True

    def _answer(self, option_index: int):
        """Process answer and move to next question."""
        result = self.session.answer(option_index)

        # Remove custom buttons
        for btn in self.buttons():
            self.removeButton(btn)

        if self.session.is_complete():
            self._show_results()
        else:
            self._show_question()

    def _show_results(self):
        """Show quiz results."""
        results = self.session.get_results()
        msg = (
            f"Du hast {results['score']} von "
            f"{results['total_questions']} Fragen richtig!\n"
            f"Du hast {results['total_earned']} Redstone Staub verdient."
        )
        self.setWindowTitle("Quiz-Ergebnis")
        self.setText(msg)
        self.setIcon(QMessageBox.Information)
        self.setStandardButtons(QMessageBox.Ok)

        # Earn dust for correct answers
        send_rewards_request({
            "action": "earn",
            "name": self.kid_name,
            "amount": results["total_earned"],
            "source": "quiz",
        })

    def exec(self):
        """Execute dialog and return True if completed."""
        super().exec()
        return self.session.is_complete()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    shop = RedstoneShopWindow("Kind")
    shop.show()
    sys.exit(app.exec())
