from qfluentwidgets import FluentIcon, HyperlinkCard
from one_dragon.i18n import Lng
from one_dragon.utils.i18_utils import gt


class HelpCard(HyperlinkCard):
    def __init__(self,
                 url: str = '',
                 text: str = '',
                 title: str = '',
                 content: str = '',
                 parent=None):
        super().__init__(
            url,
            text or gt('Click to View Guide'),
            FluentIcon.HELP,
            gt(title or Lng.UI_K_9E1BB02B03),
            gt(content or Lng.UI_K_B000479A6A),
            parent,
        )
        self.setFixedHeight(50)
        if not url:
            self.linkButton.setVisible(False)
