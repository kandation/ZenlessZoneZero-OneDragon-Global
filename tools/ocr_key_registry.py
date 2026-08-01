"""Build ``lng_ocr_*`` registry and migrate OCR ``.po`` msgids off Chinese literals.

Usage:
  uv run python tools/ocr_key_registry.py build
  uv run python tools/ocr_key_registry.py build --write-lng-keys
  uv run python tools/ocr_key_registry.py migrate-po
  uv run python tools/ocr_key_registry.py run
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parents[1]
_CACHE = _ROOT / 'translations' / 'game_ocr_cache.json'
_REGISTRY = _ROOT / 'translations' / 'ocr_key_map.json'
_OCR_PO = _ROOT / 'assets' / 'text' / 'ocr'
_LNG_KEYS = _ROOT / 'src' / 'one_dragon' / 'i18n' / 'lng_keys.py'

_CJK_RE = re.compile(r'[\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff]')


def _slug_from_en(en: str) -> str:
    s = en.strip().lower()
    s = re.sub(r'[^\w\s-]', '', s)
    s = re.sub(r'[\s\-]+', '_', s).strip('_')
    if not s or not re.search(r'[a-z0-9]', s):
        return ''
    return s[:48]


def _make_key(zh: str, en: str, used: set[str]) -> str:
    slug = _slug_from_en(en)
    if not slug or _CJK_RE.search(slug) or slug == zh.strip().lower():
        slug = f'k_{hashlib.md5(zh.encode("utf-8")).hexdigest()[:10]}'
    key = f'lng_ocr_{slug}'
    if key in used:
        key = f'lng_ocr_{slug}_{hashlib.md5(zh.encode("utf-8")).hexdigest()[:6]}'
    used.add(key)
    return key


def _key_to_const(key: str) -> str:
    body = key[len('lng_ocr_'):] if key.startswith('lng_ocr_') else key
    return 'OCR_' + body.upper()


def build_registry(cache: dict[str, dict[str, str]]) -> dict[str, Any]:
    used: set[str] = set()
    keys: dict[str, dict[str, str]] = {}
    zh_to_key: dict[str, str] = {}

    for zh in sorted(cache):
        row = cache.get(zh, {})
        en = str(row.get('en') or '').strip()
        th = str(row.get('th') or '').strip()
        kind = str(row.get('kind') or 'other')
        key = _make_key(zh, en, used)
        keys[key] = {
            'zh': zh,
            'en': en or zh,
            'th': th,
            'kind': kind,
        }
        zh_to_key[zh] = key

    return {'keys': keys, 'zh_to_key': zh_to_key}


def cmd_build(args: argparse.Namespace) -> int:
    cache: dict[str, dict[str, str]] = {}
    if _CACHE.is_file():
        raw = json.loads(_CACHE.read_text(encoding='utf-8'))
        if isinstance(raw, dict):
            cache = raw

    registry = build_registry(cache)
    keys = registry['keys']
    _REGISTRY.parent.mkdir(parents=True, exist_ok=True)
    _REGISTRY.write_text(json.dumps(registry, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'[PASS] registry: {len(keys)} lng_ocr_* keys -> {_REGISTRY}')

    if args.write_lng_keys:
        _append_lng_ocr_constants(keys)
    return 0


def _append_lng_ocr_constants(keys: dict[str, dict[str, str]]) -> None:
    """Append ``OCR_*`` constants for Python call sites (idempotent block)."""
    text = _LNG_KEYS.read_text(encoding='utf-8')
    marker_start = '    # --- OCR catalog keys (tools/ocr_key_registry.py) ---'
    marker_end = '    # --- end OCR catalog keys ---'
    if marker_start in text:
        start = text.index(marker_start)
        end = text.index(marker_end, start) + len(marker_end)
        text = text[:start] + text[end:]

    # Only export keys referenced from Python literals (common UI + enter_game)
    priority_zh = {
        '更多', '登出', '确认', '确定', '取消', '兑换码', '点击进入游戏',
        '咖啡店', '音像店', '改装店', '电玩店', '报刊亭', '喵吉长官',
    }
    lines = [marker_start]
    added = 0
    for key, meta in sorted(keys.items()):
        zh = meta.get('zh', '')
        if zh not in priority_zh:
            continue
        const = _key_to_const(key)
        lines.append(f"    {const} = '{key}'")
        added += 1
    lines.append(marker_end)
    lines.append('')

    insert_at = text.rfind('\n')
    if insert_at < 0:
        insert_at = len(text)
    new_text = text[:insert_at] + '\n' + '\n'.join(lines)
    _LNG_KEYS.write_text(new_text, encoding='utf-8')
    print(f'[PASS] lng_keys.py: appended {added} OCR_* constants')


def cmd_migrate_po(_: argparse.Namespace) -> int:
    import polib

    if not _REGISTRY.is_file():
        print('[FAIL] run build first', file=sys.stderr)
        return 1

    registry = json.loads(_REGISTRY.read_text(encoding='utf-8'))
    keys: dict[str, dict[str, str]] = registry.get('keys', {})
    zh_to_key: dict[str, str] = registry.get('zh_to_key', {})

    for lang in ('zh', 'en', 'th'):
        po_path = _OCR_PO / f'{lang}.po'
        if not po_path.is_file():
            continue
        po = polib.pofile(str(po_path))
        new_entries: list[polib.POEntry] = []
        migrated = 0
        kept = 0

        for entry in po:
            msgid = entry.msgid
            if is_lng_ocr(msgid):
                new_entries.append(entry)
                kept += 1
                continue

            key = zh_to_key.get(msgid)
            if not key and msgid.startswith('lng_game_'):
                new_entries.append(entry)
                kept += 1
                continue

            if not key:
                new_entries.append(entry)
                kept += 1
                continue

            meta = keys.get(key, {})
            if lang == 'zh':
                msgstr = meta.get('zh', msgid)
            elif lang == 'th':
                th = str(meta.get('th') or '').strip()
                msgstr = th if th and th != meta.get('zh') else meta.get('en', entry.msgstr)
            else:
                msgstr = meta.get('en', entry.msgstr)

            new_entries.append(polib.POEntry(msgid=key, msgstr=msgstr))
            migrated += 1

        po.clear()
        po.extend(new_entries)
        po.save(str(po_path))
        print(f'[PASS] migrate-po {po_path.name}: migrated={migrated} kept={kept}')

    return 0


def is_lng_ocr(msgid: str) -> bool:
    return bool(msgid) and msgid.startswith('lng_ocr_')


def main() -> int:
    parser = argparse.ArgumentParser(description='OCR lng_ocr_* registry tools')
    sub = parser.add_subparsers(dest='cmd', required=True)

    p_build = sub.add_parser('build', help='Build translations/ocr_key_map.json from game_ocr_cache.json')
    p_build.add_argument('--write-lng-keys', action='store_true', help='Append OCR_* constants to lng_keys.py')
    sub.add_parser('migrate-po', help='Rewrite ocr/*.po msgids to lng_ocr_* keys')
    sub.add_parser('run', help='build --write-lng-keys + migrate-po + compile')

    args = parser.parse_args()
    if args.cmd == 'build':
        return cmd_build(args)
    if args.cmd == 'migrate-po':
        return cmd_migrate_po(args)
    if args.cmd == 'run':
        cmd_build(argparse.Namespace(write_lng_keys=True))
        cmd_migrate_po(argparse.Namespace())
        import os
        import subprocess

        env = os.environ.copy()
        env['PYTHONPATH'] = str(_ROOT / 'src') + (os.pathsep + env['PYTHONPATH'] if env.get('PYTHONPATH') else '')
        subprocess.check_call([sys.executable, str(_ROOT / 'src' / 'one_dragon' / 'devtools' / 'compile_po.py')], env=env)
        print('[PASS] compile_po')
        return 0
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
