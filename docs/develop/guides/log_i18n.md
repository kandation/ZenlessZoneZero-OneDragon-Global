# Log message i18n

Runtime log lines use **gettext** (`assets/text/log/*.po`) with **English msgids** in source code.

## Rules

1. **Msgid language**: English string in `log.info(...)`, not Chinese literals.
2. **Named placeholders**: use `%(name)s` / `%(name)d` so translators can reorder words in `.po`.
3. **Do not pre-format** before logging — let `logging` apply placeholders after translation.

```python
# Bad — breaks translation lookup
log.info('Loading instance %d' % idx)

# OK — positional (fixed order across locales)
log.info('Found %d items', count)

# Preferred — reorderable in .po
from one_dragon.utils.log_i18n import log_nt

log.info(*log_nt('Loading instance config %(instance)d', instance=idx))
```

## Thai reorder example

```po
msgid "Agent %(agent)s failed at step %(step)s"
msgstr "ขั้นตอน %(step)s: ตัวละคร %(agent)s ล้มเหลว"
```

## API

| Function | Use |
|----------|-----|
| `log_nt(msgid, **params)` | Returns `(template, dict)` for `log.info(*log_nt(...))` |
| `log_pt(msgid, *args)` | Positional `%(args)` when order is fixed |
| `resolve_log_template(msgid)` | Translate only (wrapper uses this) |
| `format_log_message(msgid, **params)` | Fully formatted string |

All loggers from `log_utils` translate the message template automatically before `%` interpolation.

## Catalog

- Primary: `assets/text/log/{zh,en,th}.po` → `assets/text/output/{lang}/LC_MESSAGES/log.mo`
- Fallback: `ui` catalog if a string is missing from `log`

## Migration

Legacy Chinese msgids remain in `.po` until call sites are updated. New and migrated code should use English msgids + `log_nt`.

Extract templates: `uv run python tools/extract_log_strings.py`

Bulk migrate: `uv run python tools/migrate_log_i18n.py run` (needs `DEEPSEEK_API_KEY` for translate step)

Compile: `PYTHONPATH=src uv run python src/one_dragon/devtools/compile_po.py`
