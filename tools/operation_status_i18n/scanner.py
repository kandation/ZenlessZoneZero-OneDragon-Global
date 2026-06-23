"""AST scanner for Chinese operation status strings (round_fail / round_success / …)."""

from __future__ import annotations

import ast
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

_CJK_RE = re.compile(r'[\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff]')

_STATUS_METHODS = frozenset({
    'round_fail',
    'round_success',
    'round_retry',
    'round_wait',
    'op_fail',
    'op_success',
})

_STATUS_KW = 'status'


@dataclass
class StatusFinding:
    file: str
    line: int
    category: str
    method: str
    function: str
    text: str
    kind: str
    lng_key: str | None
    in_th_po: bool
    recommendation: str
    snippet: str


def _has_cjk(text: str) -> bool:
    return bool(_CJK_RE.search(text))


def _load_text_to_lng_key(root: Path) -> dict[str, str]:
    path = root / 'translations' / 'lng_key_map.json'
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding='utf-8'))
    return dict(data.get('text_to_key', {}))


def _load_th_po_msgids(root: Path) -> set[str]:
    path = root / 'assets' / 'text' / 'ui' / 'th.po'
    if not path.is_file():
        return set()
    msgids: set[str] = set()
    for line in path.read_text(encoding='utf-8').splitlines():
        if line.startswith('msgid '):
            raw = line[6:].strip()
            if raw.startswith('"') and raw.endswith('"'):
                msgids.add(ast.literal_eval(raw))
    return msgids


def _extract_lng_key(node: ast.expr) -> str | None:
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
        if node.value.id == 'Lng':
            return f'lng_{node.attr.lower()}'
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        if node.value.startswith('lng_'):
            return node.value
    return None


def _string_from_node(node: ast.expr) -> tuple[str | None, str]:
    """Return (text, kind) for status argument nodes."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value, 'literal'
    if isinstance(node, ast.JoinedStr):
        parts: list[str] = []
        for value in node.values:
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                parts.append(value.value)
            elif isinstance(value, ast.FormattedValue):
                parts.append('{…}')
        return ''.join(parts), 'f_string'
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
        if node.value.id in {'Lng', 'EnterGame', 'OneDragonApp', 'Operation', 'GroupApplication'}:
            return None, 'class_attr'
    if isinstance(node, ast.Name):
        return None, 'variable'
    return None, 'other'


def _enclosing_function(node: ast.AST, parents: dict[ast.AST, ast.AST]) -> str:
    current = node
    while current in parents:
        current = parents[current]
        if isinstance(current, ast.FunctionDef | ast.AsyncFunctionDef):
            return current.name
    return '<module>'


def _recommend(text: str, kind: str, lng_key: str | None, in_th_po: bool) -> str:
    if lng_key is not None:
        if in_th_po:
            return f'Use Lng constant or {lng_key!r}; th.po entry exists'
        return f'Use Lng key {lng_key!r} and add Thai msgstr in assets/text/ui/th.po'
    if kind == 'f_string':
        return 'Replace with English msgid + named placeholders; add th.po entry'
    if in_th_po:
        return 'Replace Chinese literal with English msgid (th.po already has entry)'
    return 'Replace with English msgid; add entry to assets/text/ui/th.po and compile'


def _build_parents(tree: ast.AST) -> dict[ast.AST, ast.AST]:
    parents: dict[ast.AST, ast.AST] = {}
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            parents[child] = node
    return parents


class _StatusScanner(ast.NodeVisitor):
    def __init__(
        self,
        rel: str,
        source: str,
        category: str,
        text_to_key: dict[str, str],
        th_msgids: set[str],
        parents: dict[ast.AST, ast.AST],
    ) -> None:
        self.rel = rel
        self.source = source
        self.category = category
        self.text_to_key = text_to_key
        self.th_msgids = th_msgids
        self.parents = parents
        self.findings: list[StatusFinding] = []

    def _add(
        self,
        node: ast.AST,
        method: str,
        text: str,
        kind: str,
        arg_node: ast.expr | None,
    ) -> None:
        if not _has_cjk(text):
            return
        lng_key = _extract_lng_key(arg_node) if arg_node is not None else None
        if lng_key is None:
            # Exact Chinese text may already have a lng key in the map.
            exact = self.text_to_key.get(text)
            if exact is not None:
                lng_key = exact
        in_po = text in self.th_msgids or (lng_key is not None and lng_key in self.th_msgids)
        line = getattr(node, 'lineno', 0) or 0
        lines = self.source.splitlines()
        snippet = lines[line - 1].strip()[:140] if 0 < line <= len(lines) else ''
        self.findings.append(
            StatusFinding(
                file=self.rel,
                line=line,
                category=self.category,
                method=method,
                function=_enclosing_function(node, self.parents),
                text=text[:300],
                kind=kind,
                lng_key=lng_key,
                in_th_po=in_po,
                recommendation=_recommend(text, kind, lng_key, in_po),
                snippet=snippet,
            )
        )

    def visit_Call(self, node: ast.Call) -> None:
        method = ''
        if isinstance(node.func, ast.Attribute):
            method = node.func.attr
        elif isinstance(node.func, ast.Name):
            method = node.func.id

        if method in _STATUS_METHODS:
            if node.args:
                text, kind = _string_from_node(node.args[0])
                if text is not None:
                    self._add(node, method, text, kind, node.args[0])
            for kw in node.keywords:
                if kw.arg == _STATUS_KW:
                    text, kind = _string_from_node(kw.value)
                    if text is not None:
                        self._add(node, method, text, kind, kw.value)

        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        if isinstance(node.target, ast.Name) and node.target.id.startswith('STATUS_'):
            if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                text = node.value.value
                if _has_cjk(text):
                    self._add(node, 'classvar', text, 'classvar', node.value)
        self.generic_visit(node)

    def visit_Assign(self, node: ast.Assign) -> None:
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id.startswith('STATUS_'):
                if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                    text = node.value.value
                    if _has_cjk(text):
                        self._add(node, 'classvar', text, 'classvar', node.value)
        self.generic_visit(node)


def scan_file(
    path: Path,
    root: Path,
    category: str,
    text_to_key: dict[str, str],
    th_msgids: set[str],
) -> list[StatusFinding]:
    rel = path.relative_to(root).as_posix()
    source = path.read_text(encoding='utf-8')
    try:
        tree = ast.parse(source, filename=rel)
    except SyntaxError:
        return []
    scanner = _StatusScanner(rel, source, category, text_to_key, th_msgids, _build_parents(tree))
    scanner.visit(tree)
    return scanner.findings


def scan_paths(
    root: Path,
    paths: list[Path],
    category_resolver: Any,
) -> list[dict[str, Any]]:
    text_to_key = _load_text_to_lng_key(root)
    th_msgids = _load_th_po_msgids(root)
    rows: list[dict[str, Any]] = []
    for path in paths:
        if '__pycache__' in path.parts or path.suffix != '.py':
            continue
        rel = path.relative_to(root).as_posix()
        category = category_resolver(rel)
        for finding in scan_file(path, root, category, text_to_key, th_msgids):
            rows.append(asdict(finding))
    return rows
