"""Qt UI i18n audit：可见窗口点击主导航 + Pivot 子页，扫描中文/未翻译文本与错误日志。

只点击左侧垂直导航与顶部 Pivot 子菜单，不点击按钮、开关、ComboBox。
运行期间屏蔽 git fetch/clone，避免误同步远程仓库。

用法::

    tools\\ui_automation.bat --lang th
    tools\\ui_automation.bat --lang th --step-delay-ms 900

报告（给 AI 读取修复）::

    .debug/ui_automation/latest_report.json
    .debug/ui_automation/latest_report.txt
    .debug/ui_automation/i18n_issues.json
"""
from __future__ import annotations

import argparse
import contextlib
import json
import logging
import os
import re
import sys
import time
import traceback
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parent.parent
_SRC = _ROOT / 'src'
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))
os.chdir(_ROOT)

OUTPUT_DIR = _ROOT / '.debug' / 'ui_automation'
SKIP_ERROR_MARKERS = ('应用未注册', 'App not registered')
os.environ.setdefault('ONEDRAGON_UI_AUTOMATION', '1')

# CJK 统一表意文字（中文为主；泰文用另一段 Unicode）
_RE_CHINESE = re.compile(r'[\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff]')
_RE_THAI = re.compile(r'[\u0e00-\u0e7f]')
# 漏翻：仍显示 Lng key 或 msgid 形态
_RE_LNG_KEY = re.compile(r'\blng_[a-z0-9_]{8,}\b', re.IGNORECASE)
_RE_MSGID = re.compile(r'^[A-Z0-9_]{6,}$')
# 不扫描纯数字/符号
_RE_SKIP = re.compile(r'^[\d\s\W_ⓘ©®™.,:;!?\-+/%()（）【】\[\]「」\'\"`~@#$^&*=|\\<>]+$')
_RE_HEX_COLOR = re.compile(r'^#[0-9a-fA-F]{3,8}$')


@dataclass(slots=True)
class I18nIssue:
    path: str
    kind: str  # chinese | untranslated | lng_key
    text: str
    widget: str


@dataclass(slots=True)
class StepResult:
    path: str
    action: str
    status: str
    label: str = ''
    duration_ms: float = 0.0
    error: str | None = None
    traceback: str | None = None
    screenshot: str | None = None
    i18n_issues: list[I18nIssue] = field(default_factory=list)
    log_errors: list[str] = field(default_factory=list)


@dataclass(slots=True)
class AutomationReport:
    started_at: str
    finished_at: str = ''
    language: str = ''
    visible: bool = True
    init_ctx: bool = False
    step_delay_ms: int = 800
    summary: dict[str, int] = field(default_factory=dict)
    steps: list[StepResult] = field(default_factory=list)
    log_lines: list[str] = field(default_factory=list)
    all_i18n_issues: list[I18nIssue] = field(default_factory=list)


class _ListLogHandler(logging.Handler):
    """收集日志；ERROR/WARNING 单独标记供报告使用。"""

    def __init__(self, lines: list[str], errors: list[str]) -> None:
        super().__init__()
        self._lines = lines
        self._errors = errors
        self.setFormatter(logging.Formatter(
            '[%(asctime)s.%(msecs)03d] [%(filename)s %(lineno)d] [%(levelname)s]: %(message)s',
            '%H:%M:%S',
        ))

    def emit(self, record: logging.LogRecord) -> None:
        try:
            line = self.format(record)
            self._lines.append(line)
            if record.levelno >= logging.ERROR:
                self._errors.append(line)
        except Exception:
            self.handleError(record)


class _ClickVisualizer:
    """顶部横幅 + 橙色框：标明当前点击的导航/子菜单。"""

    def __init__(self, window: Any) -> None:
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QFrame, QLabel

        self._window = window
        self._banner = QLabel(window)
        self._banner.setStyleSheet(
            'QLabel { background-color: rgba(255, 193, 7, 240); color: #111; '
            'padding: 12px 20px; border-radius: 8px; font-size: 16px; font-weight: bold; }'
        )
        self._banner.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._banner.move(96, 40)

        self._ring = QFrame(window)
        self._ring.setStyleSheet(
            'QFrame { border: 4px solid #FF5722; background: rgba(255, 87, 34, 60); border-radius: 6px; }'
        )
        self._ring.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._banner.hide()
        self._ring.hide()

    def show(self, message: str, target: Any | None = None) -> None:
        from PySide6.QtWidgets import QApplication

        self._banner.setText(message)
        self._banner.adjustSize()
        self._banner.show()
        self._banner.raise_()
        if target is not None and target.isVisible():
            pos = target.mapTo(self._window, target.rect().topLeft())
            self._ring.setGeometry(pos.x(), pos.y(), target.width(), target.height())
            self._ring.show()
            self._ring.raise_()
        else:
            self._ring.hide()
        QApplication.processEvents()

    def hide(self) -> None:
        self._banner.hide()
        self._ring.hide()


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


def _pump_events(app: Any, rounds: int = 6, wait_ms: int = 40) -> None:
    from PySide6.QtTest import QTest

    for _ in range(rounds):
        app.processEvents()
        QTest.qWait(wait_ms)


def _pause(ms: int, app: Any) -> None:
    if ms <= 0:
        return
    from PySide6.QtTest import QTest

    done = 0
    while done < ms:
        app.processEvents()
        QTest.qWait(50)
        done += 50


def _click_widget(
    widget: Any,
    app: Any,
    visualizer: _ClickVisualizer | None,
    message: str,
    delay_ms: int,
) -> None:
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    if visualizer is not None:
        visualizer.show(message, widget)
    widget.ensurePolished()
    QTest.mouseClick(
        widget,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
        widget.rect().center(),
    )
    _pump_events(app)
    _pause(delay_ms, app)


def _save_screenshot(widget: Any, path: Path) -> str | None:
    from PySide6.QtGui import QPixmap

    try:
        pixmap: QPixmap = widget.grab()
        if pixmap.isNull():
            return None
        path.parent.mkdir(parents=True, exist_ok=True)
        pixmap.save(str(path))
        return str(path.relative_to(_ROOT))
    except Exception:
        return None


def _widget_label(widget: Any, fallback: str) -> str:
    text_attr = getattr(widget, 'text', None)
    if callable(text_attr):
        return str(text_attr())
    return fallback


def _should_skip_error(exc: BaseException, allow_unregistered: bool) -> bool:
    return allow_unregistered and any(m in str(exc) for m in SKIP_ERROR_MARKERS)


def _normalize_text(raw: str) -> str:
    return ' '.join(raw.split())


def _classify_text(text: str, target_lang: str) -> str | None:
    """返回问题类型：chinese / lng_key / untranslated；无问题返回 None。"""
    t = _normalize_text(text)
    if len(t) < 2 or _RE_SKIP.match(t):
        return None
    if _RE_HEX_COLOR.match(t):
        return None
    if _RE_THAI.search(t) and _RE_CHINESE.search(t):
        return None
    if _RE_LNG_KEY.search(t):
        return 'lng_key'
    if _RE_MSGID.match(t):
        return 'lng_key'
    if _RE_CHINESE.search(t):
        return 'chinese'
    if target_lang == 'th' and not _RE_THAI.search(t):
        # 允许英文（品牌名、技术词）；含拉丁字母且不像 key 则放过
        if re.search(r'[A-Za-z]{2,}', t) and not _RE_LNG_KEY.search(t):
            return None
        # 纯符号或短拉丁不算
        if re.fullmatch(r'[A-Za-z0-9._\-+]+', t):
            return None
        return 'untranslated'
    return None


def _collect_texts(widget: Any) -> list[tuple[str, str]]:
    """收集控件上可见文本：(widget_type, text)。"""
    from PySide6.QtWidgets import (
        QAbstractButton,
        QLabel,
        QLineEdit,
        QTableWidget,
        QTableWidgetItem,
        QWidget,
    )

    found: list[tuple[str, str]] = []
    seen: set[str] = set()

    def _add(wtype: str, text: str) -> None:
        t = _normalize_text(text)
        if len(t) < 2 or t in seen:
            return
        seen.add(t)
        found.append((wtype, t))

    for child in widget.findChildren(QWidget):
        if not child.isVisible():
            continue
        cname = type(child).__name__
        if isinstance(child, QLabel):
            _add('QLabel', child.text())
        elif isinstance(child, QAbstractButton):
            # 记录按钮文字用于 i18n 审计，但不点击
            _add(cname, child.text())
        elif isinstance(child, QLineEdit):
            _add('QLineEdit', child.placeholderText())
        elif isinstance(child, QTableWidget):
            for r in range(min(child.rowCount(), 30)):
                for c in range(min(child.columnCount(), 10)):
                    item: QTableWidgetItem | None = child.item(r, c)
                    if item is not None:
                        _add('QTableWidget', item.text())

    return found


def _audit_i18n(root: Any, page_path: str, target_lang: str) -> list[I18nIssue]:
    from PySide6.QtWidgets import QApplication, QScrollArea

    issues = _collect_and_classify(root, page_path, target_lang)
    app = QApplication.instance()
    for scroll in root.findChildren(QScrollArea):
        bar = scroll.verticalScrollBar()
        if bar.maximum() <= 0:
            continue
        for pos in (0, bar.maximum() // 2, bar.maximum()):
            bar.setValue(pos)
            if app is not None:
                _pump_events(app, rounds=2, wait_ms=30)
            issues.extend(_collect_and_classify(root, page_path, target_lang))
    uniq: dict[tuple[str, str], I18nIssue] = {}
    for item in issues:
        uniq[(item.kind, item.text)] = item
    return list(uniq.values())


def _collect_and_classify(root: Any, page_path: str, target_lang: str) -> list[I18nIssue]:
    issues: list[I18nIssue] = []
    for wtype, text in _collect_texts(root):
        kind = _classify_text(text, target_lang)
        if kind is None:
            continue
        if 'like_interface' in page_path and kind == 'chinese':
            continue
        issues.append(I18nIssue(path=page_path, kind=kind, text=text, widget=wtype))
    return issues


@contextlib.contextmanager
def _disable_git_side_effects(ctx: Any) -> Any:
    """禁止 git 拉取/克隆/更新 remote。"""
    gs = ctx.git_service
    saved: dict[str, Callable[..., Any]] = {}

    def _patch(name: str, stub: Callable[..., Any]) -> None:
        saved[name] = getattr(gs, name)
        setattr(gs, name, stub)

    _patch('fetch_latest_code', lambda *_a, **_k: (True, '[ui_automation] skipped'))
    _patch('_fetch_remote', lambda *_a, **_k: False)
    _patch('_clone_repository', lambda *_a, **_k: (True, '[ui_automation] skipped'))
    _patch('_fetch_and_checkout_latest_branch', lambda *_a, **_k: (True, '[ui_automation] skipped'))
    _patch('update_remote', lambda *_a, **_k: None)
    _patch('is_current_branch_latest', lambda *_a, **_k: (True, ''))
    _patch('get_latest_tag', lambda *_a, **_k: ('', ''))
    _patch('fetch_total_commit', lambda *_a, **_k: 0)
    _patch('fetch_page_commit', lambda *_a, **_k: [])
    try:
        yield
    finally:
        for name, fn in saved.items():
            setattr(gs, name, fn)


@contextlib.contextmanager
def _capture_ui_errors(collected: list[tuple[str, BaseException, str]]) -> Any:
    from one_dragon_qt.widgets.base_interface import BaseInterface
    from one_dragon_qt.widgets.pivot_navi_interface import PivotNavigatorInterface
    from one_dragon_qt.windows.app_window_base import AppWindowBase

    originals = {
        'pivot': PivotNavigatorInterface.on_current_index_changed,
        'shown': BaseInterface.on_interface_shown,
        'window': AppWindowBase.init_interface_on_shown,
    }

    def _record(path: str, exc: BaseException) -> None:
        collected.append((path, exc, traceback.format_exc()))

    def pivot_changed(self: PivotNavigatorInterface, index: int) -> None:
        try:
            originals['pivot'](self, index)
        except Exception as exc:
            _record(f'{self.objectName()}[{index}]', exc)

    def iface_shown(self: BaseInterface) -> None:
        try:
            originals['shown'](self)
        except Exception as exc:
            _record(self.objectName(), exc)

    def window_shown(self: AppWindowBase, index: int) -> None:
        try:
            originals['window'](self, index)
        except Exception as exc:
            w = self.stackedWidget.widget(index)
            _record(w.objectName() if w else str(index), exc)

    PivotNavigatorInterface.on_current_index_changed = pivot_changed
    BaseInterface.on_interface_shown = iface_shown
    AppWindowBase.init_interface_on_shown = window_shown
    try:
        yield
    finally:
        PivotNavigatorInterface.on_current_index_changed = originals['pivot']
        BaseInterface.on_interface_shown = originals['shown']
        AppWindowBase.init_interface_on_shown = originals['window']


def _finish_step(
    step: StepResult,
    ui_errors: list[tuple[str, BaseException, str]],
    before_ui: int,
    before_log: int,
    log_errors: list[str],
    allow_unregistered: bool,
    page_widget: Any | None,
    page_path: str,
    target_lang: str,
    screenshot_dir: Path,
    shot_name: str,
) -> None:
    if len(ui_errors) > before_ui:
        _path, exc, tb = ui_errors[-1]
        if _should_skip_error(exc, allow_unregistered):
            step.status = 'skipped'
        else:
            step.status = 'error'
        step.error = str(exc)
        step.traceback = tb
        step.screenshot = _save_screenshot(page_widget, screenshot_dir / shot_name)

    step.log_errors = log_errors[before_log:]
    if page_widget is not None:
        step.i18n_issues = _audit_i18n(page_widget, page_path, target_lang)
    if step.i18n_issues and step.status == 'ok':
        step.status = 'i18n_warn'
    if step.log_errors and step.status == 'ok':
        step.status = 'log_warn'


def _walk_pivots(
    pivot_iface: Any,
    base_path: str,
    app: Any,
    steps: list[StepResult],
    ui_errors: list[tuple[str, BaseException, str]],
    log_errors: list[str],
    visualizer: _ClickVisualizer | None,
    delay_ms: int,
    target_lang: str,
    allow_unregistered: bool,
    screenshot_dir: Path,
    all_i18n: list[I18nIssue],
) -> None:
    for route_key, item in pivot_iface.pivot.items.items():
        path = f'{base_path}/pivot/{route_key}'
        label = _widget_label(item, route_key)
        before_ui = len(ui_errors)
        before_log = len(log_errors)
        t0 = time.perf_counter()
        step = StepResult(path=path, action='click_pivot', status='ok', label=label)
        try:
            _click_widget(item, app, visualizer, f'▶ Submenu: {label}', delay_ms)
        except Exception as exc:
            step.status = 'error'
            step.error = str(exc)
            step.traceback = traceback.format_exc()
            step.duration_ms = round((time.perf_counter() - t0) * 1000, 1)
            steps.append(step)
            continue

        _pump_events(app, rounds=4, wait_ms=50)
        child = pivot_iface.stacked_widget.currentWidget()
        child_path = f'{path}/{child.objectName()}' if child else path
        _finish_step(
            step, ui_errors, before_ui, before_log, log_errors,
            allow_unregistered, child, child_path, target_lang,
            screenshot_dir, f'pivot_{route_key}.png',
        )
        step.duration_ms = round((time.perf_counter() - t0) * 1000, 1)
        steps.append(step)
        all_i18n.extend(step.i18n_issues)


def _init_context(ctx: Any, window: Any, timeout_ms: int, app: Any) -> None:
    from PySide6.QtCore import QEventLoop, QTimer

    from zzz_od.gui.app import CtxInitRunner

    loop = QEventLoop()
    runner = CtxInitRunner(ctx, window)
    runner.finished.connect(loop.quit)
    timer = QTimer()
    timer.setSingleShot(True)
    timer.timeout.connect(loop.quit)
    timer.start(timeout_ms)
    runner.start()
    loop.exec()
    _pump_events(app)


def run_ui_automation(
    *,
    language: str | None = None,
    visible: bool = True,
    init_ctx: bool = False,
    init_timeout_ms: int = 180_000,
    allow_unregistered: bool = True,
    step_delay_ms: int = 800,
    output_dir: Path = OUTPUT_DIR,
) -> AutomationReport:
    from PySide6.QtWidgets import QApplication

    from one_dragon.utils.i18_utils import init_ui_language
    from one_dragon.utils.log_utils import LOGGER_NAME
    from one_dragon_qt.widgets.pivot_navi_interface import PivotNavigatorInterface
    from zzz_od.context.zzz_context import ZContext
    from zzz_od.gui.app import AppWindow

    report = AutomationReport(started_at=_utc_now())
    log_lines: list[str] = []
    log_errors: list[str] = []
    log_handler = _ListLogHandler(log_lines, log_errors)
    logging.getLogger(LOGGER_NAME).addHandler(log_handler)

    app = QApplication.instance() or QApplication([])
    ctx = ZContext()
    ctx.env_config.is_first_run = False

    lang = language or ctx.custom_config.ui_language
    target_lang = lang.split('_')[0].lower() if lang else 'th'
    report.language = lang
    report.visible = visible
    report.init_ctx = init_ctx
    report.step_delay_ms = step_delay_ms
    init_ui_language(lang)
    from one_dragon_qt.utils.ui_font import apply_ui_fonts

    apply_ui_fonts(lang)

    screenshot_dir = output_dir / 'screenshots'
    ui_errors: list[tuple[str, BaseException, str]] = []

    with _disable_git_side_effects(ctx), _capture_ui_errors(ui_errors):
        window = AppWindow(ctx)
        if hasattr(window, '_launch_timer'):
            window._launch_timer.stop()
        window.show()
        window.raise_()
        window.activateWindow()
        visualizer = _ClickVisualizer(window) if visible else None

        if init_ctx:
            if visualizer:
                visualizer.show('ctx.init() …')
            _init_context(ctx, window, init_timeout_ms, app)

        nav = window.navigationInterface
        for route_key, nav_widget in nav.items.items():
            if not getattr(nav_widget, 'isSelectable', False):
                continue

            path = f'nav/{route_key}'
            label = _widget_label(nav_widget, route_key)
            before_ui = len(ui_errors)
            before_log = len(log_errors)
            t0 = time.perf_counter()
            step = StepResult(path=path, action='click_nav', status='ok', label=label)
            try:
                _click_widget(nav_widget, app, visualizer, f'▶ Menu: {label}', step_delay_ms)
            except Exception as exc:
                step.status = 'error'
                step.error = str(exc)
                step.traceback = traceback.format_exc()
                step.duration_ms = round((time.perf_counter() - t0) * 1000, 1)
                report.steps.append(step)
                continue

            current = window.stackedWidget.currentWidget()
            page_path = f'{path}/{current.objectName()}' if current else path
            _finish_step(
                step, ui_errors, before_ui, before_log, log_errors,
                allow_unregistered, current, page_path, target_lang,
                screenshot_dir, f'nav_{route_key}.png',
            )
            step.duration_ms = round((time.perf_counter() - t0) * 1000, 1)
            report.steps.append(step)
            report.all_i18n_issues.extend(step.i18n_issues)
            if step.status == 'error':
                continue

            if isinstance(current, PivotNavigatorInterface):
                _walk_pivots(
                    current, page_path, app, report.steps, ui_errors, log_errors,
                    visualizer, step_delay_ms, target_lang, allow_unregistered,
                    screenshot_dir, report.all_i18n_issues,
                )

        if visualizer:
            n_i18n = len(report.all_i18n_issues)
            n_err = sum(1 for s in report.steps if s.status == 'error')
            visualizer.show(f'Done — i18n issues: {n_i18n}, errors: {n_err}')
            _pause(2000, app)
            visualizer.hide()

        if hasattr(window, '_launch_timer'):
            window._launch_timer.stop()
        if hasattr(window, '_check_version_runner') and window._check_version_runner.isRunning():
            window._check_version_runner.wait(2000)
        if hasattr(window, 'overlay_manager') and window.overlay_manager is not None:
            window.overlay_manager.shutdown()

    logging.getLogger(LOGGER_NAME).removeHandler(log_handler)
    report.log_lines = log_lines
    report.finished_at = _utc_now()
    report.summary = _summarize(report.steps, report.all_i18n_issues)
    return report


def _summarize(steps: list[StepResult], i18n_issues: list[I18nIssue]) -> dict[str, int]:
    summary: dict[str, int] = {
        'total': len(steps),
        'ok': 0,
        'error': 0,
        'skipped': 0,
        'i18n_warn': 0,
        'log_warn': 0,
        'i18n_issues': len(i18n_issues),
        'chinese': sum(1 for i in i18n_issues if i.kind == 'chinese'),
        'untranslated': sum(1 for i in i18n_issues if i.kind == 'untranslated'),
        'lng_key': sum(1 for i in i18n_issues if i.kind == 'lng_key'),
    }
    for step in steps:
        summary[step.status] = summary.get(step.status, 0) + 1
    return summary


def _write_report(report: AutomationReport, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / 'latest_report.json'
    txt_path = output_dir / 'latest_report.txt'
    log_path = output_dir / 'latest_run.log'
    i18n_path = output_dir / 'i18n_issues.json'

    json_path.write_text(json.dumps(asdict(report), ensure_ascii=False, indent=2), encoding='utf-8')
    log_path.write_text('\n'.join(report.log_lines), encoding='utf-8')
    i18n_path.write_text(
        json.dumps([asdict(i) for i in report.all_i18n_issues], ensure_ascii=False, indent=2),
        encoding='utf-8',
    )

    lines = [
        '=== UI i18n Audit Report ===',
        f'language: {report.language}',
        f'summary: {report.summary}',
        '',
        '--- i18n issues (for AI fix) ---',
    ]
    for issue in report.all_i18n_issues:
        lines.append(f'[{issue.kind}] {issue.path} | {issue.widget} | {issue.text!r}')
    lines.append('')
    lines.append('--- steps ---')
    for step in report.steps:
        mark = step.status.upper()
        lines.append(f'[{mark}] {step.path} ({step.action}) {step.label!r}')
        if step.error:
            lines.append(f'  error: {step.error}')
        for issue in step.i18n_issues:
            lines.append(f'  i18n[{issue.kind}]: {issue.text!r}')
        for le in step.log_errors:
            lines.append(f'  log: {le}')
        if step.traceback:
            lines.append(step.traceback.rstrip())
    txt_path.write_text('\n'.join(lines), encoding='utf-8')
    return json_path


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description='UI i18n audit：点击导航+Pivot，扫描中文/未翻译')
    p.add_argument('--lang', default='th', help='目标 UI 语言（默认 th）')
    p.add_argument('--headless', action='store_true', help='无界面（默认有界面）')
    p.add_argument('--init-ctx', action='store_true', help='执行 ctx.init()（较慢）')
    p.add_argument('--init-timeout-ms', type=int, default=180_000)
    p.add_argument('--strict', action='store_true', help='应用未注册也算失败')
    p.add_argument('--step-delay-ms', type=int, default=800, help='每步停顿毫秒')
    p.add_argument('--output', type=Path, default=OUTPUT_DIR)
    p.add_argument('--loop', type=int, default=1, metavar='N')
    return p.parse_args()


def main() -> int:
    args = _parse_args()
    if args.headless:
        os.environ['QT_QPA_PLATFORM'] = 'offscreen'

    last_exit = 0
    for iteration in range(1, args.loop + 1):
        report = run_ui_automation(
            language=args.lang,
            visible=not args.headless,
            init_ctx=args.init_ctx,
            init_timeout_ms=args.init_timeout_ms,
            allow_unregistered=not args.strict,
            step_delay_ms=args.step_delay_ms,
            output_dir=args.output,
        )
        json_path = _write_report(report, args.output)
        has_problem = (
            report.summary.get('error', 0) > 0
            or report.summary.get('i18n_issues', 0) > 0
        )
        print(f'[{iteration}/{args.loop}] summary={report.summary}')
        print(f'report: {json_path}')
        print(f'i18n:   {args.output / "i18n_issues.json"}')
        last_exit = 1 if has_problem else 0
        if last_exit == 0:
            break

    if args.headless:
        os._exit(last_exit)
    return last_exit


if __name__ == '__main__':
    raise SystemExit(main())
