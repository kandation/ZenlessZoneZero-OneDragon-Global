import cv2
import numpy as np
from cv2.typing import MatLike
from mss.base import MSSBase

from one_dragon.base.controller.pc_game_window import PcGameWindow
from one_dragon.base.controller.pc_screenshot.screencapper_base import ScreencapperBase
from one_dragon.base.geometry.rectangle import Rect


class MssScreencapper(ScreencapperBase):
    """Strategy for capturing using MSS"""

    def __init__(self, game_win: PcGameWindow, standard_width: int, standard_height: int):
        ScreencapperBase.__init__(self, game_win, standard_width, standard_height)
        self.mss_instance: MSSBase | None = None

    def init(self) -> bool:
        """
        MSS 

        Returns:
        """
        self.cleanup()
        try:
            from mss import mss
            self.mss_instance = mss()
            return True
        except Exception:
            return False

    def capture(self, rect: Rect, independent: bool = False) -> MatLike | None:
        """
        Take a screenshot. Scale if the resolution differs from the default.

        Args:
            rect: Screenshot region
            independent: Whether to take an independent screenshot

        Returns:
            Screenshot array, or None if failed
        """
        monitor = {"top": rect.y1, "left": rect.x1, "width": rect.width, "height": rect.height}

        try:
            if independent:
                from mss import mss
                with mss() as mss_instance:
                    screenshot = cv2.cvtColor(np.array(mss_instance.grab(monitor)), cv2.COLOR_BGRA2RGB)
            else:
                if self.mss_instance is None:
                    if not self.init():
                        return None
                screenshot = cv2.cvtColor(np.array(self.mss_instance.grab(monitor)), cv2.COLOR_BGRA2RGB)
        except Exception:
            if not independent:
                if self.init():  # See code.
                    try:
                        screenshot = cv2.cvtColor(np.array(self.mss_instance.grab(monitor)), cv2.COLOR_BGRA2RGB)
                    except Exception:
                        return None
                else:
                    return None
            else:
                return None

        return screenshot

    def cleanup(self):
        """MSS"""
        if self.mss_instance is not None:
            try:
                self.mss_instance.close()
            except Exception:
                pass
            finally:
                self.mss_instance = None
