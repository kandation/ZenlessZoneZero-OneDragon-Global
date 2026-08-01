"""ZZZ-specific OCR match-text i18n (separate from UI ``gt()`` and ``ctx.ocr.ocr()``)."""

from one_dragon.i18n.ocr_text import (
    ocr_text,
    ocr_text_cat,
    set_ocr_debug,
    set_ocr_locale,
    sync_ocr_locale_from_account,
)
from zzz_od.i18n.categories import OcrCategory, category_for_source_file, list_categories

__all__ = [
    'OcrCategory',
    'category_for_source_file',
    'list_categories',
    'ocr_text',
    'ocr_text_cat',
    'set_ocr_debug',
    'set_ocr_locale',
    'sync_ocr_locale_from_account',
]
