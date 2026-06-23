"""
Draggable list component demo

Demonstrates usage of DraggableList component.
Shows how to create a list with draggable swap positions, supports custom list row content.
Designed with Fluent Design style.
Supports theme switching.
"""

import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QScrollArea, QVBoxLayout, QWidget
from qfluentwidgets import (
    BodyLabel,
    CaptionLabel,
    CardWidget,
    FluentIcon,
    FluentWindow,
    InfoBar,
    InfoBarPosition,
    MessageBoxBase,
    PushButton,
    StrongBodyLabel,
    SubtitleLabel,
    Theme,
    qconfig,
    setTheme,
)

from one_dragon_qt.widgets.draggable_list import DraggableList
from one_dragon.i18n import Lng
from one_dragon.utils.i18_utils import gt


class TaskItem:
    """Task item data class"""

    def __init__(self, id: str, title: str, priority: str):
        self.id = id
        self.title = title
        self.priority = priority

    def __repr__(self):
        return f"TaskItem(id={self.id}, title={self.title}, priority={self.priority})"


class TaskItemWidget(CardWidget):
    """Custom display widget for task item"""

    def __init__(self, task: TaskItem, parent=None):
        super().__init__(parent=parent)

        # See code.
        self.setFixedHeight(60)

        # See code.
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(12)

        # See code.
        self.priority_label = QLabel()
        self._set_priority_style(task.priority)
        self.priority_label.setFixedWidth(60)
        layout.addWidget(self.priority_label)

        # See code.
        self.title_label = StrongBodyLabel(task.title)
        self.title_label.setWordWrap(True)
        layout.addWidget(self.title_label, 1)

        # See code.
        self.drag_hint = CaptionLabel("☰ 拖拽调整顺序")
        self.drag_hint.setStyleSheet("color: gray;")
        layout.addWidget(self.drag_hint)

    def _set_priority_style(self, priority: str):
        """Set priority label style"""
        priority_map = {
            "高": ("🔴 高", "#d13438"),
            "中": ("🟡 中", "#ff8c00"),
            "低": ("🟢 低", "#107c10"),
        }

        if priority in priority_map:
            text, color = priority_map[priority]
            self.priority_label.setText(text)
            self.priority_label.setStyleSheet(
                f"QLabel {{ "
                f"background-color: {color}; "
                f"color: white; "
                f"padding: 4px 8px; "
                f"border-radius: 4px; "
                f"font-weight: bold; "
                f" }}"
            )
            self.priority_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

    def update_task(self, task: TaskItem):
        """Update displayed task info"""
        self.title_label.setText(task.title)
        self._set_priority_style(task.priority)


class NoEffectDialog(MessageBoxBase):
    """-  DraggableList"""

    def __init__(self, parent=None):
        super().__init__(parent)

        self.yesButton.setText("确定")
        self.cancelButton.setText("取消")

        self.titleLabel = SubtitleLabel(text=gt('DraggableList dialog test'))
        self.viewLayout.addWidget(self.titleLabel)

        # See code.
        info_label = BodyLabel(
            "此对话框用于测试 DraggableList 在 MessageBoxBase 中的表现。\n\n"
            "ℹ️ 技术说明：\n"
            "为避免在 MessageBoxBase 对话框中出现位置偏移，\n"
            "此列表在创建时设置了 enable_opacity_effect=False。\n\n"
            "✅ 主界面列表：启用透明度效果（默认），拖拽时会有淡入淡出动画\n"
            "✅ 对话框列表：禁用透明度效果，避免位置偏移问题"
        )
        info_label.setWordWrap(True)
        self.viewLayout.addWidget(info_label)

        # （）
        self.test_drag_list = DraggableList(enable_opacity_effect=False)
        self.test_drag_list.order_changed.connect(self._on_order_changed)
        self.viewLayout.addWidget(self.test_drag_list)

        # See code.
        self._add_test_tasks()

        self.viewLayout.addStretch(1)

    def _add_test_tasks(self):
        """Add test tasks"""
        test_tasks = [
            TaskItem("1", "对话框任务A", "高"),
            TaskItem("2", "对话框任务B", "中"),
            TaskItem("3", "对话框任务C", "低"),
        ]

        for task in test_tasks:
            widget = TaskItemWidget(task)
            # DraggableList  enable_opacity_effect
            self.test_drag_list.add_item(task, widget)

    def _on_order_changed(self, data_list: list):
        """Callback when order changes"""
        print(f"对话框列表顺序已更新: {data_list}")


class DraggableListDemo(FluentWindow):
    """Draggable list demo window"""

    def __init__(self) -> None:
        """Initialize demo window"""
        super().__init__()
        self.setWindowTitle("DraggableList - 可拖动列表演示")
        self.resize(700, 500)  # See code.

        # See code.
        self.demo_interface = QWidget()
        self.demo_interface.setObjectName("demoInterface")
        self.addSubInterface(
            self.demo_interface,
            FluentIcon.MOVE,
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
        title_label = SubtitleLabel("DraggableList 组件演示")
        layout.addWidget(title_label)

        # See code.
        info_label = BodyLabel(
            "下方展示了可拖动列表组件的使用方法。\n\n"
            "✨ 功能特点：\n"
            "  • 支持拖拽交换列表项位置\n"
            "  • 支持自定义列表行内容\n"
            "  • 实时显示当前顺序\n"
            "  • 提供顺序变化信号\n"
            "  • 拖拽时透明度动画效果（可配置）\n"
            "  • 🆕 支持滚动区域自动滚动\n\n"
            "⚙️ 配置选项：\n"
            "  enable_opacity_effect 参数（在创建 DraggableList 时设置）：\n"
            "  • True（默认）：启用透明度效果，拖拽时列表项会变半透明\n"
            "  • False：禁用透明度效果，避免在对话框中出现位置偏移\n\n"
            "⚠️ 使用建议：\n"
            "  • 主界面窗口：使用默认值（True），获得最佳视觉效果\n"
            "  • 对话框环境：设置为 False，避免 QGraphicsEffect 嵌套导致的偏移\n\n"
            "📝 使用方法：\n"
            "  鼠标左键按住列表项，拖动到目标位置松开即可交换位置。\n"
            "  当拖动到滚动区域边缘时，列表会自动滚动。\n"
            "  点击「打开对话框测试」按钮查看禁用透明效果的表现。"
        )
        info_label.setWordWrap(True)
        layout.addWidget(info_label)

        # See code.
        list_title = StrongBodyLabel("任务列表（可拖拽调整顺序，带滚动区域）")
        layout.addWidget(list_title)

        # See code.
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFixedHeight(250)  # See code.
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        # See code.
        list_container = QWidget()
        list_layout = QVBoxLayout(list_container)
        list_layout.setContentsMargins(0, 0, 0, 0)
        list_layout.setSpacing(0)

        self.drag_list = DraggableList()
        self.drag_list.order_changed.connect(self._on_order_changed)
        list_layout.addWidget(self.drag_list)
        list_layout.addStretch()

        scroll_area.setWidget(list_container)
        layout.addWidget(scroll_area)

        # （10）
        self._add_sample_tasks()

        # See code.
        self.result_label = CaptionLabel("当前顺序: 已加载 10 个任务")
        self.result_label.setWordWrap(True)
        layout.addWidget(self.result_label)

        # See code.
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)

        self.add_btn = PushButton("➕ 添加新任务")
        self.add_btn.clicked.connect(self._add_new_task)
        btn_layout.addWidget(self.add_btn)

        self.reset_btn = PushButton("🔄 重置列表")
        self.reset_btn.clicked.connect(self._reset_list)
        btn_layout.addWidget(self.reset_btn)

        self.test_dialog_btn = PushButton("🔍 打开对话框测试")
        self.test_dialog_btn.clicked.connect(self._open_test_dialog)
        btn_layout.addWidget(self.test_dialog_btn)

        layout.addLayout(btn_layout)

    def _add_sample_tasks(self) -> None:
        """Add sample tasks"""
        sample_tasks = [
            TaskItem("1", "完成需求分析文档", "高"),
            TaskItem("2", "设计系统架构", "高"),
            TaskItem("3", "实现核心功能模块", "中"),
            TaskItem("4", "编写单元测试", "中"),
            TaskItem("5", "准备用户手册", "低"),
            TaskItem("6", "代码审查和重构", "高"),
            TaskItem("7", "性能优化", "中"),
            TaskItem("8", "集成测试", "高"),
            TaskItem("9", "部署上线", "高"),
            TaskItem("10", "用户培训", "低"),
        ]

        for task in sample_tasks:
            widget = TaskItemWidget(task)
            self.drag_list.add_item(task, widget)

    def _on_order_changed(self, data_list: list) -> None:
        """Update display when order changes"""
        task_count = len(data_list)
        order_text = " → ".join([f"{task.title[:4]}..." for task in data_list[:5]])
        if task_count > 5:
            order_text += f" → ... (共{task_count}项)"

        self.result_label.setText(f"✅ 当前顺序 ({task_count}项):\n{order_text}")

        # See code.
        InfoBar.success(
            title=gt(Lng.UI_K_2EBE2B9448),
            content=f"列表项位置已交换",
            orient=Qt.Orientation.Horizontal,
            isClosable=True,
            position=InfoBarPosition.TOP,
            duration=2000,
            parent=self
        )

    def _add_new_task(self) -> None:
        """Add new task"""
        task_count = self.drag_list.get_item_count()
        new_task = TaskItem(
            str(task_count + 1),
            f"新任务 {task_count + 1}",
            "中"
        )
        widget = TaskItemWidget(new_task)
        self.drag_list.add_item(new_task, widget)

        # See code.
        self._on_order_changed(self.drag_list.get_data_list())

    def _reset_list(self) -> None:
        """Reset list"""
        self.drag_list.clear()
        self._add_sample_tasks()

        # See code.
        self._on_order_changed(self.drag_list.get_data_list())

        InfoBar.info(
            title=gt(Lng.UI_K_259D9B4E01),
            content=gt(Lng.UI_K_EDE69DA8DB),
            orient=Qt.Orientation.Horizontal,
            isClosable=True,
            position=InfoBarPosition.TOP,
            duration=2000,
            parent=self
        )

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

    def _open_test_dialog(self) -> None:
        """Open test dialog"""
        dialog = NoEffectDialog(parent=self)
        result = dialog.exec()

        if result:
            InfoBar.success(
                title=gt(Lng.UI_K_0A5F226E0E),
                content=gt(Lng.UI_K_838660C039),
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )


def main() -> None:
    """Main function"""
    app = QApplication(sys.argv)
    window = DraggableListDemo()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
