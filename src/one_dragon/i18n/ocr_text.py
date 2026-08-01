"""In-game OCR **match text** i18n — fully separate from UI ``gt()`` and OCR engines.

Use ``ocr_text(msgid)`` (not ``ocr()`` — that name is used by ``ctx.ocr.ocr()``).
Optional: ``ocr_text_cat(category)(msgid)`` for gettext msgctxt.

Catalog: ``assets/text/ocr/{zh,en,th}.po`` (gettext domain ``ocr``).
Debug: env ``OCR_I18N_DEBUG=1``.
"""
from __future__ import annotations

import gettext
import logging
import os
import warnings
from collections.abc import Callable
from typing import Final

from one_dragon.i18n.ocr_key_map import resolve_ocr_msgid
from one_dragon.utils import os_utils

_OCR_DOMAIN: Final[str] = 'ocr'
_ocr_locale: str = 'zh'
_ocr_translations: dict[str, gettext.GNUTranslations | None] = {}
_ocr_debug: bool = os.environ.get('OCR_I18N_DEBUG', '').strip() in {'1', 'true', 'yes'}
_logger = logging.getLogger(__name__)
_gt_game_warned = False


def ocr_locale_for_game_client(game_language: str | None) -> str:
    """Map account ``game_language`` (cn/en/th) to OCR catalog locale."""
    if game_language == 'en':
        return 'en'
    if game_language == 'th':
        return 'th'
    return 'zh'


def set_ocr_locale(locale: str) -> str:
    """Set active OCR catalog locale (zh/en/th). Clears OCR translation cache."""
    global _ocr_locale
    _ocr_locale = locale
    _ocr_translations.clear()
    return _ocr_locale


def get_ocr_locale() -> str:
    return _ocr_locale


def sync_ocr_locale_from_account(game_language: str | None) -> str:
    """Align OCR locale with game client language from account config."""
    return set_ocr_locale(ocr_locale_for_game_client(game_language))


def set_ocr_debug(enabled: bool) -> None:
    global _ocr_debug
    _ocr_debug = enabled


def _load_ocr_translations(locale: str) -> gettext.GNUTranslations | None:
    if locale in _ocr_translations:
        return _ocr_translations[locale]
    translate_path = os_utils.get_resource_path('assets', 'text', 'output')
    mo_path = os.path.join(translate_path, locale, 'LC_MESSAGES', f'{_OCR_DOMAIN}.mo')
    if not os.path.isfile(mo_path):
        _ocr_translations[locale] = None
        return None
    trans = gettext.translation(
        _OCR_DOMAIN,
        localedir=translate_path,
        languages=[locale],
        fallback=False,
    )
    _ocr_translations[locale] = trans
    return trans


def _resolve(msgid: str, *, category: str | None, locale: str | None) -> str:
    if not msgid:
        return ''
    canonical = resolve_ocr_msgid(msgid)
    lang = locale or _ocr_locale
    trans = _load_ocr_translations(lang)
    if trans is None:
        resolved = canonical
    elif category:
        resolved = trans.pgettext(category, canonical)
    else:
        resolved = trans.gettext(canonical)
    if _ocr_debug:
        _logger.info(
            'ocr_text locale=%s category=%s msgid=%r canonical=%r -> %r',
            lang,
            category or '-',
            msgid,
            canonical,
            resolved,
        )
    return resolved


def ocr_text(msgid: str | None, *, category: str | None = None, locale: str | None = None) -> str:
    """Resolve on-screen match text for the active game-client locale."""
    if msgid is None:
        return ''
    return _resolve(msgid, category=category, locale=locale)


def ocr_text_cat(category: str, *, locale: str | None = None) -> Callable[[str | None], str]:
    """Return ``ocr_text(msgid)`` bound to a category (gettext msgctxt)."""

    def _bound(msgid: str | None) -> str:
        return ocr_text(msgid, category=category, locale=locale)

    return _bound


def warn_gt_game_bridge() -> None:
    """Emit once when legacy ``gt(..., 'game')`` is used."""
    global _gt_game_warned
    if _gt_game_warned:
        return
    _gt_game_warned = True
    warnings.warn(
        'gt(..., "game") is deprecated; use one_dragon.i18n.ocr_text.ocr_text() instead',
        DeprecationWarning,
        stacklevel=4,
    )


def bridge_gt_game(msgid: str | None, locale: str | None = None) -> str:
    """Shim for legacy ``gt(msgid, "game")`` call sites during migration."""
    warn_gt_game_bridge()
    return ocr_text(msgid, locale=locale)
