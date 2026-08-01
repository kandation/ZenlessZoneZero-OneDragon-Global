from __future__ import annotations

from PySide6.QtWidgets import QLabel, QWidget
from qfluentwidgets import FluentIcon

from one_dragon.base.config.config_item import ConfigItem
from one_dragon_qt.services.app_setting.app_setting_provider import GroupIdMixin
from one_dragon_qt.utils.config_utils import get_prop_adapter
from one_dragon_qt.widgets.column import Column
from one_dragon_qt.widgets.combo_box import ComboBox
from one_dragon_qt.widgets.setting_card.combo_box_setting_card import (
    ComboBoxSettingCard,
)
from one_dragon_qt.widgets.setting_card.multi_push_setting_card import (
    MultiPushSettingCard,
)
from one_dragon_qt.widgets.setting_card.spin_box_setting_card import SpinBoxSettingCard
from one_dragon_qt.widgets.setting_card.switch_setting_card import SwitchSettingCard
from one_dragon_qt.widgets.vertical_scroll_interface import VerticalScrollInterface
from zzz_od.application.suibian_temple.operations.suibian_temple_adventure_dispatch import (
    SuibianTempleAdventureDispatchDuration,
)
from zzz_od.application.suibian_temple.suibian_temple_config import (
    BangbooPrice,
    SuibianTempleAdventureMission,
    SuibianTempleConfig,
)
from zzz_od.context.zzz_context import ZContext
from one_dragon.i18n import Lng
from one_dragon.utils.i18_utils import gt


class SuibianTempleSettingInterface(VerticalScrollInterface, GroupIdMixin):

    def __init__(self, ctx: ZContext, parent=None):
        self.ctx: ZContext = ctx

        VerticalScrollInterface.__init__(
            self,
            object_name='zzz_suibian_temple_setting_interface',
            content_widget=None, parent=parent,
            nav_text_cn=Lng.GAME_CASUAL_VIEW
        )

        self.config: SuibianTempleConfig | None = None

    def get_content_widget(self) -> QWidget:
        content_widget = Column()

        self.auto_manage_switch = SwitchSettingCard(
            icon=FluentIcon.GAME,
            title=gt(Lng.GAME_AUTO_MODE),
            content=gt(Lng.UI_AUTO_ENTRUST_TASK)
        )
        self.auto_manage_switch.value_changed.connect(self._on_auto_manage_toggled)
        content_widget.add_widget(self.auto_manage_switch)

        self.yum_cha_sin_switch = SwitchSettingCard(icon=FluentIcon.GAME, title=gt(Lng.GAME_TEA_IMMORTAL))
        content_widget.add_widget(self.yum_cha_sin_switch)

        self.yum_cha_sin_refresh_switch = SwitchSettingCard(icon=FluentIcon.GAME, title=gt(Lng.UI_K_1580A77649))
        content_widget.add_widget(self.yum_cha_sin_refresh_switch)

        self.adventure_duration_opt = ComboBoxSettingCard(
            icon=FluentIcon.GAME, title=gt(Lng.UI_K_341A60EAE8),
            options_list=[
                ConfigItem(label=i, value=i.name)
                for i in SuibianTempleAdventureDispatchDuration
            ]
        )
        content_widget.add_widget(self.adventure_duration_opt)

        adventure_mission_options_list = [
            ConfigItem(label=i, value=i.name) for i in SuibianTempleAdventureMission
        ]
        self.adventure_mission_1_opt = ComboBox()
        self.adventure_mission_1_opt.set_items(adventure_mission_options_list)
        self.adventure_mission_2_opt = ComboBox()
        self.adventure_mission_2_opt.set_items(adventure_mission_options_list)
        self.adventure_mission_3_opt = ComboBox()
        self.adventure_mission_3_opt.set_items(adventure_mission_options_list)
        self.adventure_mission_4_opt = ComboBox()
        self.adventure_mission_4_opt.set_items(adventure_mission_options_list)

        self.adventure_mission_opt = MultiPushSettingCard(
            icon=FluentIcon.GAME, title=gt(Lng.UI_K_D9B8E11082),
            content=gt(Lng.UI_K_2DC10981CD),
            btn_list=[
                self.adventure_mission_1_opt,
                self.adventure_mission_2_opt,
                self.adventure_mission_3_opt,
                self.adventure_mission_4_opt,
            ],
        )
        content_widget.add_widget(self.adventure_mission_opt)

        self.craft_drag_times = SpinBoxSettingCard(
            icon=FluentIcon.GAME,
            title=gt(Lng.UI_K_577E9D5DAA),
            content=gt(Lng.UI_K_4BCE926D0F),
        )
        content_widget.add_widget(self.craft_drag_times)

        self.good_goods_purchase_switch = SwitchSettingCard(
            icon=FluentIcon.SHOPPING_CART,
            title=gt(Lng.UI_K_2052B6B1BE),
            content=gt(Lng.UI_K_8A2209B580)
        )
        content_widget.add_widget(self.good_goods_purchase_switch)

        self.boo_box_purchase_switch = SwitchSettingCard(
            icon=FluentIcon.VIDEO, title=gt(Lng.UI_K_C94AB0D24B),
            content=gt(Lng.UI_K_1AE7100E5E)
        )
        content_widget.add_widget(self.boo_box_purchase_switch)

        boo_box_price_options = [ConfigItem(label=i, value=i.name) for i in BangbooPrice]
        self.boo_box_adventure_price = ComboBox()
        self.boo_box_adventure_price.set_items(boo_box_price_options)
        self.boo_box_craft_price = ComboBox()
        self.boo_box_craft_price.set_items(boo_box_price_options)
        self.boo_box_sell_price = ComboBox()
        self.boo_box_sell_price.set_items(boo_box_price_options)

        self.boo_box_price = MultiPushSettingCard(
            icon=FluentIcon.VIDEO,
            title=gt(Lng.UI_K_B642DAD5AE),
            btn_list=[
                QLabel('游历'),
                self.boo_box_adventure_price,
                QLabel('制造'),
                self.boo_box_craft_price,
                QLabel('售卖'),
                self.boo_box_sell_price,
            ]
        )
        content_widget.add_widget(self.boo_box_price)

        content_widget.add_stretch(1)
        return content_widget

    def on_interface_shown(self) -> None:
        VerticalScrollInterface.on_interface_shown(self)

        self.config: SuibianTempleConfig = self.ctx.run_context.get_config(
            app_id='suibian_temple',
            instance_idx=self.ctx.current_instance_idx,
            group_id=self.group_id,
        )

        self.auto_manage_switch.init_with_adapter(get_prop_adapter(self.config, 'auto_manage_enabled'))

        self.yum_cha_sin_switch.init_with_adapter(get_prop_adapter(self.config, 'yum_cha_sin'))
        self.yum_cha_sin_refresh_switch.init_with_adapter(get_prop_adapter(self.config, 'yum_cha_sin_period_refresh'))
        self.adventure_duration_opt.init_with_adapter(get_prop_adapter(self.config, 'adventure_duration'))
        self.adventure_mission_1_opt.init_with_adapter(get_prop_adapter(self.config, 'adventure_mission_1'))
        self.adventure_mission_2_opt.init_with_adapter(get_prop_adapter(self.config, 'adventure_mission_2'))
        self.adventure_mission_3_opt.init_with_adapter(get_prop_adapter(self.config, 'adventure_mission_3'))
        self.adventure_mission_4_opt.init_with_adapter(get_prop_adapter(self.config, 'adventure_mission_4'))

        self.craft_drag_times.init_with_adapter(get_prop_adapter(self.config, 'craft_drag_times'))

        self.good_goods_purchase_switch.init_with_adapter(get_prop_adapter(self.config, 'good_goods_purchase_enabled'))

        self.boo_box_purchase_switch.init_with_adapter(get_prop_adapter(self.config, 'boo_box_purchase_enabled'))
        self.boo_box_adventure_price.init_with_adapter(get_prop_adapter(self.config, 'boo_box_adventure_price'))
        self.boo_box_craft_price.init_with_adapter(get_prop_adapter(self.config, 'boo_box_craft_price'))
        self.boo_box_sell_price.init_with_adapter(
            get_prop_adapter(self.config, "boo_box_sell_price")
        )

        self._on_auto_manage_toggled(self.config.auto_manage_enabled)

    def _on_auto_manage_toggled(self, checked: bool) -> None:
        visible = not checked
        self.yum_cha_sin_switch.setVisible(visible)
        self.yum_cha_sin_refresh_switch.setVisible(visible)
        self.adventure_duration_opt.setVisible(visible)
        self.adventure_mission_opt.setVisible(visible)
        self.craft_drag_times.setVisible(visible)
