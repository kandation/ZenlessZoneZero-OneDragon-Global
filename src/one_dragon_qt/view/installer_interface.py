import webbrowser

from PySide6.QtCore import QSize, Qt, QTimer, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)
from qfluentwidgets import (
    BodyLabel,
    FluentIcon,
    HyperlinkButton,
    IndeterminateProgressBar,
    PrimaryPushButton,
    ProgressBar,
    ProgressRing,
    PushButton,
    SubtitleLabel,
    TitleLabel,
)

from one_dragon.base.operation.one_dragon_env_context import OneDragonEnvContext
from one_dragon.utils import app_utils
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log
from one_dragon_qt.utils.image_utils import scale_pixmap_for_high_dpi
from one_dragon_qt.widgets.install_card.all_install_card import AllInstallCard
from one_dragon_qt.widgets.install_card.code_install_card import CodeInstallCard
from one_dragon_qt.widgets.install_card.launcher_install_card import LauncherInstallCard
from one_dragon_qt.widgets.install_card.python_install_card import PythonInstallCard
from one_dragon_qt.widgets.install_card.uv_install_card import UVInstallCard
from one_dragon_qt.widgets.install_card.venv_install_card import VenvInstallCard
from one_dragon_qt.widgets.log_display_card import LogReceiver
from one_dragon_qt.widgets.vertical_scroll_interface import VerticalScrollInterface
from one_dragon.i18n import Lng

# English msgids — match via gt() so all UI locales work (not raw Chinese substrings).
_INSTALL_READY_MSGIDS: tuple[str, ...] = (
    'Installed',
    'Synced',
    'Configured',
    '已安装',
    '已同步',
    '已配置',
)
_INSTALL_PENDING_MSGIDS: tuple[str, ...] = (
    'Not installed',
    'Not synced',
    'Not configured',
    'Update required',
    '未安装',
    '未同步',
    '未配置',
    '需更新',
)


def _install_message_matches(message: str, msgids: tuple[str, ...]) -> bool:
    for msgid in msgids:
        translated = gt(msgid)
        if translated and translated in message:
            return True
        if msgid in message:
            return True
    return False


def _install_message_indicates_ready(message: str) -> bool:
    return _install_message_matches(message, _INSTALL_READY_MSGIDS)


def _install_message_indicates_pending(message: str) -> bool:
    return _install_message_matches(message, _INSTALL_PENDING_MSGIDS)


class ClickableStepCircle(QLabel):
    """Clickable step circle"""

    clicked = Signal(int)

    def __init__(self, step_index: int, parent=None):
        super().__init__(parent)
        self.step_index = step_index
        self.setFixedSize(30, 30)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.step_index)
        super().mousePressEvent(event)


class StepIndicator(QWidget):
    """Step indicator component"""

    step_clicked = Signal(int)

    def __init__(self, steps: list, parent=None):
        super().__init__(parent)
        self.steps = steps
        self.current_step = 0
        self.setup_ui()

    def setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(20)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.step_widgets = []

        for i, step_name in enumerate(self.steps):
            # See code.
            step_container = QWidget()
            step_layout = QVBoxLayout(step_container)
            step_layout.setContentsMargins(0, 0, 0, 0)
            step_layout.setSpacing(5)
            step_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

            # See code.
            circle = ClickableStepCircle(i)
            circle.setStyleSheet("""
                QLabel {
                    border: 2px solid #d0d0d0;
                    border-radius: 15px;
                    background-color: #f0f0f0;
                    color: #666;
                    font-weight: bold;
                }
            """)
            circle.setText(str(i + 1))
            circle.clicked.connect(self.on_step_clicked)

            # See code.
            name_label = BodyLabel(gt(step_name))
            name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            name_label.setStyleSheet("color: #666;")

            step_layout.addWidget(circle, alignment=Qt.AlignmentFlag.AlignCenter)
            step_layout.addWidget(name_label, alignment=Qt.AlignmentFlag.AlignCenter)

            self.step_widgets.append((circle, name_label))
            layout.addWidget(step_container)

            # See code.
            if i < len(self.steps) - 1:
                line = QFrame()
                line.setFrameShape(QFrame.Shape.HLine)
                line.setFixedHeight(2)
                line.setFixedWidth(50)
                line.setStyleSheet("background-color: #d0d0d0;")
                layout.addWidget(line)

    def on_step_clicked(self, step_index: int):
        self.step_clicked.emit(step_index)

    def set_current_step(self, step: int):
        self.current_step = step

        for i, (circle, name_label) in enumerate(self.step_widgets):
            if i < step:
                circle.setStyleSheet("""
                    QLabel {
                        border: 2px solid #00a86b;
                        border-radius: 15px;
                        background-color: #00a86b;
                        color: white;
                        font-weight: bold;
                        font-size: 16px;
                    }
                """)
                circle.setText("✓")
                name_label.setStyleSheet("color: #00a86b; font-weight: bold;")
            elif i == step:
                circle.setStyleSheet("""
                    QLabel {
                        border: 2px solid #0078d4;
                        border-radius: 15px;
                        background-color: #0078d4;
                        color: white;
                        font-weight: bold;
                        font-size: 14px;
                    }
                """)
                circle.setText(str(i + 1))
                name_label.setStyleSheet("color: #0078d4; font-weight: bold;")
            else:
                circle.setStyleSheet("""
                    QLabel {
                        border: 2px solid #d0d0d0;
                        border-radius: 15px;
                        background-color: #f0f0f0;
                        color: #666;
                        font-weight: bold;
                        font-size: 14px;
                    }
                """)
                circle.setText(str(i + 1))
                name_label.setStyleSheet("color: #666;")

    def set_step_skipped(self, step: int):
        if step < len(self.step_widgets):
            circle, name_label = self.step_widgets[step]
            circle.setStyleSheet("""
                QLabel {
                    border: 2px solid #ff8c00;
                    border-radius: 15px;
                    background-color: #ff8c00;
                    color: white;
                    font-weight: bold;
                    font-size: 16px;
                }
            """)
            circle.setText("!")
            name_label.setStyleSheet("color: #ff8c00; font-weight: bold;")


class InstallStepWidget(QWidget):
    """Single install step widget"""

    step_completed = Signal(bool)
    step_skipped = Signal()
    status_updated = Signal()

    def __init__(self, description: str, install_cards=None, is_optional: bool = False, parent=None):
        super().__init__(parent)
        self.description = gt(description)
        self.is_optional = is_optional

        # See code.
        if install_cards is None:
            self.install_cards = []
        elif isinstance(install_cards, list):
            self.install_cards = install_cards
        else:
            self.install_cards = [install_cards]

        self.is_completed = False
        self.is_skipped = False
        self.completed_cards = 0
        self.installing_idx = -1  # See code.
        self.setup_ui()

        # See code.
        for card in self.install_cards:
            if card:
                card.finished.connect(self.on_install_finished)
                card.display_checker.finished.connect(lambda: self.status_updated.emit())

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 0, 40, 40)
        layout.setSpacing(20)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # See code.
        desc_label = BodyLabel(self.description)
        desc_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc_label.setWordWrap(True)
        layout.addWidget(desc_label)

        # See code.
        if self.install_cards:
            cards_widget = QWidget()
            cards_layout = QVBoxLayout(cards_widget)
            cards_layout.setContentsMargins(0, 0, 0, 0)

            for card in self.install_cards:
                if card:
                    cards_layout.addWidget(card)

            layout.addWidget(cards_widget)

        # See code.
        self.status_label = BodyLabel("")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status_label)

    def check_status(self):
        if self.install_cards:
            self.update_status_from_cards()

    def update_status_from_cards(self):
        if not self.install_cards:
            return

        all_completed = True
        has_pending = False

        for card in self.install_cards:
            if not card:
                continue

            message = card.contentLabel.text()
            if _install_message_indicates_ready(message):
                continue
            elif _install_message_indicates_pending(message):
                all_completed = False
                has_pending = True
            else:
                all_completed = False

        if all_completed:
            self.is_completed = True
            self.status_label.setText(gt(Lng.UI_K_5718B52B08))
            self.status_label.setStyleSheet("color: #00a86b; font-weight: bold;")
        elif has_pending:
            self.is_completed = False
            if self.is_optional:
                self.status_label.setText(gt(Lng.UI_K_E712878AC6))
            else:
                self.status_label.setText(gt(Lng.UI_K_E86A50A9C9))
            self.status_label.setStyleSheet("color: #666;")
        else:
            self.is_completed = False
            self.status_label.setText(gt(Lng.UI_CHECKING_STATUS))
            self.status_label.setStyleSheet("color: #666;")

    def start_install(self):
        if self.install_cards and not self.is_completed and not self.is_skipped:
            self.status_label.setText(gt(Lng.UI_K_1EE1990AD1))
            self.status_label.setStyleSheet("color: #0078d4;")
            self.completed_cards = 0
            self.installing_idx = 0

            # See code.
            if self.install_cards[self.installing_idx]:
                self.install_cards[self.installing_idx].start_progress()

    def skip_step(self):
        self.is_skipped = True
        self.status_label.setText(gt(Lng.UI_K_FE8B1F4F99))
        self.status_label.setStyleSheet("color: #ff8c00; font-weight: bold;")
        self.step_skipped.emit()

    def on_install_finished(self, success: bool):
        if self.installing_idx == -1:  # See code.
            return
        if not success:  # See code.
            self.status_label.setText(gt(Lng.UI_K_D06407E071))
            self.status_label.setStyleSheet("color: #d13438; font-weight: bold;")
            self.installing_idx = -1

            # See code.
            # ctx
            ctx = None
            if hasattr(self, 'install_cards') and self.install_cards:
                for card in self.install_cards:
                    if hasattr(card, 'ctx'):
                        ctx = card.ctx
                        break

            if ctx and hasattr(ctx, 'project_config'):
                webbrowser.open(ctx.project_config.doc_link)
            else:
                log.warning(*log_nt('No available context found, cannot open help document'))
            log.info(*log_nt('Step installation failed, help document opened automatically'))

            self.step_completed.emit(False)
        else:
            self.installing_idx += 1
            if self.installing_idx < len(self.install_cards):
                # See code.
                if self.install_cards[self.installing_idx]:
                    self.install_cards[self.installing_idx].start_progress()
            else:
                # See code.
                self.is_completed = True
                self.status_label.setText(gt(Lng.UI_K_3931D2C647))
                self.status_label.setStyleSheet("color: #00a86b; font-weight: bold;")
                self.installing_idx = -1
                self.step_completed.emit(True)


class InstallerInterface(VerticalScrollInterface):

    def __init__(self, ctx: OneDragonEnvContext, extra_install_cards: list | None = None, parent=None):
        VerticalScrollInterface.__init__(self, object_name='install_interface',
                                         parent=parent, content_widget=None,
                                         nav_text_cn=Lng.UI_K_04A0913E60, nav_icon=FluentIcon.DOWNLOAD)
        self.ctx: OneDragonEnvContext = ctx
        self.extra_install_cards: list | None = extra_install_cards
        self._progress_value = 0
        self._progress_message = ''
        self._installing = False

        # See code.
        self.current_step = 0
        self.install_steps = []
        self.is_all_completed = False
        self.is_advanced_mode = False

    def get_content_widget(self) -> QWidget:
        content_widget = QWidget()

        # QStackedWidget
        self.main_stack = QStackedWidget(content_widget)

        # See code.
        self.basic_widget = self.create_basic_widget()
        self.main_stack.addWidget(self.basic_widget)

        # See code.
        self.advanced_widget = self.create_advanced_widget()
        self.main_stack.addWidget(self.advanced_widget)

        # See code.
        main_layout = QVBoxLayout(content_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(self.main_stack)

        return content_widget

    def create_basic_widget(self) -> QWidget:
        content_widget = QWidget()
        main_vlayout = QVBoxLayout(content_widget)
        main_vlayout.setContentsMargins(0, 0, 0, 0)
        main_vlayout.setSpacing(0)

        center_hlayout = QHBoxLayout()
        center_hlayout.setContentsMargins(0, 0, 0, 0)
        center_hlayout.setSpacing(0)

        # logo
        logo_widget = QWidget()
        logo_vlayout = QVBoxLayout(logo_widget)
        logo_vlayout.setContentsMargins(0, 0, 0, 0)
        logo_vlayout.setSpacing(0)
        logo_vlayout.addStretch(1)
        self.card_logo_label = QLabel()
        card_logo_pixmap = QPixmap('assets/ui/logo.ico')

        target_size = QSize(160, 160)
        scaled_pixmap = scale_pixmap_for_high_dpi(
            card_logo_pixmap,
            target_size,
            self.devicePixelRatio()
        )
        self.card_logo_label.setPixmap(scaled_pixmap)
        self.card_logo_label.setFixedSize(target_size)
        self.card_logo_label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        logo_vlayout.addWidget(self.card_logo_label, alignment=Qt.AlignmentFlag.AlignHCenter)
        logo_vlayout.addStretch(1)
        center_hlayout.addWidget(logo_widget, stretch=1)

        # See code.
        button_widget = QWidget()
        button_vlayout = QVBoxLayout(button_widget)
        button_vlayout.setContentsMargins(0, 0, 0, 0)
        button_vlayout.setSpacing(24)
        button_vlayout.addStretch(1)

        # See code.
        self.install_btn = PrimaryPushButton(gt(Lng.UI_K_04A0913E60))
        self.install_btn.setFixedWidth(320)
        self.install_btn.setFixedHeight(60)
        font = self.install_btn.font()
        font.setPointSize(18)
        self.install_btn.setFont(font)
        self.install_btn.setVisible(False)
        button_vlayout.addWidget(self.install_btn, alignment=Qt.AlignmentFlag.AlignHCenter)

        # See code.
        self.advanced_btn = HyperlinkButton('', gt(Lng.UI_K_9BCBD65034))
        self.advanced_btn.clicked.connect(self.show_advanced)
        self.advanced_btn.setVisible(False)
        button_vlayout.addWidget(self.advanced_btn, alignment=Qt.AlignmentFlag.AlignHCenter)

        # See code.
        self.progress_ring = ProgressRing()
        self.progress_ring.setFixedSize(64, 64)
        self.progress_ring.setVisible(False)
        button_vlayout.addWidget(self.progress_ring, alignment=Qt.AlignmentFlag.AlignHCenter)

        # See code.
        self.progress_label = SubtitleLabel('')
        self.progress_label.setVisible(False)
        button_vlayout.addWidget(self.progress_label, alignment=Qt.AlignmentFlag.AlignHCenter)

        # See code.
        self.log_receiver = LogReceiver()
        log.addHandler(self.log_receiver)
        self.log_display_label = BodyLabel('')
        self.log_display_label.setVisible(False)
        button_vlayout.addWidget(self.log_display_label, alignment=Qt.AlignmentFlag.AlignHCenter)

        # See code.
        self.log_update_timer = QTimer()
        self.log_update_timer.timeout.connect(self.update_log_display)
        self.log_update_timer.setInterval(500)  # 500ms

        button_vlayout.addStretch(1)
        center_hlayout.addWidget(button_widget, stretch=2)

        main_vlayout.addStretch(1)
        main_vlayout.addLayout(center_hlayout)
        main_vlayout.addStretch(1)
        main_vlayout.addSpacing(40)

        # See code.
        self.code_opt = CodeInstallCard(self.ctx)
        self.uv_opt = UVInstallCard(self.ctx)
        self.python_opt = PythonInstallCard(self.ctx)
        self.venv_opt = VenvInstallCard(self.ctx)
        self.launcher_opt = LauncherInstallCard(self.ctx)

        # See code.
        base_install_cards = [self.code_opt, self.uv_opt, self.python_opt, self.venv_opt, self.launcher_opt]

        # See code.
        self.all_install_cards = base_install_cards.copy()
        if self.extra_install_cards is not None:
            self.all_install_cards.extend(self.extra_install_cards)

        # See code.
        self.all_opt = AllInstallCard(self.ctx, base_install_cards)
        self.all_opt.finished.connect(self.on_install_done)

        # See code.
        self.install_btn.clicked.connect(self.on_install_clicked)

        return content_widget

    def create_advanced_widget(self) -> QWidget:
        content_widget = QWidget()
        main_layout = QVBoxLayout(content_widget)
        main_layout.setContentsMargins(20, 20, 20, 0)
        main_layout.setSpacing(20)

        # See code.
        title_label = TitleLabel(gt(Lng.UI_K_B37E836556))
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(title_label, stretch=1)

        # See code.
        step_names = ["代码同步", "环境配置", "安装启动器"]
        if self.extra_install_cards:
            step_names.append("扩展安装")
        self.step_indicator = StepIndicator(step_names)
        self.step_indicator.step_clicked.connect(self.on_step_indicator_clicked)
        main_layout.addWidget(self.step_indicator, stretch=1)
        main_layout.addSpacing(-20)

        # See code.
        self.install_steps = [
            InstallStepWidget(
            "从 GitHub 仓库同步最新项目代码，确保使用最新功能和修复。",
            [self.code_opt]
            ),
            InstallStepWidget(
            "配置 Python 运行环境和依赖管理工具，为项目运行做好准备。",
            [self.uv_opt, self.python_opt, self.venv_opt]
            ),
            InstallStepWidget(
            "下载项目启动器，用于启动和管理一条龙应用。",
            [self.launcher_opt]
            )
        ]

        if self.extra_install_cards is not None:
            self.install_steps.append(
                InstallStepWidget(
                    "安装项目所需的扩展组件和特定功能模块，提供完整的功能体验。",
                    self.extra_install_cards,
                    is_optional=True
                )
            )

        # See code.
        for step in self.install_steps:
            step.step_completed.connect(self.on_step_completed)
            step.step_skipped.connect(self.on_step_skipped)
            step.status_updated.connect(self.on_step_updated)

        # See code.
        self.step_stack = QStackedWidget()
        for step in self.install_steps:
            self.step_stack.addWidget(step)
        main_layout.addWidget(self.step_stack, stretch=1)

        # See code.
        button_widget = QWidget()
        button_layout = QHBoxLayout(button_widget)
        button_layout.setContentsMargins(0, 0, 0, 0)

        # See code.
        self.back_btn = PushButton(gt(Lng.UI_K_5F411223CA))
        self.back_btn.setFixedSize(120, 40)
        self.back_btn.clicked.connect(self.show_quick)
        button_layout.addWidget(self.back_btn)

        # See code.
        self.source_config_btn = PushButton(gt(Lng.UI_SOURCE_CONFIGURATION))
        self.source_config_btn.setFixedSize(120, 40)
        self.source_config_btn.clicked.connect(lambda: self.window().stackedWidget.setCurrentIndex(0))
        button_layout.addWidget(self.source_config_btn)

        # See code.
        button_layout.addStretch()

        # See code.
        self.prev_btn = PushButton(gt(Lng.UI_K_EEB6908870))
        self.prev_btn.setFixedSize(120, 40)
        self.prev_btn.clicked.connect(self.go_previous_step)
        self.prev_btn.setVisible(False)

        button_layout.addWidget(self.prev_btn)

        # See code.
        self.install_step_btn = PrimaryPushButton(gt(Lng.UI_K_BB5EA0F3CF))
        self.install_step_btn.setFixedSize(120, 40)
        self.install_step_btn.clicked.connect(self.start_current_install)
        button_layout.addWidget(self.install_step_btn)

        # See code.
        self.skip_current_btn = PushButton(gt(Lng.UI_K_805CF39073))
        self.skip_current_btn.setFixedSize(120, 40)
        self.skip_current_btn.clicked.connect(self.skip_current_step)
        button_layout.addWidget(self.skip_current_btn)

        # See code.
        self.next_btn = PushButton(gt(Lng.UI_K_38CE27D846))
        self.next_btn.setFixedSize(120, 40)
        self.next_btn.clicked.connect(self.go_next_step)
        button_layout.addWidget(self.next_btn)

        main_layout.addWidget(button_widget)

        # See code.
        self.progress_bar = ProgressBar()
        self.progress_bar.setRange(0, 1)
        self.progress_bar.setVisible(False)
        main_layout.addWidget(self.progress_bar)

        self.progress_bar_2 = IndeterminateProgressBar()
        self.progress_bar_2.setVisible(False)
        main_layout.addWidget(self.progress_bar_2)

        # See code.
        for card in self.all_install_cards:
            card.progress_changed.connect(self.update_progress)

        return content_widget

    def on_install_clicked(self):
        self._installing = True
        self.install_btn.setVisible(False)
        self.advanced_btn.setVisible(False)
        self.progress_ring.setVisible(True)
        self.progress_label.setVisible(True)
        self.log_display_label.setVisible(True)
        self.log_receiver.update = True
        self.log_update_timer.start()
        self.progress_ring.setValue(self._progress_value)
        self.progress_label.setText(gt(Lng.UI_K_231FD676EA))
        self.all_opt.install_all(self.update_progress_ring)

    def update_progress_ring(self, progress: float, message: str):
        self._progress_value = int(progress * 100)
        self._progress_message = message or f"{gt(Lng.UI_K_D8CFE0855A)}: {self._progress_value}%"
        self.progress_ring.setVisible(True)
        self.progress_label.setVisible(True)
        self.progress_ring.setValue(self._progress_value)
        self.progress_label.setText(self._progress_message)

    def on_install_done(self, success: bool) -> None:
        """
        Update display after installation is done
        """
        self.is_all_completed = success
        self.progress_label.setText(gt(Lng.UI_K_176E15D2FC) if success else gt(Lng.UI_K_BFE68CA8A4))
        self._installing = False
        self.log_update_timer.stop()
        self.log_receiver.update = False
        self.log_display_label.setVisible(False)
        if success:
            if self.extra_install_cards:
                self.current_step = len(self.install_steps) - 1
                self._from_one_click_install = True
                self.show_advanced()
            else:
                self.show_completion_message()
        else:
            # See code.
            webbrowser.open(self.ctx.project_config.doc_link)
            log.info(*log_nt('Installation failed, help document opened automatically'))
            # See code.
            self.progress_label.setText(gt(Lng.UI_K_7090BE1689))
            self.progress_label.setStyleSheet("color: #d13438;")

            self.progress_label.setVisible(True)
            self.install_btn.setVisible(True)
            self.progress_ring.setVisible(False)
            self.advanced_btn.setVisible(False)

    def show_advanced(self):
        """Switch to advanced installation interface"""
        self.is_advanced_mode = True
        self.main_stack.setCurrentIndex(1)
        self.update_step_display()

    def show_quick(self):
        """Return to basic installation interface"""
        self.is_advanced_mode = False
        self.main_stack.setCurrentIndex(0)

    def update_step_display(self):
        """Update step display"""
        if not self.is_advanced_mode:
            return

        self.update_step_indicator()
        self.step_stack.setCurrentIndex(self.current_step)

        # See code.
        if getattr(self, '_from_one_click_install', False):
            self.prev_btn.setVisible(False)
            self.back_btn.setVisible(False)
            self.step_indicator.setVisible(False)
        else:
            self.prev_btn.setVisible(self.current_step > 0)
            self.back_btn.setVisible(self.current_step == 0)

        # See code.
        current_step_widget = self.install_steps[self.current_step]

        if not current_step_widget.is_completed and not current_step_widget.is_skipped:
            current_step_widget.check_status()

        if self.is_all_completed:
            self.next_btn.clicked.disconnect()
            self.next_btn.clicked.connect(self.go_next_step)
            self.is_all_completed = False

        # See code.
        if current_step_widget.is_completed or current_step_widget.is_skipped:
            self.install_step_btn.setVisible(False)
            self.skip_current_btn.setVisible(False)
            self.next_btn.setVisible(True)
            self.next_btn.setEnabled(True)
            if self.current_step == len(self.install_steps) - 1:
                self.next_btn.setText(gt(Lng.UI_K_769D88E425))
            else:
                self.next_btn.setText(gt(Lng.UI_K_38CE27D846))
        else:
            self.install_step_btn.setVisible(True)
            if current_step_widget.is_optional:
                self.skip_current_btn.setVisible(False)
                self.next_btn.setVisible(True)
                self.next_btn.setEnabled(True)
                if self.current_step == len(self.install_steps) - 1:
                    self.next_btn.setText(gt(Lng.UI_K_769D88E425))
            else:
                self.skip_current_btn.setVisible(True)
                self.next_btn.setVisible(False)

    def update_step_indicator(self):
        """Update step indicator"""
        self.step_indicator.set_current_step(self.current_step)

        for i, step in enumerate(self.install_steps):
            if step.is_skipped:
                self.step_indicator.set_step_skipped(i)

    def start_current_install(self):
        """Start installation of the current step"""
        current_step_widget = self.install_steps[self.current_step]
        current_step_widget.start_install()

    def go_previous_step(self):
        """Previous step"""
        if self.current_step > 0:
            if self.is_all_completed:
                self.is_all_completed = False
                self.next_btn.clicked.disconnect()
                self.next_btn.clicked.connect(self.go_next_step)

            self.current_step -= 1
            self.update_step_display()

    def go_next_step(self):
        """Next step"""
        current_step_widget = self.install_steps[self.current_step]

        # ，
        if current_step_widget.is_optional and not current_step_widget.is_completed:
            current_step_widget.skip_step()

        if current_step_widget.is_completed or current_step_widget.is_skipped:
            if self.current_step < len(self.install_steps) - 1:
                self.current_step += 1
                self.update_step_display()
            else:
                self.show_completion_message()

    def on_step_completed(self, success: bool):
        """Step completed callback"""
        self.update_step_display()
        self.update_all_install_cards()
        if success and self.current_step < len(self.install_steps) - 1:
            QTimer.singleShot(1000, self.auto_next_step)

    def on_step_skipped(self):
        """Step skipped callback"""
        self.step_indicator.set_step_skipped(self.current_step)
        self.update_step_display()
        if self.current_step < len(self.install_steps) - 1:
            QTimer.singleShot(500, self.auto_next_step)

    def on_step_updated(self):
        """Step status update callback"""
        self.update_step_display()

    def auto_next_step(self):
        """Auto enter next step"""
        if self.current_step < len(self.install_steps) - 1:
            self.current_step += 1
            self.update_step_display()

    def skip_current_step(self):
        """Skip current step"""
        current_step_widget = self.install_steps[self.current_step]
        if not current_step_widget.is_completed and not current_step_widget.is_skipped:
            current_step_widget.skip_step()

    def show_completion_message(self):
        """Show completion message"""
        # See code.
        self.is_advanced_mode = False
        self.main_stack.setCurrentIndex(0)

        # See code.
        self.install_btn.setText(gt(Lng.UI_K_BBB46F4905))
        self.install_btn.setVisible(True)
        self.install_btn.clicked.disconnect()
        self.install_btn.clicked.connect(self.launch_application)

        # See code.
        self.progress_ring.setVisible(False)
        self.advanced_btn.setVisible(False)

    def launch_application(self):
        """Launch application"""
        app_utils.start_one_dragon(restart=True)

    def on_step_indicator_clicked(self, step_index: int):
        """Handle step indicator click event"""
        can_jump = False

        if step_index <= self.current_step:
            can_jump = True
        elif step_index < len(self.install_steps):
            can_jump = True
            for i in range(self.current_step + 1, step_index + 1):
                step_widget = self.install_steps[i]
                if not (step_widget.is_completed or step_widget.is_skipped):
                    can_jump = False
                    break

        if can_jump:
            if self.is_all_completed:
                self.is_all_completed = False
                self.next_btn.clicked.disconnect()
                self.next_btn.clicked.connect(self.go_next_step)

            self.current_step = step_index
            self.update_step_display()

    def update_progress(self, progress: float, message: str) -> None:
        """Progress callback update"""
        if not self.is_advanced_mode:
            return

        if progress == -1:
            self.progress_bar.setVisible(False)
            self.progress_bar_2.setVisible(True)
            self.progress_bar_2.start()
        else:
            self.progress_bar.setVisible(True)
            self.progress_bar.setVal(progress)
            self.progress_bar_2.setVisible(False)
            self.progress_bar_2.stop()

    def update_log_display(self):
        """Update log display content"""
        if not hasattr(self, 'log_receiver') or not hasattr(self, 'log_display_label'):
            return

        new_logs = self.log_receiver.get_new_logs()
        if new_logs:
            latest_log = new_logs[-1]
            # See code.
            latest_chinese_log = ''
            for log_line in reversed(new_logs):
                if any('\u4e00' <= char <= '\u9fff' for char in log_line):
                    latest_chinese_log = log_line
                    break

            # See code.
            def format_log_with_line_breaks(log_text):
                if len(log_text) > 50:
                    mid_point = len(log_text) // 2
                    # See code.
                    break_point = mid_point
                    for i in range(mid_point - 10, mid_point + 10):
                        if i < len(log_text) and log_text[i] in [' ', '/', '-', '.', ',']:
                            break_point = i + 1
                            break
                    return log_text[:break_point] + '\n' + log_text[break_point:]
                return log_text

            if latest_chinese_log:
                # See code.
                formatted_chinese_log = format_log_with_line_breaks(latest_chinese_log)

                if latest_chinese_log == latest_log:
                    # ，
                    formatted_log = formatted_chinese_log
                else:
                    # See code.
                    formatted_latest_log = format_log_with_line_breaks(latest_log)
                    formatted_log = formatted_chinese_log + '\n\n' + formatted_latest_log
                self.log_display_label.setText(formatted_log)
            elif latest_log:
                # ，
                formatted_latest_log = format_log_with_line_breaks(latest_log)
                self.log_display_label.setText(formatted_latest_log)

    def show_install_options(self):
        """Show installation options"""
        self.install_btn.setVisible(True)
        self.advanced_btn.setVisible(True)
        self.progress_ring.setVisible(False)
        self.progress_label.setVisible(False)

    def update_all_install_cards(self):
        """Update all install card statuses"""
        for card in self.all_install_cards:
            if card:
                card.check_and_update_display()

    def on_interface_shown(self) -> None:
        super().on_interface_shown()

        self.show_install_options()

        # See code.
        self.update_all_install_cards()

        # ，
        if self.is_advanced_mode:
            for step in self.install_steps:
                step.check_status()
