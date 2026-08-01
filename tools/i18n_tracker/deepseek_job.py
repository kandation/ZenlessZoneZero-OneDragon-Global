"""DeepSeek batch translation with progress tracking."""

from __future__ import annotations

import json
import threading
import uuid
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from typing import Any

from tools.deepseek_client import chat_json

_DEFAULT_BATCH_SIZE = 50

_SYSTEM_TRANSLATE = (
    'You translate Zenless Zone Zero OneDragon automation UI/operation strings to Thai. '
    'Keep game terms (Hollow, Bangboo, Shiyu, Withered Domain, OneDragon) readable. '
    'Preserve %(name)s and {name} placeholders. Return JSON: '
    '{"items":[{"msgid":"...","th":"..."}]}'
)

_SYSTEM_CONST = (
    'You suggest Python constant names for i18n keys in class Lng. '
    'Format: UPPER_SNAKE_CASE, prefix by class: OP_ STATUS_ UI_ GAME_ OCR_. '
    'Be descriptive but <= 40 chars. Return JSON: '
    '{"items":[{"msgid":"...","const":"OP_EXAMPLE","reason":"..."}]}'
)


def translate_batch(entries: list[dict[str, str]]) -> list[dict[str, str]]:
    if not entries:
        return []
    payload = json.dumps(entries, ensure_ascii=False)
    result = chat_json(_SYSTEM_TRANSLATE, payload)
    return list(result.get('items') or [])


def suggest_const_batch(entries: list[dict[str, str]]) -> list[dict[str, str]]:
    if not entries:
        return []
    payload = json.dumps(entries, ensure_ascii=False)
    result = chat_json(_SYSTEM_CONST, payload)
    return list(result.get('items') or [])


def chunk_list(items: list[Any], size: int) -> list[list[Any]]:
    if size <= 0:
        size = _DEFAULT_BATCH_SIZE
    return [items[i : i + size] for i in range(0, len(items), size)]


@dataclass
class DeepSeekJobState:
    job_id: str
    status: str = 'idle'
    phase: str = ''
    total: int = 0
    done: int = 0
    batch_size: int = _DEFAULT_BATCH_SIZE
    current_batch: int = 0
    total_batches: int = 0
    translated: int = 0
    const_renamed: int = 0
    skipped: int = 0
    message: str = ''
    errors: list[str] = field(default_factory=list)
    started_at: str = ''
    finished_at: str = ''
    suggest_const: bool = False
    only_missing_th: bool = True

    def to_dict(self) -> dict[str, Any]:
        pct = round(100.0 * self.done / self.total, 1) if self.total else 0.0
        data = asdict(self)
        data['percent'] = pct
        return data


class DeepSeekJobRunner:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._current: DeepSeekJobState | None = None
        self._thread: threading.Thread | None = None
        self._cancel = threading.Event()

    def get_state(self) -> dict[str, Any]:
        with self._lock:
            if self._current is None:
                return DeepSeekJobState(job_id='', status='idle').to_dict()
            return self._current.to_dict()

    def is_running(self) -> bool:
        with self._lock:
            return self._current is not None and self._current.status == 'running'

    def cancel(self) -> bool:
        with self._lock:
            if self._current is None or self._current.status != 'running':
                return False
            self._cancel.set()
            self._current.message = 'Cancelling…'
            return True

    def start(
        self,
        payloads: list[dict[str, str]],
        *,
        batch_size: int = _DEFAULT_BATCH_SIZE,
        suggest_const: bool = False,
        only_missing_th: bool = True,
        on_batch_done: Callable[[list[tuple[str, dict[str, str]]]], None] | None = None,
    ) -> str:
        with self._lock:
            if self._current is not None and self._current.status == 'running':
                raise RuntimeError('A DeepSeek job is already running')
            job_id = uuid.uuid4().hex[:12]
            batches = chunk_list(payloads, batch_size)
            from tools.i18n_tracker.models import utc_now_iso

            self._current = DeepSeekJobState(
                job_id=job_id,
                status='running',
                phase='translate',
                total=len(payloads),
                batch_size=batch_size,
                total_batches=len(batches),
                suggest_const=suggest_const,
                only_missing_th=only_missing_th,
                started_at=utc_now_iso(),
                message='Starting…',
            )
            self._cancel.clear()
            self._thread = threading.Thread(
                target=self._run,
                args=(job_id, batches, suggest_const, on_batch_done),
                daemon=True,
            )
            self._thread.start()
            return job_id

    def _set(self, **kwargs: Any) -> None:
        with self._lock:
            if self._current is None:
                return
            for key, value in kwargs.items():
                setattr(self._current, key, value)

    def _run(
        self,
        job_id: str,
        batches: list[list[dict[str, str]]],
        suggest_const: bool,
        on_batch_done: Callable[[list[tuple[str, dict[str, str]]]], None] | None,
    ) -> None:
        from tools.i18n_tracker.models import utc_now_iso

        try:
            for batch_idx, batch in enumerate(batches, start=1):
                if self._cancel.is_set():
                    self._set(status='cancelled', message='Cancelled by user', finished_at=utc_now_iso())
                    return
                self._set(
                    current_batch=batch_idx,
                    message=f'Translating batch {batch_idx}/{len(batches)} ({len(batch)} items)…',
                    phase='translate',
                )
                try:
                    items = translate_batch(batch)
                except Exception as exc:
                    with self._lock:
                        if self._current:
                            self._current.errors.append(f'batch {batch_idx}: {exc}')
                    items = []
                th_map = {str(i.get('msgid', '')): str(i.get('th', '')) for i in items}
                batch_results: list[tuple[str, dict[str, str]]] = []
                for row in batch:
                    msgid = row['msgid']
                    th = th_map.get(msgid, '')
                    if th:
                        batch_results.append((msgid, {'th': th}))
                    with self._lock:
                        if self._current:
                            self._current.done += 1
                            if th:
                                self._current.translated += 1
                if batch_results and on_batch_done is not None:
                    on_batch_done(batch_results)
                self._set(message=f'Batch {batch_idx}/{len(batches)} done')

            if suggest_const and not self._cancel.is_set():
                flat = [row for batch in batches for row in batch]
                const_batches = chunk_list(flat, self._current.batch_size if self._current else 50)
                self._set(phase='suggest_const', message='Suggesting constant names…')
                for batch_idx, batch in enumerate(const_batches, start=1):
                    if self._cancel.is_set():
                        break
                    self._set(message=f'Const batch {batch_idx}/{len(const_batches)}…')
                    try:
                        items = suggest_const_batch(batch)
                        const_results: list[tuple[str, dict[str, str]]] = []
                        for item in items:
                            msgid = str(item.get('msgid', ''))
                            const = str(item.get('const', ''))
                            if const:
                                const_results.append((msgid, {'const': const}))
                                with self._lock:
                                    if self._current:
                                        self._current.const_renamed += 1
                        if const_results and on_batch_done is not None:
                            on_batch_done(const_results)
                    except Exception as exc:
                        with self._lock:
                            if self._current:
                                self._current.errors.append(f'const batch {batch_idx}: {exc}')

            if self._cancel.is_set():
                self._set(status='cancelled', message='Cancelled', finished_at=utc_now_iso())
            else:
                translated = 0
                with self._lock:
                    if self._current:
                        translated = self._current.translated
                self._set(
                    status='done',
                    phase='done',
                    message=f'Finished — translated {translated}',
                    finished_at=utc_now_iso(),
                )
        except Exception as exc:
            self._set(status='error', message=str(exc), finished_at=utc_now_iso())
            with self._lock:
                if self._current:
                    self._current.errors.append(str(exc))


_JOB_RUNNER = DeepSeekJobRunner()


def get_job_runner() -> DeepSeekJobRunner:
    return _JOB_RUNNER
