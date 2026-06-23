from PySide6.QtGui import QColor
from qfluentwidgets import setThemeColor


class ThemeManager:
    """Global theme color manager"""

    _current_color = (0, 120, 215)  # See code.

    @classmethod
    def get_current_color(cls) -> tuple[int, int, int]:
        """Get current theme color"""
        return cls._current_color

    @classmethod
    def set_theme_color(cls, color: tuple[int, int, int]) -> None:
        """
        Set the global theme color (usually called by automatic extraction from background image)
        :param color: RGB color tuple (R, G, B)
        """
        if not isinstance(color, tuple) or len(color) != 3:
            raise ValueError("颜色必须是包含3个整数的元组 (R, G, B)")

        # See code.
        try:
            r, g, b = (int(color[0]), int(color[1]), int(color[2]))
        except (ValueError, TypeError, IndexError):
            raise ValueError("颜色必须是包含3个整数的元组 (R, G, B)")
        if not all(0 <= c <= 255 for c in (r, g, b)):
            raise ValueError("颜色值必须在0-255范围内")

        # ，，
        if cls._current_color == (r, g, b):
            return

        cls._current_color = (r, g, b)

        # QColor
        qcolor = QColor(r, g, b)
        setThemeColor(qcolor)

    @classmethod
    def get_qcolor(cls) -> QColor:
        """Get the QColor object of the current theme color"""
        return QColor(cls._current_color[0], cls._current_color[1], cls._current_color[2])

    @classmethod
    def get_hex_color(cls) -> str:
        """Get hex string of current theme color"""
        return f"#{cls._current_color[0]:02x}{cls._current_color[1]:02x}{cls._current_color[2]:02x}"

    @classmethod
    def get_rgb_string(cls) -> str:
        """Get the RGB string of the current theme color"""
        return f"rgb({cls._current_color[0]}, {cls._current_color[1]}, {cls._current_color[2]})"

    @classmethod
    def load_from_config(cls, ctx) -> None:
        """
        Load the theme color from the configuration file (called on application startup)
        :param ctx: context object
        """
        saved_color = ctx.custom_config.theme_color
        cls._current_color = saved_color
        # qfluentwidgets
        qcolor = QColor(saved_color[0], saved_color[1], saved_color[2])
        setThemeColor(qcolor)
