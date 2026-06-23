"""Analyze i18n_issues.json and map to msgids / source."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
issues = json.loads((ROOT / '.debug/ui_automation/i18n_issues.json').read_text(encoding='utf-8'))
th_po = (ROOT / 'assets/text/ui/th.po').read_text(encoding='utf-8')
zh_po = (ROOT / 'assets/text/ui/zh.po').read_text(encoding='utf-8')

MSGID_RE = re.compile(r"msgid '((?:\\'|[^'])*)'\nmsgstr '((?:\\'|[^'])*)'", re.M)


def parse_po(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for m in MSGID_RE.finditer(text):
        mid = m.group(1).replace("\\'", "'")
        mstr = m.group(2).replace("\\'", "'")
        out[mid] = mstr
    return out


zh_map = parse_po(zh_po)
th_map = parse_po(th_po)

# msgid -> chinese from zh.po (when msgstr is chinese)
zh_by_msgstr: dict[str, str] = {}
for mid, mstr in zh_map.items():
    if mstr:
        zh_by_msgstr[mstr] = mid

lng_keys = sorted({i['text'] for i in issues if i['kind'] == 'lng_key'})
chinese = sorted({i['text'] for i in issues if i['kind'] == 'chinese'})

print('=== LNG_KEY missing th ===')
for k in lng_keys:
    th = th_map.get(k, '<missing msgid>')
    zh = zh_map.get(k, '')
    print(f'{k}\n  zh: {zh}\n  th: {th!r}\n')

print('=== CHINESE -> msgid lookup ===')
no_msgid: list[str] = []
for t in chinese:
    mid = zh_by_msgstr.get(t)
    if mid:
        th = th_map.get(mid, '')
        print(f'{t!r} -> {mid} th={th!r}')
    else:
        no_msgid.append(t)

print('\n=== NO MSGID (hardcoded/config) ===')
for t in no_msgid:
    print(repr(t))
