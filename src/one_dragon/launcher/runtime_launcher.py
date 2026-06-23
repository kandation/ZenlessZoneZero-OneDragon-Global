import ctypes
import importlib
import sys

from one_dragon.launcher.exe_launcher import ExeLauncher
from one_dragon.i18n import Lng
from one_dragon.utils.log_i18n import log_pt
from one_dragon.utils.log_utils import log


class RuntimeLauncher(ExeLauncher):
    """
    Integrated launcher base class

    Launcher that embeds Python runtime into the application directory.
    Provides common features such as code synchronization and console hiding.
    """

    def __init__(self, description: str, version: str) -> None:
        ExeLauncher.__init__(self, description, version)

    def _sync_code(self) -> None:
        """Sync code: clone on first run, auto-update on subsequent runs"""
        pre_modules = set(sys.modules)

        from one_dragon.envs.env_config import EnvConfig
        from one_dragon.envs.git_service import GitService
        from one_dragon.envs.project_config import ProjectConfig
        from one_dragon.utils.i18_utils import gt

        env_config = EnvConfig()
        git_service = GitService(ProjectConfig(), env_config)
        first_run = not git_service.check_repo_exists()

        if not first_run and not env_config.auto_update_code:
            log.info(gt(Lng.UI_K_BE0E8EDB81))
            return

        log.info(gt(Lng.UI_K_F8410135A6) if first_run else gt(Lng.UI_K_0A846F5305))
        success, msg = git_service.fetch_latest_code()

        if success:
            log.info(gt(Lng.UI_K_69A3551AF3) if first_run else gt(Lng.UI_K_54343D5DA0))  # ，
            for name in set(sys.modules) - pre_modules:
                del sys.modules[name]
            importlib.invalidate_caches()
        elif first_run:
            log.info(*log_pt('%(p0)s: %(p1)s', gt(Lng.UI_K_AF0A77F431), msg))
            sys.exit(1)
        else:
            log.info(*log_pt('%(p0)s: %(p1)s', gt(Lng.UI_K_573C7A0C10), msg))

    @staticmethod
    def _hide_console() -> None:
        """Hide console window, used for GUI mode"""
        hwnd = ctypes.windll.kernel32.GetConsoleWindow()
        if hwnd:
            ctypes.windll.user32.ShowWindow(hwnd, 0)  # SW_HIDE

    @staticmethod
    def _show_fatal_error(error_info: str) -> None:
        """Show fatal error dialog and exit"""
        ctypes.windll.user32.MessageBoxW(
            None,
            f"启动失败，报错信息如下:\n{error_info}",
            "OneDragon 集成启动器",
            0x10,  # MB_ICONERROR
        )
        sys.exit(1)

    def run_onedragon_mode(self, launch_args: list[str]) -> None:
        try:
            self._sync_code()
            self._do_run_onedragon(launch_args)
        except Exception:
            import traceback
            self._show_fatal_error(traceback.format_exc())

    def run_gui_mode(self) -> None:
        try:
            self._sync_code()
            self._hide_console()
            self._do_run_gui()
        except Exception:
            import traceback
            self._show_fatal_error(traceback.format_exc())

    def _do_run_onedragon(self, launch_args: list[str]) -> None:
        """Run OneDragon mode, subclass implementation"""
        pass

    def _do_run_gui(self) -> None:
        """Run GUI mode, subclass implementation"""
        pass
