"""
Multi-selection combo box component demo

Demonstrates usage of MultiSelectionComboBox and MultiSelectionComboBoxSettingCard components.
Designed with Fluent Design style.
Supports theme switching.
"""

import sys
from enum import Enum

from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget

from qfluentwidgets import (
    setTheme, Theme, qconfig, FluentIcon,
    PushButton, FluentWindow,
    SubtitleLabel, BodyLabel, CaptionLabel, StrongBodyLabel
)
from one_dragon_qt.widgets.multi_selection_combo_box import MultiSelectionComboBox
from one_dragon_qt.widgets.setting_card.multi_selection_combo_box_setting_card import MultiSelectionComboBoxSettingCard
from one_dragon.base.config.config_item import ConfigItem
from one_dragon.i18n import Lng
from one_dragon.utils.i18_utils import gt


class ModeEnum(Enum):
    """Mode enumeration example - different text lengths for observing label width calculation and wrapping effect"""
    SHORT = ConfigItem(label=gt('Short'), value="short", desc="短文本")
    MEDIUM = ConfigItem(label=gt('Medium Length Text'), value="medium", desc="中等长度")
    LONG = ConfigItem(label=gt('This is a very very long text label'), value="long", desc="长文本")
    WORK = ConfigItem(label=gt('Work'), value="work", desc="高效办公")
    GAME = ConfigItem(label=gt('Game'), value="game", desc="娱乐和游戏")
    STUDY = ConfigItem(label=gt('Learn'), value="study", desc="专注学习")
    REST = ConfigItem(label=gt('Rest'), value="rest", desc="放松休息")
    SPORT = ConfigItem(label=gt('Sports and Fitness'), value="sport", desc="运动和健身")
    READING = ConfigItem(label=gt('Read books'), value="reading", desc="阅读好书")
    SOCIAL = ConfigItem(label=gt('Social Interaction'), value="social", desc="朋友聚会")
    ENTERTAINMENT = ConfigItem(label=gt('Entertainment, leisure, relaxation'), value="entertainment", desc="休闲娱乐")
    CREATION = ConfigItem(label=gt('Creative Design'), value="creation", desc="设计创作")
    MEDITATION = ConfigItem(label=gt('Meditation Relaxation'), value="meditation", desc="冥想放松")


class MultiSelectionComboBoxDemo(FluentWindow):
    """Multi-selection combo box demo window"""

    def __init__(self) -> None:
        """Initialize demo window"""
        super().__init__()
        self.setWindowTitle("MultiSelectionComboBox - Fluent Design 风格演示")
        self.resize(600, 500)

        # See code.
        self.demo_interface = QWidget()
        self.demo_interface.setObjectName("demoInterface")
        self.addSubInterface(
            self.demo_interface,
            FluentIcon.GAME,
            "组件演示"
        )

        # See code.
        layout = QVBoxLayout(self.demo_interface)
        layout.setSpacing(20)
        layout.setContentsMargins(30, 30, 30, 30)

        # See code.
        self.theme_btn = PushButton("🌙 切换到暗色主题")
        self.theme_btn.clicked.connect(self._toggle_theme)
        layout.addWidget(self.theme_btn)

        # See code.
        self._create_demo_section(layout)

        layout.addStretch()

        # See code.
        self._update_theme_btn()

    def _create_demo_section(self, layout: QVBoxLayout) -> None:
        """Create component demo area"""
        # See code.
        title_label = SubtitleLabel("MultiSelectionComboBox 组件演示")
        layout.addWidget(title_label)

        # See code.
        info_label = BodyLabel(
            "下方展示了两种使用方式：\n"
            "1. 基础组件：MultiSelectionComboBox\n"
            "2. 设置卡片：MultiSelectionComboBoxSettingCard（适用于设置界面）\n\n"
            "选项文本长度不同（短/中/长），方便观察标签宽度计算和自动换行效果。\n"
            "点击下拉框选择多个选项，选中的项会以标签形式显示。\n"
            "点击标签的 ✕ 按钮可以删除该选项。"
        )
        info_label.setWordWrap(True)
        layout.addWidget(info_label)

        # 1. （）
        basic_title = StrongBodyLabel("1. 基础组件（固定宽度 400px）")
        layout.addWidget(basic_title)

        self.combo_box = MultiSelectionComboBox(
            fixed_width=400  # See code.
        )
        self.combo_box.set_placeholder_text("选择模式...")

        # ConfigItem
        items = [mode.value for mode in ModeEnum]
        self.combo_box.add_items(items)
        self.combo_box.selection_changed.connect(self._on_selection_changed)

        layout.addWidget(self.combo_box)

        # See code.
        self.result_label = CaptionLabel("当前选中: 无")
        layout.addWidget(self.result_label)

        # 2. SettingCard（ min/max_width， setting card ）
        card_title = StrongBodyLabel("2. 设置卡片 (SettingCard, min=200px, max=自动计算)")
        layout.addWidget(card_title)

        self.setting_card = MultiSelectionComboBoxSettingCard(
            icon=FluentIcon.GAME,
            title=gt(Lng.UI_K_A0FAA7A934),
            content=gt(Lng.UI_K_9817E6772A),
            options_enum=ModeEnum
        )
        self.setting_card.value_changed.connect(lambda v: print(f"SettingCard 选中: {v}"))
        layout.addWidget(self.setting_card)

    def _toggle_theme(self) -> None:
        """Toggle theme"""
        current_theme = qconfig.theme
        new_theme = Theme.DARK if current_theme == Theme.LIGHT else Theme.LIGHT
        setTheme(new_theme)
        self._update_theme_btn()

    def _update_theme_btn(self) -> None:
        """Update theme button text"""
        if qconfig.theme == Theme.LIGHT:
            self.theme_btn.setText("🌙 切换到暗色主题")
        else:
            self.theme_btn.setText("☀️ 切换到亮色主题")

    def _on_selection_changed(self, values: list) -> None:
        """Update display when selection changes"""
        if values:
            self.result_label.setText(f"✅ 当前选中 ({len(values)}项): {', '.join(str(v) for v in values)}")
        else:
            self.result_label.setText("❌ 当前选中: 无")


def main() -> None:
    """Main function"""
    app = QApplication(sys.argv)
    window = MultiSelectionComboBoxDemo()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
