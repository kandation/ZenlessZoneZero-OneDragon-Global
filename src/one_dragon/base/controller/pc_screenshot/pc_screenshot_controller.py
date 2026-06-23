import cv2
from cv2.typing import MatLike

from one_dragon.base.controller.pc_game_window import PcGameWindow
from one_dragon.base.controller.pc_screenshot.bitblt_screencapper import (
    BitBltScreencapper,
)
from one_dragon.base.controller.pc_screenshot.mss_screencapper import MssScreencapper
from one_dragon.base.controller.pc_screenshot.pil_screencapper import PilScreencapper
from one_dragon.base.controller.pc_screenshot.print_window_screencapper import (
    PrintWindowScreencapper,
)
from one_dragon.base.controller.pc_screenshot.screencapper_base import ScreencapperBase
from one_dragon.base.geometry.rectangle import Rect
from one_dragon.envs.env_config import ScreenshotMethodEnum
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log


class PcScreenshotController:
    """
    Screenshot controller
    Uses strategy pattern to manage different screenshot methods
    """

    def __init__(
        self, game_win: PcGameWindow, standard_width: int, standard_height: int
    ):
        self.game_win: PcGameWindow = game_win
        self.standard_width: int = standard_width
        self.standard_height: int = standard_height

        self.strategies: dict[str, ScreencapperBase] = {
            ScreenshotMethodEnum.PRINT_WINDOW.value.value: PrintWindowScreencapper(game_win, standard_width, standard_height),
            ScreenshotMethodEnum.BITBLT.value.value: BitBltScreencapper(game_win, standard_width, standard_height),
            ScreenshotMethodEnum.MSS.value.value: MssScreencapper(game_win, standard_width, standard_height),
            ScreenshotMethodEnum.PIL.value.value: PilScreencapper(game_win, standard_width, standard_height),
        }
        self.active_strategy_name: str | None = None

    def get_screenshot(self, independent: bool = False, resize: bool = True) -> MatLike | None:
        """
        Take a screenshot using the initialized method.

        Args:
            independent: Whether to take an independent screenshot (no initialization, use a temporary screencapper)
            resize: Whether to resize to standard resolution

        Returns:
            Screenshot array, or None if failed
        """
        if not self.active_strategy_name and not independent:
            log.error(*log_nt('Screenshot method not initialized, call init_screenshot() first'))
            return None

        rect: Rect = self.game_win.win_rect
        if rect is None or rect.width <= 0 or rect.height <= 0:
            return None

        if independent:
            # ，，
            methods_to_try_names = self._get_method_priority_list(ScreenshotMethodEnum.AUTO.value.value)
        else:
            # See code.
            methods_to_try_names = self._get_method_priority_list(self.active_strategy_name)

        for method_name in methods_to_try_names:
            try:
                strategy = self.strategies.get(method_name)
                if not strategy:
                    continue

                result = strategy.capture(rect, independent)
                if result is None:
                    continue

                if not independent and self.active_strategy_name != method_name:
                    self.active_strategy_name = method_name

                if resize and self.game_win.is_win_scale:
                    result = cv2.resize(result, (self.standard_width, self.standard_height))

                return result

            except Exception:
                continue
        return None

    def init_screenshot(self, method: str) -> str | None:
        """
        Initialize the screenshot method with fallback.

        Args:
            method: Preferred screenshot method

        Returns:
            The name of the successfully initialized method, or None if all fail
        """
        # ，
        if (
            self.active_strategy_name is not None
            and method != ScreenshotMethodEnum.AUTO.value.value
            and method == self.active_strategy_name
        ):
            return self.active_strategy_name

        self.cleanup_resources()

        methods_to_try = self._get_method_priority_list(method)

        for attempt_method in methods_to_try:
            strategy = self.strategies.get(attempt_method)
            if strategy and strategy.init():
                self.active_strategy_name = attempt_method
                return attempt_method

        self.active_strategy_name = None
        return None

    def cleanup_resources(self):
        """Clean up resources of all screenshot strategies"""
        for strategy in self.strategies.values():
            strategy.cleanup()
        self.active_strategy_name = None

    def cleanup(self):
        """Clean up resources"""
        self.cleanup_resources()

    def _get_method_priority_list(self, method: str) -> list:
        """
        Get the priority list of screenshot methods.

        Args:
            method: Preferred method

        Returns:
            List of method names sorted by priority
        """
        default_priority = [
            ScreenshotMethodEnum.PRINT_WINDOW.value.value,
            ScreenshotMethodEnum.BITBLT.value.value,
            ScreenshotMethodEnum.MSS.value.value,
            ScreenshotMethodEnum.PIL.value.value,
        ]

        if method == ScreenshotMethodEnum.AUTO.value.value or method not in self.strategies:
            return default_priority.copy()

        priority_list = [method]

        for m in default_priority:
            if m not in priority_list:
                priority_list.append(m)

        return priority_list
