from abc import ABC, abstractmethod

from cv2.typing import MatLike

from one_dragon.base.controller.pc_game_window import PcGameWindow
from one_dragon.base.geometry.rectangle import Rect


class ScreencapperBase(ABC):
    """Abstract base class for screenshot methods"""

    def __init__(self, game_win: PcGameWindow, standard_width: int, standard_height: int):
        self.game_win: PcGameWindow = game_win
        self.standard_width: int = standard_width
        self.standard_height: int = standard_height

    @abstractmethod
    def init(self) -> bool:
        """
        Initialize the screencapper.

        Returns:
            Whether initialization succeeded
        """
        raise NotImplementedError

    @abstractmethod
    def capture(self, rect: Rect, independent: bool = False) -> MatLike | None:
        """
        Take a screenshot.

        Args:
            rect: Screenshot region
            independent: Whether to take an independent screenshot

        Returns:
            Screenshot image, or None if failed
        """
        raise NotImplementedError

    @abstractmethod
    def cleanup(self):
        """Clean up resources used by the screenshotter"""
        raise NotImplementedError
