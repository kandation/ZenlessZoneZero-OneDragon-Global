"""Batch-translate UI/log strings via DeepSeek API (token-efficient JSON batches)."""
# ruff: noqa: E402
from __future__ import annotations

import argparse
import json
import random
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
if str(_ROOT / 'src') not in sys.path:
    sys.path.insert(0, str(_ROOT / 'src'))

from tools.ai_th_cache import load_ai_log_th, load_ai_ui_th, save_cache
from tools.deepseek_client import chat_json
from tools.extract_log_strings import extract_log_strings
from tools.generate_th_po import MANUAL_UI_TH

_UI_TS = _ROOT / 'translations' / 'ui_th.ts'
_QA_REPORT = _ROOT / 'translations' / 'ai_qa_report.json'

_SYSTEM_UI = (
    'You translate Simplified Chinese UI strings to Thai for '
    '"Zenless Zone Zero OneDragon" (绝区零一条龙) — a Windows game automation tool for ZZZ. '
    'Context: settings, battle assistant, hollow zero, world patrol, charge plans, coffee shop, '
    'Shiyu Defense, Notorious Hunt, Bangboo, agents, drive discs, overlays, installers. '
    'Rules: keep proper nouns (OneDragon, Hollow, Bangboo, Espresso, OCR, GPU, Git, UV, ONNX, '
    'Overlay, Steam, Bilibili) in Latin when natural; preserve 「」quotes and %s/{0} placeholders; '
    'keep button labels short; do NOT translate msgid keys back to Chinese. '
    'Return JSON only: {"items":[{"id":<int>,"th":"<thai>"}]} with one entry per input id.'
)

_SYSTEM_LOG = (
    'You translate Simplified Chinese runtime log messages to Thai for '
    'Zenless Zone Zero OneDragon automation scripts. '
    'Tone: concise technical log lines. Keep file paths, URLs, numbers, [tags], %s placeholders. '
    'Return JSON only: {"items":[{"id":<int>,"th":"<thai>"}]} with one entry per input id.'
)

_SYSTEM_QA = (
    'You QA Chinese→Thai translations for Zenless Zone Zero OneDragon (game automation tool). '
    'Score each 1-5 (5=perfect). Flag wrong game context, overly literal, or broken placeholders. '
    'Return JSON: {"reviews":[{"id":<int>,"score":<int>,"issue":"<short thai/english note or empty>"}]}'
)


def _unfinished_ui_strings() -> list[str]:
    if not _UI_TS.is_file():
        return []
    tree = ET.parse(_UI_TS)
    pending: list[str] = []
    for msg in tree.iter('message'):
        src = msg.find('source')
        trans = msg.find('translation')
        if src is None or not src.text:
            continue
        if trans is not None and trans.get('type') == 'unfinished':
            pending.append(src.text)
    return pending


def _skip_ui(msgid: str, existing: dict[str, str]) -> bool:
    if msgid in existing and existing[msgid] and existing[msgid] != msgid:
        return True
    if msgid in MANUAL_UI_TH and MANUAL_UI_TH[msgid] != msgid:
        return True
    return False


def _skip_log(msgid: str, existing: dict[str, str]) -> bool:
    return bool(existing.get(msgid)) and existing[msgid] != msgid


def _chunked(items: list[str], size: int) -> list[list[str]]:
    return [items[i:i + size] for i in range(0, len(items), size)]


def _translate_batch(
    strings: list[str],
    *,
    system_prompt: str,
    batch_size: int,
) -> dict[str, str]:
    result: dict[str, str] = {}
    for batch_idx, batch in enumerate(_chunked(strings, batch_size)):
        indexed = {i + 1: s for i, s in enumerate(batch)}
        # Compact user payload: id + zh only
        user_payload = [{'id': i, 'zh': zh} for i, zh in indexed.items()]
        user_prompt = json.dumps(user_payload, ensure_ascii=False, separators=(',', ':'))
        print(f'  [API] batch {batch_idx + 1}: {len(batch)} strings...')
        response = chat_json(system_prompt, user_prompt)
        items = response.get('items') or []
        for item in items:
            idx = int(item['id'])
            th = str(item.get('th') or '').strip()
            if idx in indexed and th and th != indexed[idx]:
                result[indexed[idx]] = th
        print(f'  [API] batch {batch_idx + 1}: got {len(items)} translations')
    return result


def translate_ui(*, batch_size: int, skip_existing: bool) -> dict[str, str]:
    pending = _unfinished_ui_strings()
    existing = load_ai_ui_th()
    if skip_existing:
        pending = [s for s in pending if not _skip_ui(s, existing)]
    if not pending:
        print('[INFO] UI: nothing to translate')
        return {}
    print(f'[INFO] UI: translating {len(pending)} strings (batch={batch_size})...')
    new_map = _translate_batch(pending, system_prompt=_SYSTEM_UI, batch_size=batch_size)
    save_cache(new_map, {})
    print(f'[PASS] UI: saved {len(new_map)} new translations')
    return new_map


def translate_log(*, batch_size: int, skip_existing: bool) -> dict[str, str]:
    all_log = sorted(extract_log_strings())
    existing = load_ai_log_th()
    pending = all_log
    if skip_existing:
        pending = [s for s in pending if not _skip_log(s, existing)]
    if not pending:
        print('[INFO] log: nothing to translate')
        return {}
    print(f'[INFO] log: translating {len(pending)} strings (batch={batch_size})...')
    new_map = _translate_batch(pending, system_prompt=_SYSTEM_LOG, batch_size=batch_size)
    save_cache({}, new_map)
    print(f'[PASS] log: saved {len(new_map)} new translations')
    return new_map


def run_qa(*, sample_size: int, module: str) -> None:
    ui = load_ai_ui_th()
    log = load_ai_log_th()
    pool: list[tuple[str, str, str]] = []
    if module in ('ui', 'all'):
        pool.extend([('ui', k, v) for k, v in ui.items() if v and v != k])
    if module in ('log', 'all'):
        pool.extend([('log', k, v) for k, v in log.items() if v and v != k])
    if not pool:
        print('[INFO] QA: no translations to review')
        return
    sample = random.sample(pool, min(sample_size, len(pool)))
    payload = [{'id': i + 1, 'mod': m, 'zh': zh, 'th': th} for i, (m, zh, th) in enumerate(sample)]
    print(f'[INFO] QA: reviewing {len(payload)} samples...')
    response = chat_json(_SYSTEM_QA, json.dumps(payload, ensure_ascii=False))
    reviews = response.get('reviews') or []
    report = []
    low_scores = 0
    for rev in reviews:
        idx = int(rev['id']) - 1
        if idx < 0 or idx >= len(sample):
            continue
        mod, zh, th = sample[idx]
        score = int(rev.get('score') or 0)
        issue = str(rev.get('issue') or '')
        report.append({'module': mod, 'zh': zh, 'th': th, 'score': score, 'issue': issue})
        if score < 4:
            low_scores += 1
    _QA_REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    avg = sum(r['score'] for r in report) / len(report) if report else 0
    print(f'[PASS] QA: avg={avg:.2f}, below 4: {low_scores}/{len(report)} -> {_QA_REPORT}')


def write_log_po() -> list[Path]:
    import polib

    from one_dragon.utils import os_utils
    from tools.generate_th_po import get_merged_ui_th

    strings = sorted(extract_log_strings())
    th_map = dict(load_ai_log_th())
    # Reuse UI translations for log.info(gt('...')) strings (display only; msgid stays Chinese)
    for msgid, msgstr in get_merged_ui_th().items():
        if msgstr and msgstr != msgid:
            th_map.setdefault(msgid, msgstr)
    base = Path(os_utils.get_path_under_work_dir('assets', 'text'))
    written: list[Path] = []

    for lang, resolver in (
        ('zh', lambda s: s),
        ('en', lambda s: s),
        ('th', lambda s: th_map.get(s, s)),
    ):
        po = polib.POFile()
        po.metadata = {
            'Content-Type': 'text/plain; charset=UTF-8',
            'Content-Transfer-Encoding': '8bit',
            'Language': lang,
        }
        for msgid in strings:
            po.append(polib.POEntry(msgid=msgid, msgstr=resolver(msgid)))
        out = base / 'log' / f'{lang}.po'
        out.parent.mkdir(parents=True, exist_ok=True)
        po.save(str(out))
        written.append(out)
        print(f'[PASS] Wrote {out} ({len(strings)} entries)')
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description='DeepSeek batch translator for OneDragon i18n')
    parser.add_argument('--module', choices=['ui', 'log', 'all'], default='all')
    parser.add_argument('--batch-size', type=int, default=45)
    parser.add_argument('--skip-existing', action='store_true', default=True)
    parser.add_argument('--no-skip-existing', action='store_false', dest='skip_existing')
    parser.add_argument('--qa', action='store_true', help='Run random QA after translation')
    parser.add_argument('--qa-only', action='store_true')
    parser.add_argument('--qa-sample', type=int, default=20)
    parser.add_argument('--write-log-po', action='store_true')
    args = parser.parse_args()

    if args.qa_only:
        run_qa(sample_size=args.qa_sample, module=args.module)
        return

    if args.module in ('ui', 'all'):
        translate_ui(batch_size=args.batch_size, skip_existing=args.skip_existing)
    if args.module in ('log', 'all'):
        translate_log(batch_size=args.batch_size, skip_existing=args.skip_existing)
    if args.write_log_po or args.module in ('log', 'all'):
        write_log_po()
    if args.qa:
        run_qa(sample_size=args.qa_sample, module=args.module)


if __name__ == '__main__':
    main()
