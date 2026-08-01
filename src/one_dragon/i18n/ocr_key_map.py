"""Stable ``lng_ocr_*`` msgids for the OCR gettext catalog.

Chinese YAML literals and legacy string literals resolve to ``lng_ocr_<slug>`` keys
before ``ocr_text()`` looks up ``assets/text/ocr/{locale}.po``.

Registry: ``translations/ocr_key_map.json`` (built by ``tools/ocr_key_registry.py``).
"""
from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Final

from one_dragon.utils import os_utils

_CJK_RE: Final[re.Pattern[str]] = re.compile(r'[\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff]')
_REGISTRY_PATH: Final[Path] = Path(os_utils.get_work_dir()) / 'translations' / 'ocr_key_map.json'

_zh_to_key: dict[str, str] | None = None
_key_meta: dict[str, dict[str, str]] | None = None
_logger = logging.getLogger(__name__)
_legacy_warned: set[str] = set()


def _load_registry() -> tuple[dict[str, str], dict[str, dict[str, str]]]:
    global _zh_to_key, _key_meta
    if _zh_to_key is not None and _key_meta is not None:
        return _zh_to_key, _key_meta

    _zh_to_key = {}
    _key_meta = {}
    if not _REGISTRY_PATH.is_file():
        return _zh_to_key, _key_meta

    data = json.loads(_REGISTRY_PATH.read_text(encoding='utf-8'))
    keys = data.get('keys', {})
    if isinstance(keys, dict):
        _key_meta = {str(k): v for k, v in keys.items() if isinstance(v, dict)}
        for key, meta in _key_meta.items():
            zh = str(meta.get('zh') or '').strip()
            if zh:
                _zh_to_key[zh] = key

    zh_index = data.get('zh_to_key', {})
    if isinstance(zh_index, dict):
        for zh, key in zh_index.items():
            if zh and key:
                _zh_to_key[str(zh)] = str(key)

    return _zh_to_key, _key_meta


def reload_ocr_key_registry() -> None:
    """Clear cached registry (e.g. after ``ocr_key_registry.py build``)."""
    global _zh_to_key, _key_meta
    _zh_to_key = None
    _key_meta = None


def is_ocr_msgid(msgid: str) -> bool:
    return bool(msgid) and msgid.startswith('lng_ocr_')


def contains_cjk(text: str) -> bool:
    return bool(text and _CJK_RE.search(text))


def resolve_ocr_msgid(msgid: str) -> str:
    """Map legacy Chinese / alias text to a stable ``lng_ocr_*`` gettext msgid."""
    if not msgid:
        return ''
    if is_ocr_msgid(msgid):
        return msgid

    zh_to_key, _ = _load_registry()
    mapped = zh_to_key.get(msgid)
    if mapped:
        return mapped

    if contains_cjk(msgid) and msgid not in _legacy_warned:
        _legacy_warned.add(msgid)
        _logger.debug(
            'ocr_text: no lng_ocr_* key for Chinese literal %r — using as msgid; '
            'run tools/ocr_key_registry.py build',
            msgid,
        )
    return msgid


def ocr_key_zh(msgid: str) -> str | None:
    """Return CN client on-screen text for an OCR key, if known."""
    _, key_meta = _load_registry()
    meta = key_meta.get(msgid)
    if not meta:
        return None
    zh = str(meta.get('zh') or '').strip()
    return zh or None
