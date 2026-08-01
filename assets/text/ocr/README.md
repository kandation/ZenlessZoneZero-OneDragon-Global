# OCR text catalogs (in-game screenshot matching)

- **Domain:** `ocr` (compiled to `assets/text/output/{locale}/LC_MESSAGES/ocr.mo`)
- **API:** `one_dragon.i18n.ocr_text.ocr_text()` — not `gt()` or `ctx.ocr.ocr()`
- **Locale:** driven by `game_account_config.game_language`, not UI language

Files are copied from legacy `assets/text/game/` until split by category (msgctxt).

```shell
uv run python src/one_dragon/devtools/compile_po.py
uv run python tools/ocr_i18n.py categories
uv run python tools/ocr_i18n.py test operation.compendium
```
