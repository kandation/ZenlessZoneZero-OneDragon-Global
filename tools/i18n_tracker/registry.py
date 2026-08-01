"""Registry persistence, merge, and conflict detection."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from tools.i18n_tracker.models import (
    FileFingerprint,
    RegistryDocument,
    RegistryEntry,
    utc_now_iso,
)

_ROOT = Path(__file__).resolve().parents[2]
REGISTRY_PATH = _ROOT / 'translations' / 'operation_i18n_registry.json'


def file_fingerprint(path: Path) -> FileFingerprint | None:
    if not path.is_file():
        return None
    data = path.read_bytes()
    return FileFingerprint(
        path=_rel(path),
        mtime_ns=path.stat().st_mtime_ns,
        sha256=hashlib.sha256(data).hexdigest(),
    )


def _rel(path: Path) -> str:
    try:
        return path.relative_to(_ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def load_registry(path: Path | None = None) -> RegistryDocument:
    target = path or REGISTRY_PATH
    if not target.is_file():
        return RegistryDocument()
    data = json.loads(target.read_text(encoding='utf-8'))
    return RegistryDocument.from_dict(data)


def save_registry(doc: RegistryDocument, path: Path | None = None) -> None:
    target = path or REGISTRY_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    doc.updated_at = utc_now_iso()
    target.write_text(
        json.dumps(doc.to_dict(), ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8',
    )


def merge_scan_results(doc: RegistryDocument, scanned: dict[str, RegistryEntry]) -> int:
    added = 0
    for msgid, entry in scanned.items():
        if msgid not in doc.entries:
            doc.entries[msgid] = entry
            added += 1
            continue
        existing = doc.entries[msgid]
        existing.sources = _merge_sources(existing.sources, entry.sources)
        if entry.const and not existing.const:
            existing.const = entry.const
        if entry.raw_zh and not existing.raw_zh:
            existing.raw_zh = entry.raw_zh
        if entry.kind != 'unknown':
            existing.kind = entry.kind
        existing.rehash()
    return added


def _merge_sources(left, right):
    seen = {(s.file, s.line, s.kind) for s in left}
    for s in right:
        key = (s.file, s.line, s.kind)
        if key not in seen:
            left.append(s)
            seen.add(key)
    return left


class ConflictError(Exception):
    def __init__(self, msgid: str, server_entry: dict[str, Any], client_patch: dict[str, Any]) -> None:
        super().__init__(f'Conflict on {msgid}')
        self.msgid = msgid
        self.server_entry = server_entry
        self.client_patch = client_patch


def patch_entry(
    doc: RegistryDocument,
    msgid: str,
    patch: dict[str, Any],
    *,
    base_revision: int | None = None,
    base_hash: str | None = None,
) -> RegistryEntry:
    if msgid not in doc.entries:
        doc.entries[msgid] = RegistryEntry(msgid=msgid, const='', entry_class='op')
    entry = doc.entries[msgid]

    if base_revision is not None and entry.revision != base_revision:
        raise ConflictError(msgid, entry.to_dict(), patch)
    if base_hash is not None and entry.content_hash != base_hash:
        raise ConflictError(msgid, entry.to_dict(), patch)

    old_const = entry.const
    for field in ('const', 'raw_zh', 'en', 'th', 'entry_class', 'kind', 'catalog',
                  'cache_zh', 'cache_en', 'cache_th', 'migration_source'):
        if field in patch:
            value = patch[field]
            if field == 'entry_class':
                entry.entry_class = str(value)
            else:
                setattr(entry, field, '' if value is None else str(value))

    if 'class' in patch:
        entry.entry_class = str(patch['class'])

    if entry.const and entry.const != old_const:
        history = list(entry.const_history)
        if old_const and old_const not in history:
            history.append(old_const)
        entry.const_history = history

    if 'th' in patch:
        entry.th_from_po = False
        entry.pending_th = None

    entry.revision += 1
    entry.rehash()
    return entry


def rename_msgid(doc: RegistryDocument, old_msgid: str, new_msgid: str) -> RegistryEntry:
    if old_msgid not in doc.entries:
        raise KeyError(old_msgid)
    if new_msgid in doc.entries and new_msgid != old_msgid:
        raise ValueError(f'msgid already exists: {new_msgid}')
    entry = doc.entries.pop(old_msgid)
    entry.msgid = new_msgid
    entry.revision += 1
    entry.rehash()
    doc.entries[new_msgid] = entry
    return entry
