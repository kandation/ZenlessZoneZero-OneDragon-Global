from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QWidget, QHBoxLayout
from qfluentwidgets import FluentIcon, SettingCardGroup, TitleLabel, PrimaryPushButton, PushButton
import webbrowser

from one_dragon.base.operation.one_dragon_env_context import OneDragonEnvContext
from one_dragon.envs.env_config import CpythonSourceEnum, EnvSourceEnum, ProxyTypeEnum, PipSourceEnum, RegionEnum, RepositoryTypeEnum
from one_dragon.utils.i18_utils import gt
from one_dragon_qt.widgets.vertical_scroll_interface import VerticalScrollInterface
from one_dragon_qt.widgets.column import Column
from one_dragon_qt.widgets.horizontal_setting_card_group import HorizontalSettingCardGroup
from one_dragon_qt.widgets.setting_card.combo_box_setting_card import ComboBoxSettingCard
from one_dragon_qt.widgets.setting_card.text_setting_card import TextSettingCard
from one_dragon.i18n import Lng


class SourceConfigInterface(VerticalScrollInterface):
    """Source configuration interface"""

    finished = Signal(bool)

    def __init__(self, ctx: OneDragonEnvContext, parent=None):
        VerticalScrollInterface.__init__(
            self,
            content_widget=None,
            object_name='source_config_interface',
            parent=parent,
            nav_text_cn=Lng.UI_SOURCE_CONFIGURATION,
            nav_icon=FluentIcon.GLOBE
        )
        self.ctx = ctx

    def get_content_widget(self) -> QWidget:
        """Get the content widget"""
        content_widget = Column()
        content_widget.v_layout.setContentsMargins(40, 40, 40, 40)
        content_widget.v_layout.setSpacing(10)

        # See code.
        title_label = TitleLabel(gt(Lng.UI_CONFIGURATION_SOURCE))
        content_widget.add_widget(title_label, alignment=Qt.AlignmentFlag.AlignCenter)

        # See code.
        region_confirm_widget = QWidget()
        region_confirm_layout = QHBoxLayout(region_confirm_widget)
        region_confirm_layout.setContentsMargins(0, 0, 0, 0)
        region_confirm_layout.setSpacing(10)

        self.region_opt = ComboBoxSettingCard(
            icon=FluentIcon.GLOBE,
            title=gt(Lng.UI_REGION_SELECTION),
            options_enum=RegionEnum
        )
        self.region_opt.value_changed.connect(self._on_region_changed)

        self.confirm_btn = PrimaryPushButton(gt(Lng.UI_CONFIRM_CONFIGURATION))
        self.confirm_btn.setFixedSize(120, 40)
        self.confirm_btn.clicked.connect(lambda: self.finished.emit(True))
        self.confirm_btn.clicked.connect(self._init_proxy)

        region_confirm_layout.addWidget(self.region_opt, 1)
        region_confirm_layout.addWidget(self.confirm_btn, 0)

        content_widget.add_widget(region_confirm_widget, alignment=Qt.AlignmentFlag.AlignCenter)

        # See code.
        self.advanced_group = self.get_advanced_group()
        content_widget.add_widget(self.advanced_group)

        # See code.
        self.links_widget = self.get_links_widget()
        content_widget.add_widget(self.links_widget, alignment=Qt.AlignmentFlag.AlignCenter)

        return content_widget

    def get_advanced_group(self) -> QWidget:
        advanced_group = SettingCardGroup(gt(Lng.UI_CONFIGURATION_SOURCE))
        advanced_group.titleLabel.setVisible(False)

        # See code.
        source_group = SettingCardGroup(gt(Lng.UI_K_66F5E225B7))

        self.repository_type_opt = ComboBoxSettingCard(
            icon=FluentIcon.CODE,
            title=gt(Lng.UI_CODE_REPOSITORY),
            options_enum=RepositoryTypeEnum
        )
        self.repository_type_opt.value_changed.connect(lambda: self.ctx.git_service.update_remote())

        self.env_source_opt = ComboBoxSettingCard(
            icon=FluentIcon.CLOUD_DOWNLOAD,
            title=gt(Lng.UI_ENVIRONMENT_DOWNLOAD_SOURCE),
            options_enum=EnvSourceEnum
        )

        self.cpython_source_opt = ComboBoxSettingCard(
            icon=FluentIcon.DOWNLOAD,
            title=gt(Lng.UI_PYTHON_DOWNLOAD_SOURCE),
            options_enum=CpythonSourceEnum
        )

        self.pip_source_opt = ComboBoxSettingCard(
            icon=FluentIcon.APPLICATION,
            title=gt(Lng.UI_PIP_SOURCE),
            options_enum=PipSourceEnum
        )

        # See code.
        first_row = HorizontalSettingCardGroup([self.repository_type_opt, self.cpython_source_opt])
        second_row = HorizontalSettingCardGroup([self.env_source_opt, self.pip_source_opt])

        # See code.
        source_group.addSettingCard(first_row)
        source_group.addSettingCard(second_row)
        advanced_group.addSettingCard(source_group)

        # See code.
        proxy_group = SettingCardGroup(gt(Lng.UI_K_2C708B7047))

        self.proxy_type_opt = ComboBoxSettingCard(
            icon=FluentIcon.GLOBE,
            title=gt(Lng.UI_PROXY_TYPE),
            options_enum=ProxyTypeEnum
        )
        self.proxy_type_opt.value_changed.connect(self._update_proxy_ui)

        self.proxy_url_input = TextSettingCard(icon=FluentIcon.WIFI, title=gt(Lng.UI_PROXY_ADDRESS))

        proxy_group.addSettingCards([self.proxy_type_opt, self.proxy_url_input])
        advanced_group.addSettingCard(proxy_group)

        return advanced_group

    def get_links_widget(self) -> QWidget:
        """Create and return the bottom horizontal link button row (without title)"""
        links_widget = QWidget()
        links_layout = QHBoxLayout(links_widget)
        links_layout.setContentsMargins(0, 0, 0, 0)
        links_layout.setSpacing(60)

        # See code.
        self.website_btn = PushButton(gt(Lng.UI_K_847652D1D8), icon=FluentIcon.HOME)
        self.website_btn.setFixedSize(140, 35)
        self.website_btn.clicked.connect(self._on_website_clicked)
        links_layout.addWidget(self.website_btn)

        # GitHub
        self.github_btn = PushButton(gt(Lng.UI_OPEN_SOURCE), icon=FluentIcon.GITHUB)
        self.github_btn.setFixedSize(140, 35)
        self.github_btn.clicked.connect(self._on_github_clicked)
        links_layout.addWidget(self.github_btn)

        # See code.
        self.help_btn = PushButton(gt(Lng.UI_K_C39CED2C54), icon=FluentIcon.DICTIONARY)
        self.help_btn.setFixedSize(140, 35)
        self.help_btn.clicked.connect(self._on_help_clicked)
        links_layout.addWidget(self.help_btn)

        # See code.
        self.qq_channel_btn = PushButton(gt(Lng.UI_K_51E9501D7A), icon=FluentIcon.CHAT)
        self.qq_channel_btn.setFixedSize(140, 35)
        self.qq_channel_btn.clicked.connect(self._on_qq_channel_clicked)
        links_layout.addWidget(self.qq_channel_btn)

        return links_widget

    def _on_region_changed(self, index: int, value: str):
        if index == 0:  # - Gitee
            self.ctx.env_config.repository_type = RepositoryTypeEnum.GITEE.value.value
            self.ctx.env_config.env_source = EnvSourceEnum.GITEE.value.value
            self.ctx.env_config.cpython_source = CpythonSourceEnum.GITEE.value.value
            self.ctx.env_config.pip_source = PipSourceEnum.ALIBABA.value.value
            self.ctx.env_config.proxy_type = ProxyTypeEnum.GHPROXY.value.value
        elif index == 1:  # - GitHub
            self.ctx.env_config.repository_type = RepositoryTypeEnum.GITHUB.value.value
            self.ctx.env_config.env_source = EnvSourceEnum.GITHUB.value.value
            self.ctx.env_config.cpython_source = CpythonSourceEnum.GITHUB.value.value
            self.ctx.env_config.pip_source = PipSourceEnum.ALIBABA.value.value
            self.ctx.env_config.proxy_type = ProxyTypeEnum.GHPROXY.value.value
        elif index == 2:  # See code.
            self.ctx.env_config.repository_type = RepositoryTypeEnum.GITHUB.value.value
            self.ctx.env_config.env_source = EnvSourceEnum.GITHUB.value.value
            self.ctx.env_config.cpython_source = CpythonSourceEnum.GITHUB.value.value
            self.ctx.env_config.pip_source = PipSourceEnum.PYPI.value.value
            self.ctx.env_config.proxy_type = ProxyTypeEnum.NONE.value.value
        self._init_config_values()

    def _init_config_values(self):
        """Initialize configuration value display"""
        self.repository_type_opt.init_with_adapter(self.ctx.env_config.get_prop_adapter('repository_type'))
        self.env_source_opt.init_with_adapter(self.ctx.env_config.get_prop_adapter('env_source'))
        self.cpython_source_opt.init_with_adapter(self.ctx.env_config.get_prop_adapter('cpython_source'))
        self.pip_source_opt.init_with_adapter(self.ctx.env_config.get_prop_adapter('pip_source'))
        self.proxy_type_opt.init_with_adapter(self.ctx.env_config.get_prop_adapter('proxy_type'))

        self._update_proxy_ui()

    def _update_proxy_ui(self):
        """Update the proxy interface display"""
        current_proxy_type = self.ctx.env_config.proxy_type
        if current_proxy_type == ProxyTypeEnum.PERSONAL.value.value:
            self.proxy_url_input.init_with_adapter(self.ctx.env_config.get_prop_adapter('personal_proxy'))
            self.proxy_url_input.titleLabel.setText(gt(Lng.UI_K_079E1F3123))
            self.proxy_url_input.line_edit.setPlaceholderText('http://127.0.0.1:8080')
            self.proxy_url_input.setVisible(True)
        elif current_proxy_type == ProxyTypeEnum.GHPROXY.value.value:
            self.proxy_url_input.init_with_adapter(self.ctx.env_config.get_prop_adapter('gh_proxy_url'))
            self.proxy_url_input.titleLabel.setText(gt(Lng.UI_K_70E7C98E26))
            self.proxy_url_input.line_edit.setPlaceholderText('https://ghproxy.link/')
            self.proxy_url_input.setVisible(True)
        else:
            self.proxy_url_input.setVisible(False)

    def _init_proxy(self):
        """Initialize proxy settings"""
        self.ctx.env_config.init_system_proxy()

    def on_interface_shown(self):
        VerticalScrollInterface.on_interface_shown(self)
        self._init_config_values()
    def _on_website_clicked(self):
        """Open the official website when the website button is clicked"""
        webbrowser.open(self.ctx.project_config.home_page_link)

    def _on_github_clicked(self):
        """GitHubGitHub"""
        webbrowser.open(self.ctx.project_config.github_homepage)

    def _on_help_clicked(self):
        """Open troubleshooting documentation when the help button is clicked"""
        webbrowser.open(self.ctx.project_config.doc_link)

    def _on_qq_channel_clicked(self):
        """Open the official community when the QQ channel button is clicked"""
        webbrowser.open(self.ctx.project_config.qq_link)
