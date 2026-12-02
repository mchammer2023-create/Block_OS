"""
BlockOS Hotbar Configuration
Loads slot config from /etc/blockos/hotbar.yaml and ~/.config/blockos/hotbar.yaml
"""

import os
import gettext
import yaml
from pathlib import Path
from typing import Dict, List, Any


# ============================================================
# Internationalization (gettext) - German is source language
# ============================================================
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
        translation = gettext.translation(
            'blockos-hotbar', localedir=LOCALE_DIR, languages=[lang_code]
        )
        translation.install()
    except FileNotFoundError:
        translation = gettext.NullTranslations()
        translation.install()

    return translation.gettext


# Module-level _() for imports (identity fallback until setup_i18n() is called)
_ = gettext.gettext


class HotbarConfig:
    """Manages hotbar slot configuration."""

    SYSTEM_CONFIG = Path("/etc/blockos/hotbar.yaml")
    USER_CONFIG_DIR = Path.home() / ".config" / "blockos"
    USER_CONFIG = USER_CONFIG_DIR / "hotbar.yaml"

    DEFAULTS = {
        "slots": [
            {
                "name": "Minecraft", "icon": "minecraft",
                "desktop_id": "prismlauncher.desktop", "category": "play",
            },
            {
                "name": "Modrinth", "icon": "modrinth",
                "desktop_id": "modrinth-app.desktop", "category": "play",
            },
            {
                "name": "Browser", "icon": "browser",
                "desktop_id": "brave-browser.desktop", "category": "internet",
            },
            {
                "name": "YouTube Kids", "icon": "youtubekids",
                "desktop_id": "youtube-kids.desktop", "category": "internet",
            },
            {
                "name": "Writer", "icon": "writer",
                "desktop_id": "libreoffice-writer.desktop", "category": "learn",
            },
            {
                "name": "Paint", "icon": "tuxpaint",
                "desktop_id": "tuxpaint.desktop", "category": "create",
            },
            {
                "name": "GCompris", "icon": "gcompris",
                "desktop_id": "gcompris.desktop", "category": "learn",
            },
            {
                "name": "Code", "icon": "thonny",
                "desktop_id": "thonny.desktop", "category": "code",
            },
            {
                "name": "Parent", "icon": "parent",
                "desktop_id": "blockos-welcome.desktop", "category": "parent",
            },
        ],
        "slot_size": 64,
        "slot_spacing": 8,
        "bar_height": 80,
        "auto_hide": True,
        "show_counter": True,
        "show_time": True,
        "kid_name": "Kind",
        "language": "de_DE",
    }

    def __init__(self):
        self._config = self._load()

    def _load(self) -> Dict[str, Any]:
        """Load config from system and user files."""
        config = dict(self.DEFAULTS)

        # Load system config
        if self.SYSTEM_CONFIG.exists():
            try:
                with open(self.SYSTEM_CONFIG, 'r', encoding='utf-8') as f:
                    system = yaml.safe_load(f) or {}
                    config.update(system)
            except Exception:
                pass

        # Load user config (overrides system)
        if self.USER_CONFIG.exists():
            try:
                with open(self.USER_CONFIG, 'r', encoding='utf-8') as f:
                    user = yaml.safe_load(f) or {}
                    config.update(user)
            except Exception:
                pass

        return config

    def save(self):
        """Save user config."""
        self.USER_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        with open(self.USER_CONFIG, 'w', encoding='utf-8') as f:
            yaml.dump(self._config, f, default_flow_style=False, allow_unicode=True)

    def get_slots(self) -> List[Dict[str, Any]]:
        """Get the list of slot configurations."""
        return self._config.get("slots", self.DEFAULTS["slots"])

    def get(self, key: str, default=None):
        """Get a config value."""
        return self._config.get(key, default)

    def set(self, key: str, value: Any):
        """Set a config value."""
        self._config[key] = value

    @property
    def slot_size(self) -> int:
        return self._config.get("slot_size", 64)

    @property
    def slot_spacing(self) -> int:
        return self._config.get("slot_spacing", 8)

    @property
    def bar_height(self) -> int:
        return self._config.get("bar_height", 80)

    @property
    def auto_hide(self) -> bool:
        return self._config.get("auto_hide", True)

    @property
    def show_counter(self) -> bool:
        return self._config.get("show_counter", True)

    @property
    def show_time(self) -> bool:
        return self._config.get("show_time", True)

    @property
    def kid_name(self) -> str:
        return self._config.get("kid_name", "Kind")

    @kid_name.setter
    def kid_name(self, value: str):
        self._config["kid_name"] = value


# System config template
SYSTEM_CONFIG_TEMPLATE = """
# BlockOS Hotbar System Configuration
# Installed at /etc/blockos/hotbar.yaml
# User overrides at ~/.config/blockos/hotbar.yaml

# Default slots (9 slots for hotbar)
# Each slot: name, icon, desktop_id, category
slots:
  - name: "Minecraft"
    icon: "minecraft"
    desktop_id: "prismlauncher.desktop"
    category: "play"
  - name: "Modrinth"
    icon: "modrinth"
    desktop_id: "modrinth-app.desktop"
    category: "play"
  - name: "Browser"
    icon: "browser"
    desktop_id: "brave-browser.desktop"
    category: "internet"
  - name: "YouTube Kids"
    icon: "youtubekids"
    desktop_id: "youtube-kids.desktop"
    category: "internet"
  - name: "Writer"
    icon: "writer"
    desktop_id: "libreoffice-writer.desktop"
    category: "learn"
  - name: "Paint"
    icon: "tuxpaint"
    desktop_id: "tuxpaint.desktop"
    category: "create"
  - name: "GCompris"
    icon: "gcompris"
    desktop_id: "gcompris.desktop"
    category: "learn"
  - name: "Code"
    icon: "thonny"
    desktop_id: "thonny.desktop"
    category: "code"
  - name: "Parent"
    icon: "parent"
    desktop_id: "blockos-welcome.desktop"
    category: "parent"

# Bar appearance
slot_size: 64
slot_spacing: 8
bar_height: 80

# Behavior
auto_hide: true
show_counter: true
show_time: true

# Kid info (set by welcome app)
kid_name: "Kind"
language: "de_DE"
"""