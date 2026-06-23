import ctypes

from cv2.typing import MatLike

from one_dragon.base.controller.pc_screenshot.gdi_screencapper_base import (
    GdiCaptureContext,
    GdiScreencapperBase,
)
from one_dragon.base.geometry.rectangle import Rect

# WinAPI / GDI constants
PW_CLIENTONLY = 0x00000001
PW_RENDERFULLCONTENT = 0x00000002
PW_FLAGS = PW_CLIENTONLY | PW_RENDERFULLCONTENT


class PrintWindowScreencapper(GdiScreencapperBase):
    """PrintWindow API"""

    def capture(self, rect: Rect, independent: bool = False) -> MatLike | None:
        """
        Get a window screenshot.

        Args:
            rect: Screenshot region
            independent: Whether to take an independent screenshot

        Returns:
            Screenshot array, or None if failed
        """
        hwnd = self.game_win.get_hwnd()
        if not hwnd:
            return None

        width = rect.width
        height = rect.height

        if width <= 0 or height <= 0:
            return None

        if independent:
            return self._capture_independent(hwnd, width, height)

        return self._capture_shared(hwnd, width, height)

    def _do_capture(self, context: GdiCaptureContext) -> bool:
        """
        PrintWindow API 

        Args:
            context: 

        Returns:
        """
        return ctypes.windll.user32.PrintWindow(context.hwnd, context.mfcDC, PW_FLAGS)
