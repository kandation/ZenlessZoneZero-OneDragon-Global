"""Log message i18n helpers (gettext + named placeholders).

Use English msgids in source. Translators reorder ``%(name)s`` placeholders in ``.po`` files.

Example::

    from one_dragon.utils.log_i18n import log_nt

    log.info(*log_nt(
        'Loading instance config %(instance)d',
        instance=self.current_instance_idx,
    ))
"""
from __future__ import annotations

from typing import Any


def resolve_log_template(msgid: str, lang: str | None = None) -> str:
    """Translate a log template from the ``log`` catalog (fallback ``ui``)."""
    from one_dragon.utils.i18_utils import gt

    if not msgid:
        return ''
    translated = gt(msgid, 'log', lang)
    if translated and translated != msgid:
        return translated
    translated = gt(msgid, 'ui', lang)
    if translated and translated != msgid:
        return translated
    return msgid


def log_nt(msgid: str, /, **params: Any) -> tuple[Any, ...]:
    """Return args for ``logger.info(*log_nt(...))``.

    Named placeholders let each locale reorder words freely::

        # en: "Agent %(agent)s failed at %(node)s"
        # th: "ตัวละคร %(agent)s ล้มเหลวที่ %(node)s"

    When there are no placeholders, returns ``(template,)`` only — do not pass an empty
  ``{}`` to :mod:`logging` (that raises ``TypeError``).
    """
    template = resolve_log_template(msgid)
    if not params:
        return (template,)
    return template, params


def log_pt(msgid: str, /, *args: Any) -> tuple[Any, ...]:
    """Return args for ``logger.info(*log_pt(...))``.

    Positional values map to ``p0``, ``p1``, … when the translated template uses
    ``%(p0)s``-style placeholders (gettext reordering). Legacy ``%s`` / ``%.2f``
    templates receive plain positional args for :mod:`logging` compatibility.
    """
    template = resolve_log_template(msgid)
    if not args:
        return (template,)
    uses_named = any(f'%(p{i})' in template for i in range(len(args)))
    if uses_named:
        mapping = {f'p{i}': value for i, value in enumerate(args)}
        return template, mapping
    return (template, *args)


def format_log_message(msgid: str, /, **params: Any) -> str:
    """Translate and fully format a log line (for display or non-logging use)."""
    template = resolve_log_template(msgid)
    if not params:
        return template
    return template % params
