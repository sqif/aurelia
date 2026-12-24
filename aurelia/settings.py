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
