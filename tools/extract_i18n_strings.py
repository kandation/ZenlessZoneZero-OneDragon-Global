"""Extract i18n strings from the project; separate UI display from in-game OCR keys."""
# ruff: noqa: E402
from __future__ import annotations

import ast
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT / 'src') not in sys.path:
    sys.path.insert(0, str(_ROOT / 'src'))

from one_dragon.utils import os_utils

# ConfigItem first argument is label; desc is UI help text
_CONFIG_ITEM_PATTERN = re.compile(
    r"""ConfigItem\s*\(\s*(['"])(?P<label>(?:\\.|(?!\1).)*)\1"""
)
_CONFIG_ITEM_DESC_PATTERN = re.compile(
    r"""ConfigItem\s*\([^)]*?\bdesc\s*=\s*(['"])(?P<desc>(?:\\.|(?!\1).)*)\1"""
)
_APP_NAME_PATTERN = re.compile(
    r"""APP_NAME\s*=\s*(['"])(?P<name>(?:\\.|(?!\1).)*)\1"""
)
# Literal gt('text') / gt("text", 'game') calls
_GT_PATTERN = re.compile(
    r"""gt\s*\(\s*(['"])(?P<msg>(?:\\.|(?!\1).)*)\1(?:\s*,\s*(['"])(?P<model>ui|game)\3)?"""
)
# UI kwargs passed to SettingCardBase / BaseInterface (gt applied at runtime)
_UI_KW_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"""nav_text_cn\s*=\s*['"](?P<msg>[^'"]+)['"]"""),
    re.compile(r"""title_cn\s*=\s*['"](?P<msg>[^'"]+)['"]"""),
    re.compile(r"""(?<!_)title\s*=\s*['"](?P<msg>[^'"]+)['"]"""),
    re.compile(r"""content\s*=\s*['"](?P<msg>[^'"]+)['"]"""),
]


@dataclass
class I18nCatalog:
    """Strings pending translation, grouped by gettext module."""

    ui_literals: set[str] = field(default_factory=set)
    ui_kw_literals: set[str] = field(default_factory=set)
    game_literals: set[str] = field(default_factory=set)
    config_item_labels: set[str] = field(default_factory=set)
    config_item_descs: set[str] = field(default_factory=set)
    app_names: set[str] = field(default_factory=set)
    ui_sources: dict[str, set[str]] = field(default_factory=dict)
    game_sources: dict[str, set[str]] = field(default_factory=dict)
    config_sources: dict[str, set[str]] = field(default_factory=dict)

    @property
    def ui_all(self) -> set[str]:
        return (
            self.ui_literals
            | self.config_item_labels
            | self.config_item_descs
            | self.app_names
            | self.ui_kw_literals
        )

    @property
    def game_all(self) -> set[str]:
        return self.game_literals


def _decode_string(raw: str) -> str:
    return ast.literal_eval(f'"{raw}"') if '\\' in raw else raw


def _add_source(bucket: dict[str, set[str]], msg: str, source: str) -> None:
    bucket.setdefault(msg, set()).add(source)


def _scan_python_file(path: Path, catalog: I18nCatalog) -> None:
    rel = path.as_posix()
    try:
        text = path.read_text(encoding='utf-8')
    except OSError:
        return

    for match in _GT_PATTERN.finditer(text):
        msg = _decode_string(match.group('msg'))
        if not msg:
            continue
        model = match.group('model') or 'ui'
        if model == 'game':
            catalog.game_literals.add(msg)
            _add_source(catalog.game_sources, msg, rel)
        else:
            catalog.ui_literals.add(msg)
            _add_source(catalog.ui_sources, msg, rel)

    for pattern in _UI_KW_PATTERNS:
        for match in pattern.finditer(text):
            msg = _decode_string(match.group('msg'))
            if not msg or msg.startswith('http'):
                continue
            catalog.ui_kw_literals.add(msg)
            _add_source(catalog.ui_sources, msg, rel)

    for match in _CONFIG_ITEM_PATTERN.finditer(text):
        label = _decode_string(match.group('label'))
        if not label:
            continue
        catalog.config_item_labels.add(label)
        _add_source(catalog.config_sources, label, rel)

    for match in _CONFIG_ITEM_DESC_PATTERN.finditer(text):
        desc = _decode_string(match.group('desc'))
        if desc:
            catalog.config_item_descs.add(desc)
            _add_source(catalog.config_sources, desc, rel)

    if path.name.endswith('_const.py'):
        for match in _APP_NAME_PATTERN.finditer(text):
            name = _decode_string(match.group('name'))
            if name:
                catalog.app_names.add(name)
                _add_source(catalog.ui_sources, name, rel)


def _scan_yaml_game_data(base_dir: Path, catalog: I18nCatalog) -> None:
    """Scan YAML fields that may be passed to gt(..., 'game') for OCR."""
    game_keys = {
        'agent_name', 'event_name', 'area_name', 'mission_type_name',
        'mission_name', 'category_name', 'tab_name', 'tp_name', 'text',
        'coffee_name', 'display_name', 'investigation_strategy', 'name',
    }
    for path in base_dir.rglob('*.yml'):
        rel = path.as_posix()
        try:
            lines = path.read_text(encoding='utf-8').splitlines()
        except OSError:
            continue
        for line in lines:
            stripped = line.strip()
            if not stripped or stripped.startswith('#'):
                continue
            for key in game_keys:
                prefix = f'{key}:'
                if not stripped.startswith(prefix):
                    continue
                value = stripped[len(prefix):].strip().strip('"').strip("'")
                if value and not value.startswith('${'):
                    catalog.game_literals.add(value)
                    _add_source(catalog.game_sources, value, rel)
                break


def extract_i18n_strings(src_dir: Path | None = None) -> I18nCatalog:
    """Scan source and game data; return categorized string catalog."""
    if src_dir is None:
        src_dir = Path(os_utils.get_path_under_work_dir('src'))

    catalog = I18nCatalog()
    for path in src_dir.rglob('*.py'):
        _scan_python_file(path, catalog)

    game_data_dir = Path(os_utils.get_path_under_work_dir('assets', 'game_data'))
    if game_data_dir.exists():
        _scan_yaml_game_data(game_data_dir, catalog)

    return catalog


def print_catalog_report(catalog: I18nCatalog) -> None:
    """Print extraction summary for translators."""
    print(f'UI gt() literals: {len(catalog.ui_literals)}')
    print(f'UI kw literals (title/nav/content): {len(catalog.ui_kw_literals)}')
    print(f'ConfigItem labels: {len(catalog.config_item_labels)}')
    print(f'ConfigItem descs: {len(catalog.config_item_descs)}')
    print(f'APP_NAME constants: {len(catalog.app_names)}')
    print(f'UI total (unique): {len(catalog.ui_all)}')
    print(f'Game gt()/YAML: {len(catalog.game_all)}')


if __name__ == '__main__':
    catalog = extract_i18n_strings()
    print_catalog_report(catalog)
