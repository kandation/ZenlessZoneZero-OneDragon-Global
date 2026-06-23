"""Extract log message templates from log.info/debug/warning/error and log_nt/log_pt calls."""
from __future__ import annotations

import re
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT / 'src') not in sys.path:
    sys.path.insert(0, str(_ROOT / 'src'))

from one_dragon.utils import os_utils

# log.info('...') / log.info(f'...{var}...')
_LOG_CALL = re.compile(
    r"""\blog\.(?:info|debug|warning|error|exception|critical)\(\s*
    (?:\*\s*)?(?:f)?(?P<quote>['"])(?P<msg>(?:\\.|(?!\1).)*)\1""",
    re.VERBOSE,
)
_LOG_GT_CALL = re.compile(
    r"""\blog\.(?:info|debug|warning|error|exception|critical)\(\s*
    gt\s*\(\s*(['"])(?P<msg>(?:\\.|(?!\1).)*)\1""",
    re.VERBOSE,
)
_LOG_NT_CALL = re.compile(
    r"""\blog\.(?:info|debug|warning|error|exception|critical)\(\s*
    \*\s*log_nt\s*\(\s*
    (?P<quote>['"])(?P<msg>(?:\\.|(?!\1).)*)\1""",
    re.VERBOSE,
)
_LOG_PT_CALL = re.compile(
    r"""\blog\.(?:info|debug|warning|error|exception|critical)\(\s*
    \*\s*log_pt\s*\(\s*
    (?P<quote>['"])(?P<msg>(?:\\.|(?!\1).)*)\1""",
    re.VERBOSE,
)
_FSTRING_VAR = re.compile(r'\{[^}]+\}')


def _decode_string(raw: str) -> str:
    return bytes(raw, 'utf-8').decode('unicode_escape') if '\\' in raw else raw


def normalize_log_template(msg: str, *, is_fstring: bool) -> str:
    """Turn f-string placeholders into %s so gettext can format args."""
    if not is_fstring and '%' not in msg and '%(' not in msg:
        return msg
    return _FSTRING_VAR.sub('%s', msg)


def extract_log_strings(src_dir: Path | None = None) -> set[str]:
    if src_dir is None:
        src_dir = Path(os_utils.get_path_under_work_dir('src'))

    found: set[str] = set()
    for path in src_dir.rglob('*.py'):
        try:
            text = path.read_text(encoding='utf-8')
        except OSError:
            continue
        for match in _LOG_CALL.finditer(text):
            raw = match.group('msg')
            msg = _decode_string(raw)
            if not msg or msg.startswith('http'):
                continue
            span_start = match.start()
            prefix = text[max(0, span_start - 3):span_start]
            is_fstring = prefix.endswith('f') or prefix.rstrip().endswith('f')
            found.add(normalize_log_template(msg, is_fstring=is_fstring))

        for pattern in (_LOG_GT_CALL, _LOG_NT_CALL, _LOG_PT_CALL):
            for match in pattern.finditer(text):
                msg = _decode_string(match.group('msg'))
                if msg:
                    found.add(msg)
    return found


if __name__ == '__main__':
    strings = extract_log_strings()
    print(f'log templates: {len(strings)}')
