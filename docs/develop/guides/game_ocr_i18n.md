# OCR text i18n (`ocr_text()` — not `gt()` or `ctx.ocr.ocr()`)

In-game automation reads **live game UI text** from screenshots. That layer is **fully separate** from app UI language.

| API | Catalog | Locale driver | Use for |
|-----|---------|---------------|---------|
| `gt('…')` | `assets/text/ui/` | `custom_config.ui_language` | Launcher, settings, logs |
| `ocr_text('…')` | `assets/text/ocr/` | `game_account_config.game_language` | OCR match targets |
| `t(Lng.OP_*)` | `assets/text/ui/` | UI language | Operation node **display** names |
| `@operation_node(Lng.OP_*)` | — | — | Graph keys (never localized) |

**Do not use `gt(..., 'game')` in new code.** It still works as a deprecated shim calling `ocr_text()`.

## Quick start

```python
from one_dragon.i18n.ocr_text import ocr_text, ocr_text_cat
from zzz_od.i18n import OcrCategory

# Plain key (most call sites)
target = ocr_text(Lng.GAME_K_3EAB44EE9A)

# With category (gettext msgctxt — for split catalogs)
target = ocr_text(Lng.GAME_K_3EAB44EE9A, category=OcrCategory.APP_COMMISSION_ASSISTANT)

# Bind category once per module
_compendium = ocr_text_cat(OcrCategory.OPERATION_COMPENDIUM)
target = _compendium(Lng.OP_K_16BFD73422)
```

## Debug

```shell
# Log every ocr_text() lookup at runtime
set OCR_I18N_DEBUG=1
uv run --env-file .env src/zzz_od/gui/app.py
```

## Categories (test one screen / operation at a time)

Categories mirror `src/zzz_od` folders:

```
operation.enter_game      → src/zzz_od/operation/enter_game/
operation.compendium      → src/zzz_od/operation/compendium/
application.commission_assistant
application.hollow_zero
hollow_zero.event
…
```

```shell
# List all categories + test hints
uv run python tools/ocr_i18n.py categories

# Build catalog JSON grouped by category
uv run python tools/ocr_i18n.py scan --summary

# Dry-run: print every OCR string for one flow (no game needed)
uv run python tools/ocr_i18n.py test operation.enter_game
uv run python tools/ocr_i18n.py test operation.enter_game --locale en --debug
```

Report: `.debug/i18n/ocr_catalog.json`

## Locale vs game client

| `game_language` | OCR catalog file | Typical in-game text |
|-----------------|------------------|----------------------|
| `cn` | `assets/text/ocr/zh.po` | Chinese |
| `en` | `assets/text/ocr/en.po` | English |

Thai app UI + Chinese game client: UI = Thai, `ocr_text()` still uses `zh` catalog.

`sync_ocr_locale_from_account()` runs on instance reload and before each operation execute.

## Catalog files

```
assets/text/ocr/zh.po   # msgstr = CN client on-screen text
assets/text/ocr/en.po   # msgstr = EN client on-screen text
assets/text/ocr/th.po   # msgstr = TH client on-screen text
```

**msgid** = stable English key `lng_ocr_<slug>` (e.g. `lng_ocr_more`, `lng_ocr_coffee_shop`), **not** Chinese literals.

| Layer | Example |
|-------|---------|
| Python | `ocr_text(Lng.OCR_MORE)` |
| YAML `text` | stays `更多` — `ocr_text(area.text)` resolves via `translations/ocr_key_map.json` |
| `zh.po` | `msgid "lng_ocr_more"` → `msgstr "更多"` |
| `th.po` | `msgid "lng_ocr_more"` → `msgstr "เพิ่มเติม"` |

Registry: `translations/ocr_key_map.json` (rebuild with `tools/ocr_key_registry.py build`).

Compiled domain: `ocr.mo` (not `game.mo`).

```shell
uv run python tools/ocr_key_registry.py run    # build registry + migrate .po + compile
uv run python src/one_dragon/devtools/compile_po.py
```

## Migration from `gt(..., 'game')`

1. `uv run python tools/ocr_i18n.py scan --summary` — see counts per category
2. Replace imports in each area:

   ```python
   # before
   from one_dragon.utils.i18_utils import gt
   gt(Lng.GAME_K_xxx, 'game')

   # after
   from one_dragon.i18n.ocr_text import ocr_text
   ocr_text(Lng.GAME_K_xxx)
   ```

3. Optional: add `category=OcrCategory.…` when splitting `.po` by msgctxt
4. Test category: `uv run python tools/ocr_i18n.py test <category>`

## Do not translate

| Kind | Example |
|------|---------|
| Dodge YAML `op_name` | `按键-闪避` |
| Template paths | `assets/template/…` |
| `@operation_node` ids | use `Lng.OP_*` only |

## Thai UI test checklist

See phases A–E in the previous checklist — run **one category** per session:

1. `uv run python tools/ocr_i18n.py test <category>` (offline)
2. Run the matching app / operation in-game
3. Enable `OCR_I18N_DEBUG=1` if OCR misses

## YAML game_data (bulk OCR catalog)

Screen `text`, map `tp_list`, agent names, hollow events, compendium missions, etc. stay **Chinese in YAML**. Populate OCR catalogs with:

```shell
uv run --env-file .env.local python tools/translate_game_yaml.py scan --summary
uv run --env-file .env.local python tools/translate_game_yaml.py translate
uv run --env-file .env.local python tools/translate_game_yaml.py sync-po
uv run --env-file .env.local python tools/translate_game_yaml.py compile
# or all steps:
uv run --env-file .env.local python tools/translate_game_yaml.py run --summary
```

- **msgid** = `lng_ocr_<slug>` from `tools/ocr_key_registry.py` (readable English, not Chinese)
- **zh msgstr** = CN client on-screen text (from YAML literal)
- **en msgstr** = exact global client on-screen English (character names stay Latin; spelling must match game UI)
- **th msgstr** = TH client on-screen text when `game_language: th`
- Cache: `translations/game_ocr_cache.json`
- Report: `.debug/i18n/game_yaml_catalog.json`

Do **not** change YAML `screen_name` / `area_name` — they are internal routing keys, not OCR targets.

## Related

- UI strings: [user_facing_i18n.md](user_facing_i18n.md)
- Gap scanner: `tools/scan_game_ocr_gaps.py`
- Stable keys: `tools/migrate_to_lng_keys.py`
