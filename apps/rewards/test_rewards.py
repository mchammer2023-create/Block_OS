"""
Unit tests for BlockOS Redstone Rewards DB.
Tests: earn, spend, caps, daily reset, conversion.
"""

import sys
import tempfile
from pathlib import Path
from rewards_db import RewardsDB

# Add app dir to path
APP_DIR = Path(__file__).parent.resolve()
sys.path.insert(0, str(APP_DIR))


def test_earn_and_spend():
    """Test earning and spending dust."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        db_path = Path(tmp.name)

    try:
        db = RewardsDB(db_path=db_path)

        # Earn dust
        result = db.earn("Alex", 50, "quiz")
        assert result is True
        assert db.get_dust("Alex") == 50

        # Spend dust
        result = db.spend("Alex", 20, "quiz_reward")
        assert result is True
        assert db.get_dust("Alex") == 30

        # Can't spend more than available
        result = db.spend("Alex", 100, "quiz_reward")
        assert result is False
        assert db.get_dust("Alex") == 30

        print("  PASS: test_earn_and_spend")
    finally:
        db_path.unlink(missing_ok=True)


def test_daily_cap():
    """Test daily earning cap."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        db_path = Path(tmp.name)

    try:
        db = RewardsDB(db_path=db_path)
        db.set_config("max_daily_bonus", "30")

        # Earn up to cap
        result = db.earn("Alex", 30, "quiz")
        assert result is True
        assert db.get_dust("Alex") == 30

        # Can't earn more than daily cap
        result = db.earn("Alex", 10, "quiz")
        assert result is False
        assert db.get_dust("Alex") == 30

        print("  PASS: test_daily_cap")
    finally:
        db_path.unlink(missing_ok=True)


def test_max_dust_stored():
    """Test max dust stored limit."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        db_path = Path(tmp.name)

    try:
        db = RewardsDB(db_path=db_path)
        db.set_config("max_dust_stored", "100")
        db.set_config("max_daily_bonus", "200")

        # Earn up to max
        result = db.earn("Alex", 100, "quiz")
        assert result is True
        assert db.get_dust("Alex") == 100

        # Can't earn more
        result = db.earn("Alex", 10, "quiz")
        assert result is False
        assert db.get_dust("Alex") == 100

        print("  PASS: test_max_dust_stored")
    finally:
        db_path.unlink(missing_ok=True)


def test_convert_to_time():
    """Test converting dust to bonus time."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        db_path = Path(tmp.name)

    try:
        db = RewardsDB(db_path=db_path)
        db.set_config("max_daily_bonus", "60")
        db.set_config("time_per_dust", "1")

        # Earn some dust
        db.earn("Alex", 30, "quiz")
        assert db.get_dust("Alex") == 30
        assert db.get_time_left("Alex") == 0

        # Convert 10 dust to 10 minutes
        minutes = db.convert_to_time("Alex", 10)
        assert minutes == 10
        assert db.get_dust("Alex") == 20
        assert db.get_time_left("Alex") == 10

        print("  PASS: test_convert_to_time")
    finally:
        db_path.unlink(missing_ok=True)


def test_conversion_daily_limit():
    """Test conversion respects daily bonus limit."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        db_path = Path(tmp.name)

    try:
        db = RewardsDB(db_path=db_path)
        db.set_config("max_daily_bonus", "200")
        db.set_config("time_per_dust", "1")

        # Earn lots of dust
        db.earn("Alex", 100, "quiz")
        assert db.get_dust("Alex") == 100

        # Can only convert up to daily limit
        db.set_config("max_daily_bonus", "10")
        minutes = db.convert_to_time("Alex", 50)
        assert minutes == 10  # capped at daily limit
        assert db.get_dust("Alex") == 90  # only 10 dust used

        # Can't convert more today
        minutes = db.convert_to_time("Alex", 50)
        assert minutes == 0

        print("  PASS: test_conversion_daily_limit")
    finally:
        db_path.unlink(missing_ok=True)


def test_daily_reset():
    """Test that daily counters reset on new day."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        db_path = Path(tmp.name)

    try:
        db = RewardsDB(db_path=db_path)
        db.set_config("max_daily_bonus", "30")

        # Earn to cap today
        db.earn("Alex", 30, "quiz")
        assert db.get_dust("Alex") == 30

        # Simulate new day by directly updating last_reset_date
        import sqlite3
        conn = sqlite3.connect(str(db_path))
        conn.execute(
            "UPDATE kids SET last_reset_date = '2020-01-01' WHERE name = 'Alex'"
        )
        conn.commit()
        conn.close()

        # Now earn should work again (daily reset triggered)
        result = db.earn("Alex", 10, "quiz")
        assert result is True
        assert db.get_dust("Alex") == 40

        print("  PASS: test_daily_reset")
    finally:
        db_path.unlink(missing_ok=True)


def test_add_focus_time():
    """Test earning dust from focus time."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        db_path = Path(tmp.name)

    try:
        db = RewardsDB(db_path=db_path)

        # GCompris: 1 dust/min, 60 min daily cap
        dust = db.add_focus_time("Alex", "gcompris", 30)
        assert dust == 30
        assert db.get_dust("Alex") == 30

        # Exceeding daily cap
        dust = db.add_focus_time("Alex", "gcompris", 40)
        assert dust == 30  # only 30 more minutes allowed (60 cap)
        assert db.get_dust("Alex") == 60

        # Daily cap reached
        dust = db.add_focus_time("Alex", "gcompris", 10)
        assert dust == 0

        print("  PASS: test_add_focus_time")
    finally:
        db_path.unlink(missing_ok=True)


def test_transactions():
    """Test transaction recording."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        db_path = Path(tmp.name)

    try:
        db = RewardsDB(db_path=db_path)

        db.earn("Alex", 25, "quiz")
        db.spend("Alex", 5, "reward")

        txns = db.get_transactions("Alex")
        assert len(txns) == 2
        assert txns[0]["type"] == "spend"
        assert txns[0]["amount"] == 5
        assert txns[1]["type"] == "earn"
        assert txns[1]["amount"] == 25

        print("  PASS: test_transactions")
    finally:
        db_path.unlink(missing_ok=True)


if __name__ == "__main__":
    print("Running rewards DB unit tests...")
    test_earn_and_spend()
    test_daily_cap()
    test_max_dust_stored()
    test_convert_to_time()
    test_conversion_daily_limit()
    test_daily_reset()
    test_add_focus_time()
    test_transactions()
    print("All tests passed!")
