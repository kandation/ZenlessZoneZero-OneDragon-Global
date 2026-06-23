"""OCR i18n categories aligned with ``src/zzz_od`` folder layout.

Each category maps to a gettext *msgctxt* and a set of source path prefixes.
Use with ``ocr_text(msgid, category=OcrCategory.…)`` or ``ocr_text_cat(OcrCategory.…)``.

Test one category:
  uv run python tools/ocr_i18n.py test operation.enter_game
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class OcrCategoryInfo:
    id: str
    label: str
    path_prefixes: tuple[str, ...]
    test_hint: str = ''


class OcrCategory:
    """Stable category ids (also used as gettext msgctxt when split)."""

    # operation/*
    OPERATION_ARCADE = 'operation.arcade'
    OPERATION_CHALLENGE_MISSION = 'operation.challenge_mission'
    OPERATION_COMPENDIUM = 'operation.compendium'
    OPERATION_ENTER_GAME = 'operation.enter_game'
    OPERATION_GOTO = 'operation.goto'
    OPERATION_HDD = 'operation.hdd'
    OPERATION_TURNING = 'operation.turning'
    OPERATION_ROOT = 'operation.root'

    # application/*
    APP_BATTLE_ASSISTANT = 'application.battle_assistant'
    APP_CHARGE_PLAN = 'application.charge_plan'
    APP_CITY_FUND = 'application.city_fund'
    APP_COFFEE = 'application.coffee'
    APP_COMMISSION_ASSISTANT = 'application.commission_assistant'
    APP_DRIVE_DISC = 'application.drive_disc_dismantle'
    APP_ENGAGEMENT = 'application.engagement_reward'
    APP_HOLLOW_ZERO = 'application.hollow_zero'
    APP_LIFE_ON_LINE = 'application.life_on_line'
    APP_NOTORIOUS_HUNT = 'application.notorious_hunt'
    APP_ONE_DRAGON = 'application.one_dragon_app'
    APP_RANDOM_PLAY = 'application.random_play'
    APP_SHIYU_DEFENSE = 'application.shiyu_defense'
    APP_SUIBIAN_TEMPLE = 'application.suibian_temple'
    APP_WORLD_PATROL = 'application.world_patrol'
    APP_ROOT = 'application.root'

    # hollow_zero/*
    HOLLOW_EVENT = 'hollow_zero.event'
    HOLLOW_RUNNER = 'hollow_zero.runner'
    HOLLOW_DATA = 'hollow_zero.game_data'

    # fallbacks
    GAME_DATA = 'game_data'
    FRAMEWORK = 'framework'
    UNKNOWN = 'unknown'


_REGISTRY: tuple[OcrCategoryInfo, ...] = (
    OcrCategoryInfo(OcrCategory.OPERATION_ARCADE, 'Arcade', ('src/zzz_od/operation/arcade/',)),
    OcrCategoryInfo(
        OcrCategory.OPERATION_CHALLENGE_MISSION,
        'Challenge mission',
        ('src/zzz_od/operation/challenge_mission/',),
    ),
    OcrCategoryInfo(
        OcrCategory.OPERATION_COMPENDIUM,
        'Compendium / training',
        ('src/zzz_od/operation/compendium/',),
        test_hint='Run compendium pick or combat simulation once',
    ),
    OcrCategoryInfo(
        OcrCategory.OPERATION_ENTER_GAME,
        'Enter game / account',
        ('src/zzz_od/operation/enter_game/',),
        test_hint='Open game + enter game flow',
    ),
    OcrCategoryInfo(OcrCategory.OPERATION_GOTO, 'Goto', ('src/zzz_od/operation/goto/',)),
    OcrCategoryInfo(OcrCategory.OPERATION_HDD, 'HDD', ('src/zzz_od/operation/hdd/',)),
    OcrCategoryInfo(OcrCategory.OPERATION_TURNING, 'Turning', ('src/zzz_od/operation/turning/',)),
    OcrCategoryInfo(
        OcrCategory.OPERATION_ROOT,
        'Shared operations',
        ('src/zzz_od/operation/',),
    ),
    OcrCategoryInfo(
        OcrCategory.APP_COMMISSION_ASSISTANT,
        'Commission assistant',
        ('src/zzz_od/application/commission_assistant/',),
        test_hint='Fishing / commission mini-games',
    ),
    OcrCategoryInfo(
        OcrCategory.APP_COFFEE,
        'Coffee shop',
        ('src/zzz_od/application/coffee/',),
    ),
    OcrCategoryInfo(
        OcrCategory.APP_HOLLOW_ZERO,
        'Hollow Zero (lost void / withered)',
        ('src/zzz_od/application/hollow_zero/',),
        test_hint='Lost Void or Withered Domain run',
    ),
    OcrCategoryInfo(
        OcrCategory.APP_SUIBIAN_TEMPLE,
        'Suibian Temple',
        ('src/zzz_od/application/suibian_temple/',),
    ),
    OcrCategoryInfo(
        OcrCategory.APP_WORLD_PATROL,
        'World patrol',
        ('src/zzz_od/application/world_patrol/',),
    ),
    OcrCategoryInfo(
        OcrCategory.APP_SHIYU_DEFENSE,
        'Shiyu defense',
        ('src/zzz_od/application/shiyu_defense/',),
    ),
    OcrCategoryInfo(
        OcrCategory.APP_RANDOM_PLAY,
        'Random play',
        ('src/zzz_od/application/random_play/',),
    ),
    OcrCategoryInfo(
        OcrCategory.APP_BATTLE_ASSISTANT,
        'Battle assistant',
        ('src/zzz_od/application/battle_assistant/',),
    ),
    OcrCategoryInfo(
        OcrCategory.APP_ONE_DRAGON,
        'One Dragon daily',
        ('src/zzz_od/application/one_dragon_app/',),
    ),
    OcrCategoryInfo(
        OcrCategory.APP_ROOT,
        'Other applications',
        ('src/zzz_od/application/',),
    ),
    OcrCategoryInfo(
        OcrCategory.HOLLOW_EVENT,
        'Hollow Zero events',
        ('src/zzz_od/hollow_zero/event/',),
    ),
    OcrCategoryInfo(
        OcrCategory.HOLLOW_RUNNER,
        'Hollow Zero runner',
        ('src/zzz_od/hollow_zero/',),
    ),
    OcrCategoryInfo(
        OcrCategory.GAME_DATA,
        'Game data (map / compendium names)',
        ('src/zzz_od/game_data/',),
    ),
    OcrCategoryInfo(
        OcrCategory.FRAMEWORK,
        'one_dragon OCR helpers',
        ('src/one_dragon/base/matcher/ocr/', 'src/one_dragon/base/screen/', 'src/one_dragon/base/operation/operation.py'),
    ),
)

# Longest prefix first so nested paths win over parents.
_SORTED_PREFIXES: tuple[tuple[str, str], ...] = tuple(
    sorted(
        ((pfx, info.id) for info in _REGISTRY for pfx in info.path_prefixes),
        key=lambda item: len(item[0]),
        reverse=True,
    )
)


def category_for_source_file(rel_path: str) -> str:
    """Resolve OCR category from a repo-relative source path."""
    normalized = rel_path.replace('\\', '/')
    for prefix, cat_id in _SORTED_PREFIXES:
        if normalized.startswith(prefix):
            return cat_id
    if normalized.startswith('src/zzz_od/'):
        return OcrCategory.UNKNOWN
    return OcrCategory.FRAMEWORK


def list_categories() -> tuple[OcrCategoryInfo, ...]:
    return _REGISTRY


def category_info(category_id: str) -> OcrCategoryInfo | None:
    for info in _REGISTRY:
        if info.id == category_id:
            return info
    return None
