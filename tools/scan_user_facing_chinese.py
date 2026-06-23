"""Scan Python sources for Chinese text and classify i18n / do-not-touch cases.

Usage:
  uv run python tools/scan_user_facing_chinese.py scan
  uv run python tools/scan_user_facing_chinese.py scan --json .debug/i18n/chinese_scan.json
  uv run python tools/scan_user_facing_chinese.py summary

Categories (see docs/develop/guides/user_facing_i18n.md):
  user_facing   - UI / CLI / logs: use English msgid + gt() or log_nt()
  fragile_match - Matching translated UI text (breaks non-zh locales)
  game_data     - In-game OCR / template keys: keep Chinese
  operation_key - Battle / op identifiers: do not change without migration
  comment       - Dev comment: English only
  docstring     - Dev docstring: English only
  lng_key       - gt(Lng.*) stable key (OK; add th.po entry)
  acceptable    - .po msgid, test fixture, or allowlisted path
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import tokenize
from dataclasses import asdict, dataclass
from io import BytesIO
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_SRC = _ROOT / 'src'
_DEFAULT_REPORT = _ROOT / '.debug' / 'i18n' / 'chinese_scan.json'

_CJK_RE = re.compile(r'[\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff]')
_GAME_PATH_PARTS = (
    '/operation/',
    '/game_data/',
    '/template/',
    '/assets/',
    'ocr_',
    'template_matcher',
    'screen_loader',
)
_OPERATION_ATTRS = frozenset({'op_name', 'states', 'triggers', 'cn', 'status'})
_SKIP_FILES = frozenset({'lng_keys.py'})


@dataclass
class Finding:
    file: str
    line: int
    category: str
    text: str
    context: str
    recommendation: str


def _has_cjk(text: str) -> bool:
    return bool(_CJK_RE.search(text))


def _is_game_path(rel: str) -> bool:
    lowered = rel.replace('\\', '/').lower()
    return any(p in lowered for p in _GAME_PATH_PARTS)


def _recommend(category: str) -> str:
    tips = {
        'user_facing': "Use English msgid: gt('Close game after run') or log.info(*log_nt('...', key=value))",
        'fragile_match': 'Match structured state (enum/icon), not gt() display text; compare English msgids via gt()',
        'game_data': 'Keep Chinese — used for in-game OCR / CV matching',
        'operation_key': 'Do not rename without YAML + operation_node migration',
        'comment': 'Run: uv run python tools/translate_comment_docs.py extract|translate|apply',
        'docstring': 'Run: uv run python tools/translate_comment_docs.py extract|translate|apply',
        'lng_key': 'Prefer gt(\"English readable msgid\") for new UI; keep Lng.* until migrated',
    }
    return tips.get(category, '')


class _Scanner(ast.NodeVisitor):
    def __init__(self, rel: str, source: str) -> None:
        self.rel = rel
        self.source = source
        self.findings: list[Finding] = []
        self._game = _is_game_path(rel)

    def _add(self, node: ast.AST, category: str, text: str, context: str) -> None:
        if not _has_cjk(text):
            return
        if category == 'user_facing' and self._game:
            category = 'game_data'
        self.findings.append(
            Finding(
                file=self.rel,
                line=getattr(node, 'lineno', 0) or 0,
                category=category,
                text=text[:200],
                context=context,
                recommendation=_recommend(category),
            )
        )

    def visit_Constant(self, node: ast.Constant) -> None:
        if isinstance(node.value, str) and _has_cjk(node.value):
            self._add(node, 'user_facing', node.value, 'string literal')
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        func_name = ''
        if isinstance(node.func, ast.Name):
            func_name = node.func.id
        elif isinstance(node.func, ast.Attribute):
            func_name = node.func.attr

        if func_name == 'gt' and node.args:
            arg = node.args[0]
            if isinstance(arg, ast.Attribute) and isinstance(arg.value, ast.Name):
                if arg.value.id == 'Lng':
                    return
            if isinstance(arg, ast.Constant) and isinstance(arg.value, str) and _has_cjk(arg.value):
                self._add(node, 'user_facing', arg.value, 'gt(msgid)')

        if func_name in {'print', 'print_message'}:
            for arg in node.args:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    self._add(node, 'user_facing', arg.value, func_name)

        if isinstance(node.func, ast.Attribute) and node.func.attr == 'add_argument':
            for kw in node.keywords:
                if kw.arg == 'help' and isinstance(kw.value, ast.Constant):
                    self._add(kw.value, 'user_facing', kw.value.value, 'argparse help=')

        if func_name in {'any', 'all'} and node.args:
            for arg in node.args:
                if isinstance(arg, ast.GeneratorExp):
                    for gen in arg.generators:
                        if isinstance(gen.iter, ast.List | ast.Tuple):
                            for elt in gen.iter.elts:
                                if isinstance(elt, ast.Constant) and _has_cjk(str(elt.value)):
                                    self._add(elt, 'fragile_match', str(elt.value), 'keyword in message')

        for kw in node.keywords:
            if kw.arg in {
                'title', 'content', 'placeholder', 'help', 'text', 'label',
                'tip_title', 'input_placeholder', 'dialog_title',
            }:
                if isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                    self._add(kw.value, 'user_facing', kw.value.value, f'{kw.arg}=')

        self.generic_visit(node)

    def visit_Assign(self, node: ast.Assign) -> None:
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id in _OPERATION_ATTRS:
                if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                    self._add(node, 'operation_key', node.value.value, f'{target.id}=')
        self.generic_visit(node)


def _scan_comments_docstrings(path: Path, rel: str) -> list[Finding]:
    findings: list[Finding] = []
    content = path.read_text(encoding='utf-8')
    try:
        tokens = list(tokenize.tokenize(BytesIO(content.encode('utf-8')).readline))
    except tokenize.TokenError:
        return findings
    for tok in tokens:
        if tok.type == tokenize.COMMENT and _has_cjk(tok.string):
            findings.append(
                Finding(
                    file=rel,
                    line=tok.start[0],
                    category='comment',
                    text=tok.string[1:].strip()[:200],
                    context='comment',
                    recommendation=_recommend('comment'),
                )
            )
    try:
        tree = ast.parse(content, filename=rel)
    except SyntaxError:
        return findings
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)):
            continue
        doc = ast.get_docstring(node, clean=False)
        if doc and _has_cjk(doc) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
                findings.append(
                    Finding(
                        file=rel,
                        line=first.lineno,
                        category='docstring',
                        text=doc[:200],
                        context=type(node).__name__,
                        recommendation=_recommend('docstring'),
                    )
                )
    return findings


def scan_src(root: Path = _SRC) -> list[Finding]:
    all_findings: list[Finding] = []
    for path in sorted(root.rglob('*.py')):
        if path.name in _SKIP_FILES:
            continue
        rel = path.relative_to(_ROOT).as_posix()
        try:
            source = path.read_text(encoding='utf-8')
            tree = ast.parse(source, filename=rel)
        except (OSError, SyntaxError):
            continue
        scanner = _Scanner(rel, source)
        scanner.visit(tree)
        all_findings.extend(scanner.findings)
        all_findings.extend(_scan_comments_docstrings(path, rel))
    return all_findings


def cmd_scan(args: argparse.Namespace) -> None:
    findings = scan_src()
    out = args.json or _DEFAULT_REPORT
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps([asdict(f) for f in findings], ensure_ascii=False, indent=2),
        encoding='utf-8',
    )
    by_cat: dict[str, int] = {}
    for f in findings:
        by_cat[f.category] = by_cat.get(f.category, 0) + 1
    print(f'findings: {len(findings)} -> {out}')
    for cat, n in sorted(by_cat.items(), key=lambda x: -x[1]):
        print(f'  {cat}: {n}')


def cmd_summary(args: argparse.Namespace) -> None:
    path = args.json or _DEFAULT_REPORT
    if not path.is_file():
        print(f'Run scan first. Missing {path}')
        return
    data = json.loads(path.read_text(encoding='utf-8'))
    by_cat: dict[str, list[dict]] = {}
    for row in data:
        by_cat.setdefault(row['category'], []).append(row)
    for cat, rows in sorted(by_cat.items(), key=lambda x: -len(x[1])):
        print(f'\n== {cat} ({len(rows)}) ==')
        for row in rows[: args.limit]:
            print(f"  {row['file']}:{row['line']}  {row['text'][:60]!r}")


def main() -> None:
    parser = argparse.ArgumentParser(description='Scan Chinese text in Python sources')
    parser.add_argument('--json', type=Path, default=None, help='Report JSON path')
    sub = parser.add_subparsers(dest='cmd', required=True)
    sub.add_parser('scan').set_defaults(func=cmd_scan)
    p_sum = sub.add_parser('summary')
    p_sum.add_argument('--limit', type=int, default=8)
    p_sum.set_defaults(func=cmd_summary)
    args = parser.parse_args()
    args.func(args)


if __name__ == '__main__':
    main()
