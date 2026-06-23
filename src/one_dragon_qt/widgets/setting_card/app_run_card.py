from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QWidget
from qfluentwidgets import (
    Action,
    FluentIcon,
    FluentThemeColor,
    RoundMenu,
    SwitchButton,
    TransparentToolButton,
)

from one_dragon.base.operation.application.application_group_config import (
    ApplicationGroupConfigItem,
)
from one_dragon.base.operation.application_run_record import AppRunRecord
from one_dragon.utils.i18_utils import gt
from one_dragon_qt.widgets.draggable_list import DraggableListItem
from one_dragon_qt.widgets.setting_card.multi_push_setting_card import (
    MultiPushSettingCard,
)
from one_dragon.i18n import Lng


class AppRunCard(DraggableListItem):

    move_top = Signal(str)  # ，
    run = Signal(str)
    switched = Signal(str, bool)
    setting_clicked = Signal(str)
    notify_clicked = Signal(str)

    def __init__(
        self,
        app: ApplicationGroupConfigItem,
        index: int = 0,
        run_record: AppRunRecord | None = None,
        switch_on: bool = False,
        parent: QWidget | None = None,
        enable_opacity_effect: bool = True
    ):
        self.app: ApplicationGroupConfigItem = app
        self.run_record: AppRunRecord | None = run_record

        self.setting_btn = TransparentToolButton(FluentIcon.SETTING, None)
        self.setting_btn.setToolTip(gt(Lng.UI_K_4006F45222))
        self.setting_btn.clicked.connect(self._on_setting_clicked)

        self.more_btn = TransparentToolButton(FluentIcon.MORE, None)
        self.more_btn.setToolTip(gt(Lng.UI_K_0EC9EAF9C3))
        self.more_btn.clicked.connect(self._show_more_menu)

        self.more_menu = RoundMenu()
        self.notify_action = Action(FluentIcon.MESSAGE, gt(Lng.UI_K_748A48377F), self.more_menu)
        self.notify_action.triggered.connect(lambda _checked=False: self._on_notify_clicked())
        self.move_top_action = Action(FluentIcon.PIN, gt(Lng.UI_K_73AA3EC5EB), self.more_menu)
        self.move_top_action.triggered.connect(lambda _checked=False: self._on_move_top_clicked())
        self.more_menu.addAction(self.notify_action)
        self.more_menu.addAction(self.move_top_action)

        self.run_btn = TransparentToolButton(FluentIcon.PLAY, None)
        self.run_btn.setToolTip(gt(Lng.OP_K_4C763BB67E))
        self.run_btn.clicked.connect(self._on_run_clicked)

        self.switch_btn = SwitchButton()
        self.switch_btn.setOnText('')
        self.switch_btn.setOffText('')
        self.switch_btn.setChecked(switch_on)
        self.switch_btn.checkedChanged.connect(self._on_switch_changed)

        # MultiPushSettingCard  content_widget
        content_widget = MultiPushSettingCard(
            btn_list=[self.setting_btn, self.more_btn, self.run_btn, self.switch_btn],
            icon=FluentIcon.GAME,
            title=self.app.app_name,
            parent=parent,
        )

        # DraggableListItem  __init__
        DraggableListItem.__init__(
            self,
            data=app,
            index=index,
            content_widget=content_widget,
            parent=parent,
            enable_opacity_effect=enable_opacity_effect
        )

    def update_display(self) -> None:
        """
        Update display state.
:return:
        """
        self.content_widget.setTitle(gt(self.app.app_name))
        if self.run_record is None:
            self.content_widget.setContent('')
        else:
            self.content_widget.setContent(f"{gt(Lng.UI_LAST_RUN)} {self.run_record.run_time}")

            status = self.run_record.run_status_under_now
            if status == AppRunRecord.STATUS_SUCCESS:
                icon = FluentIcon.COMPLETED.icon(color=FluentThemeColor.DEFAULT_BLUE.value)
            elif status == AppRunRecord.STATUS_RUNNING:
                icon = FluentIcon.COMPLETED.STOP_WATCH
            elif status == AppRunRecord.STATUS_FAIL:
                icon = FluentIcon.INFO.icon(color=FluentThemeColor.RED.value)
            else:
                icon = FluentIcon.INFO
            self.content_widget.iconLabel.setIcon(icon)

    def _on_move_top_clicked(self) -> None:
        """
        Move running order to top (for scenarios where drag-and-drop cannot handle scrolling).
:return:
        """
        self.move_top.emit(self.app.app_id)

    def _show_more_menu(self) -> None:
        """
        Show low-frequency operations menu.
        """
        pos = self.more_btn.mapToGlobal(self.more_btn.rect().bottomLeft())
        self.more_menu.popup(pos)

    def _on_run_clicked(self) -> None:
        """
        Run application
:return:
        """
        self.run.emit(self.app.app_id)

    def _on_switch_changed(self, value: bool) -> None:
        """
        Toggle switch state
:return:
        """
        self.switched.emit(self.app.app_id, value)

    def set_app(
        self,
        app: ApplicationGroupConfigItem,
        run_record: AppRunRecord | None = None,
    ):
        """
        app
        :param app:
        :return:
        """
        self.app = app
        self.run_record = run_record
        self.update_display()

    def setDisabled(self, arg__1: bool) -> None:
        self.content_widget.setDisabled(arg__1)
        self.setting_btn.setDisabled(arg__1)
        self.more_btn.setDisabled(arg__1)
        self.notify_action.setEnabled(not arg__1)
        self.move_top_action.setEnabled(not arg__1)
        self.run_btn.setDisabled(arg__1)
        self.switch_btn.setDisabled(arg__1)

    def set_switch_on(self, on: bool) -> None:
        self.switch_btn.setChecked(on)

    def set_notify_visible(self, visible: bool) -> None:
        """
        Set visibility of notification menu item.
        """
        self.notify_action.setVisible(visible)

    def _on_setting_clicked(self) -> None:
        """
        Click settings button
        """
        self.setting_clicked.emit(self.app.app_id)

    def _on_notify_clicked(self) -> None:
        """
        Click notification settings button
        """
        self.notify_clicked.emit(self.app.app_id)
