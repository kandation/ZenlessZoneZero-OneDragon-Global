from one_dragon.base.operation.one_dragon_env_context import OneDragonEnvContext
from one_dragon_qt.app.installer import InstallerWindowBase
from one_dragon_qt.view.installer_interface import InstallerInterface
from one_dragon_qt.view.source_config_interface import SourceConfigInterface
from zzz_od.gui.view.installer.gamepad_install_card import GamepadInstallCard


class ZInstallerWindow(InstallerWindowBase):

    def __init__(self, ctx: OneDragonEnvContext, win_title: str, parent=None):
        InstallerWindowBase.__init__(
            self,
            ctx=ctx,
            win_title=win_title,
            parent=parent,
            app_icon='logo.ico'
        )

        # See code.
        self.navigationInterface.setVisible(False)

        # See code.
        self._adjust_title_bar_position()

    def _adjust_title_bar_position(self):
        """Adjust title bar position to left"""
        self.titleBar.move(0, 0)
        self.titleBar.resize(self.width(), self.titleBar.height())

    def resizeEvent(self, event):
        """Override window resize event"""
        InstallerWindowBase.resizeEvent(self, event)
        self._adjust_title_bar_position()

    def create_sub_interface(self):
        # See code.
        self.source_config_interface = SourceConfigInterface(self.ctx, parent=self)
        self.source_config_interface.finished.connect(self._on_source_config_finished)
        self.add_sub_interface(self.source_config_interface)

        # See code.
        extend_install_cards = [GamepadInstallCard(self.ctx)]
        self.main_installer_interface = InstallerInterface(self.ctx, parent=self,
                                                           extra_install_cards=extend_install_cards)
        self.add_sub_interface(self.main_installer_interface)

        # See code.
        self.stackedWidget.setCurrentWidget(self.source_config_interface)

    def _on_source_config_finished(self, success: bool):
        """Switch to main installation interface after mirror source configuration complete"""
        if success:
            self.stackedWidget.setCurrentWidget(self.main_installer_interface)
