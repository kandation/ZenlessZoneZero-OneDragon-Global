"""Migrate Chinese literals in src/ to stable lng_* keys (gettext msgids).

Usage:
  uv run --env-file .env.local python tools/migrate_to_lng_keys.py --dry-run
  uv run --env-file .env.local python tools/migrate_to_lng_keys.py --apply
  uv run --env-file .env.local python tools/migrate_to_lng_keys.py --apply --translate-comments
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_SRC = _ROOT / 'src'
_LNG_KEYS = _ROOT / 'src' / 'one_dragon' / 'i18n' / 'lng_keys.py'
_CACHE = _ROOT / 'translations' / 'lng_key_map.json'
_CHINESE_RE = re.compile(r'[\u4e00-\u9fff]')

# Patterns for translatable string literals (UI / log / op graph)
_GT_PATTERN = re.compile(
    r"""gt\s*\(\s*(['"])(?P<msg>(?:\\.|(?!\1).)*)\1(?:\s*,\s*(['"])(?P<model>ui|game|log)\3)?"""
)
_OPERATION_NODE_PATTERN = re.compile(
    r"""@operation_node\s*\(\s*name\s*=\s*(['"])(?P<msg>(?:\\.|(?!\1).)*)\1"""
)
_OPERATION_NODE_ID_PATTERN = re.compile(
    r"""@operation_node\s*\(\s*(['"])(?P<msg>(?:\\.|(?!\1).)*)\1"""
)
_NODE_FROM_NAME_PATTERN = re.compile(
    r"""@node_from\([^)]*?\bfrom_name\s*=\s*(['"])(?P<msg>(?:\\.|(?!\1).)*)\1"""
)
_NODE_FROM_STATUS_PATTERN = re.compile(
    r"""@node_from\([^)]*?\bstatus\s*=\s*(['"])(?P<msg>(?:\\.|(?!\1).)*)\1"""
)
_CONFIG_ITEM_PATTERN = re.compile(
    r"""ConfigItem\s*\(\s*(['"])(?P<msg>(?:\\.|(?!\1).)*)\1"""
)
_APP_NAME_PATTERN = re.compile(
    r"""APP_NAME\s*=\s*(['"])(?P<msg>(?:\\.|(?!\1).)*)\1"""
)
_OP_NODE_CTOR_PATTERN = re.compile(
    r"""OperationNode\s*\(\s*(['"])(?P<msg>(?:\\.|(?!\1).)*)\1"""
)
_ROUND_STATUS_PATTERN = re.compile(
    r"""round_(?:success|fail|retry)\([^)]*?\bstatus\s*=\s*(['"])(?P<msg>(?:\\.|(?!\1).)*)\1"""
)
_UI_KW_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"""nav_text_cn\s*=\s*['"](?P<msg>[^'"]+)['"]"""),
    re.compile(r"""title_cn\s*=\s*['"](?P<msg>[^'"]+)['"]"""),
    re.compile(r"""(?<!_)title\s*=\s*['"](?P<msg>[^'"]+)['"]"""),
    re.compile(r"""content\s*=\s*['"](?P<msg>[^'"]+)['"]"""),
]


@dataclass
class StringOccurrence:
    text: str
    category: str
    model: str = 'ui'


@dataclass
class KeyRegistry:
    text_to_key: dict[str, str] = field(default_factory=dict)
    text_to_const: dict[str, str] = field(default_factory=dict)
    key_to_zh: dict[str, str] = field(default_factory=dict)
    key_to_en: dict[str, str] = field(default_factory=dict)
    key_to_th: dict[str, str] = field(default_factory=dict)
    key_to_model: dict[str, str] = field(default_factory=dict)
    used_keys: set[str] = field(default_factory=set)

    def get_or_create(self, text: str, category: str, model: str = 'ui') -> str:
        if text in self.text_to_key:
            return self.text_to_key[text]
        en_hint = _EN_MAP.get(text, '')
        slug = _slugify(text, en_hint)
        base = f'lng_{category}_{slug}'
        key = base
        suffix = 2
        while key in self.used_keys:
            key = f'{base}_{suffix}'
            suffix += 1
        self.used_keys.add(key)
        const = _key_to_const_name(key)
        self.text_to_key[text] = key
        self.text_to_const[text] = const
        self.key_to_zh[key] = text
        self.key_to_en[key] = _EN_MAP.get(text, text)
        self.key_to_th[key] = _TH_MAP.get(text, _EN_MAP.get(text, text))
        self.key_to_model[key] = model
        return key


def _slugify(chinese: str, en_hint: str = '') -> str:
    if en_hint and not _CHINESE_RE.search(en_hint):
        s = en_hint.strip().lower()
        s = re.sub(r'[^\w\s-]', '', s)
        s = re.sub(r'[\s\-]+', '_', s).strip('_')
        if s and re.search(r'[a-z0-9]', s):
            return s[:48]
    digest = hashlib.md5(chinese.encode('utf-8')).hexdigest()[:10]
    return f'k_{digest}'


def _key_to_const_name(key: str) -> str:
    body = key[len('lng_'):] if key.startswith('lng_') else key
    return body.upper()


def _decode_py_string(raw: str, quote: str) -> str:
    try:
        return ast.literal_eval(f'{quote}{raw}{quote}')
    except (SyntaxError, ValueError):
        return raw


def _load_po_map(po_path: Path) -> dict[str, str]:
    if not po_path.is_file():
        return {}
    result: dict[str, str] = {}
    current_id: str | None = None
    for line in po_path.read_text(encoding='utf-8').splitlines():
        if line.startswith('msgid '):
            raw = line[6:].strip()
            current_id = ast.literal_eval(raw) if raw else ''
        elif line.startswith('msgstr ') and current_id is not None:
            raw = line[7:].strip()
            msgstr = ast.literal_eval(raw) if raw else ''
            if current_id:
                result[current_id] = msgstr
            current_id = None
    return result


_EN_MAP: dict[str, str] = {}
_TH_MAP: dict[str, str] = {}


def _init_translation_maps() -> None:
    global _EN_MAP, _TH_MAP
    _EN_MAP = _load_po_map(_ROOT / 'assets' / 'text' / 'ui' / 'en.po')
    _TH_MAP = _load_po_map(_ROOT / 'assets' / 'text' / 'ui' / 'th.po')
    for module in ('game', 'log'):
        _EN_MAP.update(_load_po_map(_ROOT / 'assets' / 'text' / module / 'en.po'))
        _TH_MAP.update(_load_po_map(_ROOT / 'assets' / 'text' / module / 'th.po'))


def _categorize_gt(model: str | None, path: Path) -> tuple[str, str]:
    if model == 'game':
        return 'game', 'game'
    if model == 'log':
        return 'log', 'log'
    if 'operation' in path.as_posix():
        return 'op', 'ui'
    return 'ui', 'ui'


def collect_strings() -> list[StringOccurrence]:
    items: list[StringOccurrence] = []
    seen: set[tuple[str, str]] = set()

    def add(text: str, category: str, model: str = 'ui') -> None:
        if not text or not _CHINESE_RE.search(text):
            return
        token = (text, category)
        if token in seen:
            return
        seen.add(token)
        items.append(StringOccurrence(text=text, category=category, model=model))

    for path in sorted(_SRC.rglob('*.py')):
        rel = path.as_posix()
        try:
            content = path.read_text(encoding='utf-8')
        except OSError:
            continue
        for m in _GT_PATTERN.finditer(content):
            msg = _decode_py_string(m.group('msg'), m.group(1))
            cat, model = _categorize_gt(m.group('model'), path)
            add(msg, cat, model)
        for m in _OPERATION_NODE_PATTERN.finditer(content):
            add(_decode_py_string(m.group('msg'), m.group(1)), 'op')
        for m in _NODE_FROM_NAME_PATTERN.finditer(content):
            add(_decode_py_string(m.group('msg'), m.group(1)), 'op')
        for m in _NODE_FROM_STATUS_PATTERN.finditer(content):
            add(_decode_py_string(m.group('msg'), m.group(1)), 'status')
        for m in _CONFIG_ITEM_PATTERN.finditer(content):
            add(_decode_py_string(m.group('msg'), m.group(1)), 'ui')
        for m in _APP_NAME_PATTERN.finditer(content):
            add(_decode_py_string(m.group('msg'), m.group(1)), 'ui')
        for m in _OP_NODE_CTOR_PATTERN.finditer(content):
            add(_decode_py_string(m.group('msg'), m.group(1)), 'op')
        for m in _ROUND_STATUS_PATTERN.finditer(content):
            add(_decode_py_string(m.group('msg'), m.group(1)), 'status')
        for pat in _UI_KW_PATTERNS:
            for m in pat.finditer(content):
                add(m.group('msg'), 'ui')
        # ClassVar status constants with Chinese
        for m in re.finditer(
            r"""(?:STATUS_[A-Z0-9_]+|status)\s*:\s*ClassVar\[str\]\s*=\s*(['"])(?P<msg>(?:\\.|(?!\1).)*)\1""",
            content,
        ):
            add(_decode_py_string(m.group('msg'), m.group(1)), 'status')
        for m in re.finditer(
            r"""STATUS_[A-Z0-9_]+\s*=\s*(['"])(?P<msg>(?:\\.|(?!\1).)*)\1""",
            content,
        ):
            add(_decode_py_string(m.group('msg'), m.group(1)), 'status')

    return items


def build_registry(items: list[StringOccurrence]) -> KeyRegistry:
    reg = KeyRegistry()
    if _CACHE.is_file():
        cached = json.loads(_CACHE.read_text(encoding='utf-8'))
        reg.text_to_key = cached.get('text_to_key', {})
        reg.text_to_const = cached.get('text_to_const', {})
        reg.key_to_zh = cached.get('key_to_zh', {})
        reg.key_to_en = cached.get('key_to_en', {})
        reg.key_to_th = cached.get('key_to_th', {})
        reg.key_to_model = cached.get('key_to_model', {})
        reg.used_keys = set(reg.key_to_zh.keys())

    for item in items:
        reg.get_or_create(item.text, item.category, item.model)
    return reg


def _lng_ref(reg: KeyRegistry, text: str) -> str:
    const = reg.text_to_const[text]
    return f'Lng.{const}'


def _ensure_lng_import(content: str) -> str:
    if 'from one_dragon.i18n import Lng' in content or 'from one_dragon.i18n.lng_keys import Lng' in content:
        return content
    lines = content.splitlines(keepends=True)
    insert_at = 0
    for i, line in enumerate(lines):
        if line.startswith('from ') or line.startswith('import '):
            insert_at = i + 1
    lines.insert(insert_at, 'from one_dragon.i18n import Lng\n')
    return ''.join(lines)


def migrate_python_content(path: Path, content: str, reg: KeyRegistry) -> str:
    changed = False

    def sub_gt(m: re.Match[str]) -> str:
        nonlocal changed
        quote = m.group(1)
        msg = _decode_py_string(m.group('msg'), quote)
        if not _CHINESE_RE.search(msg):
            return m.group(0)
        model = m.group('model')
        ref = _lng_ref(reg, msg)
        changed = True
        if model:
            return f'gt({ref}, {quote}{model}{quote})'
        return f'gt({ref})'

    content = _GT_PATTERN.sub(sub_gt, content)

    def sub_op_node_name(m: re.Match[str]) -> str:
        nonlocal changed
        msg = _decode_py_string(m.group('msg'), m.group(1))
        if not _CHINESE_RE.search(msg):
            return m.group(0)
        changed = True
        ref = _lng_ref(reg, msg)
        return m.group(0).replace(f"name={m.group(1)}{m.group('msg')}{m.group(1)}", ref, 1)

    content = _OPERATION_NODE_PATTERN.sub(sub_op_node_name, content)

    def sub_from_name(m: re.Match[str]) -> str:
        nonlocal changed
        msg = _decode_py_string(m.group('msg'), m.group(1))
        if not _CHINESE_RE.search(msg):
            return m.group(0)
        changed = True
        return m.group(0).replace(
            f"from_name={m.group(1)}{m.group('msg')}{m.group(1)}",
            f'from_name={_lng_ref(reg, msg)}',
            1,
        )

    content = _NODE_FROM_NAME_PATTERN.sub(sub_from_name, content)

    def sub_status_literal(m: re.Match[str]) -> str:
        nonlocal changed
        msg = _decode_py_string(m.group('msg'), m.group(1))
        if not _CHINESE_RE.search(msg):
            return m.group(0)
        changed = True
        return m.group(0).replace(f"{m.group(1)}{m.group('msg')}{m.group(1)}", _lng_ref(reg, msg), 1)

    content = _NODE_FROM_STATUS_PATTERN.sub(sub_status_literal, content)
    content = _ROUND_STATUS_PATTERN.sub(sub_status_literal, content)

    def sub_config(m: re.Match[str]) -> str:
        nonlocal changed
        msg = _decode_py_string(m.group('msg'), m.group(1))
        if not _CHINESE_RE.search(msg):
            return m.group(0)
        changed = True
        return m.group(0).replace(f"{m.group(1)}{m.group('msg')}{m.group(1)}", _lng_ref(reg, msg), 1)

    content = _CONFIG_ITEM_PATTERN.sub(sub_config, content)
    content = _APP_NAME_PATTERN.sub(sub_config, content)
    content = _OP_NODE_CTOR_PATTERN.sub(sub_config, content)

    for pat in _UI_KW_PATTERNS:
        def sub_ui_kw(m: re.Match[str], _pat=pat) -> str:
            nonlocal changed
            msg = m.group('msg')
            if not _CHINESE_RE.search(msg):
                return m.group(0)
            changed = True
            return m.group(0).replace(f"'{msg}'", _lng_ref(reg, msg)).replace(f'"{msg}"', _lng_ref(reg, msg))

        content = pat.sub(sub_ui_kw, content)

    # STATUS_XXX = '中文'
    def sub_status_const(m: re.Match[str]) -> str:
        nonlocal changed
        msg = _decode_py_string(m.group('msg'), m.group(1))
        if not _CHINESE_RE.search(msg):
            return m.group(0)
        changed = True
        return m.group(0).replace(f"{m.group(1)}{m.group('msg')}{m.group(1)}", _lng_ref(reg, msg), 1)

    content = re.sub(
        r"""(STATUS_[A-Z0-9_]+)\s*=\s*(['"])(?P<msg>(?:\\.|(?!\2).)*)\2""",
        sub_status_const,
        content,
    )

    if changed and 'Lng.' in content:
        content = _ensure_lng_import(content)
    return content


def translate_comments_batch(texts: list[str]) -> dict[str, str]:
    from tools.deepseek_client import chat_json

    payload = {'items': texts}
    result = chat_json(
        'Translate Chinese comments/docstrings to concise English. Return JSON: {"translations": {"original": "english"}}',
        json.dumps(payload, ensure_ascii=False),
    )
    translations = result.get('translations', {})
    return {k: v for k, v in translations.items() if isinstance(v, str)}


def strip_chinese_comments(content: str, comment_map: dict[str, str]) -> str:
    """Replace Chinese in # comments and docstrings using comment_map."""

    def translate_chunk(chinese: str) -> str:
        if chinese in comment_map:
            return comment_map[chinese]
        if not _CHINESE_RE.search(chinese):
            return chinese
        return chinese  # fallback keep

    lines = []
    for line in content.splitlines(keepends=True):
        if '#' in line:
            idx = line.find('#')
            code, comment = line[:idx], line[idx:]
            if _CHINESE_RE.search(comment):
                for zh, en in sorted(comment_map.items(), key=lambda x: -len(x[0])):
                    comment = comment.replace(zh, en)
                line = code + comment
        lines.append(line)
    return ''.join(lines)


def generate_lng_keys_py(reg: KeyRegistry) -> str:
    const_to_key: dict[str, str] = {}
    for text, const in reg.text_to_const.items():
        const_to_key[const] = reg.text_to_key[text]

    lines = [
        '"""Stable i18n key constants (gettext msgids). Auto-generated by tools/migrate_to_lng_keys.py."""\n',
        '\n',
        'class Lng:\n',
        '    """UI / log / game / operation keys. Values are gettext msgids."""\n',
        '\n',
    ]
    for const in sorted(const_to_key):
        lines.append(f"    {const} = '{const_to_key[const]}'\n")
    return ''.join(lines)


def write_po(path: Path, entries: list[tuple[str, str]], header_comment: str = '') -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        'msgid ""\n',
        'msgstr ""\n',
        '"Content-Type: text/plain; charset=UTF-8\\n"\n',
        '"Content-Transfer-Encoding: 8bit\\n"\n',
        '\n',
    ]
    if header_comment:
        lines.append(f'# {header_comment}\n')
    for msgid, msgstr in sorted(entries, key=lambda x: x[0]):
        lines.append(f"msgid '{msgid}'\n")
        escaped = msgstr.replace('\\', '\\\\').replace("'", "\\'")
        lines.append(f"msgstr '{escaped}'\n")
        lines.append('\n')
    path.write_text(''.join(lines), encoding='utf-8')


def rebuild_po_files(reg: KeyRegistry) -> None:
    by_module: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for key, zh in reg.key_to_zh.items():
        module = reg.key_to_model.get(key, 'ui')
        by_module[module].append((key, zh))

    for lang, getter in [('zh', lambda k: reg.key_to_zh[k]), ('en', lambda k: reg.key_to_en[k]), ('th', lambda k: reg.key_to_th[k])]:
        for module in ('ui', 'game', 'log'):
            entries = [(k, getter(k)) for k in sorted(reg.key_to_zh) if reg.key_to_model.get(k, 'ui') == module]
            if not entries:
                continue
            write_po(_ROOT / 'assets' / 'text' / module / f'{lang}.po', entries, f'{module} {lang}')


def count_chinese_files() -> int:
    count = 0
    for path in _SRC.rglob('*.py'):
        if _CHINESE_RE.search(path.read_text(encoding='utf-8', errors='ignore')):
            count += 1
    return count


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--translate-comments', action='store_true')
    args = parser.parse_args()
    if not args.dry_run and not args.apply:
        parser.error('Specify --dry-run or --apply')

    _init_translation_maps()
    items = collect_strings()
    reg = build_registry(items)
    print(f'Collected {len(items)} Chinese string literals -> {len(reg.text_to_key)} keys')

    if args.dry_run:
        for text in sorted(reg.text_to_key)[:20]:
            print(f"  {reg.text_to_const[text]} = {reg.text_to_key[text]!r}  # {text[:40]}")
        print(f'  ... ({len(reg.text_to_key)} total)')
        print(f'Files with Chinese before: {count_chinese_files()}')
        return 0

    # Save cache
    _CACHE.parent.mkdir(parents=True, exist_ok=True)
    _CACHE.write_text(
        json.dumps(
            {
                'text_to_key': reg.text_to_key,
                'text_to_const': reg.text_to_const,
                'key_to_zh': reg.key_to_zh,
                'key_to_en': reg.key_to_en,
                'key_to_th': reg.key_to_th,
                'key_to_model': reg.key_to_model,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding='utf-8',
    )

    _LNG_KEYS.write_text(generate_lng_keys_py(reg), encoding='utf-8')
    print(f'Wrote {_LNG_KEYS}')

    migrated = 0
    for path in sorted(_SRC.rglob('*.py')):
        original = path.read_text(encoding='utf-8')
        updated = migrate_python_content(path, original, reg)
        if updated != original:
            path.write_text(updated, encoding='utf-8')
            migrated += 1
    print(f'Migrated {migrated} Python files')

    rebuild_po_files(reg)
    print('Rebuilt .po files under assets/text/')

    remaining = count_chinese_files()
    print(f'Files with Chinese after migration: {remaining}')
    return 0 if remaining == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
