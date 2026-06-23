"""OCR i18n catalog tools — scan, categorize, and test by zzz_od operation area.

Separate from UI ``gt()`` / ``apply_scan_translations.py``.

Usage:
  uv run python tools/ocr_i18n.py categories
  uv run python tools/ocr_i18n.py scan
  uv run python tools/ocr_i18n.py scan --summary
  uv run python tools/ocr_i18n.py test operation.enter_game
  uv run python tools/ocr_i18n.py test operation.enter_game --locale en --debug

Reports: ``.debug/i18n/ocr_catalog.json``
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parents[1]
_SRC = _ROOT / 'src'
_OUT = _ROOT / '.debug' / 'i18n' / 'ocr_catalog.json'

_MSGID_RE = r"(?:Lng\.\w+|'(?:\\.|[^'\\])*'|\"(?:\\.|[^\"\\])*\")"
_GT_GAME_RE = re.compile(rf"""gt\s*\(\s*(?P<msg>{_MSGID_RE})\s*,\s*['\"]game['\"]\s*\)""")
_OCR_PLAIN_RE = re.compile(rf"""ocr_text\s*\(\s*(?P<msg>{_MSGID_RE})""")


def _normalize_msgid(raw: str) -> str:
    raw = raw.strip()
    if raw.startswith('Lng.'):
        from one_dragon.i18n import Lng

        attr = raw.split('.', 1)[1]
        return str(getattr(Lng, attr, raw))
    if (raw.startswith("'") and raw.endswith("'")) or (raw.startswith('"') and raw.endswith('"')):
        import ast

        try:
            return ast.literal_eval(raw)
        except (SyntaxError, ValueError):
            return raw[1:-1]
    return raw


def _scan_file(path: Path) -> list[dict[str, Any]]:
    from zzz_od.i18n.categories import category_for_source_file

    rel = path.relative_to(_ROOT).as_posix()
    category = category_for_source_file(rel)
    text = path.read_text(encoding='utf-8')
    rows: list[dict[str, Any]] = []
    seen: set[tuple[int, str]] = set()

    for line_no, line in enumerate(text.splitlines(), start=1):
        for pattern in (_OCR_PLAIN_RE, _GT_GAME_RE):
            for m in pattern.finditer(line):
                msgid = _normalize_msgid(m.group('msg'))
                key = (line_no, msgid)
                if key in seen:
                    continue
                seen.add(key)
                rows.append({
                    'file': rel,
                    'line': line_no,
                    'category': category,
                    'msgid': msgid,
                    'legacy_gt_game': "gt(" in m.group(0) and "'game'" in line or '"game"' in line,
                    'snippet': line.strip()[:120],
                })
    return rows


def cmd_scan(args: argparse.Namespace) -> int:
    rows: list[dict[str, Any]] = []
    for path in sorted(_SRC.rglob('*.py')):
        if '__pycache__' in path.parts:
            continue
        rel = path.relative_to(_ROOT).as_posix()
        if not (rel.startswith('src/zzz_od/') or rel.startswith('src/one_dragon/base/')):
            continue
        rows.extend(_scan_file(path))

    _OUT.parent.mkdir(parents=True, exist_ok=True)
    _OUT.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'[PASS] scan: {len(rows)} OCR string refs -> {_OUT}')
    if args.summary:
        by_cat = Counter(r['category'] for r in rows)
        print('\nBy category:')
        for cat, n in by_cat.most_common():
            print(f'  {cat}: {n}')
        legacy = sum(1 for r in rows if r.get('legacy_gt_game'))
        print(f'\nlegacy gt(..., "game"): {legacy}')
    return 0


def cmd_categories(_: argparse.Namespace) -> int:
    from zzz_od.i18n.categories import list_categories

    print('OCR categories (test one at a time):\n')
    for info in list_categories():
        hint = f'  hint: {info.test_hint}' if info.test_hint else ''
        print(f'  {info.id}')
        print(f'    {info.label}{hint}')
        for pfx in info.path_prefixes[:2]:
            print(f'    - {pfx}')
        if len(info.path_prefixes) > 2:
            print(f'    - ... +{len(info.path_prefixes) - 2} paths')
        print()
    return 0


def cmd_test(args: argparse.Namespace) -> int:
    from one_dragon.i18n.ocr_text import ocr_text, set_ocr_debug, set_ocr_locale
    from zzz_od.i18n.categories import category_info

    cat = args.category
    info = category_info(cat)
    if info is None:
        print(f'[ERROR] unknown category: {cat}')
        print('Run: uv run python tools/ocr_i18n.py categories')
        return 1

    locale = args.locale or 'zh'
    set_ocr_locale(locale)
    if args.debug:
        set_ocr_debug(True)

    if _OUT.is_file():
        rows = json.loads(_OUT.read_text(encoding='utf-8'))
    else:
        rows = []
        for path in sorted(_SRC.rglob('*.py')):
            if '__pycache__' in path.parts:
                continue
            rows.extend(_scan_file(path))

    msgids: dict[str, list[str]] = defaultdict(list)
    for row in rows:
        if row['category'] == cat:
            msgids[row['msgid']].append(row['file'])

    if not msgids:
        print(f'[WARN] no OCR strings in category {cat}; run scan first')
        return 0

    print(f'=== test {cat} ({info.label}) locale={locale} ===')
    if info.test_hint:
        print(f'hint: {info.test_hint}')
    print(f'strings: {len(msgids)}\n')

    for msgid, files in sorted(msgids.items()):
        resolved = ocr_text(msgid, category=cat)
        print(f'  {msgid!r}')
        print(f'    -> {resolved!r}')
        print(f'    refs: {files[0]}' + (f' (+{len(files)-1})' if len(files) > 1 else ''))
    return 0


def main() -> int:
    if str(_ROOT) not in sys.path:
        sys.path.insert(0, str(_ROOT))

    parser = argparse.ArgumentParser(description='OCR i18n by zzz_od category')
    sub = parser.add_subparsers(dest='cmd', required=True)

    p_scan = sub.add_parser('scan', help='Build categorized OCR string catalog')
    p_scan.add_argument('--summary', action='store_true')
    p_scan.set_defaults(func=cmd_scan)

    sub.add_parser('categories', help='List testable categories').set_defaults(func=cmd_categories)

    p_test = sub.add_parser('test', help='Resolve all OCR strings for one category')
    p_test.add_argument('category', help='e.g. operation.enter_game')
    p_test.add_argument('--locale', choices=['zh', 'en', 'th'], default='zh')
    p_test.add_argument('--debug', action='store_true', help='Log each ocr_text() lookup')
    p_test.set_defaults(func=cmd_test)

    args = parser.parse_args()
    return int(args.func(args))


if __name__ == '__main__':
    raise SystemExit(main())
