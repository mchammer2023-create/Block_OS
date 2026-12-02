"""
Unit tests for BlockOS Focus-Time Tracker.
Tests: window matching, idle detection, fake-window test mode.
"""

import sys
from pathlib import Path

# Add app dir to path
APP_DIR = Path(__file__).parent.resolve()
sys.path.insert(0, str(APP_DIR))

from focus_tracker import (
    match_source, get_active_window_name, get_idle_time,
    FocusTracker, FakeFocusTracker,
)


def test_match_source():
    """Test window name to source matching."""
    assert match_source("GCompris") == "gcompris"
    assert match_source("gcompris-qt") == "gcompris"
    assert match_source("Klavaro - Touch Typing") == "klavaro"
    assert match_source("Thonny Python IDE") == "thonny"
    assert match_source("Firefox") is None
    assert match_source("LibreOffice Writer") is None
    assert match_source("") is None
    print("  PASS: test_match_source")


def test_fake_focus_tracker():
    """Test FakeFocusTracker simulated window earning."""
    earned = []

    def on_earn(source: str, minutes: int):
        earned.append((source, minutes))

    tracker = FakeFocusTracker(on_earn=on_earn)
    tracker.start()

    # Simulate GCompris for 3 minutes
    tracker.simulate_window("GCompris", 180)
    assert len(earned) == 1
    assert earned[0] == ("gcompris", 3)

    # Simulate Thonny for 1 minute
    tracker.simulate_window("Thonny Python IDE", 60)
    assert len(earned) == 2
    assert earned[1] == ("thonny", 1)

    # Simulate non-whitelisted window
    tracker.simulate_window("Firefox", 60)
    assert len(earned) == 2  # no change

    tracker.stop()
    print("  PASS: test_fake_focus_tracker")


def test_focus_tracker_init():
    """Test FocusTracker initialization."""
    tracker = FocusTracker(test_mode=True)
    assert tracker.running is False
    assert tracker._last_window is None
    assert tracker._last_source is None
    assert tracker._focus_start is None
    print("  PASS: test_focus_tracker_init")


if __name__ == "__main__":
    print("Running focus tracker unit tests...")
    test_match_source()
    test_fake_focus_tracker()
    test_focus_tracker_init()
    print("All tests passed!")
