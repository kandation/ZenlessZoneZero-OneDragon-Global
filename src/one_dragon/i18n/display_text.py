"""Resolve user-visible operation/status text for logs and overlays."""

from __future__ import annotations

import json
from functools import lru_cache

from one_dragon.utils import os_utils
from one_dragon.utils.i18_utils import gt

_GAME_WINDOW_PREFIX = '未打开游戏窗口 '

# Chinese literals without lng keys yet — resolved via gettext msgid.
_EXTRA_MSGIDS: dict[str, str] = {
    '已禁用HDR': 'HDR disabled',
    '已启用HDR': 'HDR enabled',
    '重试': 'Retry',
    '等待': 'Wait',
    '异常': 'Exception',
    '无需切换账号': 'No account switch needed',
}

# ``prefix`` -> gettext template; remainder passed as ``name``, ``target``, or ``value``.
_PREFIX_STATUS: tuple[tuple[str, str, str], ...] = (
    ('应用未启用 ', 'Application disabled: %(name)s', 'name'),
    ('应用已完成 ', 'Application completed: %(name)s', 'name'),
    ('未找到 ', 'Not found: %(target)s', 'target'),
    ('剩余电量 ', 'Remaining battery: %(value)s', 'value'),
)


@lru_cache(maxsize=1)
def _text_to_lng_key() -> dict[str, str]:
    path = os_utils.get_path_under_work_dir('translations', 'lng_key_map.json')
    with open(path, encoding='utf-8') as f:
        data = json.load(f)
    return dict(data.get('text_to_key', {}))


def resolve_display_text(text: str | None) -> str:
    """Translate lng keys, legacy Chinese literals, or gettext msgids for display."""
    if not text:
        return ''

    if text.startswith('lng_'):
        return gt(text, 'ui')

    lng_key = _text_to_lng_key().get(text)
    if lng_key is not None:
        return gt(lng_key, 'ui')

    extra_msgid = _EXTRA_MSGIDS.get(text)
    if extra_msgid is not None:
        translated = gt(extra_msgid, 'ui')
        if translated != extra_msgid:
            return translated
        translated = gt(extra_msgid, 'log')
        if translated != extra_msgid:
            return translated

    if text.startswith(_GAME_WINDOW_PREFIX):
        title = text[len(_GAME_WINDOW_PREFIX):]
        from one_dragon.utils.log_i18n import format_log_message

        return format_log_message('Game window not open: %(title)s', title=title)

    from one_dragon.utils.log_i18n import format_log_message

    for prefix, template, arg_name in _PREFIX_STATUS:
        if text.startswith(prefix):
            remainder = text[len(prefix):]
            resolved = resolve_display_text(remainder)
            return format_log_message(template, **{arg_name: resolved})

    translated = gt(text, 'ui')
    if translated != text:
        return translated
    translated = gt(text, 'log')
    if translated != text:
        return translated
    return text


def translate_status(msg: str | None, default: str = '') -> str:
    """Translate an operation round/result status for logs and overlays."""
    raw = msg if msg is not None and msg != '' else default
    return resolve_display_text(raw)
