"""Private settings. Anything missing or wrong means the safe, public version."""

import tomllib
from pathlib import Path

SETTINGS_FILE = Path(__file__).resolve().parent.parent / "local_settings.toml"


def uploads_allowed(path=SETTINGS_FILE):
    try:
        with open(path, "rb") as f:
            return tomllib.load(f).get("allow_uploads") is True
    except (OSError, ValueError):
        return False


def vat_percent(path=SETTINGS_FILE):
    """5 unless the private file says otherwise. calculate.py refuses impossible rates."""
    try:
        with open(path, "rb") as f:
            return tomllib.load(f).get("vat_percent", 5)
    except (OSError, ValueError):
        return 5


def ai_key(path=SETTINGS_FILE):
    """The key for the paid AI, or None. The AI is on only with ai_analyst = true AND a key. Never print it."""
    try:
        with open(path, "rb") as f:
            settings = tomllib.load(f)
    except (OSError, ValueError):
        return None
    key = settings.get("anthropic_key")
    return key.strip() if settings.get("ai_analyst") is True and isinstance(key, str) and key.strip() else None
