"""Compile .po catalogs to .mo after key migration."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    cmd = [sys.executable, str(_ROOT / 'src' / 'one_dragon' / 'devtools' / 'compile_po.py')]
    subprocess.check_call(cmd, cwd=_ROOT)
    print('Compiled ui/game/log .mo files')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
