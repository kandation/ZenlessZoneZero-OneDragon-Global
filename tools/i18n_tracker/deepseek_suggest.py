"""DeepSeek helpers: Thai translation and constant-name suggestions."""

from __future__ import annotations

import json

from tools.deepseek_client import chat_json

_SYSTEM_TRANSLATE = (
    'You translate Zenless Zone Zero OneDragon automation UI/operation strings to Thai. '
    'Keep game terms (Hollow, Bangboo, Shiyu, Withered Domain, OneDragon) readable. '
    'Preserve %(name)s placeholders. Return JSON: '
    '{"items":[{"msgid":"...","th":"...","en_hint":"..."}]}'
)

_SYSTEM_CONST = (
    'You suggest Python constant names for i18n keys in class Lng. '
    'Format: UPPER_SNAKE_CASE, prefix by class: OP_ status STATUS_ UI_ OCR_. '
    'Be descriptive but <= 40 chars. Return JSON: '
    '{"items":[{"msgid":"...","const":"OP_EXAMPLE","reason":"..."}]}'
)


def suggest_thai(entries: list[dict[str, str]]) -> list[dict[str, str]]:
    if not entries:
        return []
    payload = json.dumps(entries, ensure_ascii=False)
    result = chat_json(_SYSTEM_TRANSLATE, payload)
    return list(result.get('items') or [])


def suggest_const_names(entries: list[dict[str, str]]) -> list[dict[str, str]]:
    if not entries:
        return []
    payload = json.dumps(entries, ensure_ascii=False)
    result = chat_json(_SYSTEM_CONST, payload)
    return list(result.get('items') or [])
