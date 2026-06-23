"""Scan operation status strings (round_fail / round_success / …) for UI i18n gaps.

Focused scanner — does not walk the whole repo unless asked. Uses the same
category ids as ``tools/ocr_i18n.py`` / ``zzz_od.i18n.categories``.

Usage:
  uv run python -m tools.operation_status_i18n categories
  uv run python -m tools.operation_status_i18n scan
  uv run python -m tools.operation_status_i18n scan --category operation.enter_game
  uv run python -m tools.operation_status_i18n scan --path src/zzz_od/operation/enter_game/
  uv run python -m tools.operation_status_i18n scan --summary

Reports: ``.debug/i18n/operation_status/<category>.json`` (plus ``_all.json`` when scanning multiple).
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_OUT_DIR = _ROOT / '.debug' / 'i18n' / 'operation_status'
_SRC = _ROOT / 'src'


def _resolve_paths(category: str | None, extra_paths: list[str]) -> list[Path]:
    paths: list[Path] = []
    if extra_paths:
        for raw in extra_paths:
            p = Path(raw)
            if not p.is_absolute():
                p = _ROOT / p
            if p.is_dir():
                paths.extend(sorted(p.rglob('*.py')))
            elif p.is_file():
                paths.append(p)
        return paths

    if category:
        from zzz_od.i18n.categories import category_info

        info = category_info(category)
        if info is None:
            raise SystemExit(f'Unknown category: {category!r}. Run: categories')
        for prefix in info.path_prefixes:
            base = _ROOT / prefix
            if base.is_dir():
                paths.extend(sorted(base.rglob('*.py')))
        return paths

    # Default: zzz_od operations + framework operation.py only (not entire src).
    for sub in (_SRC / 'zzz_od' / 'operation', _SRC / 'zzz_od' / 'application'):
        if sub.is_dir():
            paths.extend(sorted(sub.rglob('*.py')))
    fw = _SRC / 'one_dragon' / 'base' / 'operation' / 'operation.py'
    if fw.is_file():
        paths.append(fw)
    return paths


def cmd_categories(_args: argparse.Namespace) -> int:
    from zzz_od.i18n.categories import list_categories

    print('Operation status i18n categories (longest prefix wins):\n')
    for info in list_categories():
        prefixes = ', '.join(info.path_prefixes)
        print(f'  {info.id}')
        print(f'    {info.label}')
        print(f'    {prefixes}')
        if info.test_hint:
            print(f'    hint: {info.test_hint}')
        print()
    return 0


def cmd_scan(args: argparse.Namespace) -> int:
    if str(_ROOT) not in sys.path:
        sys.path.insert(0, str(_ROOT))
    src_path = str(_SRC)
    if src_path not in sys.path:
        sys.path.insert(0, src_path)

    from zzz_od.i18n.categories import category_for_source_file

    from tools.operation_status_i18n.scanner import scan_paths

    paths = _resolve_paths(args.category, args.path or [])
    if args.category and args.include_framework:
        fw = _SRC / 'one_dragon' / 'base' / 'operation' / 'operation.py'
        if fw.is_file() and fw not in paths:
            paths.append(fw)
    rows = scan_paths(_ROOT, paths, category_for_source_file)

    _OUT_DIR.mkdir(parents=True, exist_ok=True)
    if args.category:
        out_name = args.category.replace('.', '_') + '.json'
        out_files = [_OUT_DIR / out_name]
    elif args.path:
        out_files = [_OUT_DIR / 'custom.json']
    else:
        out_files = [_OUT_DIR / '_all.json']

    payload = rows
    for out in out_files:
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
        print(f'[PASS] wrote {out} ({len(rows)} findings)')

    # Also split per category when scanning broad scope.
    if not args.category and not args.path:
        by_cat: dict[str, list[dict]] = defaultdict(list)
        for row in rows:
            by_cat[row['category']].append(row)
        for cat_id, cat_rows in sorted(by_cat.items()):
            cat_out = _OUT_DIR / f'{cat_id.replace(".", "_")}.json'
            cat_out.write_text(json.dumps(cat_rows, ensure_ascii=False, indent=2), encoding='utf-8')

    if args.summary:
        _print_summary(rows)
    return 0


def _print_summary(rows: list[dict]) -> None:
    print('\n[operation status gaps]')
    print(f'  total: {len(rows)}')
    by_cat = Counter(r['category'] for r in rows)
    for cat, n in by_cat.most_common():
        print(f'  {cat}: {n}')
    by_fn = Counter(r['function'] for r in rows)
    print('\n  top functions:')
    for fn, n in by_fn.most_common(8):
        print(f'    {fn}: {n}')
    missing_po = sum(1 for r in rows if not r['in_th_po'])
    print(f'\n  missing th.po entry: {missing_po}')
    has_lng = sum(1 for r in rows if r.get('lng_key'))
    print(f'  has lng_key_map match: {has_lng}')


def main() -> int:
    parser = argparse.ArgumentParser(description='Scan operation status strings for i18n gaps')
    sub = parser.add_subparsers(dest='command', required=True)

    sub.add_parser('categories', help='List scannable categories').set_defaults(func=cmd_categories)

    p_scan = sub.add_parser('scan', help='Scan status strings')
    p_scan.add_argument('--category', help='e.g. operation.enter_game')
    p_scan.add_argument('--path', action='append', help='File or directory (repeatable)')
    p_scan.add_argument(
        '--include-framework',
        action='store_true',
        help='Also scan src/one_dragon/base/operation/operation.py with --category',
    )
    p_scan.add_argument('--summary', action='store_true')
    p_scan.set_defaults(func=cmd_scan)

    args = parser.parse_args()
    return args.func(args)


if __name__ == '__main__':
    raise SystemExit(main())
