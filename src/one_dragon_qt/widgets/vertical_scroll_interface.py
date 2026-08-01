from PySide6.QtGui import QIcon, Qt
from PySide6.QtWidgets import QVBoxLayout, QWidget
from qfluentwidgets import FluentIconBase, SingleDirectionScrollArea

from one_dragon_qt.widgets.base_interface import BaseInterface


class VerticalScrollInterface(BaseInterface):

    def __init__(self, content_widget: QWidget | None, object_name: str,
                 nav_text_cn: str, nav_icon: FluentIconBase | QIcon | str = '',
                 parent=None):
        """
        :param content_widget: 
        :param object_name: 
        :param nav_text_cn: 
        :param nav_icon: 
        :param parent:
        """
        BaseInterface.__init__(self, object_name=object_name, parent=parent,
                               nav_text_cn=nav_text_cn, nav_icon=nav_icon)

        self._param_content_widget: QWidget | None = content_widget
        self._init: bool = False  # See code.

    def on_interface_shown(self) -> None:
        """
        Initialize when sub-interface is shown
        :return:
        """
        BaseInterface.on_interface_shown(self)

        self._init_layout()

    def _init_layout(self) -> None:
        """
        Initialize layout
        :return:
        """
        if self._init:
            return

        # ，0（11px）
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 11, 0, 0)
        main_layout.setSpacing(0)

        content_widget = self._param_content_widget
        if content_widget is None:
            content_widget = self.get_content_widget()

        top_widget = self.get_fixed_top_widget()
        if top_widget is not None:
            top_wrapper = QWidget(self)
            top_wrapper.setStyleSheet("QWidget { background-color: transparent; }")
            top_wrapper_layout = QVBoxLayout(top_wrapper)
            top_wrapper_layout.setContentsMargins(11, 0, 11, 0)
            top_wrapper_layout.setSpacing(0)
            top_wrapper_layout.addWidget(top_widget)
            main_layout.addWidget(top_wrapper, stretch=0)

        scroll_area = SingleDirectionScrollArea(orient=Qt.Orientation.Vertical)
        scroll_area.setViewportMargins(11, 0, 11, 0)
        main_layout.addWidget(scroll_area, stretch=1)

        # ，
        wrapper = QWidget()
        wrapper.setStyleSheet("QWidget { background-color: transparent; }")
        wrapper_layout = QVBoxLayout(wrapper)
        wrapper_layout.setContentsMargins(0, 0, 0, 11)
        wrapper_layout.setSpacing(0)
        content_widget.setStyleSheet("QWidget { background-color: transparent; }")
        wrapper_layout.addWidget(content_widget)

        scroll_area.setWidget(wrapper)
        scroll_area.setWidgetResizable(True)
        scroll_area.setStyleSheet("QScrollArea { background-color: transparent; border: none; }")

        self._init = True

    def get_content_widget(self) -> QWidget:
        """
        Content widget inside the sub-interface, to be implemented by subclasses
        :return:
        """
        raise NotImplementedError

    def get_fixed_top_widget(self) -> QWidget | None:
        """
        Return the top widget fixed above the scroll area.

        Subclasses can override this method to implement a layout with fixed top and scrollable content.
        By default, the fixed top area is not displayed.
        """
        return None
