from PySide6.QtCore import Signal
from PySide6.QtGui import QIcon, Qt
from PySide6.QtWidgets import QStackedWidget, QVBoxLayout, QWidget
from qfluentwidgets import FluentIconBase, Pivot, qrouter

from one_dragon_qt.widgets.base_interface import BaseInterface
from one_dragon_qt.widgets.page_stack_wrapper import PageStackWrapper


class PivotNavigatorInterface(BaseInterface):

    # ：True=, False=
    secondary_state_changed = Signal(bool)

    def __init__(self,
                 object_name: str, nav_text_cn: str, nav_icon: FluentIconBase | QIcon | str,
                 parent=None,
                 ):
        BaseInterface.__init__(self, object_name=object_name, parent=parent,
                               nav_text_cn=nav_text_cn, nav_icon=nav_icon)

        self.v_box_layout = QVBoxLayout(self)
        self.v_box_layout.setSpacing(0)
        self.v_box_layout.setContentsMargins(0, 0, 0, 0)

        self.pivot = Pivot(self)
        self.stacked_widget = QStackedWidget(self)
        self._last_stack_idx: int = 0
        self._page_wrappers: dict[str, PageStackWrapper] = {}

        self.v_box_layout.addWidget(self.pivot, 0, Qt.AlignmentFlag.AlignLeft)
        self.v_box_layout.addWidget(self.stacked_widget)

        self.create_sub_interface()
        qrouter.setDefaultRouteKey(self.stacked_widget, self.stacked_widget.currentWidget().objectName())
        self.stacked_widget.currentChanged.connect(self.on_current_index_changed)

    def add_sub_interface(self, sub_interface: BaseInterface,
                          enable_page_stack: bool = False) -> None:
        if enable_page_stack:
            wrapper = PageStackWrapper(sub_interface, self.stacked_widget)
            self._page_wrappers[sub_interface.objectName()] = wrapper
            actual_widget = wrapper
        else:
            actual_widget = sub_interface

        self.stacked_widget.addWidget(actual_widget)

        self.pivot.addItem(
            routeKey=sub_interface.objectName(),
            text=sub_interface.nav_text,
            onClick=lambda _checked=False, w=actual_widget: self.stacked_widget.setCurrentWidget(w),
        )

        if self.stacked_widget.currentWidget() is None:
            self.stacked_widget.setCurrentWidget(actual_widget)
        if self.pivot.currentItem() is None:
            self.pivot.setCurrentItem(sub_interface.objectName())

    def create_sub_interface(self):
        """
        Create sub-pages below.
        :return:
        """
        pass

    def on_current_index_changed(self, index: int) -> None:
        if index != self._last_stack_idx:
            last_widget = self.stacked_widget.widget(self._last_stack_idx)
            if isinstance(last_widget, PageStackWrapper | BaseInterface):
                last_widget.on_interface_hidden()
            self._last_stack_idx = index

        current_widget = self.stacked_widget.widget(index)
        self.pivot.setCurrentItem(current_widget.objectName())
        qrouter.push(self.stacked_widget, current_widget.objectName())

        # See code.
        if isinstance(current_widget, PageStackWrapper):
            self.secondary_state_changed.emit(current_widget.is_secondary_shown)
        else:
            self.secondary_state_changed.emit(False)

        if isinstance(current_widget, PageStackWrapper | BaseInterface):
            current_widget.on_interface_shown()

    def on_interface_shown(self) -> None:
        """Initialize when child interface is shown"""
        current_widget = self.stacked_widget.currentWidget()
        if isinstance(current_widget, PageStackWrapper | BaseInterface):
            current_widget.on_interface_shown()

    def on_interface_hidden(self) -> None:
        """Callback when child interface is hidden"""
        current_widget = self.stacked_widget.currentWidget()
        if isinstance(current_widget, PageStackWrapper | BaseInterface):
            current_widget.on_interface_hidden()

    def push_setting_interface(
        self,
        title: str,
        content: QWidget,
        target_wrapper: PageStackWrapper | None = None,
    ) -> None:
        """Push a secondary settings interface into a PageStackWrapper."""
        wrapper = target_wrapper
        if wrapper is None:
            current_widget = self.stacked_widget.currentWidget()
            if isinstance(current_widget, PageStackWrapper):
                wrapper = current_widget
        if wrapper is not None:
            wrapper.push_setting(title, content)
            self.secondary_state_changed.emit(True)

    def pop_setting_interface(self) -> None:
        """Reset any PageStackWrapper on this pivot that is showing secondary settings."""
        popped = False
        for index in range(self.stacked_widget.count()):
            widget = self.stacked_widget.widget(index)
            if isinstance(widget, PageStackWrapper) and widget.is_secondary_shown:
                widget.reset_to_root()
                popped = True
        if popped:
            self.secondary_state_changed.emit(False)

    def has_secondary_setting(self) -> bool:
        for index in range(self.stacked_widget.count()):
            widget = self.stacked_widget.widget(index)
            if isinstance(widget, PageStackWrapper) and widget.is_secondary_shown:
                return True
        return False
