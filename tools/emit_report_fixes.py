"""Emit msgids to fix from UI audit report."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
issues = json.loads((ROOT / '.debug/ui_automation/i18n_issues.json').read_text(encoding='utf-8'))
zh_po = (ROOT / 'assets/text/ui/zh.po').read_text(encoding='utf-8')
th_po = (ROOT / 'assets/text/ui/th.po').read_text(encoding='utf-8')
MSGID_RE = re.compile(r"msgid '((?:\\'|[^'])*)'\nmsgstr '((?:\\'|[^'])*)'", re.M)


def parse_po(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for m in MSGID_RE.finditer(text):
        out[m.group(1).replace("\\'", "'")] = m.group(2).replace("\\'", "'")
    return out


zh_map = parse_po(zh_po)
th_map = parse_po(th_po)
zh_by_msgstr = {v: k for k, v in zh_map.items() if v}
_RE_ZH = re.compile(r'[\u4e00-\u9fff]')

need: dict[str, str] = {}
for item in issues:
    text = item['text']
    if item['kind'] == 'lng_key':
        mid = text
        need[mid] = zh_map.get(mid, mid)
    elif item['kind'] == 'chinese':
        mid = zh_by_msgstr.get(text)
        if mid:
            th = th_map.get(mid, '')
            if not th or _RE_ZH.search(th):
                need[mid] = zh_map.get(mid, text)
        else:
            need[f'__hardcoded__:{text}'] = text

for mid, zh in sorted(need.items(), key=lambda x: x[0]):
    print(f'{mid}\t{zh}')
