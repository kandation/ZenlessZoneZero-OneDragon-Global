"""Load AI-generated Thai translations from cache JSON."""
from __future__ import annotations

import json
from pathlib import Path

_CACHE_PATH = Path(__file__).resolve().parents[1] / 'translations' / 'ai_th_cache.json'


def _read_cache() -> dict[str, dict[str, str]]:
    if not _CACHE_PATH.is_file():
        return {'ui': {}, 'log': {}}
    data = json.loads(_CACHE_PATH.read_text(encoding='utf-8'))
    return {
        'ui': dict(data.get('ui') or {}),
        'log': dict(data.get('log') or {}),
    }


def load_ai_ui_th() -> dict[str, str]:
    return _read_cache()['ui']


def load_ai_log_th() -> dict[str, str]:
    return _read_cache()['log']


def save_cache(ui: dict[str, str], log: dict[str, str]) -> None:
    existing = _read_cache()
    existing['ui'].update(ui)
    existing['log'].update(log)
    _CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    _CACHE_PATH.write_text(
        json.dumps(existing, ensure_ascii=False, indent=2),
        encoding='utf-8',
    )
