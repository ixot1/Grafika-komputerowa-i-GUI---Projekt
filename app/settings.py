import json
import os
from typing import Any, Dict


SETTINGS_FILE = "mapforge_settings.json"

DEFAULT_SETTINGS = {
    "theme": "dark",
    "language": "PL",
    "recent_files": [],
    "grid_visible": True,
    "minimap_visible": True
}

def load_settings() -> Dict[str, Any]:
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                res = DEFAULT_SETTINGS.copy()
                res.update(data)
                return res
        except Exception:
            pass
    return DEFAULT_SETTINGS.copy()

def save_settings(settings: Dict[str, Any]):
    try:
        with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
            json.dump(settings, f, indent=4)
    except Exception:
        pass
