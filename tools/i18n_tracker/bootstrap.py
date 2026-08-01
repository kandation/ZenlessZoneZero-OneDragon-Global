"""Bootstrap registry: scan src/zzz_od and sync from .po files."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from tools.i18n_tracker.lng_cache import enrich_document  # noqa: E402
from tools.i18n_tracker.po_bridge import sync_from_po  # noqa: E402
from tools.i18n_tracker.registry import (  # noqa: E402
    load_registry,
    merge_scan_results,
    save_registry,
)
from tools.i18n_tracker.scanner import scan_zzz_od  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description='Build operation i18n registry JSON')
    parser.add_argument('--no-po-sync', action='store_true', help='Skip importing en/th from .po')
    args = parser.parse_args()

    doc = load_registry()
    scanned = scan_zzz_od()
    added = merge_scan_results(doc, scanned)
    cache_stats = enrich_document(doc, fill_raw=True)
    stats = {}
    if not args.no_po_sync:
        stats = sync_from_po(doc, th_priority=True)
    save_registry(doc)
    print(f'Scanned {len(scanned)} keys, added {added}, total {len(doc.entries)}')
    print(f'Migration cache: {cache_stats}')
    if stats:
        print(f'PO sync: {stats}')


if __name__ == '__main__':
    main()
