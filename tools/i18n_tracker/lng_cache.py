"""Link registry entries to migrate_to_lng_keys cache (translations/lng_key_map.json)."""

from __future__ import annotations

import json
import re
from pathlib import Path

from tools.i18n_tracker.models import RegistryDocument, RegistryEntry, SourceRef

_ROOT = Path(__file__).resolve().parents[2]
_CACHE_PATH = _ROOT / 'translations' / 'lng_key_map.json'
_MIGRATION_SOURCE = 'translations/lng_key_map.json'
_CJK_RE = re.compile(r'[\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff]')


class MigrationCache:
    def __init__(self) -> None:
        self.key_to_zh: dict[str, str] = {}
        self.key_to_en: dict[str, str] = {}
        self.key_to_th: dict[str, str] = {}
        self.text_to_key: dict[str, str] = {}
        self._loaded = False

    def load(self) -> None:
        if self._loaded:
            return
        if not _CACHE_PATH.is_file():
            self._loaded = True
            return
        data = json.loads(_CACHE_PATH.read_text(encoding='utf-8'))
        self.key_to_zh = dict(data.get('key_to_zh', {}))
        self.key_to_en = dict(data.get('key_to_en', {}))
        self.key_to_th = dict(data.get('key_to_th', {}))
        self.text_to_key = dict(data.get('text_to_key', {}))
        self._loaded = True

    def lookup(self, msgid: str) -> tuple[str, str, str]:
        self.load()
        return (
            self.key_to_zh.get(msgid, ''),
            self.key_to_en.get(msgid, ''),
            self.key_to_th.get(msgid, ''),
        )


_CACHE = MigrationCache()


def get_migration_cache() -> MigrationCache:
    return _CACHE


def _has_cjk(text: str) -> bool:
    return bool(_CJK_RE.search(text))


def enrich_entry(entry: RegistryEntry, *, fill_raw: bool = True) -> bool:
    """Attach migration cache fields; optionally fix raw_zh from cache. Returns True if cache hit."""
    zh, en, th = _CACHE.lookup(entry.msgid)
    if not zh and not en and not th:
        return False

    entry.cache_zh = zh or entry.cache_zh
    entry.cache_en = en or entry.cache_en
    entry.cache_th = th or entry.cache_th
    entry.migration_source = _MIGRATION_SOURCE

    has_cache_ref = any(s.kind == 'migration_cache' for s in entry.sources)
    if not has_cache_ref:
        entry.sources.append(
            SourceRef(
                file=_MIGRATION_SOURCE,
                line=0,
                kind='migration_cache',
                snippet=zh[:120] if zh else msgid_snippet(entry.msgid),
            )
        )

    if fill_raw and zh:
        if not entry.raw_zh or not _has_cjk(entry.raw_zh) or entry.raw_zh == entry.en:
            entry.raw_zh = zh
    if en and (not entry.en or entry.en == zh):
        if _has_cjk(entry.en) or not entry.en:
            entry.en = en

    entry.rehash()
    return True


def msgid_snippet(msgid: str) -> str:
    zh, _, _ = _CACHE.lookup(msgid)
    return zh or msgid


def enrich_document(doc: RegistryDocument, *, fill_raw: bool = True) -> dict[str, int]:
    stats = {'hits': 0, 'raw_filled': 0, 'missing': 0}
    for entry in doc.entries.values():
        if entry.msgid.startswith('zh:') or entry.msgid.startswith('log:'):
            stats['missing'] += 1
            continue
        before_raw = entry.raw_zh
        if enrich_entry(entry, fill_raw=fill_raw):
            stats['hits'] += 1
            if fill_raw and entry.raw_zh and entry.raw_zh != before_raw:
                stats['raw_filled'] += 1
        else:
            stats['missing'] += 1
    return stats
