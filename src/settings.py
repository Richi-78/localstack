"""
Persistent user settings.

A single JSON file under XDG_DATA_HOME (~/.local/share/localstack/settings.json)
holds everything the app remembers between runs: theme, service preferences,
and anything added later. Writes merge into the existing file and never raise
-- a read-only home must not crash the GUI.
"""

import json
import os


def settings_path() -> str:
    base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return os.path.join(base, "localstack", "settings.json")


def load() -> dict:
    """Return the stored settings, or an empty dict if unreadable."""
    try:
        with open(settings_path(), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save(values: dict) -> None:
    """Merge values into the settings file, ignoring failures."""
    path = settings_path()
    try:
        os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
        data = load()
        data.update(values)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except (OSError, ValueError):
        pass
