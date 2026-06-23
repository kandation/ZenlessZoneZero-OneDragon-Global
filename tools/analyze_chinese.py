"""Analyze remaining Chinese in src/."""
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_CHINESE_RE = re.compile(r'[\u4e00-\u9fff]')

kinds: Counter[str] = Counter()
samples: list[str] = []

for path in (_ROOT / 'src').rglob('*'):
    if path.suffix not in {'.py', '.md', '.yaml', '.yml'}:
        continue
    text = path.read_text(encoding='utf-8', errors='ignore')
    if not _CHINESE_RE.search(text):
        continue
    for i, line in enumerate(text.splitlines(), 1):
        if not _CHINESE_RE.search(line):
            continue
        stripped = line.strip()
        if stripped.startswith('#'):
            kinds['comment'] += 1
        elif '"""' in line or "'''" in line:
            kinds['docstring'] += 1
        elif 'Lng.' in line and not _CHINESE_RE.search(line.split('Lng.')[0]):
            kinds['lng_const_value'] += 1
        elif any(x in line for x in ('log.', 'raise ', 'op_name=', 'detail=', 'msg=')):
            kinds['uncaught_literal'] += 1
            if len(samples) < 20:
                samples.append(f'{path.relative_to(_ROOT)}:{i}: {line[:120]}')
        else:
            kinds['other'] += 1
            if len(samples) < 20:
                samples.append(f'{path.relative_to(_ROOT)}:{i}: {line[:120]}')

print('kinds:', dict(kinds))
print('samples:')
for s in samples:
    print(' ', s)
