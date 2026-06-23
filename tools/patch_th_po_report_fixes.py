"""Apply audit report Thai fixes directly to assets/text/ui/th.po and compile .mo."""
from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
if str(_ROOT / 'src') not in sys.path:
    sys.path.insert(0, str(_ROOT / 'src'))

import polib

from one_dragon.devtools.compile_po import compile_lang
from tools.manual_ui_th_report_fixes import LITERAL_TH, MSGID_TH


def patch_th_po() -> int:
    po_path = _ROOT / 'assets' / 'text' / 'ui' / 'th.po'
    po = polib.pofile(str(po_path))
    updated = 0
    all_fixes = {**MSGID_TH, **LITERAL_TH}

    for msgid, thai in all_fixes.items():
        entry = po.find(msgid)
        if entry is None:
            po.append(polib.POEntry(msgid=msgid, msgstr=thai))
            updated += 1
        elif entry.msgstr != thai:
            entry.msgstr = thai
            updated += 1

    po.save(str(po_path))
    compile_lang('ui', 'th')
    print(f'[PASS] Patched {updated} entries in {po_path.name}')
    return updated


if __name__ == '__main__':
    patch_th_po()
