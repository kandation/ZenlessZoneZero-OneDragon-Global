"""Scan zzz_od for game/OCR i18n gaps (strings that should use Lng keys + game catalog).

Usage:
  uv run python tools/scan_game_ocr_gaps.py
  uv run python tools/scan_game_ocr_gaps.py --summary

Report: .debug/i18n/game_ocr_gaps.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parents[1]
_ZZZ_OD = _ROOT / 'src' / 'zzz_od'
_OUT = _ROOT / '.debug' / 'i18n' / 'game_ocr_gaps.json'

_CJK_RE = re.compile(r'[\u4e00-\u9fff]')
_OP_NAME_RE = re.compile(r"""op_name\s*=\s*(['"])(?P<text>(?:\\.|(?!\1).)*)\1""")
_OP_NODE_RE = re.compile(r"""@operation_node\s*\(\s*(['"])(?P<text>(?:\\.|(?!\1).)*)\1""")
_NODE_FROM_RE = re.compile(
    r"""@node_from\([^)]*?\b(?:from_name|status)\s*=\s*(['"])(?P<text>(?:\\.|(?!\1).)*)\1"""
)
_GT_GAME_ZH_RE = re.compile(
    r"""gt\s*\(\s*(['"])(?P<text>(?:\\.|(?!\1).)*)\1\s*,\s*['\"]game['\"]\s*\)"""
)
_GT_ZH_RE = re.compile(r"""gt\s*\(\s*(['"])(?P<text>(?:\\.|(?!\1).)*)\1\s*\)""")


def _has_cjk(text: str) -> bool:
    return bool(_CJK_RE.search(text))


def _is_lng_key(text: str) -> bool:
    return text.startswith('lng_')


def _scan_file(path: Path) -> list[dict[str, Any]]:
    rel = path.relative_to(_ROOT).as_posix()
    text = path.read_text(encoding='utf-8')
    rows: list[dict[str, Any]] = []

    def add(category: str, line: int, snippet: str, text_val: str) -> None:
        if not _has_cjk(text_val):
            return
        rows.append({
            'file': rel,
            'line': line,
            'category': category,
            'text': text_val[:200],
            'snippet': snippet.strip()[:120],
        })

    for i, line in enumerate(text.splitlines(), start=1):
        for m in _OP_NODE_RE.finditer(line):
            val = m.group('text')
            if not _is_lng_key(val):
                add('operation_node_id', i, line, val)
        for m in _NODE_FROM_RE.finditer(line):
            val = m.group('text')
            if not _is_lng_key(val):
                add('node_from_key', i, line, val)
        for m in _OP_NAME_RE.finditer(line):
            val = m.group('text')
            if not _is_lng_key(val) and 'Lng.' not in line:
                add('op_name_display', i, line, val)
        for m in _GT_GAME_ZH_RE.finditer(line):
            val = m.group('text')
            if not _is_lng_key(val) and 'Lng.' not in line:
                add('gt_game_msgid', i, line, val)
        for m in _GT_ZH_RE.finditer(line):
            if ', \'game\'' in line or ', "game"' in line:
                continue
            val = m.group('text')
            if not _is_lng_key(val) and 'Lng.' not in line and _has_cjk(val):
                add('gt_ui_chinese_msgid', i, line, val)

    return rows


def scan_all() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for path in sorted(_ZZZ_OD.rglob('*.py')):
        if '__pycache__' in path.parts:
            continue
        rows.extend(_scan_file(path))
    return rows


def print_summary(rows: list[dict[str, Any]]) -> None:
    from collections import Counter

    by_cat = Counter(r['category'] for r in rows)
    print('[game OCR gaps]')
    for cat, n in by_cat.most_common():
        print(f'  {cat}: {n}')
    print(f'  total: {len(rows)}')
    files = {r['file'] for r in rows}
    print(f'  files: {len(files)}')


def main() -> None:
    if str(_ROOT) not in sys.path:
        sys.path.insert(0, str(_ROOT))
    parser = argparse.ArgumentParser(description='Scan zzz_od game/OCR i18n gaps')
    parser.add_argument('--summary', action='store_true')
    args = parser.parse_args()

    rows = scan_all()
    _OUT.parent.mkdir(parents=True, exist_ok=True)
    _OUT.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'[PASS] wrote {_OUT} ({len(rows)} rows)')
    if args.summary:
        print_summary(rows)


if __name__ == '__main__':
    main()
