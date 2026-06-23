import gettext
import locale
import os

from one_dragon.utils import os_utils

_gt: dict[str, dict[str, gettext.GNUTranslations | None]] = {}
_default_lang = 'zh'


def detect_language() -> str:
    """Automatically detect system language."""
    try:
        system_locale = locale.getdefaultlocale()[0]
        if system_locale and system_locale.startswith('zh'):
            return 'zh'
        if system_locale and system_locale.startswith('th'):
            return 'th'
        return 'en'
    except Exception:
        return 'zh'


def detect_and_set_default_language() -> str:
    """Detect system language and set as default UI language."""
    return update_default_lang(detect_language())


def init_ui_language(ui_language: str) -> str:
    """Apply UI language before widgets call gt(). Values: auto|zh|en|th."""
    if ui_language == 'auto':
        return detect_and_set_default_language()
    return update_default_lang(ui_language)


def get_translations(model: str, lang: str) -> gettext.GNUTranslations | None:
    translate_path = os_utils.get_resource_path('assets', 'text', 'output')
    lang_dir = os.path.join(translate_path, lang, 'LC_MESSAGES', f'{model}.mo')
    if not os.path.isfile(lang_dir):
        return None
    gettext.bindtextdomain(model, translate_path)
    return gettext.translation(model, localedir=translate_path, languages=[lang])


def gt(msg: str | None, model: str = 'ui', lang: str | None = None) -> str:
    """UI / log gettext. For in-game match text use ``one_dragon.i18n.ocr_text.ocr_text()``."""
    if msg is None or not msg:
        return ''
    if model == 'game':
        from one_dragon.i18n.ocr_text import bridge_gt_game

        return bridge_gt_game(msg, locale=lang)
    if lang is None:
        lang = _default_lang
    if model not in _gt:
        _gt[model] = {}
    if lang not in _gt[model]:
        _gt[model][lang] = get_translations(model, lang)
    trans = _gt[model][lang]
    return trans.gettext(msg) if trans is not None else msg


def coalesce_gt(msg: str | None, default: str, model: str = 'ui', lang: str | None = None) -> str:
    if lang is None and model != 'game':
        lang = _default_lang
    return gt(msg if msg is not None else default, model, lang)


def update_default_lang(lang: str) -> str:
    global _default_lang
    _default_lang = lang
    _gt.clear()
    return lang


def get_default_lang() -> str:
    return _default_lang


# --- Legacy aliases (delegate to ocr_text) ---

def game_catalog_lang(game_language: str | None) -> str:
    from one_dragon.i18n.ocr_text import ocr_locale_for_game_client

    return ocr_locale_for_game_client(game_language)


def set_game_catalog_lang(lang: str | None) -> None:
    from one_dragon.i18n.ocr_text import set_ocr_locale

    if lang is not None:
        set_ocr_locale(lang)


def get_game_catalog_lang() -> str:
    from one_dragon.i18n.ocr_text import get_ocr_locale

    return get_ocr_locale()


def sync_game_catalog_from_account(game_language: str | None) -> str:
    from one_dragon.i18n.ocr_text import sync_ocr_locale_from_account

    return sync_ocr_locale_from_account(game_language)


def gt_game(msgid: str, lang: str | None = None) -> str:
    from one_dragon.i18n.ocr_text import ocr_text

    return ocr_text(msgid, locale=lang)
