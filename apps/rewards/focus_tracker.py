"""
BlockOS Focus-Time Tracker
Tracks active window and idle time on X11 for rewards earning.
Whitelisted educational apps earn Redstone Dust.
"""

import os
import sys
import time
import subprocess
import threading
from pathlib import Path
from typing import Optional, Dict, Any, List, Callable

# Add app dir to path
APP_DIR = Path(__file__).parent.resolve()
sys.path.insert(0, str(APP_DIR))

# Whitelisted educational apps and their earning source names
# Matches earning_sources in /etc/blockos/rewards.yaml
FOCUS_WHITELIST: Dict[str, str] = {
    "gcompris": "gcompris",
    "klavaro": "klavaro",
    "thonny": "thonny",
}

# Poll interval in seconds
POLL_INTERVAL = 5

# Idle threshold - if idle longer than this, stop earning (seconds)
IDLE_THRESHOLD = 300  # 5 minutes


def run_cmd(cmd: List[str]) -> str:
    """Run a command and return stdout."""
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
        return result.stdout.strip()
    except Exception:
        return ""


def get_active_window_name() -> str:
    """Get the name of the currently active window on X11."""
    # Try xdotool first
    win_id = run_cmd(["xdotool", "getactivewindow"])
    if win_id:
        name = run_cmd(["xdotool", "getwindowname", win_id])
        if name:
            return name

    # Fallback: xprop
    win_id = run_cmd(["xprop", "-root", "_NET_ACTIVE_WINDOW"])
    if win_id:
        # Extract window ID from output like
        # "_NET_ACTIVE_WINDOW(WINDOW): window id # 0x123456"
        parts = win_id.split("#")
        if len(parts) > 1:
            wid = parts[1].strip()
            name = run_cmd(["xprop", "-id", wid, "WM_NAME"])
            if name:
                # Parse WM_NAME(string) = "Title"
                if '"' in name:
                    return name.split('"')[1]

    return ""


def get_idle_time() -> float:
    """Get idle time in seconds using xprintidle or xssstate."""
    # Try xprintidle
    idle = run_cmd(["xprintidle"])
    if idle:
        try:
            return int(idle) / 1000.0  # xprintidle returns milliseconds
        except ValueError:
            pass

    # Fallback: xssstate
    state = run_cmd(["xssstate"])
    if state:
        try:
            return float(state)
        except ValueError:
            pass

    return 0.0


def match_source(window_name: str) -> Optional[str]:
    """Match a window name to an earning source."""
    wn_lower = window_name.lower()
    for key, source in FOCUS_WHITELIST.items():
        if key in wn_lower:
            return source
    return None


class FocusTracker:
    """Tracks focus time on whitelisted windows."""

    def __init__(self, on_earn: Optional[Callable[[str, int], None]] = None,
                 test_mode: bool = False):
        self.on_earn = on_earn
        self.test_mode = test_mode
        self.running = False
        self.thread: Optional[threading.Thread] = None
        self._last_window: Optional[str] = None
        self._last_source: Optional[str] = None
        self._focus_start: Optional[float] = None

    def start(self):
        """Start tracking in a background thread."""
        self.running = True
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def stop(self):
        """Stop tracking."""
        self.running = False
        if self._focus_start and self._last_source:
            # Final earning for current session
            elapsed = int(time.time() - self._focus_start)
            if elapsed >= POLL_INTERVAL:
                self._award(self._last_source, elapsed)
        if self.thread:
            self.thread.join(timeout=2)

    def _loop(self):
        """Main tracking loop."""
        while self.running:
            try:
                self._tick()
            except Exception:
                pass
            time.sleep(POLL_INTERVAL)

    def _tick(self):
        """Single tracking tick."""
        window_name = get_active_window_name()
        source = match_source(window_name)
        idle = get_idle_time()

        now = time.time()

        # If no whitelisted window or user is idle, end current focus session
        if not source or idle > IDLE_THRESHOLD:
            if self._focus_start and self._last_source:
                elapsed = int(now - self._focus_start)
                if elapsed >= POLL_INTERVAL:
                    self._award(self._last_source, elapsed)
            self._focus_start = None
            self._last_source = None
            self._last_window = None
            return

        # Source changed - end previous session, start new one
        if source != self._last_source:
            if self._focus_start and self._last_source:
                elapsed = int(now - self._focus_start)
                if elapsed >= POLL_INTERVAL:
                    self._award(self._last_source, elapsed)
            self._focus_start = now
            self._last_source = source
            self._last_window = window_name
            return

        # Same source, continue tracking
        if not self._focus_start:
            self._focus_start = now
            self._last_source = source
            self._last_window = window_name

    def _award(self, source: str, seconds: int):
        """Award dust for focus time (calls callback)."""
        minutes = max(1, seconds // 60)
        if self.on_earn:
            self.on_earn(source, minutes)


class FakeFocusTracker:
    """Test mode: simulates focus time for unit testing."""

    def __init__(self, on_earn: Optional[Callable[[str, int], None]] = None):
        self.on_earn = on_earn
        self.running = False
        self.simulated_windows: List[str] = []
        self._index = 0

    def start(self):
        self.running = True

    def stop(self):
        self.running = False

    def simulate_window(self, window_name: str, duration_seconds: int):
        """Simulate a window being active for a duration."""
        source = match_source(window_name)
        if source and self.on_earn:
            minutes = max(1, duration_seconds // 60)
            self.on_earn(source, minutes)


if __name__ == "__main__":
    # Manual test mode
    def on_earn(source: str, minutes: int):
        print(f"Earned {minutes} min focus in {source}")

    tracker = FocusTracker(on_earn=on_earn)
    tracker.start()
    try:
        while True:
            time.sleep(10)
    except KeyboardInterrupt:
        tracker.stop()
