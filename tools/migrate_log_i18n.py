"""Migrate runtime log calls to English msgids + log_nt / log_pt.

Workflow:
  extract    - scan src/**/*.py for log.* call sites
  translate  - fill translations/log_en_cache.json (DeepSeek or manual)
  apply      - rewrite sources to log.info(*log_nt(...)) / log_pt(...)
  sync-po    - rebuild assets/text/log/{en,zh,th}.po from cache + legacy th.po
  run        - extract + translate + apply + sync-po

Cache: translations/log_en_cache.json  maps legacy template -> English msgid
Catalog: translations/log_i18n_catalog.json
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parents[1]
_SRC = _ROOT / 'src'
_CACHE_PATH = _ROOT / 'translations' / 'log_en_cache.json'
_CATALOG_PATH = _ROOT / 'translations' / 'log_i18n_catalog.json'
_LOG_PO_DIR = _ROOT / 'assets' / 'text' / 'log'
_CJK_RE = re.compile(r'[\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff]')
_LOG_LEVELS = frozenset({'debug', 'info', 'warning', 'error', 'critical', 'exception'})
_PLACEHOLDER_RE = re.compile(r'%(?!\()([sdif])')
# Already-migrated English msgids (identity mapping).
_SEED_EN: dict[str, str] = {
    'Refreshing application registration...': 'Refreshing application registration...',
    'Application registration refresh complete': 'Application registration refresh complete',
    'Loading instance config %(instance)d': 'Loading instance config %(instance)d',
}


def _has_cjk(text: str) -> bool:
    return bool(_CJK_RE.search(text))


def _is_usable_en(text: str, source: str = '') -> bool:
    cleaned = text.strip()
    if not cleaned or cleaned == source:
        return False
    if source and _has_cjk(source) and _has_cjk(cleaned):
        return False
    return True


def _load_json(path: Path) -> Any:
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding='utf-8'))


def _save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')


def _positional_to_named(template: str) -> tuple[str, list[str]]:
    """Turn %s/%d into %(p0)s/%(p0)d; return template and param names."""
    names: list[str] = []
    out: list[str] = []
    i = 0
    while i < len(template):
        if template[i] == '%' and i + 1 < len(template) and template[i + 1] != '(':
            spec = template[i + 1]
            if spec in 'sdif':
                name = f'p{len(names)}'
                names.append(name)
                out.append(f'%({name}){spec}')
                i += 2
                continue
        out.append(template[i])
        i += 1
    return ''.join(out), names


def _fstring_parts(node: ast.JoinedStr) -> tuple[str, list[ast.expr]]:
    parts: list[str] = []
    exprs: list[ast.expr] = []
    for value in node.values:
        if isinstance(value, ast.Constant) and isinstance(value.value, str):
            parts.append(value.value)
        elif isinstance(value, ast.FormattedValue):
            name = f'p{len(exprs)}'
            parts.append(f'%({name})s')
            exprs.append(value.value)
    return ''.join(parts), exprs


@dataclass
class LogCallSite:
    file: str
    lineno: int
    end_lineno: int
    col_offset: int
    end_col_offset: int
    level: str
    template: str
    arg_exprs: list[str] = field(default_factory=list)
    kwarg_exprs: dict[str, str] = field(default_factory=dict)
    source: str = ''  # original Chinese / legacy template key for cache


def _expr_source(expr: ast.expr, source: str) -> str:
    try:
        return ast.get_source_segment(source, expr) or ast.unparse(expr)
    except Exception:
        return ast.unparse(expr)


def _parse_log_call(node: ast.Call, source: str) -> LogCallSite | None:
    if not isinstance(node.func, ast.Attribute):
        return None
    if not isinstance(node.func.value, ast.Name) or node.func.value.id != 'log':
        return None
    if node.func.attr not in _LOG_LEVELS:
        return None
    if not node.args:
        return None

    first = node.args[0]
    template = ''
    arg_exprs: list[str] = []
    legacy = ''

    if isinstance(first, ast.Call) and isinstance(first.func, ast.Name):
        if first.func.id in ('log_nt', 'log_pt'):
            return None
    if isinstance(first, ast.Starred) and isinstance(first.value, ast.Call):
        if isinstance(first.value.func, ast.Name) and first.value.func.id in ('log_nt', 'log_pt'):
            return None

    if isinstance(first, ast.Constant) and isinstance(first.value, str):
        template = first.value
        legacy = template
        arg_exprs = [_expr_source(a, source) for a in node.args[1:]]
    elif isinstance(first, ast.JoinedStr):
        template, f_exprs = _fstring_parts(first)
        legacy = template
        arg_exprs = [_expr_source(e, source) for e in f_exprs]
    elif isinstance(first, ast.BinOp) and isinstance(first.op, ast.Mod):
        if isinstance(first.left, ast.Constant) and isinstance(first.left.value, str):
            template = first.left.value
            legacy = template
            arg_exprs = [_expr_source(first.right, source)]
        else:
            return None
    else:
        return None

    kwarg_exprs = {
        kw.arg: _expr_source(kw.value, source)
        for kw in node.keywords
        if kw.arg is not None
    }
    return LogCallSite(
        file='',
        lineno=node.lineno,
        end_lineno=getattr(node, 'end_lineno', node.lineno) or node.lineno,
        col_offset=node.col_offset,
        end_col_offset=getattr(node, 'end_col_offset', node.col_offset) or node.col_offset,
        level=node.func.attr,
        template=template,
        arg_exprs=arg_exprs,
        kwarg_exprs=kwarg_exprs,
        source=legacy,
    )


def extract_sites(src_dir: Path | None = None) -> list[LogCallSite]:
    root = src_dir or _SRC
    sites: list[LogCallSite] = []
    for path in sorted(root.rglob('*.py')):
        try:
            text = path.read_text(encoding='utf-8')
            tree = ast.parse(text, filename=str(path))
        except (OSError, SyntaxError):
            continue
        rel = path.relative_to(_ROOT).as_posix()
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            site = _parse_log_call(node, text)
            if site is None:
                continue
            site.file = rel
            sites.append(site)
    return sites


def _english_for(template: str, cache: dict[str, str]) -> str:
    if template in cache and _is_usable_en(cache[template], template):
        return cache[template]
    if not _has_cjk(template) and template in _SEED_EN:
        return template
    if not _has_cjk(template):
        return template
    return ''


def _build_call_expr(site: LogCallSite, en_template: str) -> str:
    named_tpl, names = _positional_to_named(en_template)
    if site.arg_exprs:
        if len(names) != len(site.arg_exprs):
            # fallback positional
            args_str = ', '.join(site.arg_exprs)
            inner = f"log_pt({en_template!r}, {args_str})"
        else:
            pairs = ', '.join(f'{n}={expr}' for n, expr in zip(names, site.arg_exprs, strict=True))
            inner = f"log_nt({named_tpl!r}, {pairs})"
    else:
        inner = f"log_nt({en_template!r})"
    kw = ''
    if site.kwarg_exprs:
        kw = ', ' + ', '.join(f'{k}={v}' for k, v in site.kwarg_exprs.items())
    return f"log.{site.level}(*{inner}{kw})"


def translate_cache(
    cache: dict[str, str],
    templates: list[str],
    *,
    batch_size: int = 25,
    skip_cached: bool = True,
) -> int:
    from tools.deepseek_client import chat_json

    pending = []
    for tpl in templates:
        if skip_cached and _is_usable_en(cache.get(tpl, ''), tpl):
            continue
        if not _has_cjk(tpl) and tpl not in cache:
            cache[tpl] = tpl
            continue
        if not _has_cjk(tpl):
            continue
        pending.append(tpl)

    if not pending:
        print('[INFO] translate: nothing pending')
        return 0

    system = (
        'Translate Simplified Chinese log message templates to concise English msgids '
        'for a game automation app. Preserve %(name)s and %s/%d placeholders exactly '
        '(convert {var} style to %(p0)s if present). Keep product names (ONNX, SMTP, Feishu). '
        'Return JSON: {"items":[{"id":1,"en":"..."}]}'
    )
    translated = 0
    for batch_idx in range(0, len(pending), batch_size):
        batch = pending[batch_idx: batch_idx + batch_size]
        payload = [{'id': i + 1, 'zh': t} for i, t in enumerate(batch)]
        print(f'  [API] batch {batch_idx // batch_size + 1}: {len(batch)} templates...')
        try:
            response = chat_json(system, json.dumps(payload, ensure_ascii=False), timeout_sec=300)
        except RuntimeError as exc:
            print(f'  [WARN] API failed: {exc}')
            break
        items = response if isinstance(response, list) else response.get('items') or []
        id_to_zh = {i + 1: t for i, t in enumerate(batch)}
        for item in items:
            batch_id = int(item.get('id', -1))
            en = str(item.get('en') or '').strip()
            zh = id_to_zh.get(batch_id)
            if zh and _is_usable_en(en, zh):
                cache[zh] = en
                translated += 1
        _save_json(_CACHE_PATH, cache)
    return translated


def _char_offset(text: str, lineno: int, col_offset: int) -> int:
    lines = text.splitlines(keepends=True)
    return sum(len(lines[i]) for i in range(lineno - 1)) + col_offset


def apply_sites(sites: list[LogCallSite], cache: dict[str, str], *, dry_run: bool = False) -> int:
    by_file: dict[str, list[LogCallSite]] = {}
    for site in sites:
        by_file.setdefault(site.file, []).append(site)

    changed_files = 0
    for rel in by_file:
        path = _ROOT / rel
        text = path.read_text(encoding='utf-8')
        try:
            tree = ast.parse(text, filename=str(path))
        except SyntaxError:
            continue

        replacements: list[tuple[int, int, str]] = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            site = _parse_log_call(node, text)
            if site is None:
                continue
            en = _english_for(site.template, cache)
            if not en:
                continue
            if not _has_cjk(site.template) and not site.arg_exprs:
                continue
            if not _has_cjk(site.template):
                en = site.template
            segment = ast.get_source_segment(text, node)
            if not segment:
                continue
            start = _char_offset(text, node.lineno, node.col_offset)
            end = start + len(segment)
            replacements.append((start, end, _build_call_expr(site, en)))

        if not replacements:
            continue
        replacements.sort(key=lambda x: x[0], reverse=True)
        new_text = text
        for start, end, new_call in replacements:
            new_text = new_text[:start] + new_call + new_text[end:]

        if 'log_nt' in new_text or 'log_pt' in new_text:
            new_text = _ensure_log_i18n_import(new_text)
        if new_text != text:
            if not dry_run:
                path.write_text(new_text, encoding='utf-8')
            changed_files += 1
    return changed_files


def _ensure_log_i18n_import(text: str) -> str:
    need_nt = 'log_nt' in text
    need_pt = 'log_pt' in text
    imports: list[str] = []
    if need_nt:
        imports.append('log_nt')
    if need_pt:
        imports.append('log_pt')
    if not imports:
        return text
    imp_line = f"from one_dragon.utils.log_i18n import {', '.join(imports)}\n"
    if 'from one_dragon.utils.log_i18n import' in text:
        return text
    if 'from one_dragon.utils.log_utils import log\n' in text:
        return text.replace(
            'from one_dragon.utils.log_utils import log\n',
            imp_line + 'from one_dragon.utils.log_utils import log\n',
            1,
        )
    lines = text.splitlines(keepends=True)
    insert_at = 0
    for i, line in enumerate(lines):
        if line and line[0] not in ' \t' and (
            line.startswith('import ') or line.startswith('from ')
        ):
            insert_at = i + 1
    lines.insert(insert_at, imp_line)
    return ''.join(lines)


def _read_po_map(path: Path) -> dict[str, str]:
    import polib

    if not path.is_file():
        return {}
    po = polib.pofile(str(path))
    return {e.msgid: e.msgstr for e in po if e.msgid}


def sync_po_files(cache: dict[str, str]) -> None:
    import polib

    legacy_th = _read_po_map(_LOG_PO_DIR / 'th.po')
    legacy_zh = _read_po_map(_LOG_PO_DIR / 'zh.po')

    merged_en: dict[str, dict[str, str]] = {}
    for zh_tpl, en_tpl in cache.items():
        if not en_tpl:
            continue
        zh_msg = legacy_zh.get(zh_tpl) or (zh_tpl if _has_cjk(zh_tpl) else en_tpl)
        th_msg = legacy_th.get(zh_tpl) or legacy_th.get(en_tpl) or en_tpl
        merged_en[en_tpl] = {'en': en_tpl, 'zh': zh_msg, 'th': th_msg}

    for lang in ('en', 'zh', 'th'):
        po_path = _LOG_PO_DIR / f'{lang}.po'
        po = polib.pofile(str(po_path)) if po_path.is_file() else polib.POFile()
        existing = {e.msgid: e for e in po}
        for en_id, row in merged_en.items():
            msgstr = row[lang]
            if en_id in existing:
                existing[en_id].msgstr = msgstr
            else:
                po.append(polib.POEntry(msgid=en_id, msgstr=msgstr))
        po.save(str(po_path))
    print(f'[INFO] sync-po: merged {len(merged_en)} English msgids')


def cmd_extract(_: argparse.Namespace) -> None:
    sites = extract_sites()
    unique = sorted({s.template for s in sites})
    cjk = [t for t in unique if _has_cjk(t)]
    _save_json(_CATALOG_PATH, [asdict(s) for s in sites])
    print(f'call sites: {len(sites)}')
    print(f'unique templates: {len(unique)} (CJK: {len(cjk)})')


def cmd_translate(args: argparse.Namespace) -> None:
    cache = _load_json(_CACHE_PATH)
    if not isinstance(cache, dict):
        cache = {}
    cache.update(_SEED_EN)
    sites = extract_sites()
    templates = sorted({s.template for s in sites})
    n = translate_cache(cache, templates, batch_size=args.batch_size, skip_cached=not args.force)
    _save_json(_CACHE_PATH, cache)
    print(f'[INFO] translated {n} new entries; cache size {len(cache)}')


def cmd_apply(args: argparse.Namespace) -> None:
    cache = _load_json(_CACHE_PATH)
    if not isinstance(cache, dict):
        cache = {}
    cache.update(_SEED_EN)
    # identity for English-only templates
    sites = extract_sites()
    for s in sites:
        if not _has_cjk(s.template) and s.template not in cache:
            cache[s.template] = s.template
    n = apply_sites(sites, cache, dry_run=args.dry_run)
    print(f'[INFO] apply: {n} files {"(dry-run)" if args.dry_run else "updated"}')


def cmd_sync_po(_: argparse.Namespace) -> None:
    cache = _load_json(_CACHE_PATH)
    if not isinstance(cache, dict):
        cache = {}
    sync_po_files(cache)


def cmd_run(args: argparse.Namespace) -> None:
    cmd_extract(args)
    cmd_translate(args)
    cmd_apply(args)
    cmd_sync_po(args)


def main() -> None:
    parser = argparse.ArgumentParser(description='Migrate log calls to log_nt English msgids')
    sub = parser.add_subparsers(dest='cmd', required=True)
    sub.add_parser('extract')
    p_tr = sub.add_parser('translate')
    p_tr.add_argument('--batch-size', type=int, default=25)
    p_tr.add_argument('--force', action='store_true')
    p_ap = sub.add_parser('apply')
    p_ap.add_argument('--dry-run', action='store_true')
    sub.add_parser('sync-po')
    p_run = sub.add_parser('run')
    p_run.add_argument('--batch-size', type=int, default=25)
    args = parser.parse_args()
    if str(_ROOT) not in sys.path:
        sys.path.insert(0, str(_ROOT))
    dispatch = {
        'extract': cmd_extract,
        'translate': cmd_translate,
        'apply': cmd_apply,
        'sync-po': cmd_sync_po,
        'run': cmd_run,
    }
    dispatch[args.cmd](args)


if __name__ == '__main__':
    main()
