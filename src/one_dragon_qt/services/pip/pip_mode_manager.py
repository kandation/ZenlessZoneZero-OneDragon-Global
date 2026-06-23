from __future__ import annotations

from cv2.typing import MatLike
from PySide6.QtCore import QTimer

from one_dragon.base.controller.pc_controller_base import PcControllerBase
from one_dragon.base.controller.pc_screenshot.pc_screenshot_controller import (
    PcScreenshotController,
)
from one_dragon.base.operation.one_dragon_context import OneDragonContext
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log
from one_dragon_qt.services.pip.pip_capture_worker import PipCaptureWorker
from one_dragon_qt.widgets.pip_window import PipWindow


class PipModeManager:
    """
    Picture-in-picture mode manager

    When enabled, polls the game window state:
    - Game switches to background -> automatically show PiP and resume capture
    - Game switches to foreground -> automatically hide PiP and pause capture
    - PiP is clicked -> bring game to foreground
    - PiP is closed via right-click -> hide and pause capture, reset when game next comes to foreground
    """

    POLL_INTERVAL_MS: int = 200

    def __init__(self, ctx: OneDragonContext) -> None:
        self.ctx = ctx
        self._controller: PcControllerBase | None = None
        self._pip_window: PipWindow | None = None
        self._worker: PipCaptureWorker | None = None
        self._screenshot_ctrl: PcScreenshotController | None = None
        self._poll_timer = QTimer()
        self._poll_timer.timeout.connect(self._on_poll)
        self._active: bool = False
        self._dismissed: bool = False

    @property
    def is_active(self) -> bool:
        return self._active

    def start(self) -> bool:
        """Starts the picture-in-picture mode. Enters polling wait even if the game has not started yet."""
        if self._active:
            return True

        if self.ctx.controller is None:
            self.ctx.init_controller()

        self._active = True
        self._poll_timer.start(self.POLL_INTERVAL_MS)
        return True

    def pause(self) -> None:
        """Pauses polling and capture, retains resources. Can be resumed via resume."""
        self._poll_timer.stop()
        if self._worker is not None:
            self._worker.pause()
        if self._pip_window is not None:
            self._pip_window.hide()

    def resume(self) -> None:
        """Resumes polling."""
        if self._active:
            self._poll_timer.start(self.POLL_INTERVAL_MS)

    def stop(self) -> None:
        """Stops the picture-in-picture mode, releases all resources."""
        self._active = False
        self._poll_timer.stop()
        self._release_resources()

    def _release_resources(self) -> None:
        """Releases capture/worker/window resources without changing the _active state."""
        if self._worker is not None:
            self._worker.stop()
            if self._pip_window is not None:
                self._worker.frame_ready.disconnect(self._pip_window.on_frame_ready)
            self._worker = None
        if self._pip_window is not None:
            self._pip_window.closed.disconnect(self._on_pip_closed)
            self._pip_window.clicked.disconnect(self._on_pip_clicked)
            self._pip_window.hide()
            self._pip_window.deleteLater()
            self._pip_window = None
        if self._screenshot_ctrl is not None:
            self._screenshot_ctrl.cleanup()
            self._screenshot_ctrl = None
        self._controller = None

    def _on_poll(self) -> None:
        """
        Polls the foreground state of the game window.

        Three phases:
        1. Wait for controller to appear (when game is not started)
        2. Wait for game window to be ready and initialize capture controller
        3. Foreground/background switching logic
        """
        try:
            self._do_poll()
        except Exception:
            log.error(*log_nt('Picture-in-picture polling exception'), exc_info=True)

    def _do_poll(self) -> None:
        controller = self.ctx.controller

        # 1: controller ，
        if controller is None:
            return

        # controller ，
        if self._controller is not None and self._controller is not controller:
            self._release_resources()

        # 2:  controller
        if self._controller is None:
            if not controller.is_game_window_ready:
                return
            self._controller = controller
            self._screenshot_ctrl = self._create_screenshot_controller()
            if self._screenshot_ctrl is None:
                self._controller = None
                return

        game_win = self._controller.game_win
        if not game_win.is_win_valid:
            return

        # 3: /
        if game_win.is_win_active:
            self._dismissed = False
            if self._pip_window is not None and self._pip_window.isVisible():
                if self._worker is not None:
                    self._worker.pause()
                self._pip_window.hide()
        else:
            if self._dismissed:
                return
            if self._pip_window is None:
                self._pip_window, self._worker = self._create_pip_and_worker()
            if self._pip_window is not None and not self._pip_window.isVisible():
                if self._worker is not None:
                    self._worker.resume()
                self._pip_window.show()

    def _create_screenshot_controller(self) -> PcScreenshotController | None:
        c = self._controller
        ctrl = PcScreenshotController(c.game_win, c.standard_width, c.standard_height)
        if ctrl.init_screenshot(c.screenshot_method) is None:
            log.warning(*log_nt('Picture-in-picture screenshotter initialization failed'))
            return None
        return ctrl

    def _create_pip_and_worker(self) -> tuple[PipWindow | None, PipCaptureWorker | None]:
        """Creates the picture-in-picture window and capture thread."""
        if self._screenshot_ctrl is None:
            return None, None

        screenshot_ctrl = self._screenshot_ctrl
        game_win = self._controller.game_win

        def capture() -> MatLike | None:
            if game_win.win_rect is None:
                return None
            return screenshot_ctrl.get_screenshot(resize=False)

        pip = PipWindow(self.ctx.pip_config)
        worker = PipCaptureWorker(capture)
        worker.frame_ready.connect(pip.on_frame_ready)
        worker.start()

        pip.clicked.connect(self._on_pip_clicked)
        pip.closed.connect(self._on_pip_closed)
        return pip, worker

    def _on_pip_clicked(self) -> None:
        self._controller.game_win.active()

    def _on_pip_closed(self) -> None:
        """User right-clicks to close the picture-in-picture window, pauses screenshot and waits for the game to switch to foreground before resetting."""
        self._dismissed = True
        if self._worker is not None:
            self._worker.pause()
