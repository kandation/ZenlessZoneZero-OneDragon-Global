import shutil
from contextlib import suppress
from pathlib import Path

from packaging import version
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QIcon
from qfluentwidgets import ComboBox, FluentIcon, FluentThemeColor

from one_dragon.base.config.config_item import ConfigItem
from one_dragon.base.operation.one_dragon_env_context import OneDragonEnvContext
from one_dragon.base.web.common_downloader import CommonDownloaderParam
from one_dragon.envs.env_config import DEFAULT_ENV_PATH
from one_dragon.utils import app_utils, os_utils
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_pt
from one_dragon.utils.log_utils import log
from one_dragon_qt.widgets.setting_card.common_download_card import (
    ZipDownloaderSettingCard,
)
from one_dragon.i18n import Lng

# See code.
LAUNCHER_EXE = 'OneDragon-Launcher.exe'
LAUNCHER_BACKUP = 'OneDragon-Launcher.bak.exe'
LAUNCHER_ZIP_SUFFIX = 'Launcher.zip'

# See code.
RUNTIME_LAUNCHER_EXE = 'OneDragon-RuntimeLauncher.exe'
RUNTIME_LAUNCHER_BACKUP = 'OneDragon-RuntimeLauncher.bak.exe'
RUNTIME_LAUNCHER_ZIP_SUFFIX = 'RuntimeLauncher.zip'
RUNTIME_DIR = '.runtime'
RUNTIME_DIR_BACKUP = '.runtime.bak'


class LauncherVersionChecker(QThread):
    """
    Launcher version information checker.

    This thread fetches the current launcher version and latest version info in the background.
    After completion, emits three strings via the check_finished signal:
        (current_version, latest_stable, latest_beta)
        - current_version: current launcher version, empty string if not exist
        - latest_stable: latest stable version tag
        - latest_beta: latest beta version tag
    """
    check_finished = Signal(str, str, str)

    def __init__(self, ctx: OneDragonEnvContext, exe_name: str):
        super().__init__()
        self.ctx = ctx
        self.exe_name = exe_name

    def run(self) -> None:
        exe_path = Path(os_utils.get_work_dir()) / self.exe_name
        current_version = app_utils.get_exe_version(str(exe_path)) if exe_path.exists() else ""
        latest_stable, latest_beta = self.ctx.git_service.get_latest_tag()
        self.check_finished.emit(current_version, latest_stable, latest_beta)


class LauncherDownloadCard(ZipDownloaderSettingCard):

    def __init__(self, ctx: OneDragonEnvContext):
        self.ctx: OneDragonEnvContext = ctx
        self._launcher_type: str = 'launcher'  # 'launcher' | 'runtime'
        self.version_checker = LauncherVersionChecker(ctx, LAUNCHER_EXE)
        self.version_checker.check_finished.connect(self._on_version_check_finished)
        self.target_version = "latest"
        self.current_version: str | None = None
        self.latest_stable: str | None = None
        self.latest_beta: str | None = None

        ZipDownloaderSettingCard.__init__(
            self,
            ctx=ctx,
            icon=FluentIcon.INFO,
            title=gt(Lng.UI_K_9700BBE944),
            content=gt(Lng.UI_K_0410CB0057),
        )

        # See code.
        self.type_combo = ComboBox()
        self.type_combo.addItem(gt(Lng.UI_K_C2BDE70083), userData='launcher')
        self.type_combo.addItem(gt(Lng.UI_K_96B36061B2), userData='runtime')
        self.type_combo.currentIndexChanged.connect(self._on_type_changed)
        self.btn_layout.insertWidget(1, self.type_combo, alignment=Qt.AlignmentFlag.AlignRight)

        # ： /
        self.set_options_by_list([
            ConfigItem(Lng.UI_K_185CF70649, 'stable'),
            ConfigItem(Lng.UI_K_81C1E83E1D, 'beta')
        ])

    # ----  ----

    @property
    def _exe_name(self) -> str:
        return RUNTIME_LAUNCHER_EXE if self._launcher_type == 'runtime' else LAUNCHER_EXE

    @property
    def _backup_name(self) -> str:
        return RUNTIME_LAUNCHER_BACKUP if self._launcher_type == 'runtime' else LAUNCHER_BACKUP

    @property
    def _zip_suffix(self) -> str:
        return RUNTIME_LAUNCHER_ZIP_SUFFIX if self._launcher_type == 'runtime' else LAUNCHER_ZIP_SUFFIX

    @property
    def _is_runtime(self) -> bool:
        return self._launcher_type == 'runtime'

    def _on_type_changed(self, _index: int) -> None:
        self._launcher_type = self.type_combo.currentData()
        # ，
        old_checker = self.version_checker
        old_checker.check_finished.disconnect(self._on_version_check_finished)
        # （ exe）
        self.version_checker = LauncherVersionChecker(self.ctx, self._exe_name)
        self.version_checker.check_finished.connect(self._on_version_check_finished)
        # ，
        self.current_version = None
        self.latest_stable = None
        self.latest_beta = None
        self.check_and_update_display()

    def _get_downloader_param(self, _idx = None) -> CommonDownloaderParam:
        zip_file_name = f'{self.ctx.project_config.project_name}-{self._zip_suffix}'
        exe_path = str(Path(os_utils.get_work_dir()) / self._exe_name)

        base = (
            'latest/download'
            if self.target_version == 'latest'
            else f'download/{self.target_version}'
        )
        download_url = f'{self.ctx.project_config.github_homepage}/releases/{base}/{zip_file_name}'

        return CommonDownloaderParam(
            save_file_path=DEFAULT_ENV_PATH,
            save_file_name=zip_file_name,
            github_release_download_url=download_url,
            check_existed_list=[exe_path],
            unzip_dir_path=os_utils.get_work_dir()
        )

    def _on_version_check_finished(self, current_version: str, latest_stable: str, latest_beta: str) -> None:
        """
        Callback after version check finished (empty string indicates not exist)

        Args:
            current_version: current launcher version
            latest_stable: latest stable version tag
            latest_beta: latest beta version tag
        """
        # See code.
        self.current_version = current_version
        self.latest_stable = latest_stable
        self.latest_beta = latest_beta

        # See code.
        if self.current_version:
            with suppress(Exception):
                self.window().titleBar.setLauncherVersion(self.current_version)

        # See code.
        self._select_channel_by_version()

        # UI
        self.check_and_update_display()

    def _update_ui_by_version(self) -> None:
        """
        UI
        :return:
        """
        # See code.
        selected_channel = self.combo_box.currentData()
        if selected_channel == 'stable':
            # See code.
            self.target_version = self.latest_stable or 'latest'
        else:
            # ：，，
            self.target_version = self.latest_beta or self.latest_stable or 'latest'

        self._update_downloader_and_runner()

        # UI
        if self.current_version and self.current_version == self.target_version:
            # ：
            self._update_ui_state(
                icon=FluentIcon.INFO.icon(color=FluentThemeColor.DEFAULT_BLUE.value),
                message=f"{gt(Lng.UI_K_9D5BF2A10A)} {self.current_version}",
                button_text=gt(Lng.UI_K_9D5BF2A10A),
                button_enabled=False
            )
        elif self.current_version:
            # ：
            self._update_ui_state(
                icon=FluentIcon.INFO.icon(color=FluentThemeColor.GOLD.value),
                message=f"{gt(Lng.UI_K_F6A99887BB)} {gt(Lng.UI_K_9B601B8EFA)}: {self.current_version}; {gt(Lng.UI_K_BC15BF0B06)}: {self.target_version}",
                button_text=gt(Lng.UI_K_F26EF91424),
                button_enabled=True
            )
        else:
            # ：
            self._update_ui_state(
                icon=FluentIcon.INFO.icon(color=FluentThemeColor.RED.value),
                message=f"{gt(Lng.UI_K_F45C4E6567)} {gt(Lng.UI_K_BC15BF0B06)}: {self.target_version}",
                button_text=gt(Lng.UI_K_F26EF91424),
                button_enabled=True
            )

    def check_and_update_display(self) -> None:
        """
        Check launcher status and update display
        Override parent method to implement launcher-specific logic
        :return:
        """
        # See code.
        is_running = self.download_runner is not None and self.download_runner.isRunning()

        # See code.
        self.cancel_btn.setVisible(is_running)
        self.cancel_btn.setEnabled(is_running)

        # ，
        if is_running:
            self.download_btn.setText(gt(Lng.UI_DOWNLOADING))
            self.download_btn.setDisabled(True)
            self.combo_box.setDisabled(True)
            self.type_combo.setDisabled(True)
            return

        # See code.
        self.combo_box.setEnabled(True)
        self.type_combo.setEnabled(True)

        # See code.
        is_checking = self.version_checker.isRunning()

        # See code.
        need_check = (
            self.current_version is None  # See code.
            or self.latest_stable is None  # See code.
            or self.latest_beta is None  # See code.
        )

        # （）
        if need_check and not is_checking:
            self.version_checker.start()
            is_checking = True  # See code.

        # UI
        if is_checking or need_check:
            # ，
            self._update_ui_state(
                icon=FluentIcon.INFO,
                message=gt(Lng.UI_K_0C3F383215),
                button_text=gt(Lng.UI_K_0410CB0057),
                button_enabled=False
            )
        else:
            # ，UI
            self._update_ui_by_version()

    def _update_ui_state(
        self,
        icon: QIcon,
        message: str,
        button_text: str,
        button_enabled: bool
    ) -> None:
        """
        UI
        :param icon: 
        :param message: 
        :param button_text: 
        :param button_enabled: 
        :return:
        """
        self.iconLabel.setIcon(icon)
        self.contentLabel.setText(message)
        self.download_btn.setText(button_text)
        self.download_btn.setEnabled(button_enabled)

    def _select_channel_by_version(self) -> None:
        """
        (/)
        :return:
        """
        try:
            is_beta = (self.current_version and version.parse(self.current_version).is_prerelease)
        except Exception:
            is_beta = False

        if is_beta:
            # See code.
            self.combo_box.setCurrentIndex(1)
        else:
            # （、）
            self.combo_box.setCurrentIndex(0)

    def _on_download_click(self) -> None:
        self._swap_backup(backup=True)
        self._delete_legacy_files()
        ZipDownloaderSettingCard._on_download_click(self)

    def _swap_backup(self, backup: bool) -> None:
        """Backup or rollback launcher files."""
        work_dir = Path(os_utils.get_work_dir())
        action = '备份' if backup else '回滚'

        # exe
        exe_path = work_dir / self._exe_name
        bak_path = work_dir / self._backup_name
        src, dst = (exe_path, bak_path) if backup else (bak_path, exe_path)
        if src.exists():
            try:
                if backup and dst.exists():
                    dst.unlink()
                src.replace(dst)
                log.info(*log_pt('%(p0)s file: %(p1)s -> %(p2)s', action, src.name, dst.name))
            except Exception as e:
                log.error(*log_pt('%(p0)s file failed %(p1)s: %(p2)s', action, src.name, e))

        # .runtime
        if self._is_runtime:
            rt_path = work_dir / RUNTIME_DIR
            rt_bak = work_dir / RUNTIME_DIR_BACKUP
            src_d, dst_d = (rt_path, rt_bak) if backup else (rt_bak, rt_path)
            if src_d.exists():
                try:
                    if dst_d.exists():
                        shutil.rmtree(dst_d)
                    src_d.rename(dst_d)
                    log.info(*log_pt('%(p0)s directory: %(p1)s -> %(p2)s', action, src_d.name, dst_d.name))
                except Exception as e:
                    log.error(*log_pt('%(p0)s directory failed %(p1)s: %(p2)s', action, src_d.name, e))

    def _delete_legacy_files(self) -> None:
        """
        Delete legacy files from old versions
        :return:
        """
        work_dir = os_utils.get_work_dir()
        legacy_files = [
            'OneDragon Installer.exe',
            'OneDragon Launcher.exe',
            'OneDragon Scheduler.exe'
        ]

        for legacy_file in legacy_files:
            legacy_path = Path(work_dir) / legacy_file
            if legacy_path.exists():
                try:
                    legacy_path.unlink()
                    log.info(*log_pt('Delete old version residual file: %(p0)s', legacy_file))
                except Exception as e:
                    log.error(*log_pt('Delete old version residual file failed %(p0)s: %(p1)s', legacy_file, e))

    def _cleanup_backup(self) -> None:
        """Delete backup launcher files (and .runtime.bak directory for integrated launcher)."""
        work_dir = Path(os_utils.get_work_dir())

        bak_path = work_dir / self._backup_name
        if bak_path.exists():
            try:
                bak_path.unlink()
                log.info(*log_pt('Delete backup file: %(p0)s', self._backup_name))
            except Exception as e:
                log.error(*log_pt('Delete backup file failed %(p0)s: %(p1)s', self._backup_name, e))

        if self._is_runtime:
            rt_bak = work_dir / RUNTIME_DIR_BACKUP
            if rt_bak.exists():
                try:
                    shutil.rmtree(rt_bak)
                    log.info(*log_pt('Delete backup directory: %(p0)s', RUNTIME_DIR_BACKUP))
                except Exception as e:
                    log.error(*log_pt('Delete backup directory failed %(p0)s: %(p1)s', RUNTIME_DIR_BACKUP, e))

    def _on_download_finish(self, success: bool, message: str) -> None:
        """After download completes, handle backup: delete on success, rollback on failure."""
        if success:
            self._cleanup_backup()

            if not self.version_checker.isRunning():
                self.version_checker.start()
        else:
            self._swap_backup(backup=False)

        ZipDownloaderSettingCard._on_download_finish(self, success, message)
