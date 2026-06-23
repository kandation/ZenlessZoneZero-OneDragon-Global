"""Repair syntax damage from aggressive gt() paren normalization."""
from __future__ import annotations

import re
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_SRC = _ROOT / 'src'
_LNG_LINE = 'from one_dragon.i18n import Lng'


def _fix_misplaced_lng_import(content: str) -> str:
    if f'import (\n{_LNG_LINE}\n' not in content:
        return content
    content = content.replace(f'import (\n{_LNG_LINE}\n', 'import (\n')
    if _LNG_LINE not in content:
        lines = content.splitlines(keepends=True)
        insert_at = 0
        for i, line in enumerate(lines):
            if line.startswith('from ') or line.startswith('import '):
                insert_at = i + 1
        lines.insert(insert_at, f'{_LNG_LINE}\n')
        content = ''.join(lines)
    return content


def _balance_parens(line: str) -> str:
    if 'Lng.' not in line or 'gt(' not in line:
        return line
    opens = line.count('(')
    closes = line.count(')')
    if opens <= closes:
        return line
    missing = opens - closes
    stripped = line.rstrip('\n')
    suffix = '\n' if line.endswith('\n') else ''
    return stripped + ')' * missing + suffix


def main() -> None:
    fixed_imports = 0
    fixed_parens = 0
    for path in _SRC.rglob('*.py'):
        original = path.read_text(encoding='utf-8')
        updated = _fix_misplaced_lng_import(original)
        if updated != original:
            fixed_imports += 1
        lines = updated.splitlines(keepends=True)
        balanced = ''.join(_balance_parens(line) for line in lines)
        if balanced != original:
            path.write_text(balanced, encoding='utf-8')
            fixed_parens += 1
    print(f'fixed imports: {fixed_imports}, fixed paren files: {fixed_parens}')


if __name__ == '__main__':
    main()
