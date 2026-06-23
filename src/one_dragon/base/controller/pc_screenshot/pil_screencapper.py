import numpy as np
from cv2.typing import MatLike
from pyautogui import screenshot as pyautogui_screenshot

from one_dragon.base.controller.pc_screenshot.screencapper_base import ScreencapperBase
from one_dragon.base.geometry.rectangle import Rect


class PilScreencapper(ScreencapperBase):
    """PIL (pyautogui)"""

    def init(self) -> bool:
        """
        PIL 

        PIL 

        Returns:
             True
        """
        return True

    def capture(self, rect: Rect, independent: bool = False) -> MatLike | None:
        """
        Take a screenshot using PIL.

        Args:
            rect: Screenshot region
            independent: Whether to take an independent screenshot

        Returns:
            Screenshot array, or None if failed
        """
        try:
            img = pyautogui_screenshot(region=(rect.x1, rect.y1, rect.width, rect.height))
            screenshot = np.array(img)
        except Exception:
            return None

        return screenshot

    def cleanup(self):
        """PIL"""
        pass
