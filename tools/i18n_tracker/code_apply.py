"""Apply registry edits back to source code (const renames, msgid updates)."""

from __future__ import annotations

import re
from pathlib import Path

from tools.i18n_tracker.models import RegistryEntry

_ROOT = Path(__file__).resolve().parents[2]
_LNG_KEYS = _ROOT / 'src' / 'one_dragon' / 'i18n' / 'lng_keys.py'
_ZZZ_OD = _ROOT / 'src' / 'zzz_od'


def rename_const_in_code(old_const: str, new_const: str, *, scope: Path | None = None) -> list[str]:
    """Rename Lng.OLD_CONST to Lng.NEW_CONST under scope; update lng_keys.py."""
    if not old_const or not new_const or old_const == new_const:
        return []
    changed: list[str] = []
    pattern = re.compile(rf'\bLng\.{re.escape(old_const)}\b')

    search_root = scope or _ZZZ_OD
    for path in sorted(search_root.rglob('*.py')):
        if '__pycache__' in path.parts:
            continue
        text = path.read_text(encoding='utf-8')
        new_text, count = pattern.subn(f'Lng.{new_const}', text)
        if count:
            path.write_text(new_text, encoding='utf-8')
            changed.append(str(path.relative_to(_ROOT)))

    if _LNG_KEYS.is_file():
        text = _LNG_KEYS.read_text(encoding='utf-8')
        line_re = re.compile(rf'^(\s*){re.escape(old_const)}\s*=')
        new_lines: list[str] = []
        touched = False
        for line in text.splitlines():
            m = line_re.match(line)
            if m:
                new_lines.append(f'{m.group(1)}{new_const} ={line.split("=", 1)[1]}')
                touched = True
            else:
                new_lines.append(line)
        if touched:
            _LNG_KEYS.write_text('\n'.join(new_lines) + ('\n' if text.endswith('\n') else ''), encoding='utf-8')
            changed.append(str(_LNG_KEYS.relative_to(_ROOT)))
    return changed


def rename_msgid_in_po(old_msgid: str, new_msgid: str, catalog: str = 'ui') -> list[str]:
    import polib

    changed: list[str] = []
    po_root = _ROOT / 'assets' / 'text' / catalog
    for lang in ('en', 'th', 'zh'):
        path = po_root / f'{lang}.po'
        if not path.is_file():
            continue
        po = polib.pofile(str(path))
        hit = False
        for entry in po:
            if entry.msgid == old_msgid:
                entry.msgid = new_msgid
                hit = True
        if hit:
            po.save(str(path))
            changed.append(str(path.relative_to(_ROOT)))
    return changed


def apply_const_rename(entry: RegistryEntry, new_const: str) -> dict[str, list[str]]:
    old_const = entry.const
    files = rename_const_in_code(old_const, new_const)
    entry.const = new_const
    if old_const and old_const not in entry.const_history:
        entry.const_history.append(old_const)
    entry.revision += 1
    entry.rehash()
    return {'files': files}
