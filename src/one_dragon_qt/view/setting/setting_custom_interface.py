import ctypes
import os
import shutil
from ctypes import wintypes

from PySide6.QtGui import QColor
from PySide6.QtWidgets import QFileDialog, QWidget
from qfluentwidgets import (
    ColorDialog,
    Dialog,
    FluentIcon,
    PrimaryPushButton,
    SettingCardGroup,
    Theme,
    setTheme,
)

from one_dragon.base.config.custom_config import (
    BackgroundTypeEnum,
    ThemeEnum,
    UILanguageEnum,
)
from one_dragon.base.operation.one_dragon_context import OneDragonContext
from one_dragon.utils import app_utils, os_utils
from one_dragon.utils.i18_utils import gt
from one_dragon_qt.services.theme_manager import ThemeManager
from one_dragon_qt.widgets.column import Column
from one_dragon_qt.widgets.setting_card.combo_box_setting_card import (
    ComboBoxSettingCard,
)
from one_dragon_qt.widgets.setting_card.help_card import HelpCard
from one_dragon_qt.widgets.setting_card.password_switch_setting_card import (
    PasswordSwitchSettingCard,
)
from one_dragon_qt.widgets.vertical_scroll_interface import VerticalScrollInterface
from one_dragon.i18n import Lng


class SettingCustomInterface(VerticalScrollInterface):

    def __init__(self, ctx: OneDragonContext, parent=None):
        self.ctx: OneDragonContext = ctx

        VerticalScrollInterface.__init__(
            self,
            object_name='setting_custom_interface',
            content_widget=None, parent=parent,
            nav_text_cn=Lng.UI_K_2FD99BE22C
        )

    def get_content_widget(self) -> QWidget:
        content_widget = Column(self)

        self.help_opt = HelpCard(
            title='设置说明',
            content='语言、主题和背景调整后，部分效果可能需要重启后生效',
        )
        content_widget.add_widget(self.help_opt)
        content_widget.add_widget(self._init_basic_group())
        content_widget.add_stretch(1)

        return content_widget

    def _init_basic_group(self) -> SettingCardGroup:
        basic_group = SettingCardGroup(gt(Lng.UI_APPEARANCE))

        self.ui_language_opt = ComboBoxSettingCard(
            icon=FluentIcon.LANGUAGE, title=gt(Lng.UI_UI_LANGUAGE),
            options_enum=UILanguageEnum
        )
        self.ui_language_opt.value_changed.connect(self._on_ui_language_changed)
        basic_group.addSettingCard(self.ui_language_opt)

        self.theme_opt = ComboBoxSettingCard(
            icon=FluentIcon.CONSTRACT, title=gt(Lng.UI_UI_THEME),
            options_enum=ThemeEnum
        )
        self.theme_opt.value_changed.connect(self._on_theme_changed)
        basic_group.addSettingCard(self.theme_opt)

        # See code.
        self.custom_theme_color_btn = PrimaryPushButton(icon=FluentIcon.PALETTE, text=gt(Lng.UI_K_EDB9BA1366))
        self.custom_theme_color_btn.clicked.connect(self._on_custom_theme_color_clicked)

        # （）
        self.theme_color_mode_opt = PasswordSwitchSettingCard(
            icon=FluentIcon.PALETTE,
            title=gt(Lng.UI_K_EDB9BA1366),
            content=gt(Lng.UI_K_7A01C37427),
            extra_btn=self.custom_theme_color_btn,
            password_hint='使用此功能需要密码哦~',
            password_hash='b0cd76b7d7829362d581b739c0b295abf53182792609078bb17a9dd917ffba7c',
            dialog_title=gt('Hehe~'),
            dialog_content=Lng.UI_WRONG_PASSWORD,
            dialog_button_text='再试试吧',
        )
        self.theme_color_mode_opt.value_changed.connect(self._on_theme_color_mode_changed)

        basic_group.addSettingCard(self.theme_color_mode_opt)

        self.background_type_opt = ComboBoxSettingCard(
            icon=FluentIcon.BACKGROUND_FILL,
            title=gt(Lng.UI_K_242B29179D),
            content=gt(Lng.UI_K_001200A983),
            options_enum=BackgroundTypeEnum
        )
        self.background_type_opt.value_changed.connect(self._on_background_type_changed)
        basic_group.addSettingCard(self.background_type_opt)

        self.banner_select_btn = PrimaryPushButton(FluentIcon.EDIT, gt(Lng.UI_SELECT), self)
        self.banner_select_btn.clicked.connect(self._on_banner_select_clicked)
        self.custom_banner_opt = PasswordSwitchSettingCard(
            icon=FluentIcon.PHOTO,
            title=gt(Lng.UI_CUSTOM_HOMEPAGE_BACKGROUND),
            extra_btn=self.banner_select_btn,
            password_hint='使用此功能需要密码哦~',
            password_hash='d678f04ece93caaa4d030696429101725cbf31657dd9ded4fdc3b71b3ee05c54',
            dialog_title=gt('Hehe~'),
            dialog_content=Lng.UI_WRONG_PASSWORD,
            dialog_button_text='再试试吧',
        )
        self.custom_banner_opt.value_changed.connect(self.reload_banner)
        basic_group.addSettingCard(self.custom_banner_opt)

        return basic_group

    def on_interface_shown(self) -> None:
        VerticalScrollInterface.on_interface_shown(self)
        self.ui_language_opt.init_with_adapter(self.ctx.custom_config.get_prop_adapter('ui_language'))
        self.theme_opt.init_with_adapter(self.ctx.custom_config.get_prop_adapter('theme'))
        self.theme_color_mode_opt.init_with_adapter(self.ctx.custom_config.get_prop_adapter('custom_theme_color'))
        self.custom_banner_opt.init_with_adapter(self.ctx.custom_config.get_prop_adapter('custom_banner'))
        self.background_type_opt.init_with_adapter(self.ctx.custom_config.get_prop_adapter('background_type'))

    def _on_ui_language_changed(self, index: int, value: str) -> None:
        language = self.ctx.custom_config.ui_language
        dialog = Dialog(gt(Lng.UI_NOTICE), gt(Lng.UI_LANGUAGE_CHANGED_SUCCESSFULLY_PLEASE_RESTART_THE), self)
        dialog.setTitleBarVisible(False)
        dialog.yesButton.setText(gt(Lng.UI_RESTART_NOW))
        dialog.cancelButton.setText(gt(Lng.UI_RESTART_LATER))

        if dialog.exec():
            app_utils.start_one_dragon(True)

    def _on_theme_changed(self, index: int, value: str) -> None:
        setTheme(Theme[self.ctx.custom_config.theme.upper()],lazy=True)

    def _on_theme_color_mode_changed(self, value: bool) -> None:
        if not value:
            self.ctx.signal.reload_banner = True

    def _on_custom_theme_color_clicked(self) -> None:
        _c = self.ctx.custom_config.theme_color
        _d = ColorDialog(QColor(_c[0], _c[1], _c[2]), gt(Lng.UI_K_C91665BC97), self)
        _d.colorChanged.connect(self._update_custom_theme_color)
        _d.yesButton.setText(gt(Lng.UI_OK))
        _d.cancelButton.setText(gt(Lng.UI_CANCEL))
        _d.exec()

    def _update_custom_theme_color(self, color: QColor) -> None:
        _ct = (color.red(), color.green(), color.blue())
        self.ctx.custom_config.theme_color = _ct
        ThemeManager.set_theme_color(_ct)

    def _on_banner_select_clicked(self) -> None:
        _dp = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
        ctypes.windll.shell32.SHGetFolderPathW(None, 0x0027, None, 0, _dp)
        _fp, _ = QFileDialog.getOpenFileName(
            self,
            f"{gt(Lng.UI_K_D86870F6D5)}{gt(Lng.UI_K_D748497CB5)}",
            _dp.value,
            filter="Images and Videos (*.png *.jpg *.jpeg *.webp *.bmp *.webm *.mp4 *.avi *.mov *.mkv);;Images (*.png *.jpg *.jpeg *.webp *.bmp);;Videos (*.webm *.mp4 *.avi *.mov *.mkv)"
        )
        if _fp is not None and _fp != '':
            _bp = os.path.join(os_utils.get_path_under_work_dir('custom', 'assets', 'ui'), 'banner')
            shutil.copyfile(_fp, _bp)
            self.reload_banner()

    def _on_background_type_changed(self, index: int, value: str) -> None:
        """Callback when background type changes"""
        self.reload_banner()

    def reload_banner(self) -> None:
        self.ctx.signal.reload_banner = True
