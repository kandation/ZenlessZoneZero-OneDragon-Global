"""Locale-aware UI fonts for Qt / QFluentWidgets."""

from __future__ import annotations

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication
from qfluentwidgets import getFont, setFontFamilies

from one_dragon.utils.i18_utils import get_default_lang

_FONT_FAMILIES_BY_LANG: dict[str, list[str]] = {
    'th': ['Leelawadee UI', 'Segoe UI', 'Tahoma', 'Microsoft YaHei'],
    'zh': ['Microsoft YaHei', 'Segoe UI', 'PingFang SC'],
    'en': ['Segoe UI', 'Tahoma', 'Microsoft YaHei'],
}

_DEFAULT_FONT_FAMILIES = _FONT_FAMILIES_BY_LANG['en']


def ui_font_families(lang: str | None = None) -> list[str]:
    """Return ordered font family names for the given UI language."""
    resolved = lang or get_default_lang()
    return list(_FONT_FAMILIES_BY_LANG.get(resolved, _DEFAULT_FONT_FAMILIES))


def apply_ui_fonts(lang: str | None = None) -> list[str]:
    """Apply locale font families to QFluentWidgets and QApplication."""
    families = ui_font_families(lang)
    setFontFamilies(families, save=False)
    app = QApplication.instance()
    if app is not None:
        app_font = getFont(10)
        app.setFont(app_font)
    return families


def make_ui_font(
    size: int = 12,
    weight: QFont.Weight = QFont.Weight.Normal,
    lang: str | None = None,
) -> QFont:
    """Create a QFont using the locale family stack."""
    font = QFont()
    font.setFamilies(ui_font_families(lang))
    font.setPointSize(size)
    font.setWeight(weight)
    return font
