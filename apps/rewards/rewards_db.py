"""
BlockOS Redstone Rewards - Database layer
SQLite schema and operations for the rewards daemon.
"""

import sqlite3
from pathlib import Path
from datetime import date, datetime
from typing import Optional, Dict, Any, List

DB_PATH = Path("/var/lib/blockos/rewards.db")


class RewardsDB:
    """SQLite database for Redstone Rewards."""

    SCHEMA = """
    CREATE TABLE IF NOT EXISTS kids (
        name TEXT PRIMARY KEY,
        dust INTEGER DEFAULT 0,
        total_earned INTEGER DEFAULT 0,
        daily_earned INTEGER DEFAULT 0,
        last_reset_date TEXT DEFAULT '',
        bedtime_hour INTEGER DEFAULT 20,
        screen_time_daily_min INTEGER DEFAULT 120,
        time_left_min INTEGER DEFAULT 0
    );

    CREATE TABLE IF NOT EXISTS earning_sources (
        source_name TEXT PRIMARY KEY,
        dust_per_min INTEGER DEFAULT 1,
        daily_cap_minutes INTEGER DEFAULT 60,
        daily_earned_minutes INTEGER DEFAULT 0,
        enabled INTEGER DEFAULT 1
    );

    CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        kid_name TEXT NOT NULL,
        amount INTEGER NOT NULL,
        source TEXT NOT NULL,
        type TEXT NOT NULL,  -- 'earn', 'spend', 'convert'
        timestamp TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS daily_limits (
        kid_name TEXT NOT NULL,
        date TEXT NOT NULL,
        bonus_minutes_used INTEGER DEFAULT 0,
        max_bonus_minutes INTEGER DEFAULT 60,
        PRIMARY KEY (kid_name, date)
    );

    CREATE TABLE IF NOT EXISTS config (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    );
    """

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        """Initialize the database schema."""
        conn = self._connect()
        conn.executescript(self.SCHEMA)
        self._seed_defaults(conn)
        conn.commit()
        conn.close()

    def _seed_defaults(self, conn: sqlite3.Connection):
        """Insert default earning sources and config if not present."""
        # Default earning sources
        default_sources = [
            ("gcompris", 1, 60, 0, 1),
            ("klavaro", 1, 60, 0, 1),
            ("thonny", 1, 60, 0, 1),
            ("quiz", 5, 30, 0, 1),
        ]
        conn.executemany(
            "INSERT OR IGNORE INTO earning_sources "
            "(source_name, dust_per_min, daily_cap_minutes, "
            "daily_earned_minutes, enabled) VALUES (?, ?, ?, ?, ?)",
            default_sources,
        )

        # Default config
        default_config = [
            ("conversion_rate", "10"),   # 10 dust = 1 unit of time
            ("time_per_dust", "1"),      # 1 min per dust
            ("max_daily_bonus", "60"),   # max 60 min bonus per day
            ("max_dust_stored", "200"),  # max 200 dust
            ("conversion_enabled", "1"), # conversion on
        ]
        conn.executemany(
            "INSERT OR IGNORE INTO config (key, value) VALUES (?, ?)",
            default_config,
        )

    def ensure_kid(self, name: str):
        """Ensure a kid record exists."""
        conn = self._connect()
        conn.execute(
            "INSERT OR IGNORE INTO kids "
            "(name, dust, total_earned, daily_earned, last_reset_date, "
            "bedtime_hour, screen_time_daily_min, time_left_min) "
            "VALUES (?, 0, 0, 0, '', 20, 120, 0)",
            (name,),
        )
        conn.commit()
        conn.close()

    def get_kid(self, name: str) -> Optional[Dict[str, Any]]:
        """Get kid data by name."""
        self.ensure_kid(name)
        conn = self._connect()
        row = conn.execute("SELECT * FROM kids WHERE name = ?", (name,)).fetchone()
        conn.close()
        if row:
            return dict(row)
        return None

    def get_dust(self, name: str) -> int:
        """Get current dust amount for a kid."""
        kid = self.get_kid(name)
        return kid["dust"] if kid else 0

    def get_time_left(self, name: str) -> int:
        """Get remaining bonus time in minutes."""
        kid = self.get_kid(name)
        return kid["time_left_min"] if kid else 0

    def _daily_reset_if_needed(self, conn: sqlite3.Connection, name: str):
        """Reset daily counters if it's a new day."""
        kid = conn.execute("SELECT * FROM kids WHERE name = ?", (name,)).fetchone()
        if not kid:
            return
        today = date.today().isoformat()
        if kid["last_reset_date"] != today:
            conn.execute(
                "UPDATE kids SET daily_earned = 0, last_reset_date = ? WHERE name = ?",
                (today, name),
            )
            # Reset earning source daily counters
            conn.execute(
                "UPDATE earning_sources SET daily_earned_minutes = 0",
            )

    def earn(self, name: str, amount: int, source: str) -> bool:
        """
        Award dust to a kid. Returns True if successful.
        Checks daily caps and max dust stored.
        """
        conn = self._connect()
        try:
            self.ensure_kid(name)
            self._daily_reset_if_needed(conn, name)

            kid = conn.execute("SELECT * FROM kids WHERE name = ?", (name,)).fetchone()
            if not kid:
                return False

            # Check max dust stored
            max_dust = self._get_config_int(conn, "max_dust_stored", 200)
            if kid["dust"] + amount > max_dust:
                amount = max_dust - kid["dust"]
                if amount <= 0:
                    return False

            # Check daily earning cap
            max_daily = self._get_config_int(conn, "max_daily_bonus", 60)
            if kid["daily_earned"] + amount > max_daily:
                amount = max_daily - kid["daily_earned"]
                if amount <= 0:
                    return False

            # Update kid
            conn.execute(
                "UPDATE kids SET dust = dust + ?, "
                "total_earned = total_earned + ?, daily_earned = daily_earned + ? "
                "WHERE name = ?",
                (amount, amount, amount, name),
            )

            # Record transaction
            conn.execute(
                "INSERT INTO transactions "
                "(kid_name, amount, source, type, timestamp) "
                "VALUES (?, ?, ?, 'earn', ?)",
                (name, amount, source, datetime.now().isoformat()),
            )

            conn.commit()
            return True
        finally:
            conn.close()

    def spend(self, name: str, amount: int, source: str) -> bool:
        """Spend dust. Returns True if successful."""
        conn = self._connect()
        try:
            kid = conn.execute("SELECT * FROM kids WHERE name = ?", (name,)).fetchone()
            if not kid or kid["dust"] < amount:
                return False

            conn.execute(
                "UPDATE kids SET dust = dust - ? WHERE name = ?",
                (amount, name),
            )

            conn.execute(
                "INSERT INTO transactions "
                "(kid_name, amount, source, type, timestamp) "
                "VALUES (?, ?, ?, 'spend', ?)",
                (name, amount, source, datetime.now().isoformat()),
            )

            conn.commit()
            return True
        finally:
            conn.close()

    def convert_to_time(self, name: str, dust_amount: int) -> int:
        """
        Convert dust to bonus time minutes.
        Returns the number of minutes added.
        """
        conn = self._connect()
        try:
            self._daily_reset_if_needed(conn, name)

            kid = conn.execute("SELECT * FROM kids WHERE name = ?", (name,)).fetchone()
            if not kid or kid["dust"] < dust_amount:
                return 0

            rate = self._get_config_int(conn, "time_per_dust", 1)
            minutes = dust_amount * rate

            # Check daily bonus limit
            today = date.today().isoformat()
            limit_row = conn.execute(
                "SELECT * FROM daily_limits WHERE kid_name = ? AND date = ?",
                (name, today),
            ).fetchone()

            max_bonus = self._get_config_int(conn, "max_daily_bonus", 60)
            used = limit_row["bonus_minutes_used"] if limit_row else 0
            available = max_bonus - used
            if minutes > available:
                minutes = available
                dust_amount = minutes // rate if rate > 0 else 0

            if minutes <= 0:
                return 0

            # Apply conversion
            conn.execute(
                "UPDATE kids SET dust = dust - ?, "
                "time_left_min = time_left_min + ? WHERE name = ?",
                (dust_amount, minutes, name),
            )

            # Update daily limits
            if limit_row:
                conn.execute(
                    "UPDATE daily_limits SET "
                    "bonus_minutes_used = bonus_minutes_used + ? "
                    "WHERE kid_name = ? AND date = ?",
                    (minutes, name, today),
                )
            else:
                conn.execute(
                    "INSERT INTO daily_limits "
                    "(kid_name, date, bonus_minutes_used, max_bonus_minutes) "
                    "VALUES (?, ?, ?, ?)",
                    (name, today, minutes, max_bonus),
                )

            # Record transaction
            conn.execute(
                "INSERT INTO transactions "
                "(kid_name, amount, source, type, timestamp) "
                "VALUES (?, ?, ?, 'convert', ?)",
                (name, dust_amount, "conversion", datetime.now().isoformat()),
            )

            conn.commit()
            return minutes
        finally:
            conn.close()

    def add_focus_time(self, name: str, source: str, minutes: int) -> int:
        """
        Award dust for focus time spent in an app.
        Returns dust earned.
        """
        conn = self._connect()
        try:
            self._daily_reset_if_needed(conn, name)

            # Get earning source config
            src = conn.execute(
                "SELECT * FROM earning_sources WHERE source_name = ? AND enabled = 1",
                (source,),
            ).fetchone()
            if not src:
                return 0

            # Check daily cap for this source
            if src["daily_earned_minutes"] >= src["daily_cap_minutes"]:
                return 0

            available_minutes = src["daily_cap_minutes"] - src["daily_earned_minutes"]
            charge_minutes = min(minutes, available_minutes)
            dust_earned = charge_minutes * src["dust_per_min"]

            # Earn the dust
            self.earn(name, dust_earned, source)

            # Update source daily counter
            conn.execute(
                "UPDATE earning_sources SET daily_earned_minutes = "
                "daily_earned_minutes + ? WHERE source_name = ?",
                (charge_minutes, source),
            )

            conn.commit()
            return dust_earned
        finally:
            conn.close()

    def get_earning_sources(self) -> List[Dict[str, Any]]:
        """Get all earning sources."""
        conn = self._connect()
        rows = conn.execute(
            "SELECT * FROM earning_sources ORDER BY source_name"
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    def _get_config_int(self, conn: sqlite3.Connection, key: str, default: int) -> int:
        row = conn.execute("SELECT value FROM config WHERE key = ?", (key,)).fetchone()
        if row:
            try:
                return int(row["value"])
            except ValueError:
                return default
        return default

    def get_config(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """Get a config value."""
        conn = self._connect()
        row = conn.execute("SELECT value FROM config WHERE key = ?", (key,)).fetchone()
        conn.close()
        if row:
            return row["value"]
        return default

    def set_config(self, key: str, value: str):
        """Set a config value."""
        conn = self._connect()
        conn.execute(
            "INSERT OR REPLACE INTO config (key, value) VALUES (?, ?)",
            (key, value),
        )
        conn.commit()
        conn.close()

    def get_transactions(self, name: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent transactions for a kid."""
        conn = self._connect()
        rows = conn.execute(
            "SELECT * FROM transactions WHERE kid_name = ? "
            "ORDER BY timestamp DESC LIMIT ?",
            (name, limit),
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]
