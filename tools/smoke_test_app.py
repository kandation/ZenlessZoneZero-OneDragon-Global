"""Smoke-test GUI app imports and AppWindow construction."""
from __future__ import annotations

import os
import sys

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
_SRC = os.path.join(_ROOT, 'src')
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

os.chdir(_ROOT)


def main() -> int:
    from PySide6.QtWidgets import QApplication
    from one_dragon.utils.i18_utils import init_ui_language
    from zzz_od.context.zzz_context import ZContext
    from zzz_od.gui.app import AppWindow

    app = QApplication([])
    ctx = ZContext()
    init_ui_language(ctx.custom_config.ui_language)
    window = AppWindow(ctx)
    print(f'AppWindow OK: {window.windowTitle()!r}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
