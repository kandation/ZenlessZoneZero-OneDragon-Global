"""HTTP API and static UI for the operation i18n tracker."""

from __future__ import annotations

import json
import mimetypes
import sys
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from tools.i18n_tracker.code_apply import (  # noqa: E402
    apply_const_rename,
    rename_msgid_in_po,
)
from tools.i18n_tracker.deepseek_job import get_job_runner  # noqa: E402
from tools.i18n_tracker.deepseek_suggest import (  # noqa: E402
    suggest_const_names,
    suggest_thai,
)
from tools.i18n_tracker.lng_cache import enrich_document  # noqa: E402
from tools.i18n_tracker.models import RegistryDocument  # noqa: E402
from tools.i18n_tracker.po_bridge import export_th_to_po, sync_from_po  # noqa: E402
from tools.i18n_tracker.registry import (  # noqa: E402
    ConflictError,
    load_registry,
    merge_scan_results,
    patch_entry,
    rename_msgid,
    save_registry,
)
from tools.i18n_tracker.scanner import scan_zzz_od  # noqa: E402

_STATIC = Path(__file__).resolve().parent / 'static'
_LOCK = threading.RLock()
_DOC: RegistryDocument | None = None


def get_doc() -> RegistryDocument:
    global _DOC
    with _LOCK:
        if _DOC is None:
            _DOC = load_registry()
        return _DOC


def persist_doc() -> None:
    with _LOCK:
        if _DOC is not None:
            save_registry(_DOC)


def detect_file_conflicts(doc: RegistryDocument) -> list[dict[str, Any]]:
    conflicts: list[dict[str, Any]] = []
    for path_str, fp in doc.files.items():
        disk = Path(_ROOT / path_str)
        if not disk.is_file():
            conflicts.append({'path': path_str, 'reason': 'missing'})
            continue
        stat = disk.stat()
        if stat.st_mtime_ns != fp.mtime_ns:
            conflicts.append({'path': path_str, 'reason': 'mtime'})
    return conflicts


def _json_response(handler: BaseHTTPRequestHandler, status: int, payload: Any) -> None:
    body = json.dumps(payload, ensure_ascii=False).encode('utf-8')
    handler.send_response(status)
    handler.send_header('Content-Type', 'application/json; charset=utf-8')
    handler.send_header('Content-Length', str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def _read_json(handler: BaseHTTPRequestHandler) -> dict[str, Any]:
    length = int(handler.headers.get('Content-Length', 0))
    if length <= 0:
        return {}
    raw = handler.rfile.read(length)
    return json.loads(raw.decode('utf-8'))


def _entry_rows(doc: RegistryDocument, query: dict[str, list[str]]) -> list[dict[str, Any]]:
    q = (query.get('q') or [''])[0].strip().lower()
    cls = (query.get('class') or [''])[0].strip().lower()
    only_ops = (query.get('scope') or [''])[0] == 'operation'
    rows: list[dict[str, Any]] = []
    for msgid, entry in doc.entries.items():
        if only_ops and not any('operation/' in s.file for s in entry.sources):
            if entry.entry_class != 'op':
                continue
        if cls and entry.entry_class != cls:
            continue
        hay = ' '.join(
            [
                msgid,
                entry.const,
                entry.raw_zh,
                entry.cache_zh,
                entry.en,
                entry.th,
                entry.entry_class,
            ]
        ).lower()
        if q and q not in hay:
            continue
        row = entry.to_dict()
        row['sources'] = [s.to_dict() for s in entry.sources]
        rows.append(row)
    rows.sort(key=lambda r: (r.get('class', ''), r.get('const', ''), r.get('msgid', '')))
    return rows


class TrackerHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args: Any) -> None:
        print(f'[{self.log_date_time_string()}] {fmt % args}')

    def do_OPTIONS(self) -> None:
        self.send_response(HTTPStatus.NO_CONTENT)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PATCH, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        if path in ('/', '/index.html'):
            return self._serve_static('index.html')
        if path.startswith('/static/'):
            return self._serve_static(path.removeprefix('/static/'))
        if path == '/api/health':
            return _json_response(self, 200, {'ok': True})
        if path == '/api/registry':
            with _LOCK:
                doc = get_doc()
                return _json_response(
                    self,
                    200,
                    {
                        'meta': {
                            'version': doc.version,
                            'scope': doc.scope,
                            'updated_at': doc.updated_at,
                            'count': len(doc.entries),
                        },
                        'entries': _entry_rows(doc, query),
                    },
                )
        if path == '/api/conflicts':
            with _LOCK:
                doc = get_doc()
                return _json_response(
                    self,
                    200,
                    {'files': detect_file_conflicts(doc)},
                )
        if path == '/api/meta':
            with _LOCK:
                doc = get_doc()
                return _json_response(
                    self,
                    200,
                    {
                        'version': doc.version,
                        'scope': doc.scope,
                        'updated_at': doc.updated_at,
                        'count': len(doc.entries),
                        'registry_path': 'translations/operation_i18n_registry.json',
                        'deepseek': get_job_runner().get_state(),
                    },
                )
        if path == '/api/deepseek/status':
            return _json_response(self, 200, get_job_runner().get_state())
        self.send_error(HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        body = _read_json(self)

        if path == '/api/scan':
            with _LOCK:
                doc = get_doc()
                scanned = scan_zzz_od()
                added = merge_scan_results(doc, scanned)
                enrich_document(doc, fill_raw=True)
                sync_from_po(doc, th_priority=True)
                persist_doc()
                return _json_response(self, 200, {'added': added, 'total': len(doc.entries)})

        if path == '/api/enrich-migration-cache':
            with _LOCK:
                doc = get_doc()
                stats = enrich_document(doc, fill_raw=True)
                persist_doc()
                return _json_response(self, 200, stats)

        if path == '/api/sync-from-po':
            with _LOCK:
                doc = get_doc()
                stats = sync_from_po(doc, th_priority=True)
                persist_doc()
                return _json_response(self, 200, stats)

        if path == '/api/export-th-po':
            with _LOCK:
                doc = get_doc()
                written = export_th_to_po(doc, only_changed=False)
                persist_doc()
                return _json_response(self, 200, {'written': written})

        if path == '/api/reload':
            global _DOC
            with _LOCK:
                _DOC = load_registry()
                return _json_response(self, 200, {'count': len(_DOC.entries)})

        if path == '/api/deepseek/translate':
            items = suggest_thai(body.get('entries') or [])
            return _json_response(self, 200, {'items': items})

        if path == '/api/deepseek/jobs/start':
            return self._start_deepseek_job(body)

        if path == '/api/deepseek/jobs/cancel':
            cancelled = get_job_runner().cancel()
            return _json_response(self, 200, {'cancelled': cancelled})

        if path == '/api/deepseek/suggest-const':
            items = suggest_const_names(body.get('entries') or [])
            return _json_response(self, 200, {'items': items})

        if path.startswith('/api/entries/') and path.endswith('/apply-const'):
            msgid = path.removeprefix('/api/entries/').removesuffix('/apply-const')
            new_const = str(body.get('const', '')).strip()
            with _LOCK:
                doc = get_doc()
                if msgid not in doc.entries:
                    return _json_response(self, 404, {'error': 'not found'})
                result = apply_const_rename(doc.entries[msgid], new_const)
                persist_doc()
                return _json_response(self, 200, result)

        if path.startswith('/api/entries/') and path.endswith('/rename-msgid'):
            msgid = path.removeprefix('/api/entries/').removesuffix('/rename-msgid')
            new_msgid = str(body.get('msgid', '')).strip()
            with _LOCK:
                doc = get_doc()
                try:
                    entry = rename_msgid(doc, msgid, new_msgid)
                    rename_msgid_in_po(msgid, new_msgid, entry.catalog)
                    persist_doc()
                    return _json_response(self, 200, entry.to_dict())
                except (KeyError, ValueError) as exc:
                    return _json_response(self, 400, {'error': str(exc)})

        self.send_error(HTTPStatus.NOT_FOUND)

    def do_PATCH(self) -> None:
        parsed = urlparse(self.path)
        if not parsed.path.startswith('/api/entries/'):
            return self.send_error(HTTPStatus.NOT_FOUND)
        msgid = parsed.path.removeprefix('/api/entries/')
        body = _read_json(self)
        base_revision = body.pop('base_revision', None)
        base_hash = body.pop('base_hash', None)
        if base_revision is not None:
            base_revision = int(base_revision)

        with _LOCK:
            doc = get_doc()
            try:
                entry = patch_entry(
                    doc,
                    msgid,
                    body,
                    base_revision=base_revision,
                    base_hash=base_hash,
                )
                if 'th' in body:
                    entry.pending_th = entry.th
                    entry.th_from_po = False
                persist_doc()
                return _json_response(self, 200, entry.to_dict())
            except ConflictError as exc:
                return _json_response(
                    self,
                    409,
                    {
                        'error': 'conflict',
                        'server': exc.server_entry,
                        'client': exc.client_patch,
                    },
                )

    def _start_deepseek_job(self, body: dict[str, Any]) -> None:
        runner = get_job_runner()
        if runner.is_running():
            return _json_response(self, 409, {'error': 'job_already_running', 'job': runner.get_state()})

        msgids = [str(m) for m in body.get('msgids') or []]
        batch_size = int(body.get('batch_size') or 50)
        suggest_const = bool(body.get('suggest_const', False))
        only_missing_th = bool(body.get('only_missing_th', True))

        with _LOCK:
            doc = get_doc()
            payloads: list[dict[str, str]] = []
            for msgid in msgids:
                entry = doc.entries.get(msgid)
                if entry is None:
                    continue
                if only_missing_th and entry.th and entry.th_from_po:
                    continue
                raw = entry.cache_zh or entry.raw_zh
                payloads.append(
                    {
                        'msgid': msgid,
                        'raw_zh': raw,
                        'en': entry.en,
                        'class': entry.entry_class,
                        'const': entry.const,
                    }
                )

        if not payloads:
            return _json_response(self, 400, {'error': 'no_entries_to_translate'})

        def on_batch_done(results: list[tuple[str, dict[str, str]]]) -> None:
            with _LOCK:
                doc_inner = get_doc()
                for msgid, data in results:
                    entry = doc_inner.entries.get(msgid)
                    if entry is None:
                        continue
                    if 'th' in data:
                        patch_entry(doc_inner, msgid, {'th': data['th']})
                        entry.pending_th = data['th']
                        entry.th_from_po = False
                    if 'const' in data and data['const'] and data['const'] != entry.const:
                        apply_const_rename(entry, data['const'])
                persist_doc()

        try:
            job_id = runner.start(
                payloads,
                batch_size=batch_size,
                suggest_const=suggest_const,
                only_missing_th=only_missing_th,
                on_batch_done=on_batch_done,
            )
        except RuntimeError as exc:
            return _json_response(self, 409, {'error': str(exc)})

        return _json_response(
            self,
            200,
            {'job_id': job_id, 'queued': len(payloads), 'batch_size': batch_size},
        )

    def _serve_static(self, name: str) -> None:
        file_path = _STATIC / name
        if not file_path.is_file():
            return self.send_error(HTTPStatus.NOT_FOUND)
        data = file_path.read_bytes()
        ctype = mimetypes.guess_type(str(file_path))[0] or 'application/octet-stream'
        self.send_response(HTTPStatus.OK)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def main(host: str = '127.0.0.1', port: int = 8765) -> None:
    server = ThreadingHTTPServer((host, port), TrackerHandler)
    print(f'i18n tracker: http://{host}:{port}')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\nStopped.')
        server.server_close()


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Operation i18n tracker web UI')
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=8765)
    args = parser.parse_args()
    main(args.host, args.port)
