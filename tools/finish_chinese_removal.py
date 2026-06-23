"""Translate Chinese comments and docstrings in src/ to English via DeepSeek."""
from __future__ import annotations

import argparse
import ast
import json
import re
import tokenize
from io import BytesIO
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_SRC = _ROOT / 'src'
_CACHE = _ROOT / 'translations' / 'comment_en_cache.json'
_CHINESE_RE = re.compile(r'[\u4e00-\u9fff]')


def _load_cache() -> dict[str, str]:
    if _CACHE.is_file():
        return json.loads(_CACHE.read_text(encoding='utf-8'))
    return {}


def _save_cache(cache: dict[str, str]) -> None:
    _CACHE.parent.mkdir(parents=True, exist_ok=True)
    _CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding='utf-8')


def _translate_batch(texts: list[str], cache: dict[str, str]) -> None:
    missing = [t for t in texts if t not in cache and _CHINESE_RE.search(t)]
    if not missing:
        return
    try:
        from tools.deepseek_client import chat_json
    except Exception:
        for t in missing:
            cache[t] = re.sub(_CHINESE_RE, '', t).strip() or 'See code.'
        return

    batch_size = 35
    for i in range(0, len(missing), batch_size):
        chunk = missing[i : i + batch_size]
        result = chat_json(
            'Translate Chinese to concise English for Python comments/docstrings. '
            'Return JSON {"translations": {"original": "english"}}. Output must contain no Chinese.',
            json.dumps({'items': chunk}, ensure_ascii=False),
        )
        translations = result.get('translations', {})
        for t in chunk:
            en = translations.get(t, '')
            if not en or _CHINESE_RE.search(en):
                en = re.sub(_CHINESE_RE, '', t).strip() or 'See code.'
            cache[t] = en


def _collect_texts(path: Path) -> list[str]:
    content = path.read_text(encoding='utf-8')
    texts: list[str] = []
    try:
        tokens = list(tokenize.tokenize(BytesIO(content.encode('utf-8')).readline))
    except tokenize.TokenError:
        tokens = []
    for tok in tokens:
        if tok.type == tokenize.COMMENT and _CHINESE_RE.search(tok.string):
            texts.append(tok.string[1:].strip())
    try:
        tree = ast.parse(content)
    except SyntaxError:
        return texts
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)):
            doc = ast.get_docstring(node, clean=False)
            if doc and _CHINESE_RE.search(doc):
                texts.append(doc)
    return texts


def _apply_comments(path: Path, cache: dict[str, str]) -> str:
    content = path.read_text(encoding='utf-8')
    try:
        tokens = list(tokenize.tokenize(BytesIO(content.encode('utf-8')).readline))
    except tokenize.TokenError:
        return content
    lines = content.splitlines(keepends=True)
    for tok in tokens:
        if tok.type != tokenize.COMMENT or not _CHINESE_RE.search(tok.string):
            continue
        body = tok.string[1:].strip()
        en = cache.get(body, body)
        line_idx = tok.start[0] - 1
        old = lines[line_idx]
        prefix = old[: old.index('#')]
        lines[line_idx] = f'{prefix}# {en}\n'
    return ''.join(lines)


def _apply_docstrings(path: Path, cache: dict[str, str]) -> str:
    content = path.read_text(encoding='utf-8')
    try:
        tree = ast.parse(content)
    except SyntaxError:
        return content
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)):
            continue
        doc = ast.get_docstring(node, clean=False)
        if not doc or not _CHINESE_RE.search(doc):
            continue
        en = cache.get(doc, doc)
        if not node.body:
            continue
        first = node.body[0]
        if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
            old_repr = repr(doc)
            new_repr = repr(en)
            if old_repr in content:
                content = content.replace(old_repr, new_repr, 1)
    return content


def count_chinese_files() -> int:
    return sum(
        1
        for p in _SRC.rglob('*.py')
        if _CHINESE_RE.search(p.read_text(encoding='utf-8', errors='ignore'))
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--collect-only', action='store_true')
    args = parser.parse_args()
    cache = _load_cache()
    all_texts: list[str] = []
    for path in sorted(_SRC.rglob('*.py')):
        all_texts.extend(_collect_texts(path))
    unique = list(dict.fromkeys(all_texts))
    print(f'Found {len(unique)} unique Chinese comment/docstring blocks')
    _translate_batch(unique, cache)
    _save_cache(cache)
    if args.collect_only:
        return 0
    changed = 0
    for path in sorted(_SRC.rglob('*.py')):
        original = path.read_text(encoding='utf-8')
        updated = _apply_docstrings(path, cache)
        updated = _apply_comments(path, cache)
        if updated != original:
            path.write_text(updated, encoding='utf-8')
            changed += 1
    print(f'Updated {changed} files; remaining with Chinese: {count_chinese_files()}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
