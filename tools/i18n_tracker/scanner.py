"""Scan src/zzz_od for translatable operation strings and link to Lng keys."""

from __future__ import annotations

import ast
import hashlib
import re
from pathlib import Path

from tools.i18n_tracker.models import RegistryEntry, SourceRef

_ROOT = Path(__file__).resolve().parents[2]
_ZZZ_OD = _ROOT / 'src' / 'zzz_od'
_LNG_KEYS = _ROOT / 'src' / 'one_dragon' / 'i18n' / 'lng_keys.py'
_CHINESE_RE = re.compile(r'[\u4e00-\u9fff]')

_LNG_ATTR_RE = re.compile(r'\bLng\.([A-Z][A-Z0-9_]*)\b')
_GT_LNG_RE = re.compile(r"""gt\s*\(\s*Lng\.([A-Z][A-Z0-9_]*)\s*[,)]""")
_OPERATION_NODE_LNG_RE = re.compile(
    r"""@operation_node\s*\(\s*Lng\.([A-Z][A-Z0-9_]*)\s*[,)]"""
)
_NODE_FROM_LNG_RE = re.compile(
    r"""@node_from\([^)]*?\b(?:from_name|status)\s*=\s*Lng\.([A-Z][A-Z0-9_]*)\s*[,)]"""
)
_LOG_NT_RE = re.compile(
    r"""log_(?:info|debug|warning|error)\s*\(\s*\*log_(?:nt|pt)\s*\(\s*(['"])(?P<msg>(?:\\.|(?!\1).)*)\1"""
)
_CHINESE_LITERAL_RE = re.compile(
    r"""(?:gt|round_(?:success|fail|retry))\s*\([^)]*?(['"])(?P<msg>(?:\\.|(?!\1).)*)\1"""
)


def _load_lng_maps() -> tuple[dict[str, str], dict[str, str]]:
    """Return const->msgid and msgid->const from lng_keys.py."""
    const_to_msgid: dict[str, str] = {}
    msgid_to_const: dict[str, str] = {}
    if not _LNG_KEYS.is_file():
        return const_to_msgid, msgid_to_const
    text = _LNG_KEYS.read_text(encoding='utf-8')
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        name, _, value = line.partition('=')
        const = name.strip()
        value = value.strip().strip("'\"")
        if const.isupper() and value.startswith('lng_'):
            const_to_msgid[const] = value
            msgid_to_const[value] = const
    return const_to_msgid, msgid_to_const


def _class_from_msgid(msgid: str) -> str:
    if msgid.startswith('lng_op_'):
        return 'op'
    if msgid.startswith('lng_status_'):
        return 'status'
    if msgid.startswith('lng_ui_'):
        return 'ui'
    if msgid.startswith('lng_log_'):
        return 'log'
    if msgid.startswith('lng_ocr_'):
        return 'ocr'
    if msgid.startswith('lng_game_'):
        return 'game'
    return 'unknown'


def _decode_py_string(raw: str, quote: str) -> str:
    try:
        return ast.literal_eval(f'{quote}{raw}{quote}')
    except (SyntaxError, ValueError):
        return raw


def _rel(path: Path) -> str:
    try:
        return path.relative_to(_ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _scan_file(
    path: Path,
    const_to_msgid: dict[str, str],
    msgid_to_const: dict[str, str],
) -> dict[str, RegistryEntry]:
    text = path.read_text(encoding='utf-8')
    rel = _rel(path)
    found: dict[str, RegistryEntry] = {}

    def add(msgid: str, const: str, kind: str, line_no: int, snippet: str, raw_zh: str = '') -> None:
        if not msgid:
            return
        if msgid not in found:
            found[msgid] = RegistryEntry(
                msgid=msgid,
                const=const or msgid_to_const.get(msgid, ''),
                catalog='ui' if not msgid.startswith('lng_log_') else 'log',
                entry_class=_class_from_msgid(msgid),
                kind=kind,
                raw_zh=raw_zh,
            )
        entry = found[msgid]
        if const and not entry.const:
            entry.const = const
        if raw_zh and not entry.raw_zh:
            entry.raw_zh = raw_zh
        entry.sources.append(SourceRef(file=rel, line=line_no, kind=kind, snippet=snippet[:120]))
        entry.rehash()

    for line_no, line in enumerate(text.splitlines(), start=1):
        for const in _LNG_ATTR_RE.findall(line):
            msgid = const_to_msgid.get(const, '')
            if msgid:
                add(msgid, const, 'lng_ref', line_no, line.strip())

        for const in _GT_LNG_RE.findall(line):
            msgid = const_to_msgid.get(const, '')
            if msgid:
                add(msgid, const, 'gt', line_no, line.strip())

        for const in _OPERATION_NODE_LNG_RE.findall(line):
            msgid = const_to_msgid.get(const, '')
            if msgid:
                add(msgid, const, 'operation_node', line_no, line.strip())

        for const in _NODE_FROM_LNG_RE.findall(line):
            msgid = const_to_msgid.get(const, '')
            if msgid:
                add(msgid, const, 'node_from', line_no, line.strip())

        for match in _LOG_NT_RE.finditer(line):
            quote = match.group(1)
            msg = _decode_py_string(match.group('msg'), quote)
            if msg and not _CHINESE_RE.search(msg):
                log_id = f'log:{hashlib.md5(msg.encode()).hexdigest()[:12]}'
                entry = found.get(log_id)
                if entry is None:
                    entry = RegistryEntry(
                        msgid=log_id,
                        const='',
                        catalog='log',
                        entry_class='log',
                        kind='log_nt',
                        raw_zh='',
                        en=msg,
                    )
                    found[log_id] = entry
                entry.sources.append(
                    SourceRef(file=rel, line=line_no, kind='log_nt', snippet=line.strip()[:120])
                )
                entry.rehash()

        for match in _CHINESE_LITERAL_RE.finditer(line):
            quote = match.group(1)
            msg = _decode_py_string(match.group('msg'), quote)
            if not msg or not _CHINESE_RE.search(msg):
                continue
            kind = 'chinese_literal'
            if 'round_' in line:
                kind = 'round_status'
            elif 'gt(' in line:
                kind = 'gt_literal'
            pseudo = f'zh:{hashlib.md5(msg.encode()).hexdigest()[:12]}'
            add(pseudo, '', kind, line_no, line.strip(), raw_zh=msg)

    return found


def scan_zzz_od() -> dict[str, RegistryEntry]:
    const_to_msgid, msgid_to_const = _load_lng_maps()
    merged: dict[str, RegistryEntry] = {}
    if not _ZZZ_OD.is_dir():
        return merged
    for path in sorted(_ZZZ_OD.rglob('*.py')):
        if '__pycache__' in path.parts:
            continue
        for msgid, entry in _scan_file(path, const_to_msgid, msgid_to_const).items():
            if msgid not in merged:
                merged[msgid] = entry
            else:
                existing = merged[msgid]
                existing.sources.extend(entry.sources)
                if entry.const and not existing.const:
                    existing.const = entry.const
                if entry.raw_zh and not existing.raw_zh:
                    existing.raw_zh = entry.raw_zh
                existing.rehash()
    return merged
