from __future__ import annotations

from PySide6.QtWidgets import QWidget
from qfluentwidgets import BodyLabel, MessageBoxBase, SubtitleLabel

from one_dragon.utils.i18_utils import gt
from zzz_od.context.zzz_context import ZContext
from one_dragon.i18n import Lng


class PreFlightCheckDialog(MessageBoxBase):

    def __init__(self, issues: list[str], parent: QWidget | None = None):
        MessageBoxBase.__init__(self, parent)
        self.yesButton.setText(gt(Lng.UI_K_C70A9B048F))
        self.cancelButton.setText(gt(Lng.UI_K_170A741A79))

        self.titleLabel = SubtitleLabel(gt(Lng.UI_K_EEC5E483DF))
        self.viewLayout.addWidget(self.titleLabel)
        self.viewLayout.addSpacing(8)

        self.viewLayout.addWidget(BodyLabel(gt(Lng.UI_K_7753F550A6)))
        self.viewLayout.addSpacing(4)

        for issue in issues:
            item = BodyLabel(f'{issue}')
            item.setWordWrap(True)
            self.viewLayout.addWidget(item)

        self.widget.setMinimumWidth(420)


def check_pre_flight(ctx: ZContext) -> list[tuple[str, str, str | None]]:
    from one_dragon.utils import yolo_config_utils

    issues: list[tuple[str, str, str | None]] = []

    if not ctx.game_account_config.game_path:
        issues.append((
            gt(Lng.UI_K_82B16C952F),
            'app_accounts_interface',
            None,
        ))

    if not yolo_config_utils.is_model_existed('flash_classifier', ctx.model_config.flash_classifier):
        issues.append((
            gt(Lng.UI_K_6D9083C9E9),
            'app_setting_interface',
            'resource_download_interface',
        ))

    return issues
