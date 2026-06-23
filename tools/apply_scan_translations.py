"""Translate and apply user-facing Chinese from chinese_scan.json via DeepSeek.

Skips game_data / operation_key / docstrings (use translate_comment_docs.py).

Workflow:
  uv run python tools/apply_scan_translations.py translate
  uv run python tools/apply_scan_translations.py apply
  uv run python tools/apply_scan_translations.py sync-po
  uv run python tools/apply_scan_translations.py run

Cache: translations/ui_user_facing_cache.json
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parents[1]
_SRC = _ROOT / 'src'
_SCAN_PATH = _ROOT / '.debug' / 'i18n' / 'chinese_scan.json'
_CACHE_PATH = _ROOT / 'translations' / 'ui_user_facing_cache.json'
_UI_PO = _ROOT / 'assets' / 'text' / 'ui'

_CJK_RE = re.compile(r'[\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff]')
_REAL_UI_CONTEXTS = frozenset({
    'gt(msgid)', 'argparse help=', 'print', 'print_message',
    'title=', 'content=', 'placeholder=', 'help=', 'text=', 'label=',
    'tip_title=', 'input_placeholder=', 'dialog_title=',
})
_GT_WRAP_CONTEXTS = frozenset({
    'argparse help=', 'print', 'print_message',
    'title=', 'content=', 'placeholder=', 'help=', 'text=', 'label=',
    'tip_title=', 'input_placeholder=', 'dialog_title=',
})


def _has_cjk(text: str) -> bool:
    return bool(_CJK_RE.search(text))


def _load_scan() -> list[dict[str, Any]]:
    if not _SCAN_PATH.is_file():
        raise FileNotFoundError(f'Run scan first: {_SCAN_PATH}')
    return json.loads(_SCAN_PATH.read_text(encoding='utf-8'))


def _ui_findings(scan: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        row for row in scan
        if row.get('category') == 'user_facing'
        and row.get('context') in _REAL_UI_CONTEXTS
        and _has_cjk(row.get('text', ''))
    ]


def _unique_zh(findings: list[dict[str, Any]]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for row in findings:
        text = row['text'].strip()
        if text not in seen:
            seen.add(text)
            out.append(text)
    return sorted(seen)


def _is_usable_en(en: str, zh: str) -> bool:
    if not en or not en.strip() or en.strip() == zh.strip():
        return False
    return not _has_cjk(en)


def _is_usable_th(th: str, en: str) -> bool:
    return bool(th and th.strip() and th.strip() != en.strip())


def translate_ui_cache(
    cache: dict[str, dict[str, str]],
    zh_texts: list[str],
    *,
    batch_size: int = 20,
) -> int:
    from tools.deepseek_client import chat_json

    pending = [z for z in zh_texts if not _is_usable_en(cache.get(z, {}).get('en', ''), z)]
    if not pending:
        print('[INFO] translate: nothing pending')
        return 0

    system = (
        'Translate Simplified Chinese UI strings for a game automation desktop app. '
        'Return JSON: {"items":[{"id":1,"en":"...","th":"..."}]}. '
        'English: concise developer-readable msgid. Thai: natural UI Thai. '
        'Preserve %(name)s placeholders and {braces} if present. No Chinese in en/th.'
    )
    done = 0
    for i in range(0, len(pending), batch_size):
        batch = pending[i: i + batch_size]
        payload = [{'id': j + 1, 'zh': t} for j, t in enumerate(batch)]
        print(f'  [API] batch {i // batch_size + 1}: {len(batch)} strings...')
        try:
            resp = chat_json(system, json.dumps(payload, ensure_ascii=False), timeout_sec=300)
        except RuntimeError as exc:
            print(f'  [WARN] {exc}')
            break
        items = resp if isinstance(resp, list) else resp.get('items') or []
        id_to_zh = {j + 1: t for j, t in enumerate(batch)}
        for item in items:
            bid = int(item.get('id', -1))
            zh = id_to_zh.get(bid)
            en = str(item.get('en') or '').strip()
            th = str(item.get('th') or '').strip()
            if zh and _is_usable_en(en, zh):
                cache[zh] = {'en': en, 'th': th if _is_usable_th(th, en) else en}
                done += 1
        _save_cache(cache)
    return done


def _save_cache(cache: dict[str, dict[str, str]]) -> None:
    _CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    _CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding='utf-8')


def _load_cache() -> dict[str, dict[str, str]]:
    if not _CACHE_PATH.is_file():
        return {}
    data = json.loads(_CACHE_PATH.read_text(encoding='utf-8'))
    return data if isinstance(data, dict) else {}


def _char_offset(text: str, lineno: int, col: int) -> int:
    lines = text.splitlines(keepends=True)
    return sum(len(lines[i]) for i in range(lineno - 1)) + col


def _span_for_node(source: str, node: ast.AST) -> tuple[int, int] | None:
    segment = ast.get_source_segment(source, node)
    if not segment:
        return None
    lines = source.splitlines(keepends=True)
    if not (1 <= node.lineno <= len(lines)):
        return None
    line_start = sum(len(lines[i]) for i in range(node.lineno - 1))
    line_text = lines[node.lineno - 1]
    idx = line_text.find(segment)
    if idx < 0:
        return None
    start = line_start + idx
    return start, start + len(segment)


def _ensure_gt_import(text: str) -> str:
    if 'from one_dragon.utils.i18_utils import gt' in text:
        return text
    lines = text.splitlines(keepends=True)
    insert_at = 0
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped or stripped.startswith('#'):
            i += 1
            continue
        if line[0] in ' \t':
            break
        if stripped.startswith('import ') or stripped.startswith('from '):
            insert_at = i + 1
            i += 1
            if '(' in stripped and ')' not in stripped:
                while i < len(lines):
                    if ')' in lines[i]:
                        insert_at = i + 1
                        i += 1
                        break
                    i += 1
            continue
        break
    lines.insert(insert_at, 'from one_dragon.utils.i18_utils import gt\n')
    return ''.join(lines)


class _Replacer(ast.NodeVisitor):
    def __init__(self, rel: str, source: str, cache: dict[str, dict[str, str]]) -> None:
        self.rel = rel
        self.source = source
        self.cache = cache
        self.replacements: list[tuple[int, int, str]] = []
        self.needs_gt = False

    def visit_Constant(self, node: ast.Constant) -> None:
        # Only replace via visit_Call to avoid duplicate spans.
        return

    def _map(self, zh: str) -> str | None:
        zh = zh.strip()
        row = self.cache.get(zh) or self.cache.get(zh[:200])
        if not row:
            return None
        en = row.get('en', '')
        return en if _is_usable_en(en, zh) else None

    def _schedule(self, node: ast.AST, zh: str, *, wrap_gt: bool, msgid_only: bool = False) -> None:
        en = self._map(zh)
        if not en:
            return
        span = _span_for_node(self.source, node)
        if not span:
            return
        start, end = span
        if msgid_only:
            new = repr(en)
        elif wrap_gt:
            new = f'gt({en!r})'
            self.needs_gt = True
        else:
            new = repr(en)
        self.replacements.append((start, end, new))

    def visit_Call(self, node: ast.Call) -> None:
        func_name = ''
        if isinstance(node.func, ast.Name):
            func_name = node.func.id
        elif isinstance(node.func, ast.Attribute):
            func_name = node.func.attr

        is_gt_call = func_name == 'gt'

        if is_gt_call and node.args:
            arg = node.args[0]
            if isinstance(arg, ast.Constant) and isinstance(arg.value, str) and _has_cjk(arg.value):
                self._schedule(arg, arg.value, wrap_gt=False, msgid_only=True)

        if func_name in {'print', 'print_message'}:
            for arg in node.args:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str) and _has_cjk(arg.value):
                    self._schedule(arg, arg.value, wrap_gt=True)

        for kw in node.keywords:
            if kw.arg in {
                'title', 'content', 'placeholder', 'help', 'text', 'label',
                'tip_title', 'input_placeholder', 'dialog_title',
            }:
                if isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                    if _has_cjk(kw.value.value):
                        self._schedule(kw.value, kw.value.value, wrap_gt=True)

        if not is_gt_call:
            for arg in node.args:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str) and _has_cjk(arg.value):
                    self._schedule(arg, arg.value, wrap_gt=True)

        self.generic_visit(node)

    def visit_JoinedStr(self, node: ast.JoinedStr) -> None:
        for value in node.values:
            if isinstance(value, ast.Constant) and isinstance(value.value, str) and _has_cjk(value.value):
                stripped = value.value.strip()
                if stripped and self._map(stripped):
                    self._schedule(value, stripped, wrap_gt=True)
                elif self._map(value.value):
                    self._schedule(value, value.value, wrap_gt=True)
        self.generic_visit(node)


def apply_ui_cache(cache: dict[str, dict[str, str]], *, dry_run: bool = False) -> int:
    findings = _ui_findings(_load_scan())
    targets = {row['file'] for row in findings}
    changed = 0
    for rel in sorted(targets):
        path = _ROOT / rel
        if not path.is_file():
            continue
        text = path.read_text(encoding='utf-8')
        try:
            tree = ast.parse(text, filename=rel)
        except SyntaxError:
            continue
        rep = _Replacer(rel, text, cache)
        rep.visit(tree)
        if not rep.replacements:
            continue
        # Drop overlapping spans (keep first scheduled per start).
        merged: list[tuple[int, int, str]] = []
        seen_spans: set[tuple[int, int]] = set()
        for start, end, new in sorted(rep.replacements, key=lambda x: x[0]):
            if (start, end) in seen_spans:
                continue
            if any(not (end <= s or start >= e) for s, e in seen_spans):
                continue
            seen_spans.add((start, end))
            merged.append((start, end, new))
        new_text = text
        for start, end, new in sorted(merged, key=lambda x: x[0], reverse=True):
            new_text = new_text[:start] + new + new_text[end:]
        if rep.needs_gt:
            new_text = _ensure_gt_import(new_text)
        if new_text != text:
            if not dry_run:
                path.write_text(new_text, encoding='utf-8')
            changed += 1
    return changed


def sync_po(cache: dict[str, dict[str, str]]) -> None:
    import polib

    for lang, _key in (('en', 'en'), ('zh', 'zh'), ('th', 'th')):
        po_path = _UI_PO / f'{lang}.po'
        po = polib.pofile(str(po_path)) if po_path.is_file() else polib.POFile()
        existing = {e.msgid: e for e in po}
        for zh, row in cache.items():
            en = row.get('en', '')
            if not _is_usable_en(en, zh):
                continue
            if lang == 'en':
                msgstr = en
            elif lang == 'zh':
                msgstr = zh
            else:
                msgstr = row.get('th') or en
            if en in existing:
                existing[en].msgstr = msgstr
            else:
                po.append(polib.POEntry(msgid=en, msgstr=msgstr))
        po.save(str(po_path))
    print(f'[INFO] sync-po: {len(cache)} UI msgids')


def cmd_translate(args: argparse.Namespace) -> None:
    cache = _load_cache()
    zh_texts = _unique_zh(_ui_findings(_load_scan()))
    n = translate_ui_cache(cache, zh_texts, batch_size=args.batch_size)
    print(f'[PASS] translated {n} new; cache size {len(cache)}')


def cmd_apply(args: argparse.Namespace) -> None:
    cache = _load_cache()
    n = apply_ui_cache(cache, dry_run=args.dry_run)
    print(f'[PASS] apply: {n} files {"(dry-run)" if args.dry_run else "updated"}')


def cmd_sync_po(_: argparse.Namespace) -> None:
    sync_po(_load_cache())


def cmd_run(args: argparse.Namespace) -> None:
    cmd_translate(args)
    apply_args = argparse.Namespace(dry_run=False)
    cmd_apply(apply_args)
    cmd_sync_po(args)


def main() -> None:
    if str(_ROOT) not in sys.path:
        sys.path.insert(0, str(_ROOT))
    parser = argparse.ArgumentParser(description='Apply UI translations from chinese_scan.json')
    sub = parser.add_subparsers(dest='cmd', required=True)
    p_tr = sub.add_parser('translate')
    p_tr.add_argument('--batch-size', type=int, default=20)
    p_tr.set_defaults(func=cmd_translate)
    p_ap = sub.add_parser('apply')
    p_ap.add_argument('--dry-run', action='store_true')
    p_ap.set_defaults(func=cmd_apply)
    sub.add_parser('sync-po').set_defaults(func=cmd_sync_po)
    p_run = sub.add_parser('run')
    p_run.add_argument('--batch-size', type=int, default=20)
    p_run.set_defaults(func=cmd_run)
    args = parser.parse_args()
    args.func(args)


if __name__ == '__main__':
    main()
