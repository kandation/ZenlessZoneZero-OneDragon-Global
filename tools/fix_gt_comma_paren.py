"""Fix ',)' and '),)' artifacts from gt() migration."""
from __future__ import annotations

import re
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_SRC = _ROOT / 'src'

# gt(Lng.XXX),) -> gt(Lng.XXX),
_GT_COMMA_PAREN = re.compile(
    r'(gt\(Lng\.[A-Z0-9_]+(?:,\s*[\'"]ui[\'"])?\)),\)',
)

# title=Lng.XXX -> title=gt(Lng.XXX)  (missed gt wrapper)
_LNG_TITLE = re.compile(
    r'\b(title|text|content)=Lng\.([A-Z0-9_]+)',
)


def fix_file(path: Path) -> bool:
    content = path.read_text(encoding='utf-8')
    updated = _GT_COMMA_PAREN.sub(r'\1,', content)
    updated = _LNG_TITLE.sub(r'\1=gt(Lng.\2)', updated)
    if updated == content:
        return False
    path.write_text(updated, encoding='utf-8')
    return True


def main() -> None:
    n = sum(1 for p in _SRC.rglob('*.py') if fix_file(p))
    print(f'fixed {n} files')


if __name__ == '__main__':
    main()
