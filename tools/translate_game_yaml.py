"""Translate game_data YAML strings into OCR catalogs (assets/text/ocr/*.po).

Chinese literals stay in YAML as msgids. Runtime ``ocr_text()`` / ``gt(..., 'game')``
resolves them to on-screen text for CN (zh) or global EN client (en).

Usage:
  uv run --env-file .env.local python tools/translate_game_yaml.py scan
  uv run --env-file .env.local python tools/translate_game_yaml.py scan --summary
  uv run --env-file .env.local python tools/translate_game_yaml.py translate
  uv run --env-file .env.local python tools/translate_game_yaml.py sync-po
  uv run --env-file .env.local python tools/translate_game_yaml.py compile
  uv run --env-file .env.local python tools/translate_game_yaml.py run

Cache: translations/game_ocr_cache.json
Report: .debug/i18n/game_yaml_catalog.json
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import re
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parents[1]
_GAME_DATA = _ROOT / 'assets' / 'game_data'
_SRC = _ROOT / 'src'
_OUT = _ROOT / '.debug' / 'i18n' / 'game_yaml_catalog.json'
_CACHE = _ROOT / 'translations' / 'game_ocr_cache.json'
_OCR_PO = _ROOT / 'assets' / 'text' / 'ocr'
_LNG_MAP = _ROOT / 'translations' / 'lng_key_map.json'

_CJK_RE = re.compile(r'[\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff]')
_GT_GAME_RE = re.compile(
    r"""gt\s*\(\s*(['"])(?P<msg>(?:\\.|(?!\1).)*)\1\s*,\s*['\"]game['\"]\s*\)"""
)
_OCR_TEXT_RE = re.compile(
    r"""ocr_text\s*\(\s*(?:Lng\.\w+|(['"])(?P<msg>(?:\\.|(?!\1).)*)\1)"""
)

# Fields passed to gt(..., 'game') / ocr_text() — not internal screen/area ids.
_OCR_SCALAR_KEYS = frozenset({
    'text', 'agent_name', 'event_name', 'entry_name', 'option_name',
    'area_name', 'tp_name', 'mission_type_name', 'mission_name',
    'category_name', 'tab_name', 'coffee_name', 'display_name',
    'investigation_strategy', 'name', 'mission_name_display',
    'mission_type_name_display', 'category', 'target_cn',
})
_LIST_KEYS = frozenset({'tp_list', 'goto_list'})

# screen_info internal ids — never OCR targets
_SCREEN_INFO_SKIP_KEYS = frozenset({'screen_name', 'area_name'})


@dataclass
class GameString:
    text: str
    kind: str
    sources: set[str] = field(default_factory=set)


def _has_cjk(text: str) -> bool:
    return bool(_CJK_RE.search(text))


def _kind_for(rel: str, key: str) -> str:
    rel_l = rel.replace('\\', '/')
    if '/agent/' in rel_l or key == 'agent_name':
        return 'character'
    if '/hollow_zero/' in rel_l or key in {'event_name', 'entry_name', 'option_name'}:
        return 'hollow_event'
    if 'map_area' in rel_l or key in {'area_name', 'tp_name'} or key == 'tp_list':
        return 'location'
    if 'compendium' in rel_l or key.startswith('mission'):
        return 'mission'
    if 'coffee' in rel_l:
        return 'coffee'
    if 'resonium' in rel_l:
        return 'resonium'
    if '/screen_info/' in rel_l or key == 'text':
        return 'screen_ui'
    return 'other'


def _add(bucket: dict[str, GameString], text: str, kind: str, source: str) -> None:
    text = text.strip()
    if not text or text.startswith('${') or text.startswith('lng_'):
        return
    if text not in bucket:
        bucket[text] = GameString(text=text, kind=kind)
    else:
        bucket[text].kind = bucket[text].kind if bucket[text].kind != 'other' else kind
    bucket[text].sources.add(source)


def _walk_yaml(obj: Any, *, rel: str, key: str | None, bucket: dict[str, GameString]) -> None:
    rel_l = rel.replace('\\', '/')
    if isinstance(obj, str):
        if '/screen_info/' in rel_l and key in _SCREEN_INFO_SKIP_KEYS:
            return
        if key in _OCR_SCALAR_KEYS or (key is None and _has_cjk(obj)):
            if _has_cjk(obj):
                _add(bucket, obj, _kind_for(rel, key or ''), f'{rel}:{key or "?"}')
        return
    if isinstance(obj, list):
        list_key = key or ''
        if list_key in _LIST_KEYS or list_key == 'tp_list':
            for item in obj:
                if isinstance(item, str) and _has_cjk(item):
                    _add(bucket, item, _kind_for(rel, 'tp_name'), f'{rel}:{list_key}')
                elif isinstance(item, dict):
                    _walk_yaml(item, rel=rel, key=None, bucket=bucket)
        else:
            for item in obj:
                _walk_yaml(item, rel=rel, key=key, bucket=bucket)
        return
    if isinstance(obj, dict):
        for k, v in obj.items():
            if '/screen_info/' in rel_l and k in _SCREEN_INFO_SKIP_KEYS:
                continue
            if (
                k in _OCR_SCALAR_KEYS
                or k in _LIST_KEYS
                or k in {
                    'area_list', 'category_list', 'mission_type_list', 'mission_list',
                    'options', 'entries', 'event_list', 'tp_list',
                }
                or isinstance(v, dict | list)
            ):
                _walk_yaml(v, rel=rel, key=k, bucket=bucket)


def _scan_yaml_files() -> dict[str, GameString]:
    bucket: dict[str, GameString] = {}
    if not _GAME_DATA.is_dir():
        return bucket
    for path in sorted(_GAME_DATA.rglob('*.yml')):
        rel = path.relative_to(_ROOT).as_posix()
        try:
            import yaml

            data = yaml.safe_load(path.read_text(encoding='utf-8'))
        except Exception:
            continue
        if data is not None:
            _walk_yaml(data, rel=rel, key=None, bucket=bucket)
    return bucket


def _decode_py_string(raw: str) -> str:
    try:
        return ast.literal_eval(raw)
    except (SyntaxError, ValueError):
        return raw


def _scan_python_game_refs(bucket: dict[str, GameString]) -> None:
    for path in sorted(_SRC.rglob('*.py')):
        if '__pycache__' in path.parts:
            continue
        rel = path.relative_to(_ROOT).as_posix()
        try:
            text = path.read_text(encoding='utf-8')
        except OSError:
            continue
        for m in _GT_GAME_RE.finditer(text):
            if 'Lng.' in m.group('msg'):
                continue
            msg = _decode_py_string(m.group('msg'))
            if _has_cjk(msg):
                _add(bucket, msg, 'python_ref', f'{rel}:gt_game')
        for m in _OCR_TEXT_RE.finditer(text):
            if m.group('msg') is None:
                continue
            msg = _decode_py_string(m.group('msg'))
            if _has_cjk(msg):
                _add(bucket, msg, 'python_ref', f'{rel}:ocr_text')


def _load_lng_game_keys() -> dict[str, str]:
    """lng_game_k_* -> Chinese source text."""
    if not _LNG_MAP.is_file():
        return {}
    data = json.loads(_LNG_MAP.read_text(encoding='utf-8'))
    key_to_zh: dict[str, str] = data.get('key_to_zh', {})
    return {k: v for k, v in key_to_zh.items() if k.startswith('lng_game_') and v}


def _lng_game_chinese() -> list[tuple[str, str]]:
    return [(cn, 'python_lng') for cn in _load_lng_game_keys().values()]


def scan_catalog() -> list[dict[str, Any]]:
    bucket = _scan_yaml_files()
    _scan_python_game_refs(bucket)
    rows = []
    for text in sorted(bucket):
        gs = bucket[text]
        rows.append({
            'text': text,
            'kind': gs.kind,
            'sources': sorted(gs.sources)[:5],
        })
    seen = {r['text'] for r in rows}
    for cn, kind in _lng_game_chinese():
        if cn not in seen:
            rows.append({'text': cn, 'kind': kind, 'sources': ['translations/lng_key_map.json']})
            seen.add(cn)
    rows.sort(key=lambda r: r['text'])
    return rows


def _load_cache() -> dict[str, dict[str, str]]:
    if not _CACHE.is_file():
        return {}
    data = json.loads(_CACHE.read_text(encoding='utf-8'))
    return data if isinstance(data, dict) else {}


def _save_cache(cache: dict[str, dict[str, str]]) -> None:
    _CACHE.parent.mkdir(parents=True, exist_ok=True)
    _CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding='utf-8')


def _is_usable_en(en: str, zh: str) -> bool:
    return bool(en and en.strip() and en.strip() != zh.strip())


def _is_usable_th(th: str, zh: str) -> bool:
    return bool(th and th.strip() and th.strip() != zh.strip())


_SYSTEM = (
    'You translate Simplified Chinese strings from Zenless Zone Zero (绝区零) '
    'into the EXACT on-screen English text used by the global/NA game client. '
    'These strings are OCR match targets for game automation — spelling and casing must match the game UI.\n\n'
    'Rules:\n'
    '- Agent/character names: use official global Latin names (e.g. 安比→Anby Demara, 艾莲→Ellen Joe, '
    '妮可→Nicole Demara). Keep Latin in en even for names.\n'
    '- Locations/shops: official EN map names (六分街→Sixth Street, 汀曼咖啡→Coffee Shop, '
    '随便观→Suibian Temple, 德丰大押→Dew Feng Pawnshop).\n'
    '- Hollow Zero / Lost Void terms: official EN (零号空洞→Hollow Zero, 迷失之地→Lost Void, '
    '鸣徽→Resonia, 武备→Gear).\n'
    '- UI buttons/labels: exact EN client wording (确认→Confirm, 取消→Cancel).\n'
    '- Skills/moves/resonia: official EN localization when known.\n'
    '- Preserve brackets/punctuation structure ([空洞]→[Hollow] if that is EN client style).\n'
    '- Keep Latin acronyms unchanged (HDD, UP, etc.).\n'
    '- zh must equal the input Chinese (CN client display).\n'
    '- en must be what the EN game client shows — not a free translation.\n'
    '- If unsure, prefer widely used global ZZZ wiki/official terms.\n'
    'Return JSON only: {"items":[{"id":<int>,"zh":"...","en":"..."}]}'
)


def translate_cache(
    cache: dict[str, dict[str, str]],
    pending: list[tuple[str, str]],
    *,
    batch_size: int = 25,
) -> int:
    from tools.deepseek_client import chat_json

    todo = [(zh, kind) for zh, kind in pending if not _is_usable_en(cache.get(zh, {}).get('en', ''), zh)]
    if not todo:
        print('[INFO] translate: nothing pending')
        return 0

    done = 0
    for i in range(0, len(todo), batch_size):
        batch = todo[i: i + batch_size]
        payload = [{'id': j + 1, 'zh': zh, 'kind': kind} for j, (zh, kind) in enumerate(batch)]
        print(f'  [API] batch {i // batch_size + 1}: {len(batch)} strings...')
        try:
            resp = chat_json(_SYSTEM, json.dumps(payload, ensure_ascii=False), timeout_sec=300)
        except RuntimeError as exc:
            print(f'  [WARN] {exc}')
            break
        items = resp if isinstance(resp, list) else resp.get('items') or []
        id_to_zh = {j + 1: zh for j, (zh, _) in enumerate(batch)}
        for item in items:
            bid = int(item.get('id', -1))
            zh = id_to_zh.get(bid)
            en = str(item.get('en') or '').strip()
            cn = str(item.get('zh') or zh or '').strip()
            if zh and _is_usable_en(en, zh):
                cache[zh] = {'zh': cn or zh, 'en': en, 'kind': cache.get(zh, {}).get('kind', '')}
                done += 1
        _save_cache(cache)
    return done


def sync_po(cache: dict[str, dict[str, str]]) -> None:
    import polib

    if str(_ROOT) not in sys.path:
        sys.path.insert(0, str(_ROOT))
    from tools.ocr_key_registry import build_registry

    registry = build_registry(cache)
    keys: dict[str, dict[str, str]] = registry['keys']

    # lng_game_k_* msgids (legacy Python keys — migrate to lng_ocr_* over time)
    lng_entries: dict[str, tuple[str, str]] = {}
    for lng_key, cn in _load_lng_game_keys().items():
        ocr_key = registry['zh_to_key'].get(cn)
        if ocr_key:
            meta = keys[ocr_key]
            lng_entries[lng_key] = (str(meta.get('zh', cn)), str(meta.get('en', cn)))
            continue
        en = cache.get(cn, {}).get('en', '')
        lng_entries[lng_key] = (cn, en if _is_usable_en(en, cn) else cn)

    for lang in ('zh', 'en', 'th'):
        po_path = _OCR_PO / f'{lang}.po'
        po = polib.pofile(str(po_path)) if po_path.is_file() else polib.POFile()
        existing = {e.msgid: e for e in po}

        for ocr_key, meta in sorted(keys.items()):
            zh = str(meta.get('zh', ''))
            en = str(meta.get('en', ''))
            th = str(meta.get('th', ''))
            if lang == 'zh':
                msgstr = zh
            elif lang == 'th':
                msgstr = th if _is_usable_th(th, zh) else en
            else:
                msgstr = en
            if ocr_key in existing:
                existing[ocr_key].msgstr = msgstr
            else:
                po.append(polib.POEntry(msgid=ocr_key, msgstr=msgstr))

        for lng_key, (cn, en_text) in sorted(lng_entries.items()):
            msgstr = cn if lang == 'zh' else en_text
            if lng_key in existing:
                existing[lng_key].msgstr = msgstr
            else:
                po.append(polib.POEntry(msgid=lng_key, msgstr=msgstr))

        po.save(str(po_path))
        print(f'[PASS] sync-po {po_path.name}: {len(keys)} lng_ocr + {len(lng_entries)} lng_game keys')


def compile_po() -> None:
    env = os.environ.copy()
    src = str(_ROOT / 'src')
    env['PYTHONPATH'] = src + (os.pathsep + env['PYTHONPATH'] if env.get('PYTHONPATH') else '')
    cmd = [sys.executable, str(_ROOT / 'src' / 'one_dragon' / 'devtools' / 'compile_po.py')]
    subprocess.check_call(cmd, cwd=_ROOT, env=env)
    print('[PASS] compiled .mo files')


def cmd_scan(args: argparse.Namespace) -> None:
    rows = scan_catalog()
    _OUT.parent.mkdir(parents=True, exist_ok=True)
    _OUT.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'[PASS] scan: {len(rows)} strings -> {_OUT}')
    if args.summary:
        by_kind = Counter(r['kind'] for r in rows)
        print('\nBy kind:')
        for kind, n in by_kind.most_common():
            print(f'  {kind}: {n}')


def cmd_translate(args: argparse.Namespace) -> None:
    rows = scan_catalog()
    _OUT.parent.mkdir(parents=True, exist_ok=True)
    _OUT.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
    cache = _load_cache()
    for row in rows:
        zh = row['text']
        cache.setdefault(zh, {'zh': zh, 'en': '', 'kind': row.get('kind', '')})
    pending = [(r['text'], r.get('kind', 'other')) for r in rows]
    n = translate_cache(cache, pending, batch_size=args.batch_size)
    print(f'[PASS] translated {n} new; cache {len(cache)} total')


def cmd_sync_po(_: argparse.Namespace) -> None:
    cache = _load_cache()
    if not cache:
        print('[WARN] empty cache — run translate first')
        return
    sync_po(cache)


def cmd_compile(_: argparse.Namespace) -> None:
    compile_po()


def cmd_run(args: argparse.Namespace) -> None:
    cmd_scan(args)
    cmd_translate(args)
    cmd_sync_po(args)
    cmd_compile(args)


def main() -> None:
    if str(_ROOT) not in sys.path:
        sys.path.insert(0, str(_ROOT))
    parser = argparse.ArgumentParser(description='Translate game_data YAML for OCR i18n')
    sub = parser.add_subparsers(dest='cmd', required=True)

    p_scan = sub.add_parser('scan')
    p_scan.add_argument('--summary', action='store_true')
    p_scan.set_defaults(func=cmd_scan)

    p_tr = sub.add_parser('translate')
    p_tr.add_argument('--batch-size', type=int, default=25)
    p_tr.set_defaults(func=cmd_translate)

    sub.add_parser('sync-po').set_defaults(func=cmd_sync_po)
    sub.add_parser('compile').set_defaults(func=cmd_compile)

    p_run = sub.add_parser('run')
    p_run.add_argument('--summary', action='store_true')
    p_run.add_argument('--batch-size', type=int, default=25)
    p_run.set_defaults(func=cmd_run)

    args = parser.parse_args()
    args.func(args)


if __name__ == '__main__':
    main()
