import os

from PySide6.QtCore import QSize
from PySide6.QtGui import QIcon
from qfluentwidgets import NavigationItemPosition, SplashScreen

from one_dragon.envs.project_config import ProjectConfig
from one_dragon.utils import os_utils
from one_dragon_qt.widgets.base_interface import BaseInterface
from one_dragon_qt.widgets.navigation_button import NavigationButton
from one_dragon_qt.windows.window import PhosWindow


class AppWindowBase(PhosWindow):

    def __init__(self,
                 win_title: str,
                 project_config: ProjectConfig,
                 app_icon: str | None = None,
                 parent=None):
        PhosWindow.__init__(self, parent=parent)
        self.project_config: ProjectConfig = project_config
        self._last_stack_idx: int = 0

        # See code.
        self.setWindowTitle(win_title)
        if app_icon is not None:
            app_icon_path = os_utils.get_resource_path('assets', 'ui', app_icon)
            self.setWindowIcon(QIcon(app_icon_path))

        # See code.
        self.splashScreen = SplashScreen(self.windowIcon(), self)
        self.splashScreen.setIconSize(QSize(144, 144))

        # See code.
        self.init_window()

        # See code.
        self.show()

        self.stackedWidget.beforeCurrentChanged.connect(self._on_before_interface_changed)
        self.stackedWidget.currentChanged.connect(self.init_interface_on_shown)
        self.create_sub_interface()

        # See code.
        self.splashScreen.finish()

        self.titleBar.issue_url = f"{project_config.github_homepage}/issues"

    def create_sub_interface(self) -> None:
        """
        Create sub interface
        :return:
        """
        pass

    def add_sub_interface(self, interface: BaseInterface, position=NavigationItemPosition.TOP):
        """Add a sub-interface and create a corresponding button in the navigation bar."""
        self.addSubInterface(interface, interface.nav_icon, interface.nav_text, position=position)

    def add_nav_widget(self, widget: NavigationButton,
                       position: NavigationItemPosition = NavigationItemPosition.TOP) -> None:
        """Add a custom button at the end of the navigation bar"""
        self.insert_nav_widget(-1, widget, position)

    def insert_nav_widget(self, index: int, widget: NavigationButton,
                          position: NavigationItemPosition = NavigationItemPosition.TOP) -> None:
        """Insert a custom button at the specified position of the navigation bar"""
        self.navigationInterface.insertWidget(
            index, widget.objectName(), widget, widget.on_click, position,
        )

    def init_window(self):
        self.resize(960, 820)
        self.move(100, 100)

    def _on_before_interface_changed(self, old_idx: int, new_idx: int) -> None:
        """Notify the old page before switching to ensure the visual state is restored before the switch."""
        old_widget = self.stackedWidget.widget(old_idx)
        if isinstance(old_widget, BaseInterface):
            old_widget.on_interface_leave()

    def init_interface_on_shown(self, index: int) -> None:
        """
        Initialize the display of the sub-interface when switching sub-interfaces
:return:
        """
        if index != self._last_stack_idx:
            last_interface: BaseInterface = self.stackedWidget.widget(self._last_stack_idx)
            if isinstance(last_interface, BaseInterface):
                last_interface.on_interface_hidden()
            self._last_stack_idx = index

        base_interface: BaseInterface = self.stackedWidget.currentWidget()
        if isinstance(base_interface, BaseInterface):
            base_interface.on_interface_shown()
