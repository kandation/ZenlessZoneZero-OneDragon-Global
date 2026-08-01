"""Key-based i18n for OneDragon (gettext msgid = stable English key)."""

from one_dragon.i18n.display_text import resolve_display_text, translate_status
from one_dragon.i18n.lng_keys import Lng
from one_dragon.utils.i18_utils import gt

__all__ = ['Lng', 'resolve_display_text', 't', 'translate_status']


def t(key: str, model: str = 'ui') -> str:
    """Translate a stable lng key for display. Keys must not contain Chinese."""
    return gt(key, model)
