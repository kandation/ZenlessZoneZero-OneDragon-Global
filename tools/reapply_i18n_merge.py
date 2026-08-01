"""Re-apply i18n string migrations onto upstream Python files (safe upstream sync).

Strategy:
1. Pure-additive i18n assets/tools are copied from the i18n branch.
2. Shared Python files keep **upstream logic** (``origin/main``).
3. This script 3-way-merges each shared file (base → upstream + i18n) with UTF-8.
4. When merge fails, upstream is kept and Chinese→Lng replacements are applied from registry.

Usage:
    uv run python tools/reapply_i18n_merge.py --branch i18n-backup
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / 'translations' / 'operation_i18n_registry.json'
_LNG_KEYS = ROOT / 'src' / 'one_dragon' / 'i18n' / 'lng_keys.py'
_CHINESE_RE = re.compile(r'[\u4e00-\u9fff]')
_GT_CHINESE_RE = re.compile(
    r"""gt\s*\(\s*(['"])(?P<msg>(?:\\.|(?!\1).)*)\1\s*(?:,\s*['"]game['"])?\s*\)"""
)
_LOG_CHINESE_RE = re.compile(
    r"""log_(?:info|debug|warning|error)\s*\(\s*(['"])(?P<msg>(?:\\.|(?!\1).)*)\1"""
)


def _run_git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ['git', *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding='utf-8',
    )


def merge_base(upstream_ref: str, i18n_ref: str) -> str:
    result = _run_git('merge-base', upstream_ref, i18n_ref)
    result.check_returncode()
    return result.stdout.strip()


def changed_files(base: str, ref: str, path: str) -> list[str]:
    result = _run_git('diff', '--name-only', f'{base}..{ref}', '--', path)
    result.check_returncode()
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def git_show(ref: str, rel_path: str) -> str | None:
    result = _run_git('show', f'{ref}:{rel_path}')
    if result.returncode != 0:
        return None
    return result.stdout


def three_way_merge(base_text: str, upstream_text: str, i18n_text: str) -> tuple[str, bool]:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        ours = tmp_path / 'ours.py'
        base = tmp_path / 'base.py'
        theirs = tmp_path / 'theirs.py'
        ours.write_text(upstream_text, encoding='utf-8', newline='\n')
        base.write_text(base_text, encoding='utf-8', newline='\n')
        theirs.write_text(i18n_text, encoding='utf-8', newline='\n')
        proc = subprocess.run(
            ['git', 'merge-file', str(ours), str(base), str(theirs)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding='utf-8',
        )
        merged = ours.read_text(encoding='utf-8')
        return merged, proc.returncode == 0


def _decode_py_string(raw: str, quote: str) -> str:
    try:
        return ast.literal_eval(f'{quote}{raw}{quote}')
    except (SyntaxError, ValueError):
        return raw


def load_zh_to_const_map() -> dict[str, str]:
    mapping: dict[str, str] = {}
    if REGISTRY_PATH.is_file():
        data = json.loads(REGISTRY_PATH.read_text(encoding='utf-8'))
        for entry in data.get('entries', {}).values():
            raw_zh = (entry.get('raw_zh') or '').strip()
            const = (entry.get('const') or '').strip()
            if raw_zh and const and _CHINESE_RE.search(raw_zh):
                mapping[raw_zh] = f'Lng.{const}'
    if _LNG_KEYS.is_file():
        const_to_msgid: dict[str, str] = {}
        for line in _LNG_KEYS.read_text(encoding='utf-8').splitlines():
            line = line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            name, _, value = line.partition('=')
            const = name.strip()
            msgid = value.strip().strip("'\"")
            if const.isupper() and msgid.startswith('lng_'):
                const_to_msgid[const] = msgid
        for catalog in ('ui', 'game', 'log', 'ocr'):
            po_path = ROOT / 'assets' / 'text' / catalog / 'zh.po'
            if not po_path.is_file():
                continue
            msgid = ''
            for line in po_path.read_text(encoding='utf-8').splitlines():
                if line.startswith('msgid '):
                    msgid = ast.literal_eval(line[6:].strip())
                elif line.startswith('msgstr ') and msgid:
                    msgstr = ast.literal_eval(line[7:].strip())
                    if msgstr and msgid in const_to_msgid.values():
                        const = next(k for k, v in const_to_msgid.items() if v == msgid)
                        mapping.setdefault(msgstr, f'Lng.{const}')
                    msgid = ''
    return mapping


def apply_registry_replacements(text: str, zh_to_const: dict[str, str]) -> str:
    if not zh_to_const:
        return text

    def _gt_sub(match: re.Match[str]) -> str:
        quote = match.group(1)
        msg = _decode_py_string(match.group('msg'), quote)
        repl = zh_to_const.get(msg)
        if not repl:
            return match.group(0)
        suffix = ", 'game'" if ", 'game'" in match.group(0) else ''
        return f'gt({repl}{suffix})'

    text = _GT_CHINESE_RE.sub(_gt_sub, text)

    uses_lng = 'Lng.' in text
    if uses_lng and 'from one_dragon.i18n import Lng' not in text:
        lines = text.splitlines()
        insert_at = 0
        for i, line in enumerate(lines):
            if line.startswith('import ') or line.startswith('from '):
                insert_at = i + 1
        lines.insert(insert_at, 'from one_dragon.i18n import Lng')
        text = '\n'.join(lines)
        if text and not text.endswith('\n'):
            text += '\n'
    return text


def process_file(
    rel: str,
    *,
    base: str,
    upstream_ref: str,
    i18n_ref: str,
    zh_to_const: dict[str, str],
) -> tuple[str, str]:
    upstream_text = git_show(upstream_ref, rel)
    i18n_text = git_show(i18n_ref, rel)
    base_text = git_show(base, rel)
    if upstream_text is None:
        return 'skip', 'missing upstream'
    if i18n_text is None:
        return 'skip', 'missing i18n'
    if base_text is None:
        base_text = ''

    if upstream_text == i18n_text:
        return 'skip', 'identical'

    merged, ok = three_way_merge(base_text, upstream_text, i18n_text)
    if ok and '<<<<<<<' not in merged:
        Path(ROOT / rel).write_text(merged, encoding='utf-8', newline='\n')
        return 'merged', ''

    fallback = apply_registry_replacements(upstream_text, zh_to_const)
    Path(ROOT / rel).write_text(fallback, encoding='utf-8', newline='\n')
    return 'fallback', 'registry replacements on upstream'


def main() -> int:
    parser = argparse.ArgumentParser(description='Re-apply i18n onto upstream Python files')
    parser.add_argument('--upstream', default='origin/main')
    parser.add_argument('--branch', default='i18n-backup')
    parser.add_argument('--path', default='src/')
    args = parser.parse_args()

    base = merge_base(args.upstream, args.branch)
    upstream_changed = set(changed_files(base, args.upstream, args.path))
    i18n_changed = set(changed_files(base, args.branch, args.path))
    shared = sorted(upstream_changed & i18n_changed)
    print(f'merge-base: {base[:8]}  shared files: {len(shared)}')

    zh_to_const = load_zh_to_const_map()
    stats = {'merged': 0, 'fallback': 0, 'skip': 0}
    for rel in shared:
        if not rel.endswith('.py'):
            continue
        status, detail = process_file(
            rel,
            base=base,
            upstream_ref=args.upstream,
            i18n_ref=args.branch,
            zh_to_const=zh_to_const,
        )
        stats[status] = stats.get(status, 0) + 1
        if status != 'skip':
            note = f' ({detail})' if detail else ''
            print(f'  {status.upper():8} {rel}{note}')

    print(f'Summary: {stats}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
