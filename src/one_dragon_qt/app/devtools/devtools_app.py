import sys
from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication
from qfluentwidgets import Theme, setTheme

from one_dragon.base.operation.one_dragon_context import OneDragonContext
from one_dragon.utils.i18_utils import gt
from one_dragon_qt.app.devtools.image_processing_interface import (
    ImageProcessingInterface,
)
from one_dragon_qt.services.styles_manager import OdQtStyleSheet
from one_dragon_qt.windows.app_window_base import AppWindowBase
from one_dragon.i18n import Lng


class DevtoolsAppWindow(AppWindowBase):
    """Development tools main window"""

    def __init__(self, ctx: OneDragonContext, parent=None):
        """Initialize development tools main window"""
        self.ctx: OneDragonContext = ctx
        AppWindowBase.__init__(
            self,
            win_title=gt(Lng.UI_K_2C509530BF),
            project_config=ctx.project_config,
            app_icon="logo.ico",
            parent=parent,
        )

    def init_window(self):
        """Initialize window"""
        self.resize(1200, 800)

        # See code.
        screen = QApplication.primaryScreen()
        geometry = screen.availableGeometry()
        w, h = geometry.width(), geometry.height()
        self.move(w // 2 - self.width() // 2, h // 2 - self.height() // 2)

        # ID
        self.setObjectName("DevtoolsWindow")
        self.navigationInterface.setObjectName("NavigationInterface")
        self.stackedWidget.setObjectName("StackedWidget")
        self.titleBar.setObjectName("TitleBar")

        # See code.
        self.hBoxLayout.setContentsMargins(0, 0, 0, 0)
        self.navigationInterface.setContentsMargins(0, 0, 0, 0)

        # See code.
        OdQtStyleSheet.NAVIGATION_INTERFACE.apply(self.navigationInterface)
        OdQtStyleSheet.STACKED_WIDGET.apply(self.stackedWidget)
        OdQtStyleSheet.AREA_WIDGET.apply(self.areaWidget)
        OdQtStyleSheet.TITLE_BAR.apply(self.titleBar)

    def create_sub_interface(self):
        """Create and add each sub-interface"""

        # See code.
        self.add_sub_interface(ImageProcessingInterface(self.ctx, parent=self))


def create_devtools_app(ctx: Optional[OneDragonContext] = None):
    """Create development tools application"""
    if ctx is None:
        # ，
        from one_dragon.base.operation.one_dragon_context import OneDragonContext
        ctx = OneDragonContext()
        ctx.init_by_config()

    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)

    app.setAttribute(Qt.ApplicationAttribute.AA_DontCreateNativeWidgetSiblings)

    # See code.
    if hasattr(ctx, 'custom_config') and hasattr(ctx.custom_config, 'theme'):
        setTheme(Theme[ctx.custom_config.theme.upper()])
    else:
        setTheme(Theme.AUTO)

    # See code.
    window = DevtoolsAppWindow(ctx)
    window.show()
    window.activateWindow()

    return app, window


if __name__ == "__main__":
    app, window = create_devtools_app()

    # See code.
    sys.exit(app.exec())
