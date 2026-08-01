from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import Signal

from one_dragon.base.operation.application.application_group_config import (
    ApplicationGroupConfigItem,
)
from one_dragon_qt.widgets.draggable_list import DraggableList
from one_dragon_qt.widgets.setting_card.app_run_card import AppRunCard

if TYPE_CHECKING:
    from one_dragon.base.operation.one_dragon_context import OneDragonContext


class AppRunList(DraggableList):
    """
    Dragon application list

Supports dragging to adjust application execution order and provides application status management.

Signals:
    app_list_changed(list[ApplicationGroupConfigItem]): Triggered when the application list order changes
    app_run_clicked(str): Triggered when running an application, parameter is app_id
    app_switch_changed(str, bool): Triggered when the application switch status changes, parameters are app_id and status
    app_setting_clicked(str): Triggered when clicking the application settings button, parameter is app_id
    app_notify_clicked(str): Triggered when clicking the application notification settings button, parameter is app_id
    """

    # （）
    app_list_changed = Signal(list)

    # See code.
    app_run_clicked = Signal(str)

    # See code.
    app_switch_changed = Signal(str, bool)

    # See code.
    app_setting_clicked = Signal(str)

    # See code.
    app_notify_clicked = Signal(str)

    def __init__(self, ctx: OneDragonContext, parent=None, enable_opacity_effect: bool = True):
        """
        Initialize dragon application list

Args:
    ctx: context object
    parent: parent widget
    enable_opacity_effect: whether to enable drag opacity effect (default True)
        Set to False in MessageBoxBase and other dialogs to avoid position offset
        """
        self.ctx: OneDragonContext = ctx
        self._enable_opacity_effect: bool = enable_opacity_effect

        # ，
        super().__init__(parent=parent, enable_opacity_effect=enable_opacity_effect)

        # 0
        self._layout.setSpacing(0)

        # See code.
        self._app_cards: list[AppRunCard] = []

        # See code.
        self.order_changed.connect(self._handle_order_changed)

    def set_app_list(
        self,
        app_list: list[ApplicationGroupConfigItem],
        instance_idx: int
    ) -> None:
        """
        Args:
            app_list: 
            instance_idx:
        """
        # ，（）
        if len(self._app_cards) > 0 and len(self._app_cards) == len(app_list):
            self._update_existing_cards(app_list, instance_idx)
        else:
            # ，
            self._create_new_cards(app_list, instance_idx)

    def _update_existing_cards(
        self,
        app_list: list[ApplicationGroupConfigItem],
        instance_idx: int
    ) -> None:
        """
        Update existing cards (when the number of cards is the same, only update data)

Args:
    app_list: application configuration list
    instance_idx: instance index
        """
        for idx, app in enumerate(app_list):
            if idx < len(self._app_cards):
                card = self._app_cards[idx]
                card.update_item(app, idx)
                run_record = self.ctx.run_context.get_run_record(
                    app_id=app.app_id,
                    instance_idx=instance_idx
                )
                card.set_app(
                    app,
                    run_record,
                    is_migrated=app.app_id not in self.ctx.run_context.default_group_apps,
                )
                card.set_switch_on(app.enabled)
                card.set_notify_visible(app.app_id in self.ctx.notify_config.app_map)

    def _create_new_cards(
        self,
        app_list: list[ApplicationGroupConfigItem],
        instance_idx: int
    ) -> None:
        """
        Args:
            app_list: 
            instance_idx:
        """
        self._app_cards.clear()
        self.clear()

        for idx, app in enumerate(app_list):
            run_record = self.ctx.run_context.get_run_record(
                app_id=app.app_id,
                instance_idx=instance_idx
            )
            card = AppRunCard(
                app=app,
                index=idx,
                run_record=run_record,
                switch_on=app.enabled,
                is_migrated=app.app_id not in self.ctx.run_context.default_group_apps,
                enable_opacity_effect=self._enable_opacity_effect,
            )
            self._app_cards.append(card)
            self.add_list_item(card)

            # margins，
            card.layout().setContentsMargins(0, 0, 0, 0)

            card.update_display()

            # See code.
            card.move_top.connect(self._on_app_move_top)
            card.run.connect(self.app_run_clicked.emit)
            card.switched.connect(self.app_switch_changed.emit)
            card.setting_clicked.connect(self.app_setting_clicked.emit)
            card.notify_clicked.connect(self.app_notify_clicked.emit)
            card.set_notify_visible(app.app_id in self.ctx.notify_config.app_map)

    def update_cards_display(self) -> None:
        """
        Update the display status of all cards (for refreshing running status)
        """
        for card in self._app_cards:
            card.update_display()

    def _on_app_move_top(self, app_id: str) -> None:
        """
        Args:
            app_id: ID
        """
        # See code.
        for idx, card in enumerate(self._app_cards):
            if card.app.app_id == app_id:
                if idx > 0:  # See code.
                    # _app_cards
                    self._app_cards.pop(idx)
                    self._app_cards.insert(0, card)

                    # _items
                    self._items.pop(idx)
                    self._items.insert(0, card)

                    # See code.
                    for i, c in enumerate(self._app_cards):
                        c.update_item(c.data, i)

                    # See code.
                    self._rebuild_layout()

                    # See code.
                    new_app_list = [card.app for card in self._app_cards]
                    self.app_list_changed.emit(new_app_list)
                break

    def _handle_order_changed(self, new_data_list: list) -> None:
        """
        Args:
            new_data_list:
        """
        # _app_cards
        new_card_list: list[AppRunCard] = []
        for data in new_data_list:
            for card in self._app_cards:
                if card.data == data:
                    new_card_list.append(card)
                    break
        self._app_cards = new_card_list

        # See code.
        for idx, card in enumerate(self._app_cards):
            card.update_item(card.data, idx)

        # See code.
        new_app_list = [card.app for card in self._app_cards]
        self.app_list_changed.emit(new_app_list)
