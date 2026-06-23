"""Qt Linguist workflow for OneDragon i18n.

1. Scan gt() / ConfigItem labels via extract_i18n_strings.
2. Emit a QObject stub so pyside6-lupdate can build .ts catalogs.
3. Apply Thai overrides and export gettext .po files the app loads at runtime.
4. Optionally compile .qm via pyside6-lrelease (for Qt Linguist review).

Run:  tools\\qt_translate.bat   or   python tools/qt_translate.py
Edit: pyside6-linguist translations\\ui_th.ts
"""
# ruff: noqa: E402
from __future__ import annotations

import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
if str(_ROOT / 'src') not in sys.path:
    sys.path.insert(0, str(_ROOT / 'src'))

import polib

from one_dragon.utils import os_utils
from tools.extract_i18n_strings import extract_i18n_strings
from tools.generate_th_po import MANUAL_GAME_TH, get_merged_ui_th, _load_po_dict

_TRANSLATIONS_DIR = _ROOT / 'translations'
_STUB_UI_PATH = _TRANSLATIONS_DIR / 'gt_ui_stub.py'
_STUB_GAME_PATH = _TRANSLATIONS_DIR / 'gt_game_stub.py'
_UI_TS = _TRANSLATIONS_DIR / 'ui_th.ts'
_GAME_TS = _TRANSLATIONS_DIR / 'game_th.ts'


def _find_qt_tool(name: str) -> str:
    scripts = Path(sys.executable).parent
    for candidate in (f'{name}.exe', name):
        path = scripts / candidate
        if path.is_file():
            return str(path)
    found = shutil.which(name)
    if found:
        return found
    raise FileNotFoundError(f'Qt tool not found: {name} (install PySide6 in .venv)')


def _escape_py_string(text: str) -> str:
    return text.replace('\\', '\\\\').replace("'", "\\'")


def write_gt_stubs(ui_strings: set[str], game_strings: set[str]) -> tuple[Path, Path]:
    """Write QObject stubs with tr() calls for pyside6-lupdate (ui / game separate)."""
    _TRANSLATIONS_DIR.mkdir(parents=True, exist_ok=True)

    ui_lines = [
        '"""Auto-generated UI stub — do not edit."""',
        'from PySide6.QtCore import QObject',
        '',
        '',
        'class GtUiStub(QObject):',
        '    def _collect(self) -> None:',
    ]
    for msg in sorted(ui_strings):
        ui_lines.append(f"        self.tr('{_escape_py_string(msg)}')")
    ui_lines.append('')
    _STUB_UI_PATH.write_text('\n'.join(ui_lines), encoding='utf-8')

    game_lines = [
        '"""Auto-generated game OCR stub — do not edit."""',
        'from PySide6.QtCore import QObject',
        '',
        '',
        'class GtGameStub(QObject):',
        '    def _collect(self) -> None:',
    ]
    for msg in sorted(game_strings):
        game_lines.append(f"        self.tr('{_escape_py_string(msg)}')")
    game_lines.append('')
    _STUB_GAME_PATH.write_text('\n'.join(game_lines), encoding='utf-8')
    return _STUB_UI_PATH, _STUB_GAME_PATH


def run_lupdate(stub_path: Path, ts_path: Path) -> None:
    """Run pyside6-lupdate to refresh a .ts catalog from the stub."""
    lupdate = _find_qt_tool('pyside6-lupdate')
    ts_path.parent.mkdir(parents=True, exist_ok=True)
    if not ts_path.exists():
        _write_empty_ts(ts_path, 'th')

    cmd = [
        lupdate,
        str(stub_path),
        '-ts', str(ts_path),
        '-locations', 'none',
        '-no-obsolete',
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if result.returncode != 0:
        print(result.stdout)
        print(result.stderr, file=sys.stderr)
        raise RuntimeError(f'pyside6-lupdate failed for {ts_path.name}')
    print(f'[PASS] lupdate -> {ts_path.name}')


def _write_empty_ts(path: Path, lang: str) -> None:
    path.write_text(
        f'<?xml version="1.0" encoding="utf-8"?>\n'
        f'<!DOCTYPE TS>\n'
        f'<TS version="2.1" language="{lang}">\n</TS>\n',
        encoding='utf-8',
    )


def _build_ui_th_map(existing_th: dict[str, str]) -> dict[str, str]:
    """Merge AI, bulk, manual Thai UI strings with any existing th.po translations."""
    merged = dict(existing_th)
    merged.update(get_merged_ui_th())
    for msgid, msgstr in existing_th.items():
        if msgstr and msgstr != msgid:
            merged[msgid] = msgstr
    return merged


def _build_game_th_map() -> dict[str, str]:
    return dict(MANUAL_GAME_TH)


def apply_translations_to_ts(
    ts_path: Path,
    trans_map: dict[str, str],
    context_name: str,
    lang: str = 'th',
) -> int:
    """Fill <translation> nodes for one context in a .ts file."""
    tree = ET.parse(ts_path)
    root = tree.getroot()
    root.set('version', '2.1')
    root.set('language', lang)

    translated = 0
    for context in root.findall('context'):
        name_el = context.find('name')
        if name_el is None or name_el.text != context_name:
            continue
        for message in context.findall('message'):
            source_el = message.find('source')
            if source_el is None or not source_el.text:
                continue
            source = source_el.text
            trans_el = message.find('translation')
            if trans_el is None:
                trans_el = ET.SubElement(message, 'translation')

            msgstr = trans_map.get(source)
            if msgstr and msgstr != source:
                trans_el.text = msgstr
                trans_el.attrib.pop('type', None)
                translated += 1
            else:
                trans_el.text = ''
                trans_el.set('type', 'unfinished')

    tree.write(ts_path, encoding='utf-8', xml_declaration=True)
    return translated


def ts_to_po_dict(
    ts_path: Path,
    context_name: str,
    trans_map: dict[str, str],
    pass_through_unfinished: bool,
) -> dict[str, str]:
    """Read one context from .ts and build msgid -> msgstr for .po export."""
    tree = ET.parse(ts_path)
    entries: dict[str, str] = {}

    for context in tree.findall('context'):
        name_el = context.find('name')
        if name_el is None or name_el.text != context_name:
            continue
        for message in context.findall('message'):
            source_el = message.find('source')
            if source_el is None or not source_el.text:
                continue
            msgid = source_el.text
            trans_el = message.find('translation')
            msgstr = ''
            unfinished = False
            if trans_el is not None:
                unfinished = trans_el.get('type') == 'unfinished'
                msgstr = trans_el.text or ''

            if msgid in trans_map and trans_map[msgid]:
                entries[msgid] = trans_map[msgid]
            elif msgstr and not unfinished:
                entries[msgid] = msgstr
            elif pass_through_unfinished:
                entries[msgid] = msgid
            else:
                entries[msgid] = msgid

    return entries


def write_po(model: str, entries: dict[str, str], lang: str = 'th') -> Path:
    base_dir = Path(os_utils.get_path_under_work_dir('assets', 'text'))
    po = polib.POFile()
    po.metadata = {
        'Content-Type': 'text/plain; charset=UTF-8',
        'Content-Transfer-Encoding': '8bit',
        'Language': lang,
    }
    for msgid in sorted(entries.keys()):
        po.append(polib.POEntry(msgid=msgid, msgstr=entries[msgid]))
    output = base_dir / model / f'{lang}.po'
    po.save(str(output))
    return output


def run_lrelease(ts_path: Path, qm_path: Path) -> None:
    """Compile .ts to .qm (optional; app runtime uses gettext .mo)."""
    lrelease = _find_qt_tool('pyside6-lrelease')
    qm_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [lrelease, str(ts_path), '-qm', str(qm_path)]
    result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if result.returncode != 0:
        raise RuntimeError(f'pyside6-lrelease failed: {result.stderr}')
    print(f'[PASS] lrelease -> {qm_path}')


def compile_gettext_mo() -> None:
    from one_dragon.devtools.compile_po import compile_po_files
    compile_po_files()
    print('[PASS] gettext .mo files compiled')


def qt_translate_pipeline() -> None:
    catalog = extract_i18n_strings()
    print(f'[INFO] Scanned UI strings: {len(catalog.ui_all)}')
    print(f'[INFO] Scanned game strings: {len(catalog.game_all)}')

    ui_stub, game_stub = write_gt_stubs(catalog.ui_all, catalog.game_all)
    print(f'[PASS] Wrote stubs: {ui_stub.name}, {game_stub.name}')

    run_lupdate(ui_stub, _UI_TS)
    run_lupdate(game_stub, _GAME_TS)

    existing_th_ui = _load_po_dict('ui', 'th')
    ui_th_map = _build_ui_th_map(existing_th_ui)
    game_th_map = _build_game_th_map()

    ui_done = apply_translations_to_ts(_UI_TS, ui_th_map, context_name='GtUiStub', lang='th')
    game_done = apply_translations_to_ts(_GAME_TS, game_th_map, context_name='GtGameStub', lang='th')
    print(f'[INFO] Thai translations applied: ui={ui_done}, game={game_done}')

    ui_entries = ts_to_po_dict(_UI_TS, 'GtUiStub', ui_th_map, pass_through_unfinished=True)
    game_entries = ts_to_po_dict(_GAME_TS, 'GtGameStub', game_th_map, pass_through_unfinished=True)

    ui_po = write_po('ui', ui_entries, lang='th')
    game_po = write_po('game', game_entries, lang='th')
    print(f'[PASS] Wrote {ui_po} ({len(ui_entries)} entries)')
    print(f'[PASS] Wrote {game_po} ({len(game_entries)} entries)')

    qm_base = Path(os_utils.get_path_under_work_dir('assets', 'text', 'output', 'th', 'LC_MESSAGES'))
    run_lrelease(_UI_TS, qm_base / 'ui.qm')
    run_lrelease(_GAME_TS, qm_base / 'game.qm')

    compile_gettext_mo()

    ui_unfinished = len(catalog.ui_all) - ui_done
    if ui_unfinished > 0:
        print(f'[NOTE] {ui_unfinished} UI strings still unfinished in { _UI_TS.name }')
        print('       Edit with: pyside6-linguist translations\\ui_th.ts')
        print('       Then re-run: tools\\qt_translate.bat')


if __name__ == '__main__':
    qt_translate_pipeline()
