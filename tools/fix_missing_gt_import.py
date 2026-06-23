"""Add missing `gt` import to files that use gt(Lng.*) but only import Lng."""
from __future__ import annotations

import re
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_SRC = _ROOT / 'src'
_GT_LNG = re.compile(r'\bgt\s*\(\s*Lng\.')
_GT_IMPORT = re.compile(r'from one_dragon\.utils\.i18_utils import.*\bgt\b')
_GT_IMPORT_LINE = 'from one_dragon.utils.i18_utils import gt\n'


def needs_gt_import(path: Path) -> bool:
    text = path.read_text(encoding='utf-8')
    if not _GT_LNG.search(text):
        return False
    if _GT_IMPORT.search(text):
        return False
    # via one_dragon.i18n.t
    if 'from one_dragon.i18n import' in text and re.search(r'\bt\s*\(\s*Lng\.', text):
        return False
    return True


def add_gt_import(content: str) -> str:
    if _GT_IMPORT.search(content):
        return content
    lines = content.splitlines(keepends=True)
    insert_at = 0
    for i, line in enumerate(lines):
        if line.startswith('from ') or line.startswith('import '):
            insert_at = i + 1
    lines.insert(insert_at, _GT_IMPORT_LINE)
    return ''.join(lines)


def main() -> None:
    fixed: list[str] = []
    for path in sorted(_SRC.rglob('*.py')):
        if not needs_gt_import(path):
            continue
        original = path.read_text(encoding='utf-8')
        updated = add_gt_import(original)
        path.write_text(updated, encoding='utf-8')
        fixed.append(str(path.relative_to(_ROOT)))
    print(f'fixed {len(fixed)} files')
    for p in fixed:
        print(f'  {p}')


if __name__ == '__main__':
    main()
