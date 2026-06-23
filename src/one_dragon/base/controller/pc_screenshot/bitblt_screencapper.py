import ctypes

from cv2.typing import MatLike

from one_dragon.base.controller.pc_screenshot.gdi_screencapper_base import (
    GdiCaptureContext,
    GdiScreencapperBase,
)
from one_dragon.base.geometry.rectangle import Rect

# WinAPI / GDI constants
SRCCOPY = 0x00CC0020


class BitBltScreencapper(GdiScreencapperBase):
    """BitBlt API"""

    def capture(self, rect: Rect, independent: bool = False) -> MatLike | None:
        """
        Capture screenshot of the window region

        Args:
            rect: Screenshot region (window coordinates on screen)
            independent: Whether to capture independently

        Returns:
            Screenshot array, None on failure
        """
        if independent:
            return self._capture_independent(0, rect.width, rect.height, src_x=rect.x1, src_y=rect.y1)
        else:
            return self._capture_shared(0, rect.width, rect.height, src_x=rect.x1, src_y=rect.y1)

    def _do_capture(self, context: GdiCaptureContext) -> bool:
        """
        BitBlt API 

        Args:
            context: 

        Returns:
        """
        return ctypes.windll.gdi32.BitBlt(
            context.mfcDC, 0, 0, context.width, context.height,
            context.hwndDC, context.src_x, context.src_y, SRCCOPY
        )
