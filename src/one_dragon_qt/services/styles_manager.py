from enum import Enum
from qfluentwidgets import StyleSheetBase, Theme, qconfig
from .._rc import resource


def fake_init() -> bool:
    """
    resource 
     resource
    """
    return resource is not None


class OdQtStyleSheet(StyleSheetBase, Enum):
    """Style sheet type enum"""

    NONE = "none"
    DIALOG = "dialog"
    SAMPLE_CARD = "sample_card"
    LINK_CARD = "link_card"
    GAME_DIALOG = "game_dialog"
    SHARED_BATTLE_DIALOG = "shared_battle_dialog"
    NOTICE_CARD = "notice_card"
    PIVOT = "pivot"
    MULTI_SELECTION_COMBO_BOX = "multi_selection_combo_box"

    # See code.
    STACKED_WIDGET = "stacked_widget"
    TITLE_BAR = "title_bar"
    NAVIGATION_INTERFACE = "navigation_interface"
    AREA_WIDGET = "area_widget"

    def path(self, theme=Theme.AUTO):
        """
        Get the path of the stylesheet

        Get the corresponding `.qss` file path based on the theme setting.

        Args:
            theme (Theme): Theme setting, defaults to Theme.AUTO

        Returns:
            str: Path to the stylesheet file
        """
        theme = qconfig.theme if theme == Theme.AUTO else theme
        return f":/one_dragon_qt/qss/{theme.value.lower()}/{self.value}.qss"
