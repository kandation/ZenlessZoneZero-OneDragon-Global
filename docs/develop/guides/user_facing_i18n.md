# User-facing string i18n

Developers write **readable English msgids** in source. Translators localize in `.po` files.

## Preferred patterns

```python
from one_dragon.utils.i18_utils import gt

# UI label / argparse help
help=gt('Close the game after the run completes')

# Log (reorderable placeholders)
from one_dragon.utils.log_i18n import log_nt
log.info(*log_nt('Loading config %(name)s', name=path))
```

## Do not translate

| Kind | Example | Why |
|------|---------|-----|
| Game OCR / template | `states: "[前台-强攻]"` | Must match game pixels / YAML |
| Operation keys | `op_name: "按键-闪避"` | Runtime lookup key |
| `.po` msgid keys | Chinese in `gt('开')` legacy | Until migrated |

## Fragile patterns (fix these)

```python
# BAD: matches Chinese UI text — breaks Thai/EN locale
if "已安装" in card.contentLabel.text():
    ...

# GOOD: structured state or English msgid
if card.is_ready:
    ...
# or compare gt('Installed') against known ready msgids
```

## Audit tool

```shell
uv run python tools/scan_user_facing_chinese.py scan
uv run python tools/scan_user_facing_chinese.py summary
```

Report: `.debug/i18n/chinese_scan.json`

## Related

- UI / game catalogs: `assets/text/ui/`, `assets/text/game/`
- **Game OCR / `zzz_od`:** [game_ocr_i18n.md](game_ocr_i18n.md) — use `ocr_text()`, not `gt(..., 'game')`
- Logs: `docs/develop/guides/log_i18n.md`
- Comments: `tools/translate_comment_docs.py`
