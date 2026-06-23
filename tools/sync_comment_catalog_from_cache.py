"""Rebuild catalog translations from comment_en_cache.json without API calls."""
from __future__ import annotations

import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from tools.translate_comment_docs import (  # noqa: E402
    _DEFAULT_CACHE,
    _DEFAULT_CATALOG,
    _is_usable_translation,
    _save_catalog,
    extract_all,
    _load_cache,
)


def main() -> int:
    entries = extract_all()
    cache = _load_cache(_DEFAULT_CACHE)
    hit = 0
    for entry in entries:
        cached = cache.get(entry.content, '')
        if _is_usable_translation(cached, entry.content):
            entry.translation = cached
            hit += 1
    _save_catalog(entries, _DEFAULT_CATALOG)
    print(f'[PASS] catalog: {len(entries)} entries, {hit} translations from cache -> {_DEFAULT_CATALOG}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
