"""Move misplaced 'from one_dragon.i18n import Lng' out of parenthesized imports."""
from __future__ import annotations

from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_SRC = _ROOT / 'src'
_LNG = 'from one_dragon.i18n import Lng'


def fix_content(content: str) -> str:
    lines = content.splitlines()
    out: list[str] = []
    need_lng = False
    i = 0
    while i < len(lines):
        line = lines[i]
        if (
            line.rstrip().endswith('import (')
            and i + 1 < len(lines)
            and lines[i + 1].strip() == _LNG
        ):
            out.append(line)
            i += 2
            while i < len(lines):
                out.append(lines[i])
                if lines[i].strip() == ')':
                    i += 1
                    break
                i += 1
            out.append(_LNG)
            need_lng = True
            continue
        out.append(line)
        i += 1
    result = '\n'.join(out)
    if result and not result.endswith('\n'):
        result += '\n'
    if 'Lng.' in result and _LNG not in result:
        # insert after imports
        rlines = result.splitlines(keepends=True)
        insert_at = 0
        for idx, rline in enumerate(rlines):
            if rline.startswith('from ') or rline.startswith('import '):
                insert_at = idx + 1
        rlines.insert(insert_at, f'{_LNG}\n')
        result = ''.join(rlines)
    return result


def main() -> None:
    n = 0
    for path in _SRC.rglob('*.py'):
        original = path.read_text(encoding='utf-8')
        updated = fix_content(original)
        if updated != original:
            path.write_text(updated, encoding='utf-8')
            n += 1
            print(path.relative_to(_ROOT))
    print(f'fixed {n} files')


if __name__ == '__main__':
    main()
