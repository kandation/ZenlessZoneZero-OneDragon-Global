"""Fix broken gt(Lng.XXX)), syntax introduced by migrate_to_lng_keys.py."""
from __future__ import annotations

import re
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_SRC = _ROOT / 'src'
_PATTERN = re.compile(r'gt\(Lng\.[A-Z0-9_]+(?:,\s*[\'"]game[\'"])?\)\),')


def main() -> None:
    fixed = 0
    for path in _SRC.rglob('*.py'):
        text = path.read_text(encoding='utf-8')
        new_text, n = _PATTERN.subn(lambda m: m.group(0)[:-2] + ',', text)
        if n:
            path.write_text(new_text, encoding='utf-8')
            fixed += n
            print(f'fixed {n} in {path.relative_to(_ROOT)}')
    print(f'total fixes: {fixed}')


if __name__ == '__main__':
    main()
