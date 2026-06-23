"""Remove legacy gt(Lng.XXX, 'ui') third-arg and extra parens."""
from __future__ import annotations

import re
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_SRC = _ROOT / 'src'

_PATTERNS = [
    (re.compile(r"gt\(Lng\.([A-Z0-9_]+),\s*['\"]ui['\"]\)\)"), r'gt(Lng.\1)'),
    (re.compile(r"gt\(Lng\.([A-Z0-9_]+),\s*['\"]ui['\"]\)"), r'gt(Lng.\1)'),
    (re.compile(r"(gt\(Lng\.[A-Z0-9_]+\))\s+#"), r'\1)  #'),  # missing ) before comment
]


def main() -> None:
    n = 0
    for path in _SRC.rglob('*.py'):
        text = path.read_text(encoding='utf-8')
        updated = text
        for pat, repl in _PATTERNS:
            updated = pat.sub(repl, updated)
        if updated != text:
            path.write_text(updated, encoding='utf-8')
            n += 1
    print(f'fixed {n} files')


if __name__ == '__main__':
    main()
