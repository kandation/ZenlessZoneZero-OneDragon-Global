import ast
import os
from collections.abc import Callable
from contextlib import suppress
from dataclasses import dataclass
from typing import Any

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from qfluentwidgets import (
    BodyLabel,
    CheckBox,
    FluentIcon,
    InfoBarIcon,
    LineEdit,
    PushButton,
    ScrollArea,
    SimpleCardWidget,
    SingleDirectionScrollArea,
    TableWidget,
    ToolButton,
)

from one_dragon.base.config.config_item import ConfigItem
from one_dragon.base.geometry.rectangle import Rect
from one_dragon.base.operation.one_dragon_context import OneDragonContext
from one_dragon.base.screen.screen_area import ScreenArea
from one_dragon.base.screen.screen_info import ScreenInfo
from one_dragon.base.screen.template_info import (
    TemplateInfo,
    TemplateShapeEnum,
    get_template_root_dir_path,
    get_template_sub_dir_path,
)
from one_dragon.utils import cv2_utils, os_utils
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log
from one_dragon_qt.mixins.history_mixin import HistoryMixin
from one_dragon_qt.utils.layout_utils import Margins
from one_dragon_qt.widgets.cv2_image import Cv2Image
from one_dragon_qt.widgets.editable_combo_box import EditableComboBox
from one_dragon_qt.widgets.row import Row
from one_dragon_qt.widgets.setting_card.multi_push_setting_card import (
    MultiLineSettingCard,
    MultiPushSettingCard,
)
from one_dragon_qt.widgets.setting_card.push_setting_card import PushSettingCard
from one_dragon_qt.widgets.vertical_scroll_interface import VerticalScrollInterface
from one_dragon_qt.widgets.zoomable_image_label import ZoomableClickImageLabel
from one_dragon.i18n import Lng


class ScreenInfoWorker(QObject):

    signal = Signal()


@dataclass
class ColumnMeta:
    """Table column metadata"""
    display_name: str
    attr_name: str | None = None
    parser: Callable[[str], Any] | None = None
    width: int | None = None  # None =
    formatter: Callable[[Any], str] | None = None  # → ，None = str()


def _parse_rect(text: str) -> Rect:
    """Parse a rectangle, validated as (x1, y1, x2, y2) structure."""
    stripped = text.strip().strip('()[]')
    parts = [p.strip() for p in stripped.split(',')]
    if len(parts) != 4:
        raise ValueError(f'需要 4 个坐标值，实际: {len(parts)} 个')
    return Rect(*(int(p) for p in parts))


def _parse_color_range(text: str) -> list[list[int]] | None:
    """Parse a color range, validated as [[r,g,b],[r,g,b]] structure."""
    if not text.strip():
        return None
    val = ast.literal_eval(text)
    if (isinstance(val, list) and len(val) == 2
            and all(isinstance(v, list) and len(v) == 3 for v in val)):
        return val
    raise ValueError(f'需要 [[r,g,b],[r,g,b]]，实际: {val}')


class DevtoolsScreenManageInterface(VerticalScrollInterface, HistoryMixin):

    AREA_COLUMNS: list[ColumnMeta] = [
        ColumnMeta('操作', width=40),
        ColumnMeta('标识', width=40),
        ColumnMeta('区域名称', 'area_name', lambda x: x),
        ColumnMeta('位置', 'pc_rect', _parse_rect, 200),
        ColumnMeta('OCR文本', 'text', lambda x: x),
        ColumnMeta('OCR阈值', 'lcs_percent', lambda x: float(x) if x else 0.5, 70),
        ColumnMeta('模板目录', 'template_sub_dir', lambda x: x),
        ColumnMeta('模板ID', 'template_id', lambda x: x),
        ColumnMeta('模板阈值', 'template_match_threshold', lambda x: float(x) if x else 0.7, 70),
        ColumnMeta('颜色范围', 'color_range', _parse_color_range,
                   formatter=lambda v: '' if v is None else str(v)),
        ColumnMeta('前往画面', 'goto_list', lambda x: [i.strip() for i in x.split(',') if i.strip()],
                   formatter=lambda v: ','.join(v) if v else ''),
        ColumnMeta('手柄键', 'gamepad_key', lambda x: x.strip() or None, 120,
                   formatter=lambda v: '' if v is None else str(v)),
    ]

    AREA_FIELD_2_COLUMN: dict[str, int] = {col.display_name: idx for idx, col in enumerate(AREA_COLUMNS)}

    def __init__(self, ctx: OneDragonContext, parent=None):
        VerticalScrollInterface.__init__(
            self,
            content_widget=None,
            object_name='devtools_screen_manage_interface',
            parent=parent,
            nav_text_cn=Lng.UI_K_260814D669
        )
        self._init_history()  # See code.

        self.ctx: OneDragonContext = ctx

        self.chosen_screen: ScreenInfo | None = None
        self.last_screen_dir: str | None = None  # See code.

        self._whole_update = ScreenInfoWorker()
        self._whole_update.signal.connect(self._update_display_by_screen)

        self._image_update = ScreenInfoWorker()
        self._image_update.signal.connect(self._update_image_display)

        self._area_table_update = ScreenInfoWorker()
        self._area_table_update.signal.connect(self._update_area_table_display)

        self._existed_yml_update = ScreenInfoWorker()
        self._existed_yml_update.signal.connect(self._update_existed_yml_options)

    def get_content_widget(self) -> QWidget:
        main_widget = QWidget()
        main_layout = QHBoxLayout(main_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(12)

        left_panel = self._init_left_part()
        right_panel = self._init_right_part()

        main_layout.addWidget(left_panel)
        main_layout.addWidget(right_panel, 1)

        return main_widget

    def _init_left_part(self) -> QWidget:
        scroll_area = SingleDirectionScrollArea()

        control_widget = QWidget()
        control_layout = QVBoxLayout(control_widget)
        control_layout.setContentsMargins(0, 0, 0, 0)
        control_layout.setSpacing(12)

        self.merge_opt = PushSettingCard(
            icon=FluentIcon.SETTING,
            title=gt(Lng.UI_K_F7FF842B51),
            content=gt(Lng.UI_K_2D6D095FB6),
            text=gt('Update'),
        )
        self.merge_opt.clicked.connect(self._on_merge_clicked)
        control_layout.addWidget(self.merge_opt)

        btn_row = Row(spacing=6, margins=Margins(0, 0, 0, 0))
        control_layout.addWidget(btn_row)

        self.existed_yml_btn = EditableComboBox()
        self.existed_yml_btn.setPlaceholderText(gt(Lng.UI_K_02ED03D509))
        self.existed_yml_btn.currentTextChanged.connect(self._on_choose_existed_yml)
        self._update_existed_yml_options()
        btn_row.add_widget(self.existed_yml_btn)

        self.create_btn = PushButton(text=gt(Lng.UI_K_26BB841878))
        self.create_btn.clicked.connect(self._on_create_clicked)
        btn_row.add_widget(self.create_btn)

        self.save_btn = PushButton(text=gt(Lng.UI_SAVE))
        self.save_btn.clicked.connect(self._on_save_clicked)
        btn_row.add_widget(self.save_btn)

        self.delete_btn = ToolButton(FluentIcon.DELETE, parent=None)
        self.delete_btn.clicked.connect(self._on_delete_clicked)
        btn_row.add_widget(self.delete_btn)

        self.cancel_btn = PushButton(text=gt(Lng.UI_CANCEL))
        self.cancel_btn.clicked.connect(self._on_cancel_clicked)
        btn_row.add_widget(self.cancel_btn)

        btn_row.add_stretch(1)

        img_btn_row = Row(spacing=6, margins=Margins(0, 0, 0, 0))
        control_layout.addWidget(img_btn_row)

        self.pc_alt_opt = CheckBox(text=gt(Lng.UI_K_BB726D2562))
        self.pc_alt_opt.stateChanged.connect(self._on_pc_alt_changed)
        img_btn_row.add_widget(self.pc_alt_opt)

        img_btn_row.add_stretch(1)

        self.choose_image_btn = PushButton(text=gt(Lng.UI_K_BA9FC45DD9))
        self.choose_image_btn.clicked.connect(self.choose_existed_image)
        img_btn_row.add_widget(self.choose_image_btn)

        self.screenshot_btn = PushButton(text=gt(Lng.UI_K_369ABFF3BC))
        self.screenshot_btn.clicked.connect(self._on_screenshot_clicked)
        img_btn_row.add_widget(self.screenshot_btn)

        self.choose_template_btn = PushButton(text=gt(Lng.UI_K_A1CA39D89A))
        self.choose_template_btn.clicked.connect(self.choose_existed_template)
        img_btn_row.add_widget(self.choose_template_btn)

        self.screen_id_label = BodyLabel(text=gt('ID'))
        self.screen_id_edit = LineEdit()
        self.screen_id_edit.setMinimumWidth(200)
        self.screen_id_edit.editingFinished.connect(self._on_screen_id_changed)

        self.screen_name_label = BodyLabel(text=gt(Lng.UI_K_D7EC2D3FEA))
        self.screen_name_edit = LineEdit()
        self.screen_name_edit.setMinimumWidth(200)
        self.screen_name_edit.editingFinished.connect(self._on_screen_name_changed)

        self.screen_info_opt = MultiLineSettingCard(
            icon=FluentIcon.HOME,
            title=gt(Lng.UI_K_6BCAA39762),
            line_list=[
                [self.screen_id_label, self.screen_id_edit],
                [self.screen_name_label, self.screen_name_edit]
            ]
        )
        control_layout.addWidget(self.screen_info_opt)

        self._control_layout = control_layout
        self.table_widget = self._init_area_table_widget()
        control_layout.addWidget(self.table_widget, stretch=1)

        self.popup_table_btn = PushButton(text=gt(Lng.UI_K_BA3E9D08EE))
        self.popup_table_btn.clicked.connect(self._on_popup_table)
        control_layout.addWidget(self.popup_table_btn)

        self._popup_win: QDialog | None = None

        scroll_area.setWidget(control_widget)
        scroll_area.setWidgetResizable(True)

        return scroll_area

    def _init_area_table_widget(self) -> QWidget:
        """
        Create area table widget
        """
        widget = SimpleCardWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        # See code.
        scroll_area = ScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self.area_table = TableWidget()
        self.area_table.cellChanged.connect(self._on_area_table_cell_changed)
        self.area_table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.area_table.setBorderVisible(True)
        self.area_table.setBorderRadius(8)
        self.area_table.setWordWrap(True)
        self.area_table.setColumnCount(len(self.AREA_COLUMNS))
        self.area_table.verticalHeader().hide()
        self.area_table.setHorizontalHeaderLabels([gt(col.display_name) for col in self.AREA_COLUMNS])
        for idx, col in enumerate(self.AREA_COLUMNS):
            if col.width is not None:
                self.area_table.setColumnWidth(idx, col.width)

        # See code.
        self._sync_table_width()
        self.area_table.horizontalHeader().sectionResized.connect(self._on_table_column_resized)

        # table
        self.area_table_row_selected: int = -1  # See code.
        self.area_table.cellClicked.connect(self.on_area_table_cell_clicked)

        # See code.
        scroll_area.setWidget(self.area_table)
        layout.addWidget(scroll_area)

        return widget

    def _sync_table_width(self) -> None:
        """Synchronize table width to the sum of all column widths."""
        total = sum(
            self.area_table.columnWidth(c)
            for c in range(self.area_table.columnCount())
        )
        self.area_table.setFixedWidth(total + 2)

    def _on_table_column_resized(self, _index: int, _old: int, _new: int) -> None:
        """When column width changes, synchronize the overall table width."""
        self._sync_table_width()

    def _on_popup_table(self) -> None:
        """Pop up the area table into a separate window."""
        if self._popup_win is not None:
            self._popup_win.activateWindow()
            return

        self._popup_win = QDialog(self)
        self._popup_win.setWindowTitle(gt(Lng.UI_K_F71739FBD2))
        self._popup_win.setWindowFlags(
            self._popup_win.windowFlags() | Qt.WindowType.WindowMaximizeButtonHint
        )
        self._popup_win.setMinimumSize(1200, 600)
        self._popup_win.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self._popup_win.destroyed.connect(self._on_popup_closed)

        popup_layout = QVBoxLayout(self._popup_win)
        popup_layout.setContentsMargins(4, 4, 4, 4)

        # See code.
        self.table_widget.setParent(self._popup_win)
        popup_layout.addWidget(self.table_widget)
        self.table_widget.show()
        self.popup_table_btn.hide()

        # ，
        self._control_layout.addStretch(1)

        self._popup_win.show()

    def _on_popup_closed(self) -> None:
        """Reset the table to its original position after the popup is closed."""
        # （layout  item）
        last = self._control_layout.count() - 1
        spacer = self._control_layout.itemAt(last)
        if spacer is not None and spacer.widget() is None:
            self._control_layout.removeItem(spacer)

        # See code.
        btn_idx = self._control_layout.indexOf(self.popup_table_btn)
        self._control_layout.insertWidget(btn_idx, self.table_widget, stretch=1)
        self.table_widget.show()
        self.popup_table_btn.show()
        self._popup_win = None

    def _update_existed_yml_options(self) -> None:
        """Update the existing yml options."""
        self.existed_yml_btn.set_items([
            ConfigItem(i.screen_name)
            for i in self.ctx.screen_loader.screen_info_list
        ])

    def _init_right_part(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        self.x_pos_label = LineEdit()
        self.x_pos_label.setReadOnly(True)
        self.x_pos_label.setPlaceholderText(gt(Lng.UI_K_8CAC9E056A))

        self.y_pos_label = LineEdit()
        self.y_pos_label.setReadOnly(True)
        self.y_pos_label.setPlaceholderText(gt(Lng.UI_K_35D82A3965))

        self.image_click_pos_opt = MultiPushSettingCard(icon=FluentIcon.MOVE, title=gt(Lng.UI_K_E0E052B066),
                                                        content=gt(Lng.UI_K_674CE4A8BE),
                                                        btn_list=[self.x_pos_label, self.y_pos_label])
        layout.addWidget(self.image_click_pos_opt)

        # MixinUI
        history_ui = self._create_history_ui()
        layout.addWidget(history_ui)

        self.image_label = ZoomableClickImageLabel()
        self.image_label.left_clicked_with_pos.connect(self._on_image_left_clicked)
        self.image_label.rect_selected.connect(self._on_image_rect_selected)
        self.image_label.image_pasted.connect(self._on_image_pasted)
        layout.addWidget(self.image_label, 1)

        return widget

    def on_interface_shown(self) -> None:
        """Initialize when the child interface is shown."""
        VerticalScrollInterface.on_interface_shown(self)
        self._update_display_by_screen()

    def _update_display_by_screen(self) -> None:
        """Update the interface display uniformly based on the screen image."""
        chosen = self.chosen_screen is not None

        self.merge_opt.setDisabled(chosen)

        self.existed_yml_btn.setDisabled(chosen)
        self.create_btn.setDisabled(chosen)
        self.save_btn.setDisabled(not chosen)
        self.delete_btn.setDisabled(not chosen)
        self.cancel_btn.setDisabled(not chosen)

        self.choose_image_btn.setDisabled(not chosen)
        self.screen_id_edit.setDisabled(not chosen)
        self.screen_name_edit.setDisabled(not chosen)
        self.pc_alt_opt.setDisabled(not chosen)

        if not chosen:  # See code.
            self.screen_id_edit.setText('')
            self.screen_name_edit.setText('')
            self.pc_alt_opt.setChecked(False)
        else:
            self.screen_id_edit.setText(self.chosen_screen.screen_id)
            self.screen_name_edit.setText(self.chosen_screen.screen_name)
            self.pc_alt_opt.setChecked(self.chosen_screen.pc_alt)

        self._update_image_display()
        self._update_area_table_display()

    def _update_area_table_display(self):
        """Update the area table display."""
        self.area_table.blockSignals(True)
        area_list = [] if self.chosen_screen is None else self.chosen_screen.area_list
        area_cnt = len(area_list)
        self.area_table.setRowCount(area_cnt + 1)

        for idx in range(area_cnt):
            area_item = area_list[idx]

            del_btn = ToolButton(FluentIcon.DELETE, parent=None)
            del_btn.setFixedSize(32, 32)
            del_btn.clicked.connect(self._on_row_delete_clicked)

            id_check = CheckBox()
            id_check.setChecked(area_item.id_mark)
            id_check.setProperty('area_name', area_item.area_name)
            id_check.stateChanged.connect(self.on_area_id_check_changed)
            id_check.setFixedSize(32, 32)
            id_check.setStyleSheet(id_check.styleSheet() + 'CheckBox { margin-left: 8px; }')

            self.area_table.setCellWidget(idx, 0, del_btn)
            self.area_table.setCellWidget(idx, 1, id_check)

            for col_idx, col in enumerate(self.AREA_COLUMNS):
                if col.attr_name is None:
                    continue
                val = getattr(area_item, col.attr_name)
                text = col.formatter(val) if col.formatter else str(val)
                self.area_table.setItem(idx, col_idx, QTableWidgetItem(text))

        # See code.
        add_btn = ToolButton(FluentIcon.ADD, parent=None)
        add_btn.setFixedSize(32, 32)
        add_btn.clicked.connect(self._on_area_add_clicked)
        self.area_table.setCellWidget(area_cnt, 0, add_btn)
        for col_idx in range(1, len(self.AREA_COLUMNS)):
            self.area_table.setItem(area_cnt, col_idx, QTableWidgetItem(''))

        self.area_table.blockSignals(False)

    def _update_image_display(self):
        """Update the image display."""
        image_to_show = None if self.chosen_screen is None else self.chosen_screen.get_image_to_show(self.area_table_row_selected)
        if image_to_show is not None:
            image = Cv2Image(image_to_show)
            # ，
            preserve_state = (self.image_label.original_pixmap is not None and
                            image_to_show.shape[:2] == (self.image_label.original_pixmap.height(),
                                                        self.image_label.original_pixmap.width()))
            self.image_label.setImage(image, preserve_state)
        else:
            self.image_label.setImage(None)

    def _on_choose_existed_yml(self, screen_name: str):
        """An existing yml has been selected."""
        self.chosen_screen = None
        # See code.
        with suppress(Exception):
            self.chosen_screen = self.ctx.screen_loader.get_screen(screen_name, copy=True)
        if self.chosen_screen is None:
            return
        # See code.
        self._clear_history()
        self._update_history_buttons()
        self._whole_update.signal.emit()

    def _on_create_clicked(self):
        """Create a new one."""
        if self.chosen_screen is not None:
            return

        self.chosen_screen = ScreenInfo({})
        # See code.
        self._clear_history()
        self._whole_update.signal.emit()

    def _on_save_clicked(self) -> None:
        """Save."""
        if self.chosen_screen is None:
            return

        self.ctx.screen_loader.save_screen(self.chosen_screen)
        self._existed_yml_update.signal.emit()

    def _on_delete_clicked(self) -> None:
        """Delete."""
        if self.chosen_screen is None:
            return
        self.ctx.screen_loader.delete_screen(self.chosen_screen.screen_id)
        self.chosen_screen = None
        self._whole_update.signal.emit()
        self._existed_yml_update.signal.emit()

    def _on_cancel_clicked(self) -> None:
        """Cancel editing."""
        self.chosen_screen = None
        self.existed_yml_btn.blockSignals(True)
        self.existed_yml_btn.setCurrentIndex(-1)
        self.existed_yml_btn.blockSignals(False)
        self.area_table_row_selected = -1
        self.x_pos_label.setText('')
        self.y_pos_label.setText('')
        # See code.
        self._clear_history()
        self._whole_update.signal.emit()

    def choose_existed_image(self) -> None:
        """Select an existing image."""
        default_dir = os_utils.get_path_under_work_dir('.debug', 'images')
        if self.last_screen_dir is not None:
            default_dir = self.last_screen_dir
        elif self.chosen_screen is not None:
            screen_dir = os_utils.get_path_under_work_dir('.debug', 'devtools', 'screen', self.chosen_screen.screen_id)
            if os.path.exists(screen_dir):
                default_dir = screen_dir

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            gt(Lng.UI_K_BA9FC45DD9),
            dir=default_dir,
            filter="PNG (*.png)",
        )
        if file_path is not None and file_path.endswith('.png'):
            fix_file_path = os.path.normpath(file_path)
            log.info(*log_nt('Select path %(p0)s', p0=fix_file_path))
            self.last_screen_dir = os.path.dirname(fix_file_path)
            self._on_image_chosen(fix_file_path)

    def _on_image_chosen(self, image_file_path: str) -> None:
        """Callback after an image is selected."""
        if self.chosen_screen is None:
            return

        self.chosen_screen.screen_image = cv2_utils.read_image(image_file_path)
        self._image_update.signal.emit()

    def _on_screenshot_clicked(self) -> None:
        """
        Screenshot button clicked.
        :return:
        """
        _, screen = self.ctx.controller.screenshot()
        if screen is None:
            return

        if self.chosen_screen is None:
            # ，
            self.chosen_screen = ScreenInfo({})
            # See code.
            self._clear_history()
            self._whole_update.signal.emit()

        self.chosen_screen.screen_image = screen
        self._image_update.signal.emit()

    def _on_image_pasted(self, image_data) -> None:
        """
        Callback after loading an image via drag-and-drop or paste, equivalent to "Select Image".

        Args:
            image_data: File path (str) or numpy array (RGB format)
        """
        if self.chosen_screen is None:
            return

        if isinstance(image_data, str):
            # ， read_image
            self.chosen_screen.screen_image = cv2_utils.read_image(image_data)
        else:
            # numpy ，
            self.chosen_screen.screen_image = image_data
        self._image_update.signal.emit()

    def choose_existed_template(self) -> None:
        if self.chosen_screen is None:
            return

        template_root_dir = get_template_root_dir_path()
        template_sub_dir = get_template_sub_dir_path(self.chosen_screen.screen_id)

        if os.path.exists(template_sub_dir):
            default_dir = template_sub_dir
        else:
            default_dir = template_root_dir

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            gt(Lng.UI_K_A3FBA140D3),
            dir=default_dir,
            filter="YML (*.yml)",
        )
        if file_path is not None and file_path.endswith('.yml'):
            fix_file_path = os.path.normpath(file_path)
            log.info(*log_nt('Select path %(p0)s', p0=fix_file_path))
            self._on_template_chosen(fix_file_path)

    def _on_template_chosen(self, template_file_path: str) -> None:
        """
        After selecting a template, import the area corresponding to the template.

        Args:
            template_file_path: path of the template file
        """
        if self.chosen_screen is None:
            return

        directory, filename = os.path.split(template_file_path)
        template_id = os.path.basename(directory)
        sub_dir = os.path.basename(os.path.dirname(directory))

        template_info = TemplateInfo(sub_dir=sub_dir, template_id=template_id)
        template_info.update_template_shape(TemplateShapeEnum.RECTANGLE.value.value)

        area = ScreenArea()
        area.area_name = template_info.template_name
        if len(template_info.point_list) >= 2:
            p1 = template_info.point_list[0]
            p2 = template_info.point_list[1]
            # See code.
            area.pc_rect = Rect(max(0, p1.x - 10), max(0, p1.y - 10),
                                min(self.ctx.project_config.screen_standard_width, p2.x + 10),
                                min(self.ctx.project_config.screen_standard_height, p2.y + 10))
        area.template_sub_dir = sub_dir
        area.template_id = template_id

        self.chosen_screen.area_list.append(area)
        self._area_table_update.signal.emit()

    def _on_screen_id_changed(self) -> None:
        if self.chosen_screen is None:
            return

        self.chosen_screen.screen_id = self.screen_id_edit.text()

    def _on_screen_name_changed(self) -> None:
        if self.chosen_screen is None:
            return

        self.chosen_screen.screen_name = self.screen_name_edit.text()

    def _on_pc_alt_changed(self, checked: bool) -> None:
        if self.chosen_screen is None:
            return

        self.chosen_screen.pc_alt = self.pc_alt_opt.isChecked()

    def _on_area_add_clicked(self) -> None:
        """Add a new area."""
        if self.chosen_screen is None:
            return

        self.chosen_screen.area_list.append(ScreenArea())
        self._area_table_update.signal.emit()

    def _on_row_delete_clicked(self):
        """Delete a row."""
        if self.chosen_screen is None:
            return

        button_idx = self.sender()
        if button_idx is not None:
            row_idx = self.area_table.indexAt(button_idx.pos()).row()
            self.chosen_screen.remove_area_by_idx(row_idx)
            self.area_table.removeRow(row_idx)
            self._image_update.signal.emit()

    def _on_area_table_cell_changed(self, row: int, column: int) -> None:
        """Table cell content changed."""
        if self.chosen_screen is None:
            return
        if row < 0 or row >= len(self.chosen_screen.area_list):
            return
        area_item = self.chosen_screen.area_list[row]
        text = self.area_table.item(row, column).text().strip()

        # AREA_COLUMNS
        if column >= len(self.AREA_COLUMNS):
            return
        col_meta = self.AREA_COLUMNS[column]
        if col_meta.attr_name is None:
            return
        attr_name = col_meta.attr_name
        handler = col_meta.parser

        # See code.
        old_value = getattr(area_item, attr_name)

        # See code.
        try:
            new_value = handler(text)
            setattr(area_item, attr_name, new_value)
            if attr_name == 'pc_rect':
                self._image_update.signal.emit()
        except Exception as e:
            # ，
            log.error(*log_nt('Parse failed'), exc_info=True)
            self.show_info_bar(
                '解析失败',
                f'{col_meta.display_name}: {e}',
                icon=InfoBarIcon.ERROR,
                duration=5000,
            )
            return

        # See code.
        table_change = {
            'type': 'table_edit',
            'row_index': row,
            'change_type': attr_name,
            'old_value': old_value,
            'new_value': text
        }
        self._add_history_record(table_change)

    def _on_image_left_clicked(self, x: int, y: int) -> None:
        """
        Show coordinates after left click on image.

        Args:
            x: x coordinate of the click
            y: y coordinate of the click
        """
        if self.chosen_screen is None or self.chosen_screen.screen_image is None:
            return

        self.x_pos_label.setText(str(x))
        self.y_pos_label.setText(str(y))

    def _on_image_rect_selected(self, x1: int, y1: int, x2: int, y2: int) -> None:
        """Callback after selecting a region on the image."""
        if self.chosen_screen is None or self.area_table_row_selected is None:
            return
        if self.area_table_row_selected < 0 or self.area_table_row_selected >= len(self.chosen_screen.area_list):
            return

        area_item = self.chosen_screen.area_list[self.area_table_row_selected]

        # See code.
        rect_change = {
            'row_index': self.area_table_row_selected,
            'old_rect': Rect(area_item.pc_rect.x1, area_item.pc_rect.y1, area_item.pc_rect.x2, area_item.pc_rect.y2),
            'new_rect': Rect(x1, y1, x2, y2)
        }

        # See code.
        self._add_history_record(rect_change)

        self.area_table.blockSignals(True)
        self.area_table.item(self.area_table_row_selected, self.AREA_FIELD_2_COLUMN['位置']).setText(f'({x1}, {y1}, {x2}, {y2})')
        self.area_table.blockSignals(False)

        area_item.pc_rect = Rect(x1, y1, x2, y2)
        self._image_update.signal.emit()

        # See code.
        self._update_history_buttons()

    def on_area_id_check_changed(self):
        if self.chosen_screen is None:
            return
        btn: CheckBox = self.sender()
        if btn is not None:
            row_idx = self.area_table.indexAt(btn.pos()).row()
            if row_idx < 0 or row_idx >= len(self.chosen_screen.area_list):
                return
            self.chosen_screen.area_list[row_idx].id_mark = btn.isChecked()

    def on_area_table_cell_clicked(self, row: int, column: int):
        if self.area_table_row_selected == row:
            self.area_table_row_selected = None
        else:
            self.area_table_row_selected = row
        self._update_image_display()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        """
        Handle keyboard shortcuts
        """
        # Mixin
        if self.history_key_press_event(event):
            return

        super().keyPressEvent(event)

    def _handle_specific_keys(self, event: QKeyEvent) -> bool:
        """
        Handle screen management specific keyboard shortcuts
        """
        # See code.
        return False

    def _has_valid_context(self) -> bool:
        """
        Check whether there is a valid context (selected screen).
        """
        return self.chosen_screen is not None

    def _apply_undo(self, change_record: dict[str, Any]) -> None:
        """
        Apply undo operation
        """
        if self.chosen_screen is None:
            return

        if change_record.get('type') == 'table_edit':
            # See code.
            row_index = change_record['row_index']
            change_type = change_record['change_type']
            old_value = change_record['old_value']

            # See code.
            if row_index < 0 or row_index >= len(self.chosen_screen.area_list):
                return

            area_item = self.chosen_screen.area_list[row_index]

            # See code.
            setattr(area_item, change_type, old_value)

            # ，
            if change_type == 'pc_rect':
                self._image_update.signal.emit()

            # See code.
            self._update_area_table_display()

        else:
            # See code.
            row_index = change_record['row_index']
            old_rect = change_record['old_rect']

            # See code.
            if row_index < 0 or row_index >= len(self.chosen_screen.area_list):
                return

            # See code.
            area_item = self.chosen_screen.area_list[row_index]
            area_item.pc_rect = old_rect

            # See code.
            self.area_table.blockSignals(True)
            self.area_table.item(row_index, self.AREA_FIELD_2_COLUMN['位置']).setText(f'({old_rect.x1}, {old_rect.y1}, {old_rect.x2}, {old_rect.y2})')
            self.area_table.blockSignals(False)

            # See code.
            self._image_update.signal.emit()

    def _apply_redo(self, change_record: dict[str, Any]) -> None:
        """
        Apply redo operation
        """
        if self.chosen_screen is None:
            return

        if change_record.get('type') == 'table_edit':
            # See code.
            row_index = change_record['row_index']
            change_type = change_record['change_type']
            new_value = change_record['new_value']

            # See code.
            if row_index < 0 or row_index >= len(self.chosen_screen.area_list):
                return

            area_item = self.chosen_screen.area_list[row_index]

            # See code.
            parser = next((col.parser for col in self.AREA_COLUMNS if col.attr_name == change_type), None)
            parsed = parser(new_value) if parser else new_value
            setattr(area_item, change_type, parsed)

            if change_type == 'pc_rect':
                self._image_update.signal.emit()

            # See code.
            self._area_table_update.signal.emit()

        else:
            # See code.
            row_index = change_record['row_index']
            new_rect = change_record['new_rect']

            # See code.
            if row_index < 0 or row_index >= len(self.chosen_screen.area_list):
                return

            # See code.
            area_item = self.chosen_screen.area_list[row_index]
            area_item.pc_rect = new_rect

            # See code.
            self.area_table.blockSignals(True)
            self.area_table.item(row_index, self.AREA_FIELD_2_COLUMN['位置']).setText(f'({new_rect.x1}, {new_rect.y1}, {new_rect.x2}, {new_rect.y2})')
            self.area_table.blockSignals(False)

            # See code.
            self._image_update.signal.emit()

    def _on_merge_clicked(self) -> None:
        self.ctx.screen_loader.reload(from_separated_files=True)
        self.ctx.screen_loader.save(reload_after_save=False)
        self._existed_yml_update.signal.emit()
