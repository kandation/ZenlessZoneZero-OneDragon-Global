"""Bridge between registry entries and gettext .po catalogs.

Thai priority: th.po on disk is authoritative when syncing *into* the registry.
Registry pending Thai edits are written back to th.po on export.
"""

from __future__ import annotations

from pathlib import Path

import polib

from tools.i18n_tracker.models import RegistryDocument
from tools.i18n_tracker.registry import file_fingerprint

_ROOT = Path(__file__).resolve().parents[2]
_TEXT_ROOT = _ROOT / 'assets' / 'text'


def _po_path(catalog: str, lang: str) -> Path:
    return _TEXT_ROOT / catalog / f'{lang}.po'


def read_po_map(catalog: str, lang: str) -> dict[str, str]:
    path = _po_path(catalog, lang)
    if not path.is_file():
        return {}
    return {
        entry.msgid: entry.msgstr
        for entry in polib.pofile(str(path))
        if entry.msgid
    }


def sync_from_po(doc: RegistryDocument, *, th_priority: bool = True) -> dict[str, int]:
    """Import en/th/zh from .po files into registry entries."""
    stats = {'th_updated': 0, 'en_updated': 0, 'zh_updated': 0, 'skipped': 0}

    catalogs = {'ui', 'log'}
    po_by_lang = {
        lang: {
            cat: read_po_map(cat, lang)
            for cat in catalogs
        }
        for lang in ('en', 'th', 'zh')
    }

    for msgid, entry in doc.entries.items():
        if msgid.startswith('zh:') or msgid.startswith('log:'):
            stats['skipped'] += 1
            continue
        cat = entry.catalog if entry.catalog in catalogs else 'ui'
        en_map = po_by_lang['en'].get(cat, {})
        th_map = po_by_lang['th'].get(cat, {})
        zh_map = po_by_lang['zh'].get(cat, {})

        if msgid in en_map and en_map[msgid]:
            entry.en = en_map[msgid]
            stats['en_updated'] += 1
        if msgid in zh_map and zh_map[msgid]:
            entry.raw_zh = zh_map[msgid]
            stats['zh_updated'] += 1
        if msgid in th_map and th_map[msgid]:
            if th_priority or not entry.th or entry.th_from_po:
                entry.th = th_map[msgid]
                entry.th_from_po = True
                entry.pending_th = None
                stats['th_updated'] += 1
        entry.rehash()

    for catalog in catalogs:
        for lang in ('en', 'th', 'zh'):
            fp = file_fingerprint(_po_path(catalog, lang))
            if fp is not None:
                doc.files[fp.path] = fp

    return stats


def export_th_to_po(doc: RegistryDocument, *, only_changed: bool = True) -> int:
    """Write registry Thai strings into th.po (ui + log)."""
    written = 0
    for catalog in ('ui', 'log'):
        path = _po_path(catalog, 'th')
        po = polib.pofile(str(path)) if path.is_file() else polib.POFile()
        index = {e.msgid: e for e in po}
        for entry in doc.entries.values():
            if entry.catalog != catalog:
                continue
            if entry.msgid.startswith('zh:') or entry.msgid.startswith('log:'):
                continue
            if not entry.th:
                continue
            if only_changed and entry.th_from_po and entry.pending_th is None:
                continue
            target = entry.pending_th or entry.th
            if entry.msgid in index:
                if index[entry.msgid].msgstr != target:
                    index[entry.msgid].msgstr = target
                    written += 1
            else:
                po.append(polib.POEntry(msgid=entry.msgid, msgstr=target))
                written += 1
            entry.th = target
            entry.th_from_po = True
            entry.pending_th = None
        path.parent.mkdir(parents=True, exist_ok=True)
        po.save(str(path))
        fp = file_fingerprint(path)
        if fp is not None:
            doc.files[fp.path] = fp
    return written
