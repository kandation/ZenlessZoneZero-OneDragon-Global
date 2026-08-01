"""Apply i18n-branch patches onto upstream-based working tree (3-way safe)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOTH_LIST = ROOT / '.debug' / 'both_zzz.txt'
FRAMEWORK_LIST = ROOT / '.debug' / 'both_framework.txt'


def _run(cmd: list[str], *, cwd: Path = ROOT) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding='utf-8')


def merge_base() -> str:
    result = _run(['git', 'merge-base', 'origin/main', 'i18n'])
    result.check_returncode()
    return result.stdout.strip()


def apply_patch(file_path: str, base: str) -> tuple[str, str]:
    rel = file_path.strip().replace('\\', '/')
    if not rel:
        return 'skip', 'empty'
    patch = _run(['git', 'diff', f'{base}..i18n', '--', rel])
    if patch.returncode != 0:
        return 'fail', patch.stderr.strip() or 'diff failed'
    if not patch.stdout.strip():
        return 'skip', 'no diff'
    apply = subprocess.run(
        ['git', 'apply', '--3way', '--whitespace=fix'],
        cwd=ROOT,
        input=patch.stdout,
        capture_output=True,
        text=True,
        encoding='utf-8',
    )
    if apply.returncode != 0:
        apply = subprocess.run(
            ['git', 'apply', '--reject', '--whitespace=fix'],
            cwd=ROOT,
            input=patch.stdout,
            capture_output=True,
            text=True,
            encoding='utf-8',
        )
        if apply.returncode != 0:
            return 'fail', (apply.stderr or apply.stdout).strip()[:200]
        return 'reject', 'partial .rej files'
    return 'ok', ''


def main() -> int:
    lists = [p for p in (BOTH_LIST, FRAMEWORK_LIST) if p.is_file()]
    if not lists:
        print('No file lists found', file=sys.stderr)
        return 1
    base = merge_base()
    print(f'merge-base: {base[:8]}')
    stats = {'ok': 0, 'reject': 0, 'fail': 0, 'skip': 0}
    failed: list[str] = []
    for list_path in lists:
        for line in list_path.read_text(encoding='utf-8').splitlines():
            status, msg = apply_patch(line, base)
            stats[status] = stats.get(status, 0) + 1
            rel = line.strip()
            if status == 'ok':
                print(f'  OK  {rel}')
            elif status == 'reject':
                print(f'  REJ {rel} ({msg})')
            elif status == 'fail':
                print(f'  FAIL {rel}: {msg}')
                failed.append(rel)
    print(f"\nSummary: {stats}")
    if failed:
        out = ROOT / '.debug' / 'i18n_patch_failed.txt'
        out.write_text('\n'.join(failed) + '\n', encoding='utf-8')
        print(f'Failed list: {out}')
    return 0 if not failed else 2


if __name__ == '__main__':
    raise SystemExit(main())
