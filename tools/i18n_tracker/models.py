"""Data models for the operation i18n translation tracker."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from typing import Any


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


def entry_hash(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(canonical.encode('utf-8')).hexdigest()[:16]


@dataclass
class SourceRef:
    file: str
    line: int
    kind: str
    snippet: str = ''

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SourceRef:
        return cls(
            file=str(data.get('file', '')),
            line=int(data.get('line', 0)),
            kind=str(data.get('kind', '')),
            snippet=str(data.get('snippet', '')),
        )


@dataclass
class RegistryEntry:
    msgid: str
    const: str
    catalog: str = 'ui'
    entry_class: str = 'op'
    kind: str = 'unknown'
    raw_zh: str = ''
    en: str = ''
    th: str = ''
    sources: list[SourceRef] = field(default_factory=list)
    revision: int = 1
    content_hash: str = ''
    th_from_po: bool = False
    pending_th: str | None = None
    const_history: list[str] = field(default_factory=list)
    cache_zh: str = ''
    cache_en: str = ''
    cache_th: str = ''
    migration_source: str = ''

    def canonical_payload(self) -> dict[str, Any]:
        return {
            'msgid': self.msgid,
            'const': self.const,
            'catalog': self.catalog,
            'class': self.entry_class,
            'kind': self.kind,
            'raw_zh': self.raw_zh,
            'en': self.en,
            'th': self.th,
        }

    def rehash(self) -> None:
        self.content_hash = entry_hash(self.canonical_payload())

    def to_dict(self) -> dict[str, Any]:
        return {
            'msgid': self.msgid,
            'const': self.const,
            'catalog': self.catalog,
            'class': self.entry_class,
            'kind': self.kind,
            'raw_zh': self.raw_zh,
            'en': self.en,
            'th': self.th,
            'sources': [s.to_dict() for s in self.sources],
            'revision': self.revision,
            'content_hash': self.content_hash,
            'th_from_po': self.th_from_po,
            'pending_th': self.pending_th,
            'const_history': list(self.const_history),
            'cache_zh': self.cache_zh,
            'cache_en': self.cache_en,
            'cache_th': self.cache_th,
            'migration_source': self.migration_source,
        }

    @classmethod
    def from_dict(cls, msgid: str, data: dict[str, Any]) -> RegistryEntry:
        entry = cls(
            msgid=msgid,
            const=str(data.get('const', '')),
            catalog=str(data.get('catalog', 'ui')),
            entry_class=str(data.get('class', data.get('entry_class', 'op'))),
            kind=str(data.get('kind', 'unknown')),
            raw_zh=str(data.get('raw_zh', '')),
            en=str(data.get('en', '')),
            th=str(data.get('th', '')),
            sources=[SourceRef.from_dict(s) for s in data.get('sources', [])],
            revision=int(data.get('revision', 1)),
            content_hash=str(data.get('content_hash', '')),
            th_from_po=bool(data.get('th_from_po', False)),
            pending_th=data.get('pending_th'),
            const_history=list(data.get('const_history', [])),
            cache_zh=str(data.get('cache_zh', '')),
            cache_en=str(data.get('cache_en', '')),
            cache_th=str(data.get('cache_th', '')),
            migration_source=str(data.get('migration_source', '')),
        )
        if not entry.content_hash:
            entry.rehash()
        return entry


@dataclass
class FileFingerprint:
    path: str
    mtime_ns: int
    sha256: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> FileFingerprint:
        return cls(
            path=str(data['path']),
            mtime_ns=int(data['mtime_ns']),
            sha256=str(data['sha256']),
        )


@dataclass
class RegistryDocument:
    version: int = 1
    scope: str = 'src/zzz_od'
    updated_at: str = field(default_factory=utc_now_iso)
    files: dict[str, FileFingerprint] = field(default_factory=dict)
    entries: dict[str, RegistryEntry] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            'version': self.version,
            'scope': self.scope,
            'updated_at': self.updated_at,
            'files': {k: v.to_dict() for k, v in self.files.items()},
            'entries': {k: v.to_dict() for k, v in self.entries.items()},
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RegistryDocument:
        doc = cls(
            version=int(data.get('version', 1)),
            scope=str(data.get('scope', 'src/zzz_od')),
            updated_at=str(data.get('updated_at', utc_now_iso())),
            files={
                k: FileFingerprint.from_dict(v)
                for k, v in data.get('files', {}).items()
            },
            entries={
                k: RegistryEntry.from_dict(k, v)
                for k, v in data.get('entries', {}).items()
            },
        )
        return doc
