"""
BlockOS Welcome Configuration
Handles first-run detection and persistence of parent setup data.
"""

import os
import json
from pathlib import Path
from typing import Optional, Dict, Any


class WelcomeConfig:
    """Manages the welcome app configuration and first-run state."""

    # System-wide config (written by installer, read by welcome app)
    SYSTEM_CONFIG = Path("/etc/blockos/welcome.yaml")
    # User config (written by welcome app after parent setup)
    USER_CONFIG_DIR = Path.home() / ".config" / "blockos"
    USER_CONFIG = USER_CONFIG_DIR / "welcome.json"
    # Marker file to indicate welcome is complete
    DONE_MARKER = USER_CONFIG_DIR / ".welcome_done"

    # Default values
    DEFAULTS = {
        "parent_pin": "",           # 4-digit PIN, hashed
        "kid_name": "Kind",         # Display name for kid
        "screen_time_daily_min": 120,  # Daily limit in minutes
        "bedtime_hour": 20,         # Bedtime (24h format)
        "rewards_enabled": True,    # Redstone Rewards on/off
        "minecraft_configured": False,  # Prism Launcher sign-in done
        "language": "de_DE",        # UI language
        "version": 1,               # Config version for migrations
    }

    def __init__(self):
        self._config = self.DEFAULTS.copy()
        self._load()

    def _load(self):
        """Load configuration from user config file."""
        if self.USER_CONFIG.exists():
            try:
                with open(self.USER_CONFIG, 'r', encoding='utf-8') as f:
                    loaded = json.load(f)
                    self._config.update(loaded)
            except (json.JSONDecodeError, OSError):
                pass  # Keep defaults on error

        # Also check system config for pre-set values from installer
        if self.SYSTEM_CONFIG.exists():
            try:
                import yaml
                with open(self.SYSTEM_CONFIG, 'r', encoding='utf-8') as f:
                    sys_config = yaml.safe_load(f) or {}
                    # System config provides defaults, user config overrides
                    for key, value in sys_config.items():
                        if key not in self._config:
                            continue
                        user_exists = self.USER_CONFIG.exists()
                        user_text = self.USER_CONFIG.read_text() if user_exists else ""
                        if key not in user_text:
                            self._config[key] = value
            except Exception:
                pass

    def save(self):
        """Save configuration to user config file."""
        self.USER_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        with open(self.USER_CONFIG, 'w', encoding='utf-8') as f:
            json.dump(self._config, f, ensure_ascii=False, indent=2)

        # Mark welcome as done
        self.DONE_MARKER.write_text("done\n")

    def is_configured(self) -> bool:
        """Check if welcome setup has been completed."""
        return self.DONE_MARKER.exists()

    def get(self, key: str, default=None):
        """Get a configuration value."""
        return self._config.get(key, default)

    def set(self, key: str, value: Any):
        """Set a configuration value."""
        self._config[key] = value

    def update(self, data: Dict[str, Any]):
        """Update multiple configuration values."""
        self._config.update(data)

    def all(self) -> Dict[str, Any]:
        """Get all configuration as a dict."""
        return self._config.copy()

    # Convenience properties
    @property
    def parent_pin(self) -> str:
        return self._config.get("parent_pin", "")

    @parent_pin.setter
    def parent_pin(self, value: str):
        self._config["parent_pin"] = value

    @property
    def kid_name(self) -> str:
        return self._config.get("kid_name", "Kind")

    @kid_name.setter
    def kid_name(self, value: str):
        self._config["kid_name"] = value

    @property
    def screen_time_daily_min(self) -> int:
        return self._config.get("screen_time_daily_min", 120)

    @screen_time_daily_min.setter
    def screen_time_daily_min(self, value: int):
        self._config["screen_time_daily_min"] = max(0, min(480, value))

    @property
    def bedtime_hour(self) -> int:
        return self._config.get("bedtime_hour", 20)

    @bedtime_hour.setter
    def bedtime_hour(self, value: int):
        self._config["bedtime_hour"] = max(0, min(23, value))

    @property
    def rewards_enabled(self) -> bool:
        return self._config.get("rewards_enabled", True)

    @rewards_enabled.setter
    def rewards_enabled(self, value: bool):
        self._config["rewards_enabled"] = bool(value)

    @property
    def minecraft_configured(self) -> bool:
        return self._config.get("minecraft_configured", False)

    @minecraft_configured.setter
    def minecraft_configured(self, value: bool):
        self._config["minecraft_configured"] = bool(value)

    @property
    def language(self) -> str:
        return self._config.get("language", "de_DE")

    @language.setter
    def language(self, value: str):
        self._config["language"] = value

    def reset(self):
        """Reset to defaults (for testing)."""
        self._config = self.DEFAULTS.copy()
        if self.USER_CONFIG.exists():
            self.USER_CONFIG.unlink()
        if self.DONE_MARKER.exists():
            self.DONE_MARKER.unlink()


# System config template (installed by Calamares/build)
SYSTEM_CONFIG_TEMPLATE = """
# BlockOS Welcome System Configuration
# This file is installed by the build system and provides defaults
# User overrides are stored in ~/.config/blockos/welcome.json

# Parent PIN hash (set by welcome app, not here)
# parent_pin_hash: ""

# Default kid name (can be overridden by parent)
kid_name: "Kind"

# Default screen time limits (minutes per day)
screen_time_daily_min: 120

# Default bedtime (24h format)
bedtime_hour: 20

# Enable Redstone Rewards by default
rewards_enabled: true

# Default UI language
language: "de_DE"

# Config version
version: 1
"""