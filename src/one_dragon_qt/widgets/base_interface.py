from PySide6.QtGui import QIcon, Qt
from PySide6.QtWidgets import QWidget
from qfluentwidgets import FluentIconBase, InfoBar, InfoBarIcon, InfoBarPosition

from one_dragon.utils.i18_utils import gt


class BaseInterface(QWidget):

    def __init__(self,
                 object_name: str,
                 nav_text_cn: str,
                 nav_icon: FluentIconBase | QIcon | str,
                 parent=None):
        """
        :param object_name: 
        :param nav_text_cn: 
        :param nav_icon:
        """
        QWidget.__init__(self, parent=parent)
        self.nav_text: str = gt(nav_text_cn)
        self.nav_icon: FluentIconBase | QIcon | str = nav_icon
        self.setObjectName(object_name)

    def on_interface_leave(self) -> None:
        """
        Called before visual switching, to restore margin/title bar and other visual states that must be synchronized
        :return:
        """
        pass

    def on_interface_shown(self) -> None:
        """
        Initialize when sub-interface is shown
        :return:
        """
        pass

    def on_interface_hidden(self) -> None:
        """
        Callback when a child interface is hidden
        :return:
        """
        pass

    def show_info_bar(
            self,
            title: str,
            content: str,
            icon: InfoBarIcon = InfoBarIcon.INFORMATION,
            orient: Qt.Orientation = Qt.Orientation.Horizontal,
            is_closable: bool = True,
            duration: int = 1000,
            position: InfoBarPosition = InfoBarPosition.TOP_RIGHT,
            parent=None,
    ):
        """
        Args:
            title: 
            content: 
            icon: 
            orient: 
            is_closable: 
            duration:  ms
            position: 
            parent:
        """
        return InfoBar.new(
            icon=icon,
            title=title,
            content=content,
            orient=orient,
            isClosable=is_closable,
            duration=duration,
            position=position,
            parent=self if parent is None else parent,
        )
