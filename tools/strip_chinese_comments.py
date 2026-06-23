"""Strip remaining Chinese characters from comments and docstrings (ASCII-only fallback)."""
from __future__ import annotations

import ast
import re
import tokenize
from io import BytesIO
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_SRC = _ROOT / 'src'
_CHINESE = re.compile(r'[\u4e00-\u9fff]+')


def _ascii_fallback(text: str) -> str:
    cleaned = _CHINESE.sub('', text).strip(' .:，。、；;')
    return cleaned if len(cleaned) >= 3 else 'See code.'


def _strip_comments(content: str) -> str:
    try:
        tokens = list(tokenize.tokenize(BytesIO(content.encode('utf-8')).readline))
    except tokenize.TokenError:
        return content
    lines = content.splitlines(keepends=True)
    for tok in tokens:
        if tok.type != tokenize.COMMENT or not _CHINESE.search(tok.string):
            continue
        idx = lines[tok.start[0] - 1].find('#')
        prefix = lines[tok.start[0] - 1][:idx]
        body = tok.string[1:].strip()
        lines[tok.start[0] - 1] = f'{prefix}# {_ascii_fallback(body)}\n'
    return ''.join(lines)


def _strip_docstrings(content: str) -> str:
    try:
        tree = ast.parse(content)
    except SyntaxError:
        return content
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)):
            continue
        doc = ast.get_docstring(node, clean=False)
        if not doc or not _CHINESE.search(doc):
            continue
        replacement = _ascii_fallback(doc)
        content = content.replace(repr(doc), repr(replacement), 1)
    return content


def main() -> None:
    changed = 0
    remaining = 0
    for path in sorted(_SRC.rglob('*.py')):
        if path.match('**/i18n/lng_keys.py'):
            continue
        original = path.read_text(encoding='utf-8')
        updated = _strip_docstrings(_strip_comments(original))
        if updated != original:
            path.write_text(updated, encoding='utf-8')
            changed += 1
    for path in _SRC.rglob('*.py'):
        if _CHINESE.search(path.read_text(encoding='utf-8', errors='ignore')):
            remaining += 1
    print(f'updated {changed} files; files with Chinese: {remaining}')


if __name__ == '__main__':
    main()
