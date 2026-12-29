"""Persistent user preferences for EyeSpeak."""
from __future__ import annotations
import json
from pathlib import Path

DEFAULTS = {"camera_index": 0, "dwell_seconds": 1.5, "speech_rate": 165,
            "volume": 0.9, "tracking_enabled": True, "gaze_sensitivity": 1.0,
            "large_keyboard": False, "high_contrast": False, "font_scale": 1.0}
PATH = Path.home() / ".eyespeak" / "settings.json"

def load_settings() -> dict:
    try:
        value = json.loads(PATH.read_text(encoding="utf-8"))
        return {**DEFAULTS, **{k: v for k, v in value.items() if k in DEFAULTS}}
    except (OSError, ValueError, TypeError):
        return DEFAULTS.copy()

def save_settings(value: dict) -> None:
    try:
        PATH.parent.mkdir(parents=True, exist_ok=True)
        PATH.write_text(json.dumps({k: value[k] for k in DEFAULTS}, indent=2), encoding="utf-8")
    except OSError:
        pass
