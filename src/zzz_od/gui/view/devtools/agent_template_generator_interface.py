from __future__ import annotations

import re
from pathlib import Path

from cv2.typing import MatLike
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QVBoxLayout, QWidget
from qfluentwidgets import (
    BodyLabel,
    CaptionLabel,
    FluentIcon,
    InfoBarIcon,
    LineEdit,
    PrimaryPushButton,
    SimpleCardWidget,
    SubtitleLabel,
)

from one_dragon.base.geometry.point import Point
from one_dragon.base.screen.template_info import TemplateInfo
from one_dragon.utils import cv2_utils, os_utils
from one_dragon.utils.i18_utils import gt
from one_dragon_qt.utils.layout_utils import Margins
from one_dragon_qt.widgets.column import Column
from one_dragon_qt.widgets.vertical_scroll_interface import VerticalScrollInterface
from zzz_od.context.zzz_context import ZContext
from zzz_od.gui.view.devtools.template_card_widget import TemplateCardWidget
from one_dragon.i18n import Lng

TEMPLATE_CONFIGS = [
    {
        'name': '1号位大头像',
        'sub_dir': 'battle',
        'template_id': 'avatar_1_{agent_id}',
        'template_ref': 'avatar_1_template',
    },
    {
        'name': '2号位小头像',
        'sub_dir': 'battle',
        'template_id': 'avatar_2_{agent_id}',
        'template_ref': 'avatar_2_template',
    },
    {
        'name': '连携头像',
        'sub_dir': 'battle',
        'template_id': 'avatar_chain_{agent_id}',
        'template_ref': 'avatar_chain_template',
    },
    {
        'name': '快速支援头像',
        'sub_dir': 'battle',
        'template_id': 'avatar_quick_{agent_id}',
        'template_ref': 'avatar_quick_template',
    },
    {
        'name': '零号空洞头像',
        'sub_dir': 'hollow',
        'template_id': 'avatar_{agent_id}',
        'template_ref': 'avatar_hollow_template',
    },
    {
        'name': '组队预设头像',
        'sub_dir': 'predefined_team',
        'template_id': 'avatar_{agent_id}',
        'template_ref': 'avatar_template_team',
    },
]


class AgentTemplateGeneratorInterface(VerticalScrollInterface):

    def __init__(self, ctx: ZContext, parent=None):
        VerticalScrollInterface.__init__(
            self,
            content_widget=None,
            object_name='agent_template_generator_interface',
            nav_text_cn=Lng.UI_K_5E3AC457BC,
            nav_icon=FluentIcon.PEOPLE,
            parent=parent,
        )
        self.ctx: ZContext = ctx
        self.agent_id: str | None = None
        self.last_screen_dir: str | None = None
        self._template_ref_cache: dict[str, TemplateInfo] = {}
        self._agent_id_pattern = re.compile(r'^[a-z][a-z0-9_]*$')

    def get_content_widget(self) -> QWidget:
        # See code.
        center_widget = QWidget()
        center_layout = QHBoxLayout(center_widget)
        center_layout.setContentsMargins(0, 0, 0, 0)

        # ： +
        left_column = Column(spacing=16, margins=Margins(0, 0, 0, 0))
        left_column.setFixedWidth(300)
        center_layout.addWidget(left_column, alignment=Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)

        # See code.
        title_card = SimpleCardWidget()
        title_layout = Column(spacing=8, margins=Margins(16, 16, 16, 16))
        title_card_layout = QVBoxLayout(title_card)
        title_card_layout.setContentsMargins(0, 0, 0, 0)
        title_card_layout.addWidget(title_layout)

        title_label = SubtitleLabel(text=gt(Lng.UI_K_5E3AC457BC))
        title_layout.add_widget(title_label)

        hint_label = CaptionLabel(text=gt(Lng.UI_K_D57D8269AD))
        hint_label.setWordWrap(True)
        title_layout.add_widget(hint_label)

        left_column.add_widget(title_card)

        # See code.
        input_card = SimpleCardWidget()
        input_layout = Column(spacing=16, margins=Margins(16, 16, 16, 16))
        input_card_layout = QVBoxLayout(input_card)
        input_card_layout.setContentsMargins(0, 0, 0, 0)
        input_card_layout.addWidget(input_layout)

        # See code.
        self.agent_id_edit = LineEdit()
        self.agent_id_edit.setPlaceholderText(gt(Lng.UI_K_F77124F06F))
        self.agent_id_edit.textChanged.connect(self._on_agent_id_changed)
        input_layout.add_widget(self.agent_id_edit)

        # See code.
        self.btn_generate_all = PrimaryPushButton(text=gt(Lng.UI_K_BF2FDFD2D1), icon=FluentIcon.PLAY)
        self.btn_generate_all.clicked.connect(self._on_generate_all_clicked)
        input_layout.add_widget(self.btn_generate_all)

        left_column.add_widget(input_card)

        # （）
        hint_card = SimpleCardWidget()
        hint_layout = Column(spacing=12, margins=Margins(16, 16, 16, 16))
        hint_card_layout = QVBoxLayout(hint_card)
        hint_card_layout.setContentsMargins(0, 0, 0, 0)
        hint_card_layout.addWidget(hint_layout)

        hint_title = BodyLabel(text=gt(Lng.UI_K_4AB4FB95FB))
        hint_layout.add_widget(hint_title)

        hint_items = [
            gt('Avatar 1: 3-player team, switch target to slot 1'),
            gt('Avatar 2: 3-player team, switch target to slot 2'),
            gt('Chain Avatar: Trigger target character chain (avatar on left)'),
            gt('Quick Support: Trigger target character quick support'),
            gt('Hollow Avatar: Move on grid, target character in team slot 1'),
            gt('Preset formation: Menu-More, target character in Team 1 Slot 1'),
        ]

        for item in hint_items:
            item_label = CaptionLabel(text=item)
            hint_layout.add_widget(item_label)

        left_column.add_widget(hint_card)
        left_column.add_stretch(1)

        # ：6 -
        right_column = Column(spacing=16, margins=Margins(0, 0, 0, 16))
        right_column.setFixedWidth(650)
        center_layout.addWidget(right_column, alignment=Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)

        # See code.
        self.template_cards: list[TemplateCardWidget] = []
        for _, config in enumerate(TEMPLATE_CONFIGS, start=1):
            title = gt(config["name"])
            card = TemplateCardWidget(title=title, template_config=config)
            card.btn_choose_screenshot.clicked.connect(lambda _, c=card: self._on_choose_screenshot(c))
            card.btn_capture_game.clicked.connect(lambda _, c=card: self._on_capture_game(c))
            card.btn_save.clicked.connect(lambda _, c=card: self._on_save_template(c))
            card.set_buttons_enabled(False)
            self.template_cards.append(card)
            right_column.add_widget(card)

        return center_widget

    def on_interface_shown(self) -> None:
        VerticalScrollInterface.on_interface_shown(self)

    def _set_agent_input_error(self, is_error: bool) -> None:
        if is_error:
            self.agent_id_edit.setProperty('error', True)
            self.agent_id_edit.setStyle(self.agent_id_edit.style())
        else:
            self.agent_id_edit.setProperty('error', False)
            self.agent_id_edit.setStyle(self.agent_id_edit.style())

    def _on_agent_id_changed(self, text: str) -> None:
        self._apply_agent_id(text)

    def _apply_agent_id(self, text: str) -> None:
        agent_id = text.strip().lower()
        previous_agent_id = self.agent_id
        if not agent_id:
            self.agent_id = None
            self._set_agent_input_error(False)
            self._set_cards_enabled(False)
            return

        if self._agent_id_pattern.fullmatch(agent_id) is None:
            self.agent_id = None
            self._set_agent_input_error(True)
            self._set_cards_enabled(False)
            return

        self.agent_id = agent_id
        self._set_agent_input_error(False)
        self._set_cards_enabled(True)
        if previous_agent_id != agent_id:
            for card in self.template_cards:
                card.reset_preview()

    def _set_cards_enabled(self, enabled: bool) -> None:
        for card in self.template_cards:
            card.set_buttons_enabled(enabled)
            if not enabled:
                card.reset_preview()

    def _get_template_ref(self, template_ref: str) -> TemplateInfo | None:
        if template_ref in self._template_ref_cache:
            return self._template_ref_cache[template_ref]

        template = TemplateInfo('template', template_ref)
        if not template.is_file_exists:
            return None
        self._template_ref_cache[template_ref] = template
        return template

    def _preview_template_crop(self, template_ref: str, screen_image: MatLike) -> MatLike | None:
        template = self._get_template_ref(template_ref)
        if template is None:
            return None
        template.screen_image = screen_image
        return template.get_template_raw_by_screen_point()

    def _save_template(self, agent_id: str, template_config: dict, screen_image: MatLike) -> bool:
        template_ref = template_config['template_ref']
        template_ref_info = self._get_template_ref(template_ref)
        if template_ref_info is None:
            return False

        sub_dir = template_config['sub_dir']
        template_id = template_config['template_id'].format(agent_id=agent_id)

        template = TemplateInfo(sub_dir, template_id)
        template.screen_image = screen_image
        template.template_shape = template_ref_info.template_shape
        template.point_list = [Point(p.x, p.y) for p in template_ref_info.point_list]
        template.auto_mask = template_ref_info.auto_mask

        try:
            template.save_raw()
            template.save_mask()
            return True
        except Exception:
            return False



    def _choose_screenshot(self) -> str | None:
        default_dir = os_utils.get_path_under_work_dir('.debug', 'images')
        if self.last_screen_dir is not None:
            default_dir = self.last_screen_dir

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            gt(Lng.UI_K_38B18E1674),
            dir=default_dir,
            filter="PNG (*.png)",
        )
        if file_path:
            fix_file_path = str(Path(file_path).resolve())
            self.last_screen_dir = str(Path(fix_file_path).parent)
            return fix_file_path
        return None

    def _on_choose_screenshot(self, card: TemplateCardWidget) -> None:
        if self.agent_id is None:
            self.show_info_bar(gt(Lng.UI_NOTICE), gt(Lng.UI_K_6A0FB0EEF8), icon=InfoBarIcon.WARNING)
            return

        file_path = self._choose_screenshot()
        if file_path is None:
            return

        screen_image = cv2_utils.read_image(file_path)
        if screen_image is None:
            self.show_info_bar(gt(Lng.OP_K_ACD5CB847A), gt(Lng.UI_K_E6DE746FF2), icon=InfoBarIcon.ERROR)
            return
        self._preview_and_update(card, screen_image)

    def _on_capture_game(self, card: TemplateCardWidget) -> None:
        if self.agent_id is None:
            self.show_info_bar(gt(Lng.UI_NOTICE), gt(Lng.UI_K_6A0FB0EEF8), icon=InfoBarIcon.WARNING)
            return

        _, screen = self.ctx.controller.screenshot()
        if screen is None:
            self.show_info_bar(gt(Lng.OP_K_ACD5CB847A), gt(Lng.UI_K_1648A14E65), icon=InfoBarIcon.ERROR)
            return
        self._preview_and_update(card, screen)

    def _preview_and_update(self, card: TemplateCardWidget, screen_image: MatLike) -> None:
        preview_image = self._preview_template_crop(card.template_config['template_ref'], screen_image)
        if preview_image is None:
            self.show_info_bar(gt(Lng.OP_K_ACD5CB847A), gt(Lng.UI_K_D2749074C9), icon=InfoBarIcon.ERROR)
            return

        card.screen_image = screen_image
        card.set_preview_image(preview_image)
        card.is_saved = False
        card.btn_save.setEnabled(True)

    def _on_save_template(self, card: TemplateCardWidget) -> None:
        if self.agent_id is None:
            self.show_info_bar(gt(Lng.UI_NOTICE), gt(Lng.UI_K_6A0FB0EEF8), icon=InfoBarIcon.WARNING)
            return
        if card.screen_image is None:
            self.show_info_bar(gt(Lng.UI_NOTICE), gt(Lng.UI_K_C371412312), icon=InfoBarIcon.WARNING)
            return

        success = self._save_template(self.agent_id, card.template_config, card.screen_image)
        if success:
            card.set_saved(True)
        else:
            self.show_info_bar(gt(Lng.OP_K_ACD5CB847A), gt(Lng.UI_K_AA0BA2BB3C), icon=InfoBarIcon.ERROR)

    def _on_generate_all_clicked(self) -> None:
        if self.agent_id is None:
            self.show_info_bar(gt(Lng.UI_NOTICE), gt(Lng.UI_K_6A0FB0EEF8), icon=InfoBarIcon.WARNING)
            return

        failed: list[str] = []
        for card in self.template_cards:
            screen = card.screen_image
            if screen is None:
                _, screen = self.ctx.controller.screenshot()
            if screen is None:
                failed.append(card.template_config['name'])
                continue

            preview_image = self._preview_template_crop(card.template_config['template_ref'], screen)
            if preview_image is not None:
                card.set_preview_image(preview_image)

            if self._save_template(self.agent_id, card.template_config, screen):
                card.set_saved(True)
            else:
                failed.append(card.template_config['name'])

        if failed:
            self.show_info_bar(gt(Lng.UI_K_669E899523), f"{gt(Lng.UI_K_D137F8DFBB)}: {', '.join(failed)}", icon=InfoBarIcon.WARNING)
        else:
            self.show_info_bar(gt(Lng.OP_SUCCESS), gt(Lng.UI_K_220469F7F3), icon=InfoBarIcon.SUCCESS)
