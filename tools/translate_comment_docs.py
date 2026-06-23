"""Extract, translate, and apply Chinese Python comments/docstrings -> English.

Workflow:
  1. extract  - scan src/**/*.py, write catalog JSON with file/symbol/line metadata
  2. translate - batch-call DeepSeek, fill translations in catalog + cache
  3. apply    - write English text back to source files
  4. run      - extract + translate + apply (full pass)

Catalog default: translations/chinese_comments_catalog.json
Cache default:  translations/comment_en_cache.json
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
import tokenize
from dataclasses import asdict, dataclass
from io import BytesIO
from pathlib import Path
from typing import Any, Callable

_ROOT = Path(__file__).resolve().parents[1]
_SRC = _ROOT / 'src'
_DEFAULT_CATALOG = _ROOT / 'translations' / 'chinese_comments_catalog.json'
_DEFAULT_CACHE = _ROOT / 'translations' / 'comment_en_cache.json'
_CJK_IDEOGRAPH_RE = re.compile(r'[\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff]')
_CJK_CHAR_RE = re.compile(
    r'[\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff\u3000-\u303f\uff00-\uffef]'
)
_SKIP_FILES = frozenset({'lng_keys.py'})

if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))


@dataclass
class CommentDocEntry:
    """One Chinese comment or docstring block."""

    id: int
    file: str
    line_start: int
    line_end: int
    kind: str  # comment | docstring
    symbol: str
    content: str
    translation: str = ''

    def cache_key(self) -> str:
        return self.content


def _has_chinese(text: str) -> bool:
    return bool(_CJK_CHAR_RE.search(text))


def _ideograph_count(text: str) -> int:
    return len(_CJK_IDEOGRAPH_RE.findall(text))


def _is_usable_translation(text: str, source: str = '') -> bool:
    """Reject placeholder, mostly-untranslated, or clearly truncated output."""
    cleaned = text.strip()
    if not cleaned:
        return False
    if cleaned in {'See code.', 'See code', 'N/A', 'TODO', ':return:'}:
        return False
    trans_ideographs = _ideograph_count(cleaned)
    if source and _has_chinese(source):
        src_ideographs = _ideograph_count(source)
        # Allow a few Chinese literals in examples; reject if mostly untranslated.
        if src_ideographs > 0 and trans_ideographs > max(3, src_ideographs // 3):
            return False
        src_len = len(source.strip())
        if src_len >= 12 and len(cleaned) < max(8, src_len // 4):
            return False
    elif trans_ideographs > 0:
        return False
    return True


def _should_skip(path: Path) -> bool:
    return path.name in _SKIP_FILES


def _build_line_symbol_map(tree: ast.AST) -> dict[int, str]:
    """Map source line numbers to the innermost symbol name."""
    line_map: dict[int, str] = {}

    class Visitor(ast.NodeVisitor):
        def __init__(self) -> None:
            self.stack: list[str] = []

        def _register(self, node: ast.AST, name: str) -> None:
            self.stack.append(name)
            start = getattr(node, 'lineno', None)
            end = getattr(node, 'end_lineno', None) or start
            if start is None:
                self.stack.pop()
                return
            qual = '.'.join(self.stack)
            for line_no in range(start, (end or start) + 1):
                line_map[line_no] = qual
            self.generic_visit(node)
            self.stack.pop()

        def visit_ClassDef(self, node: ast.ClassDef) -> None:
            self._register(node, node.name)

        def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
            self._register(node, node.name)

        def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
            self._register(node, node.name)

        def visit_Module(self, node: ast.Module) -> None:
            self._register(node, '<module>')

    Visitor().visit(tree)
    return line_map


def _format_docstring_block(text: str, old_segment: str, indent: str) -> str:
    """Build a valid docstring literal, avoiding delimiter collisions."""
    if old_segment.startswith("'''"):
        quote = "'''"
        alt = '"""'
    else:
        quote = '"""'
        alt = "'''"

    old_body = old_segment.strip()
    multiline = '\n' in text or (len(old_body) > 6 and old_body[3] == '\n')
    if not multiline and (quote in text or alt in text or text.count('"') >= 2):
        return f'{indent}{repr(text)}'

    if quote in text and alt not in text:
        quote = alt
    elif quote in text:
        return f'{indent}{repr(text)}'

    if multiline:
        inner = text
        if inner and not inner.endswith('\n'):
            inner += '\n'
        return f'{indent}{quote}\n{indent}{inner}{indent}{quote}'
    return f'{indent}{quote}{text}{quote}'


def extract_from_file(path: Path, next_id: int) -> tuple[list[CommentDocEntry], int]:
    rel = path.relative_to(_ROOT).as_posix()
    content = path.read_text(encoding='utf-8')
    entries: list[CommentDocEntry] = []

    line_symbol: dict[int, str] = {}
    tree: ast.AST | None = None
    try:
        tree = ast.parse(content, filename=rel)
        line_symbol = _build_line_symbol_map(tree)
    except SyntaxError:
        tree = None

    try:
        tokens = list(tokenize.tokenize(BytesIO(content.encode('utf-8')).readline))
    except tokenize.TokenError:
        tokens = []

    for tok in tokens:
        if tok.type != tokenize.COMMENT or _ideograph_count(tok.string) == 0:
            continue
        body = tok.string[1:].strip()
        line_no = tok.start[0]
        entries.append(
            CommentDocEntry(
                id=next_id,
                file=rel,
                line_start=line_no,
                line_end=line_no,
                kind='comment',
                symbol=line_symbol.get(line_no, ''),
                content=body,
            )
        )
        next_id += 1

    if tree is not None:
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)):
                continue
            doc = ast.get_docstring(node, clean=False)
            if not doc or _ideograph_count(doc) == 0:
                continue
            if not node.body:
                continue
            first = node.body[0]
            if not isinstance(first, ast.Expr) or not isinstance(first.value, ast.Constant):
                continue
            if isinstance(node, ast.Module):
                symbol = '<module>'
            elif isinstance(node, ast.ClassDef):
                symbol = node.name
            else:
                symbol = node.name
            entries.append(
                CommentDocEntry(
                    id=next_id,
                    file=rel,
                    line_start=first.lineno,
                    line_end=getattr(first, 'end_lineno', first.lineno) or first.lineno,
                    kind='docstring',
                    symbol=symbol,
                    content=doc,
                )
            )
            next_id += 1

    return entries, next_id


def extract_all(src_root: Path = _SRC) -> list[CommentDocEntry]:
    entries: list[CommentDocEntry] = []
    next_id = 1
    for path in sorted(src_root.rglob('*.py')):
        if _should_skip(path):
            continue
        file_entries, next_id = extract_from_file(path, next_id)
        entries.extend(file_entries)
    return entries


def _load_json(path: Path) -> Any:
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding='utf-8'))


def _save_catalog(entries: list[CommentDocEntry], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        'version': 1,
        'entry_count': len(entries),
        'entries': [asdict(e) for e in entries],
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')


def _load_catalog(path: Path) -> list[CommentDocEntry]:
    data = _load_json(path)
    if not data:
        return []
    return [CommentDocEntry(**item) for item in data.get('entries', [])]


def _load_cache(path: Path) -> dict[str, str]:
    data = _load_json(path)
    return data if isinstance(data, dict) else {}


def _save_cache(cache: dict[str, str], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding='utf-8')


_SYSTEM_PROMPT = (
    'You translate Simplified Chinese in Python comments and docstrings to clear technical English '
    'for "Zenless Zone Zero OneDragon" — a Windows game automation framework (Python 3.11, PySide6). '
    'Preserve structure: bullet lists, Args/Returns/:param lines, indentation and blank lines. '
    'Keep code identifiers, paths, enum names, and English fragments unchanged. '
    'Do NOT add Chinese. Do NOT wrap output in markdown. '
    'Return JSON only: {"items":[{"id":<int>,"en":"<english>"}]} with one entry per input id.'
)


def translate_catalog(
    entries: list[CommentDocEntry],
    cache: dict[str, str],
    *,
    batch_size: int = 30,
    skip_cached: bool = True,
    on_batch_done: Callable[[], None] | None = None,
) -> int:
    from tools.deepseek_client import chat_json

    content_to_ids: dict[str, list[int]] = {}
    for entry in entries:
        if skip_cached and _is_usable_translation(entry.translation, entry.content):
            continue
        if _is_usable_translation(cache.get(entry.content, ''), entry.content):
            entry.translation = cache[entry.content]
            continue
        content_to_ids.setdefault(entry.content, []).append(entry.id)

    pending_contents = list(content_to_ids.keys())
    if not pending_contents:
        print('[INFO] translate: nothing pending')
        return 0

    id_to_entry = {e.id: e for e in entries}
    translated = 0
    for batch_idx in range(0, len(pending_contents), batch_size):
        batch_contents = pending_contents[batch_idx: batch_idx + batch_size]
        payload = [
            {
                'id': idx + 1,
                'kind': id_to_entry[content_to_ids[content][0]].kind,
                'symbol': id_to_entry[content_to_ids[content][0]].symbol,
                'file': id_to_entry[content_to_ids[content][0]].file,
                'zh': content,
            }
            for idx, content in enumerate(batch_contents)
        ]
        user_prompt = json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
        batch_no = batch_idx // batch_size + 1
        batch_total = (len(pending_contents) + batch_size - 1) // batch_size
        print(f'  [API] batch {batch_no}/{batch_total}: {len(batch_contents)} unique texts...')
        try:
            response = chat_json(_SYSTEM_PROMPT, user_prompt, timeout_sec=300)
        except RuntimeError as exc:
            print(f'  [WARN] batch {batch_no} failed: {exc}')
            if on_batch_done is not None:
                on_batch_done()
            continue
        if isinstance(response, list):
            items = response
        else:
            items = response.get('items') or []
        batch_id_to_content = {idx + 1: content for idx, content in enumerate(batch_contents)}
        for item in items:
            batch_id = int(item.get('id', -1))
            en = str(item.get('en') or '').strip()
            content = batch_id_to_content.get(batch_id)
            if content is None or not _is_usable_translation(en, content):
                continue
            cache[content] = en
            for entry_id in content_to_ids[content]:
                id_to_entry[entry_id].translation = en
            translated += 1
        print(f'  [API] batch {batch_idx // batch_size + 1}: accepted {len(items)} responses')
        if on_batch_done is not None:
            on_batch_done()
    return translated


def _apply_comments(content: str, file_entries: list[CommentDocEntry]) -> str:
    comment_map = {
        (e.line_start, e.content): e.translation
        for e in file_entries
        if e.kind == 'comment' and _is_usable_translation(e.translation, e.content)
    }
    if not comment_map:
        return content
    try:
        tokens = list(tokenize.tokenize(BytesIO(content.encode('utf-8')).readline))
    except tokenize.TokenError:
        return content
    lines = content.splitlines(keepends=True)
    for tok in tokens:
        if tok.type != tokenize.COMMENT:
            continue
        body = tok.string[1:].strip()
        key = (tok.start[0], body)
        en = comment_map.get(key)
        if not en:
            continue
        line_idx = tok.start[0] - 1
        old = lines[line_idx]
        hash_idx = old.index('#')
        prefix = old[:hash_idx]
        lines[line_idx] = f'{prefix}# {en}\n'
    return ''.join(lines)


def _apply_docstrings(content: str, file_entries: list[CommentDocEntry]) -> str:
    doc_map = {
        e.content: e.translation
        for e in file_entries
        if e.kind == 'docstring' and _is_usable_translation(e.translation, e.content)
    }
    if not doc_map:
        return content
    try:
        tree = ast.parse(content)
    except SyntaxError:
        return content

    line_replacements: list[tuple[int, int, str]] = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)):
            continue
        doc = ast.get_docstring(node, clean=False)
        if not doc or doc not in doc_map:
            continue
        if not node.body:
            continue
        first = node.body[0]
        if not isinstance(first, ast.Expr) or not isinstance(first.value, ast.Constant):
            continue
        old_segment = ast.get_source_segment(content, first.value)
        if not old_segment:
            continue
        line = content.splitlines(keepends=True)[first.lineno - 1]
        indent = line[: len(line) - len(line.lstrip())]
        new_block = _format_docstring_block(doc_map[doc], old_segment, indent)
        end_line = getattr(first, 'end_lineno', first.lineno) or first.lineno
        line_replacements.append((first.lineno - 1, end_line, new_block))

    if not line_replacements:
        return content

    lines = content.splitlines(keepends=True)
    for start, end, new_block in sorted(line_replacements, key=lambda item: item[0], reverse=True):
        new_lines = new_block.splitlines(keepends=True)
        if new_lines and not new_lines[-1].endswith('\n'):
            new_lines[-1] += '\n'
        lines[start:end] = new_lines
    return ''.join(lines)


def apply_catalog(entries: list[CommentDocEntry], src_root: Path = _SRC) -> int:
    by_file: dict[str, list[CommentDocEntry]] = {}
    for entry in entries:
        if not _is_usable_translation(entry.translation, entry.content):
            continue
        by_file.setdefault(entry.file, []).append(entry)

    changed = 0
    for rel, file_entries in sorted(by_file.items()):
        path = _ROOT / rel
        if not path.is_file():
            print(f'[WARN] missing file: {rel}')
            continue
        original = path.read_text(encoding='utf-8')
        updated = _apply_docstrings(original, file_entries)
        updated = _apply_comments(updated, file_entries)
        if updated != original:
            path.write_text(updated, encoding='utf-8')
            changed += 1
    return changed


def cmd_extract(args: argparse.Namespace) -> int:
    entries = extract_all()
    unique_content = len({e.content for e in entries})
    _save_catalog(entries, Path(args.catalog))
    print(f'[PASS] extract: {len(entries)} entries ({unique_content} unique texts) -> {args.catalog}')
    return 0


def cmd_translate(args: argparse.Namespace) -> int:
    catalog_path = Path(args.catalog)
    cache_path = Path(args.cache)
    entries = _load_catalog(catalog_path)
    if not entries:
        print('[ERROR] catalog empty; run extract first')
        return 1
    cache = _load_cache(cache_path)
    for entry in entries:
        cached = cache.get(entry.content, '')
        if _is_usable_translation(cached, entry.content):
            entry.translation = cached
    def _persist() -> None:
        _save_cache(cache, cache_path)
        _save_catalog(entries, catalog_path)

    count = translate_catalog(
        entries,
        cache,
        batch_size=getattr(args, 'batch_size', 15),
        skip_cached=not args.retranslate,
        on_batch_done=_persist,
    )
    _persist()
    print(f'[PASS] translate: {count} new translations; cache -> {cache_path}')
    return 0


def cmd_apply(args: argparse.Namespace) -> int:
    catalog_path = Path(args.catalog)
    cache_path = Path(args.cache)
    entries = _load_catalog(catalog_path)
    if not entries:
        print('[ERROR] catalog empty; run extract + translate first')
        return 1
    cache = _load_cache(cache_path)
    synced = 0
    for entry in entries:
        if _is_usable_translation(entry.translation, entry.content):
            continue
        cached = cache.get(entry.content, '')
        if _is_usable_translation(cached, entry.content):
            entry.translation = cached
            synced += 1
    if synced:
        _save_catalog(entries, catalog_path)
    changed = apply_catalog(entries)
    remaining = sum(
        1 for p in _SRC.rglob('*.py')
        if not _should_skip(p) and _has_chinese(p.read_text(encoding='utf-8', errors='ignore'))
    )
    print(f'[PASS] apply: updated {changed} files; files still containing Chinese: {remaining}')
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    cmd_extract(args)
    if cmd_translate(args) != 0:
        return 1
    return cmd_apply(args)


def cmd_status(args: argparse.Namespace) -> int:
    catalog_path = Path(args.catalog)
    entries = _load_catalog(catalog_path)
    if not entries:
        entries = extract_all()
    total = len(entries)
    unique = len({e.content for e in entries})
    cache = _load_cache(Path(args.cache))
    for entry in entries:
        if _is_usable_translation(entry.translation, entry.content):
            continue
        cached = cache.get(entry.content, '')
        if _is_usable_translation(cached, entry.content):
            entry.translation = cached
    translated = sum(1 for e in entries if _is_usable_translation(e.translation, e.content))
    cached = sum(1 for v in cache.values() if _is_usable_translation(v))
    print(f'entries: {total} ({unique} unique texts)')
    print(f'catalog translated: {translated}/{total}')
    print(f'cache entries: {len(cache)} ({cached} English)')
    by_kind: dict[str, int] = {}
    for e in entries:
        by_kind[e.kind] = by_kind.get(e.kind, 0) + 1
    print(f'by kind: {by_kind}')
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description='Chinese comment/docstring -> English via DeepSeek')
    parser.add_argument('--catalog', default=str(_DEFAULT_CATALOG))
    parser.add_argument('--cache', default=str(_DEFAULT_CACHE))
    parser.add_argument('--batch-size', type=int, default=15)
    sub = parser.add_subparsers(dest='command', required=True)

    p_extract = sub.add_parser('extract', help='Scan src/ and write catalog JSON')
    p_extract.set_defaults(func=cmd_extract)

    p_translate = sub.add_parser('translate', help='Call DeepSeek for pending catalog entries')
    p_translate.add_argument('--batch-size', type=int, default=15)
    p_translate.add_argument('--retranslate', action='store_true', help='Re-translate even if cache hit')
    p_translate.set_defaults(func=cmd_translate)

    p_apply = sub.add_parser('apply', help='Write translations back to source files')
    p_apply.set_defaults(func=cmd_apply)

    p_run = sub.add_parser('run', help='extract + translate + apply')
    p_run.add_argument('--batch-size', type=int, default=15)
    p_run.add_argument('--retranslate', action='store_true')
    p_run.set_defaults(func=cmd_run)

    p_status = sub.add_parser('status', help='Show catalog/cache stats')
    p_status.set_defaults(func=cmd_status)

    args = parser.parse_args()
    return int(args.func(args))


if __name__ == '__main__':
    raise SystemExit(main())
