from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import Qt
from PySide6.QtWidgets import QWidget
from qfluentwidgets import (
    FluentIcon,
    HyperlinkButton,
    InfoBar,
    InfoBarPosition,
    PushButton,
    SettingCardGroup,
    VBoxLayout,
)

from one_dragon.base.operation.one_dragon_context import OneDragonContext
from one_dragon.envs.env_config import (
    CpythonSourceEnum,
    PipSourceEnum,
    ProxyTypeEnum,
    RepositoryTypeEnum,
    ScreenshotMethodEnum,
)
from one_dragon.utils.i18_utils import gt
from one_dragon_qt.widgets.setting_card.combo_box_setting_card import (
    ComboBoxSettingCard,
)
from one_dragon_qt.widgets.setting_card.key_setting_card import KeySettingCard
from one_dragon_qt.widgets.setting_card.password_switch_setting_card import (
    PasswordSwitchSettingCard,
)
from one_dragon_qt.widgets.setting_card.switch_setting_card import SwitchSettingCard
from one_dragon_qt.widgets.setting_card.text_setting_card import TextSettingCard
from one_dragon_qt.widgets.vertical_scroll_interface import VerticalScrollInterface
from one_dragon.i18n import Lng


class SettingEnvInterface(VerticalScrollInterface):

    def __init__(self, ctx: OneDragonContext, parent=None):
        self.ctx: OneDragonContext = ctx

        VerticalScrollInterface.__init__(
            self,
            object_name='setting_env_interface',
            content_widget=None, parent=parent,
            nav_text_cn=Lng.UI_K_4CAD5AA7D2
        )

    def get_content_widget(self) -> QWidget:
        content_widget = QWidget()
        content_layout = VBoxLayout(content_widget)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        content_layout.addWidget(self._init_basic_group())
        content_layout.addWidget(self._init_code_group())
        content_layout.addWidget(self._init_python_group())
        content_layout.addWidget(self._init_web_group())
        content_layout.addWidget(self._init_key_group())

        return content_widget

    def _init_basic_group(self) -> SettingCardGroup:
        basic_group = SettingCardGroup(gt(Lng.UI_BASIC))

        self.screenshot_method_opt = ComboBoxSettingCard(
            icon=FluentIcon.CAMERA, title=gt(Lng.UI_K_4AB4FB95FB),
            options_enum=ScreenshotMethodEnum
        )
        self.screenshot_method_opt.value_changed.connect(lambda: self.ctx.init_controller())
        basic_group.addSettingCard(self.screenshot_method_opt)

        self.debug_opt = SwitchSettingCard(
            icon=FluentIcon.SEARCH, title=gt(Lng.UI_DEBUG_MODE), content=gt(Lng.UI_NORMALLY_NO_NEED_TO_ENABLE)
        )
        self.debug_opt.value_changed.connect(lambda: self.ctx.init_async())
        basic_group.addSettingCard(self.debug_opt)

        self.copy_screenshot_opt = SwitchSettingCard(
            icon=FluentIcon.CAMERA, title=gt(Lng.UI_COPY_SCREENSHOT_TO_CLIPBOARD),
            content=gt(Lng.UI_AUTOMATICALLY_COPY_SCREENSHOT_TO_CLIPBOARD_WHEN_)
        )
        basic_group.addSettingCard(self.copy_screenshot_opt)

        return basic_group

    def _init_code_group(self) -> SettingCardGroup:
        code_group = SettingCardGroup(gt(Lng.UI_GIT_RELATED))

        self.repository_type_opt = ComboBoxSettingCard(
            icon=FluentIcon.APPLICATION, title=gt(Lng.UI_K_17BD5731ED), content=gt(Lng.UI_K_CC02F63F65),
            options_enum=RepositoryTypeEnum
        )
        self.repository_type_opt.value_changed.connect(lambda: self.ctx.git_service.update_remote())
        code_group.addSettingCard(self.repository_type_opt)

        self.auto_update_code_opt = PasswordSwitchSettingCard(
            icon=FluentIcon.SYNC, title=gt(Lng.UI_K_6697E4F93D), content=gt(Lng.UI_K_D056C5F199),
            password_hash='69fec7ebc9c57ba044c55deb4e30aa1a6d6788f1da67b824ef96a590f526d20a',
            reverse_mode=True
        )
        code_group.addSettingCard(self.auto_update_code_opt)

        self.force_update_opt = SwitchSettingCard(
            icon=FluentIcon.SYNC, title=gt(Lng.UI_K_E83A014E26), content=gt(Lng.UI_K_16B8F9E40F),
        )
        code_group.addSettingCard(self.force_update_opt)

        return code_group

    def _init_python_group(self) -> SettingCardGroup:
        python_group = SettingCardGroup(gt(Lng.UI_K_0E82895B9F))

        self.cpython_source_opt = ComboBoxSettingCard(icon=FluentIcon.GLOBE, title=gt(Lng.UI_PYTHON_DOWNLOAD_SOURCE), options_enum=CpythonSourceEnum)
        self.cpython_build_choose_best_btn = PushButton(gt(Lng.UI_K_713EF4E0E7), self)
        self.cpython_build_choose_best_btn.clicked.connect(self.on_cpython_build_choose_best_clicked)
        self.cpython_source_opt.hBoxLayout.addWidget(self.cpython_build_choose_best_btn, 0, Qt.AlignmentFlag.AlignRight)
        self.cpython_source_opt.hBoxLayout.addSpacing(16)
        python_group.addSettingCard(self.cpython_source_opt)

        self.pip_source_opt = ComboBoxSettingCard(icon=FluentIcon.GLOBE, title=gt(Lng.UI_PIP_SOURCE), options_enum=PipSourceEnum)
        self.pip_choose_best_btn = PushButton(gt(Lng.UI_K_713EF4E0E7), self)
        self.pip_choose_best_btn.clicked.connect(self.on_pip_choose_best_clicked)
        self.pip_source_opt.hBoxLayout.addWidget(self.pip_choose_best_btn, 0, Qt.AlignmentFlag.AlignRight)
        self.pip_source_opt.hBoxLayout.addSpacing(16)
        python_group.addSettingCard(self.pip_source_opt)

        return python_group

    def _init_web_group(self) -> SettingCardGroup:
        web_group = SettingCardGroup(gt(Lng.UI_K_BFB948674F))

        self.proxy_type_opt = ComboBoxSettingCard(
            icon=FluentIcon.GLOBE, title=gt(Lng.UI_K_D3EC501021), content=gt(Lng.UI_K_61432E8511),
            options_enum=ProxyTypeEnum
        )
        self.proxy_type_opt.value_changed.connect(self._on_proxy_type_changed)
        web_group.addSettingCard(self.proxy_type_opt)

        self.personal_proxy_input = TextSettingCard(
            icon=FluentIcon.WIFI, title=gt(Lng.UI_K_D0F2813620),
            input_placeholder='http://127.0.0.1:8080'
        )
        self.personal_proxy_input.value_changed.connect(lambda: self._on_proxy_changed())
        web_group.addSettingCard(self.personal_proxy_input)

        self.gh_proxy_url_opt = TextSettingCard(
            icon=FluentIcon.GLOBE, title=gt(Lng.UI_K_B5EA0B30C6)
        )
        web_group.addSettingCard(self.gh_proxy_url_opt)

        self.auto_fetch_gh_proxy_url_opt = SwitchSettingCard(
            icon=FluentIcon.SYNC, title=gt(Lng.UI_K_E9EB4ED196), content=gt(Lng.UI_K_4CF1864CFB)
        )
        self.fetch_gh_proxy_url_btn = PushButton(gt(Lng.UI_K_8DC09EBE97), self)
        self.fetch_gh_proxy_url_btn.clicked.connect(self.on_fetch_gh_proxy_url_clicked)
        self.auto_fetch_gh_proxy_url_opt.hBoxLayout.addWidget(self.fetch_gh_proxy_url_btn, 0, Qt.AlignmentFlag.AlignRight)
        self.auto_fetch_gh_proxy_url_opt.hBoxLayout.addSpacing(16)

        self.goto_gh_proxy_link_btn = HyperlinkButton('https://ghproxy.link', gt(Lng.UI_K_60233828B6), self)
        self.auto_fetch_gh_proxy_url_opt.hBoxLayout.addWidget(self.goto_gh_proxy_link_btn, 0, Qt.AlignmentFlag.AlignRight)
        self.auto_fetch_gh_proxy_url_opt.hBoxLayout.addSpacing(16)

        web_group.addSettingCard(self.auto_fetch_gh_proxy_url_opt)

        return web_group

    def _init_key_group(self) -> SettingCardGroup:
        key_group = SettingCardGroup(gt(Lng.UI_SCRIPT_KEYS))

        self.key_start_running_input = KeySettingCard(
            icon=FluentIcon.PLAY, title=gt(Lng.UI_START_RUNNING), content=gt(Lng.UI_K_251D95059C),
        )
        key_group.addSettingCard(self.key_start_running_input)

        self.key_stop_running_input = KeySettingCard(
            icon=FluentIcon.CLOSE, title=gt(Lng.UI_K_1D4EA00630), content=gt(Lng.UI_K_F9544656C6)
        )
        key_group.addSettingCard(self.key_stop_running_input)

        self.key_screenshot_input = KeySettingCard(
            icon=FluentIcon.CAMERA, title=gt(Lng.UI_GAME_SCREENSHOT), content=gt(Lng.UI_K_BA4EE66E7C)
        )
        key_group.addSettingCard(self.key_screenshot_input)

        self.key_debug_input = KeySettingCard(
            icon=FluentIcon.MOVE, title=gt(Lng.UI_K_D568B83C5F), content=gt(Lng.UI_K_623724750F)
        )
        key_group.addSettingCard(self.key_debug_input)

        return key_group

    def on_interface_shown(self) -> None:
        """
        Initialize when sub-interface is shown
        :return:
        """
        VerticalScrollInterface.on_interface_shown(self)

        self.screenshot_method_opt.init_with_adapter(self.ctx.env_config.get_prop_adapter('screenshot_method'))
        self.debug_opt.init_with_adapter(self.ctx.env_config.get_prop_adapter('is_debug'))
        self.copy_screenshot_opt.init_with_adapter(self.ctx.env_config.get_prop_adapter('copy_screenshot'))

        self.key_start_running_input.init_with_adapter(self.ctx.env_config.get_prop_adapter('key_start_running'))
        self.key_stop_running_input.init_with_adapter(self.ctx.env_config.get_prop_adapter('key_stop_running'))
        self.key_screenshot_input.init_with_adapter(self.ctx.env_config.get_prop_adapter('key_screenshot'))
        self.key_debug_input.init_with_adapter(self.ctx.env_config.get_prop_adapter('key_debug'))

        self.repository_type_opt.init_with_adapter(self.ctx.env_config.get_prop_adapter('repository_type'))

        self.force_update_opt.init_with_adapter(self.ctx.env_config.get_prop_adapter('force_update'))
        self.auto_update_code_opt.init_with_adapter(self.ctx.env_config.get_prop_adapter('auto_update_code'))
        self.pip_source_opt.init_with_adapter(self.ctx.env_config.get_prop_adapter('pip_source'))
        self.cpython_source_opt.init_with_adapter(self.ctx.env_config.get_prop_adapter('cpython_source'))

        self.proxy_type_opt.init_with_adapter(self.ctx.env_config.get_prop_adapter('proxy_type'))
        self.personal_proxy_input.init_with_adapter(self.ctx.env_config.get_prop_adapter('personal_proxy'))
        self.gh_proxy_url_opt.init_with_adapter(self.ctx.env_config.get_prop_adapter('gh_proxy_url'))
        self.auto_fetch_gh_proxy_url_opt.init_with_adapter(self.ctx.env_config.get_prop_adapter('auto_fetch_gh_proxy_url'))
        self.update_proxy_ui()

    def _on_proxy_type_changed(self, index: int, value: str) -> None:
        self.update_proxy_ui()
        self._on_proxy_changed()

    def _on_proxy_changed(self) -> None:
        """
        Proxy changed
        :return:
        """
        self.ctx.env_config.init_system_proxy()

    def on_fetch_gh_proxy_url_clicked(self) -> None:
        self.ctx.gh_proxy_service.update_proxy_url()
        self.gh_proxy_url_opt.init_with_adapter(self.ctx.env_config.get_prop_adapter('gh_proxy_url'))

    def _show_info_bar(self, title: str, content: str, duration: int = 20000):
        """Show info bar"""
        InfoBar.success(
            title=title,
            content=content,
            orient=Qt.Orientation.Horizontal,
            isClosable=True,
            position=InfoBarPosition.TOP_RIGHT,
            duration=duration,
            parent=self,
        ).setCustomBackgroundColor("white", "#202020")

    def on_pip_choose_best_clicked(self) -> None:
        # pip，toast
        self._pip_speed_thread = PipSourceSpeedTestThread(self.ctx)
        self._pip_speed_thread.log_signal.connect(lambda label, ms: self._show_info_bar(
            title=f"测速：{label}",
            content=f"耗时 {ms}ms",
            duration=2000
        ))
        def pip_result(label, ms, value):
            self.ctx.env_config.pip_source = value
            self.pip_source_opt.setValue(value)
            self._show_info_bar(
                title=gt(Lng.UI_K_27F9298782),
                content=f"已选择最快的Pip源：{label}（{ms}ms）",
                duration=3000
            )
        self._pip_speed_thread.result_signal.connect(pip_result)
        self._pip_speed_thread.start()

    def on_cpython_build_choose_best_clicked(self) -> None:
        # python-build，toast
        self._python_speed_thread = PythonSourceSpeedTestThread(self.ctx)
        self._python_speed_thread.log_signal.connect(lambda label, ms: self._show_info_bar(
            title=f"测速：{label}",
            content=f"耗时 {ms}ms",
            duration=2000
        ))
        def python_result(label, ms, value):
            self.ctx.env_config.cpython_source = value
            self.cpython_source_opt.setValue(value)
            self._show_info_bar(
                title=gt(Lng.UI_K_27F9298782),
                content=f"已选择最快的Python下载源：{label}（{ms}ms）",
                duration=3000
            )
        self._python_speed_thread.result_signal.connect(python_result)
        self._python_speed_thread.start()

    def update_proxy_ui(self) -> None:
        """
        UI
        :return:
        """
        if self.ctx.env_config.proxy_type == ProxyTypeEnum.GHPROXY.value.value:
            self.personal_proxy_input.hide()
            self.gh_proxy_url_opt.show()
            self.auto_fetch_gh_proxy_url_opt.show()
        elif self.ctx.env_config.proxy_type == ProxyTypeEnum.PERSONAL.value.value:
            self.personal_proxy_input.show()
            self.gh_proxy_url_opt.hide()
            self.auto_fetch_gh_proxy_url_opt.hide()
        elif self.ctx.env_config.proxy_type == ProxyTypeEnum.NONE.value.value:
            self.personal_proxy_input.hide()
            self.gh_proxy_url_opt.hide()
            self.auto_fetch_gh_proxy_url_opt.hide()


class SpeedTestRunnerBase(QThread):
    log_signal = Signal(str, int)
    result_signal = Signal(str, int, str)

    def __init__(self, ctx: OneDragonContext, parent=None):
        self.ctx: OneDragonContext = ctx
        super().__init__(parent)


class PythonSourceSpeedTestThread(SpeedTestRunnerBase):
    def __init__(self, ctx, parent=None):
        SpeedTestRunnerBase.__init__(self, ctx, parent)

    def run(self):
        result = self.ctx.python_service.choose_best_cpython_source()

        if result:
            best_label, best_ms = result
            best_source_value = self.ctx.env_config.cpython_source
            self.result_signal.emit(best_label, best_ms, best_source_value)
        else:
            self.result_signal.emit("Error", 9999, "")


class PipSourceSpeedTestThread(SpeedTestRunnerBase):
    def __init__(self, ctx, parent=None):
        SpeedTestRunnerBase.__init__(self, ctx, parent)

    def run(self):
        result = self.ctx.python_service.choose_best_pip_source()

        if result:
            best_label, best_ms = result
            best_source_value = self.ctx.env_config.pip_source
            self.result_signal.emit(best_label, best_ms, best_source_value)
        else:
            self.result_signal.emit("Error", 9999, "")
