from functools import partial

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QWidget, QSizePolicy, QVBoxLayout, QHBoxLayout, QFileDialog, QApplication
from qfluentwidgets import (
    ComboBox, CheckBox, SpinBox, DoubleSpinBox, PushButton, ToolButton, PlainTextEdit, LineEdit,
    FluentIcon, SubtitleLabel, BodyLabel, InfoBar, InfoBarPosition, MessageBoxBase, Dialog,
    ListWidget, SimpleCardWidget, SingleDirectionScrollArea
)

from one_dragon.base.cv_process.cv_step import CvStep
from one_dragon.base.operation.one_dragon_context import OneDragonContext
from one_dragon.utils.i18_utils import gt
from one_dragon_qt.logic.image_analysis_logic import ImageAnalysisLogic
from one_dragon_qt.widgets.color_channel_dialog import ColorChannelDialog
from one_dragon_qt.widgets.color_tip import ColorTip
from one_dragon_qt.widgets.vertical_scroll_interface import VerticalScrollInterface
from one_dragon_qt.widgets.zoomable_image_label import ZoomableClickImageLabel
from one_dragon.i18n import Lng


class PipelineNameDialog(MessageBoxBase):
    """ Custom message box for entering pipeline name """

    def __init__(self, title: str, default_text: str = '', parent=None):
        super().__init__(parent)
        self.titleLabel = SubtitleLabel(title, self)
        self.name_edit = LineEdit(self)

        self.yesButton.setText(gt(Lng.UI_OK))
        self.cancelButton.setText(gt(Lng.UI_CANCEL))

        self.name_edit.setText(default_text)
        self.name_edit.setPlaceholderText(gt(Lng.UI_K_D73C4487DB))
        self.name_edit.setClearButtonEnabled(True)

        self.viewLayout.addWidget(self.titleLabel)
        self.viewLayout.addWidget(self.name_edit)

        self.widget.setMinimumWidth(360)


class DevtoolsImageAnalysisInterface(VerticalScrollInterface):
    _CREATE_NEW_PIPELINE_TEXT = '[ New Pipeline... ]'

    @classmethod
    def _create_new_pipeline_label(cls) -> str:
        return gt(cls._CREATE_NEW_PIPELINE_TEXT)

    def __init__(self, ctx: OneDragonContext, parent=None):
        self.ctx: OneDragonContext = ctx
        self.logic = ImageAnalysisLogic(ctx)
        self.param_layout: QVBoxLayout = None
        self.param_widgets = []  # ，
        self.param_widget_map = {}  # {param_name: input_widget}

        VerticalScrollInterface.__init__(
            self,
            content_widget=self._init_content_widget(),
            object_name='devtools_image_analysis_interface',
            parent=parent,
            nav_text_cn=Lng.UI_K_FF1324D808
        )

        self._init_signal_connections()

        self._update_pipeline_combo()
        self._update_ui_status()

    def _init_signal_connections(self):
        """
        Initialize signal and slot connections
        """
        self.open_btn.clicked.connect(self._on_open_image)
        self.image_label.right_clicked_with_pos.connect(self._on_image_right_clicked)
        self.image_label.rect_selected.connect(self._on_image_rect_selected)
        self.image_label.image_pasted.connect(self._on_image_pasted)
        self.del_btn.clicked.connect(self._on_delete_step)
        self.copy_btn.clicked.connect(self._on_copy_code_clicked)
        self.up_btn.clicked.connect(self._on_move_step_up)
        self.down_btn.clicked.connect(self._on_move_step_down)
        self.add_step_combo.currentIndexChanged.connect(self._on_add_step_by_combo)
        self.run_btn.clicked.connect(self._on_run_pipeline)
        self.screenshot_btn.clicked.connect(self._on_screenshot_clicked)
        self.toggle_view_btn.clicked.connect(self._on_toggle_view)
        self.color_channel_btn.clicked.connect(self._on_color_channel_clicked)
        self.pipeline_list_widget.currentItemChanged.connect(self._on_pipeline_selection_changed)

        # See code.
        self.pipeline_combo.currentIndexChanged.connect(self._on_pipeline_combo_changed)
        self.save_pipeline_btn.clicked.connect(self._on_save_pipeline)
        self.save_as_pipeline_btn.clicked.connect(self._on_save_as_pipeline)
        self.rename_pipeline_btn.clicked.connect(self._on_rename_pipeline)
        self.delete_pipeline_btn.clicked.connect(self._on_delete_pipeline_btn_clicked)

    def _init_content_widget(self) -> QWidget:
        """
        Initialize the main content widget (Container A)
        """
        # A，
        main_widget = QWidget()
        main_layout = QHBoxLayout(main_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(12)

        # B
        control_panel_b = self._init_control_panel()

        # C
        display_panel_c = self._init_display_panel()

        main_layout.addWidget(control_panel_b)
        main_layout.addWidget(display_panel_c, stretch=1)

        return main_widget

    def _init_control_panel(self) -> QWidget:
        """
        Initialize the left control panel (Container B), vertical layout
        """
        # B，
        scroll_area = SingleDirectionScrollArea()

        control_widget = QWidget()
        control_layout = QVBoxLayout(control_widget)
        control_layout.setContentsMargins(0, 0, 16, 0)
        control_layout.setSpacing(12)

        # B1:
        op_buttons_widget = self._init_op_buttons()

        # B2:
        pipeline_widget = self._init_pipeline_list_widget()

        # B3:
        param_widget = self._init_step_param_widget()

        # B4:
        result_widget = self._init_result_widget()

        control_layout.addWidget(op_buttons_widget)
        control_layout.addWidget(pipeline_widget)
        control_layout.addWidget(param_widget)
        control_layout.addWidget(result_widget)

        scroll_area.setWidget(control_widget)
        scroll_area.setWidgetResizable(True)

        return scroll_area

    def _init_display_panel(self) -> QWidget:
        """
        Initialize the right display panel (Container C), vertical layout
        """
        # C，
        display_widget = QWidget()
        display_layout = QVBoxLayout(display_widget)
        display_layout.setContentsMargins(0, 0, 0, 0)
        display_layout.setSpacing(12)

        # C1:
        self.image_label = ZoomableClickImageLabel()

        display_layout.addWidget(self.image_label, stretch=1)

        return display_widget

    def _init_op_buttons(self) -> QWidget:
        """
        Create the top operation buttons (B1)
        """
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addStretch(1)
        self.open_btn = PushButton(text=gt(Lng.UI_K_E2FB29CF31), icon=FluentIcon.DOCUMENT)
        layout.addWidget(self.open_btn)
        self.screenshot_btn = PushButton(text=gt(Lng.UI_K_369ABFF3BC), icon=FluentIcon.CAMERA)
        layout.addWidget(self.screenshot_btn)
        self.toggle_view_btn = PushButton(text=gt(Lng.UI_K_03816381EC))
        layout.addWidget(self.toggle_view_btn)
        self.run_btn = PushButton(text=gt(Lng.UI_K_1A6AA24E76), icon=FluentIcon.PLAY_SOLID)
        layout.addWidget(self.run_btn)
        self.color_channel_btn = PushButton(text=gt(Lng.UI_K_16DA16D3BF), icon=FluentIcon.INFO)
        layout.addWidget(self.color_channel_btn)
        layout.addStretch(1)
        return widget

    def _init_pipeline_list_widget(self) -> QWidget:
        """
        Create the pipeline step list widget (B2)
        """
        widget = SimpleCardWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(8)

        # See code.
        pipeline_manage_widget = self._init_pipeline_manage_widget()
        layout.addWidget(pipeline_manage_widget)

        # See code.
        self.pipeline_list_widget = ListWidget()
        layout.addWidget(self.pipeline_list_widget)

        # See code.
        step_manage_widget = self._init_step_manage_widget()
        layout.addWidget(step_manage_widget)

        return widget

    def _init_pipeline_manage_widget(self) -> QWidget:
        """
        Create pipeline management panel
        """
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        self.pipeline_combo = ComboBox()
        self.pipeline_combo.setPlaceholderText(gt(Lng.UI_K_6FC2694911))
        layout.addWidget(self.pipeline_combo, 1)

        self.save_pipeline_btn = PushButton(gt(Lng.UI_SAVE))
        layout.addWidget(self.save_pipeline_btn)

        self.save_as_pipeline_btn = PushButton(gt(Lng.UI_K_4D554A901C))
        layout.addWidget(self.save_as_pipeline_btn)

        self.rename_pipeline_btn = PushButton(gt(Lng.UI_K_C8CE4B36CB))
        layout.addWidget(self.rename_pipeline_btn)

        self.delete_pipeline_btn = PushButton(gt(Lng.UI_DELETE))
        layout.addWidget(self.delete_pipeline_btn)

        return widget

    def _init_step_manage_widget(self) -> QWidget:
        """
        Create step management panel
        """
        btn_widget = QWidget()
        btn_layout = QHBoxLayout(btn_widget)
        btn_layout.setContentsMargins(0, 0, 0, 0)
        self.add_step_combo = ComboBox()
        self.add_step_combo.setPlaceholderText(gt(Lng.UI_K_7A3F6A9EFD))
        self.add_step_combo.addItems(self.logic.get_available_step_names())
        self.add_step_combo.setCurrentIndex(-1)
        btn_layout.addStretch(1)
        btn_layout.addWidget(self.add_step_combo)
        self.del_btn = PushButton(gt(Lng.UI_K_407FD4F2FB))
        btn_layout.addWidget(self.del_btn)
        self.copy_btn = PushButton(gt(Lng.UI_K_9813426F60))
        btn_layout.addWidget(self.copy_btn)
        btn_layout.addSpacing(20)
        self.up_btn = ToolButton(FluentIcon.UP)
        btn_layout.addWidget(self.up_btn)
        self.down_btn = ToolButton(FluentIcon.DOWN)
        btn_layout.addWidget(self.down_btn)
        btn_layout.addStretch(1)
        return btn_widget

    def _init_step_param_widget(self) -> QWidget:
        """
        Create the parameter settings widget for a single step (B3)
        """
        widget = SimpleCardWidget()
        self.param_layout = QVBoxLayout(widget)
        self.param_layout.setContentsMargins(12, 8, 12, 8)
        self.param_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.param_title_label = SubtitleLabel(gt(Lng.UI_K_9E4AB3933A))
        self.param_layout.addWidget(self.param_title_label)

        return widget

    def _init_result_widget(self) -> QWidget:
        """
        Create the result text box (B4)
        """
        self.result_text = PlainTextEdit()
        self.result_text.setReadOnly(True)
        self.result_text.setObjectName('result_text')
        self.result_text.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.result_text.setFixedHeight(150)
        return self.result_text

    def _update_param_display(self):
        """
        Update the parameter display area based on the currently selected step.
        """
        self._clear_param_widgets()

        current_row = self.pipeline_list_widget.currentRow()
        if current_row < 0 or current_row >= len(self.logic.pipeline.steps):
            self.param_title_label.setText(gt(Lng.UI_K_9E4AB3933A))
            return

        step = self.logic.pipeline.steps[current_row]
        self.param_title_label.setText(f"{step.name} - {gt(Lng.UI_K_9E4AB3933A)}")

        description = step.get_description()
        if description:
            desc_label = BodyLabel(description)
            desc_label.setWordWrap(True)
            self.param_layout.addWidget(desc_label)
            self.param_widgets.append(desc_label)

        param_defs = step.get_params()
        for param_name, definition in param_defs.items():
            self._create_param_widget(step, param_name, definition)

        # ，，
        for param_name, definition in param_defs.items():
            if 'parent' not in definition:
                self._refresh_dependent_widgets(step, param_name)

    def _clear_param_widgets(self):
        """
        Clear all dynamically generated parameter widgets
        """
        for widget in self.param_widgets:
            self.param_layout.removeWidget(widget)
            widget.deleteLater()
        self.param_widgets.clear()
        self.param_widget_map.clear()

    def _create_param_row(self, label_text: str, input_widget: QWidget) -> QWidget:
        """
        Create a parameter row with a label and an input widget.
        :param label_text: Label text
        :param input_widget: Input widget
        :return:
        """
        row_widget = QWidget()
        row_layout = QHBoxLayout(row_widget)
        row_layout.setContentsMargins(0, 0, 0, 0)

        label_widget = BodyLabel(label_text)
        row_layout.addWidget(label_widget)
        row_layout.addStretch(1)
        row_layout.addWidget(input_widget)
        return row_widget

    def _create_param_widget(self, step: CvStep, param_name: str, definition: dict):
        """
        Create input widget for a single parameter
        """
        param_type = definition['type']
        label_text = definition.get('label', param_name)
        tooltip_text = definition.get('tooltip', None)

        def _set_tooltip(widget: QWidget):
            if tooltip_text:
                widget.setToolTip(tooltip_text)

        input_widget = None

        if param_type == 'tuple_int':
            # ，，
            component_labels = ['R', 'G', 'B'] if 'rgb' in param_name else ['H', 'S', 'V']
            current_value = step.params.get(param_name, definition.get('default', (0, 0, 0)))

            if not isinstance(current_value, (list, tuple)):
                current_value = definition.get('default', (0, 0, 0))
                step.params[param_name] = current_value

            for i in range(len(current_value)):
                sub_label_text = f"{label_text} {component_labels[i]}"
                spin_box = SpinBox()
                spin_box.setFixedWidth(160)
                param_range = definition.get('range', [(0, 255), (0, 255), (0, 255)])
                min_val, max_val = param_range[i] if isinstance(param_range[0], tuple) else param_range
                spin_box.setRange(min_val, max_val)
                spin_box.setValue(current_value[i])
                spin_box.valueChanged.connect(partial(self._on_tuple_param_changed, step, param_name, i))

                tuple_row = self._create_param_row(sub_label_text, spin_box)
                _set_tooltip(tuple_row)
                self.param_layout.addWidget(tuple_row)
                self.param_widgets.append(tuple_row)
            return  # ，

        elif param_type == 'int':
            spin_box = SpinBox()
            spin_box.setFixedWidth(160)
            min_val, max_val = definition.get('range', (0, 9999))
            spin_box.setRange(min_val, max_val)
            spin_box.setValue(step.params.get(param_name, definition.get('default', 0)))
            spin_box.valueChanged.connect(partial(self._on_param_value_changed, step, param_name))
            input_widget = spin_box
        elif param_type == 'bool':
            check_box = CheckBox()
            check_box.setChecked(step.params.get(param_name, definition.get('default', False)))
            check_box.stateChanged.connect(partial(self._on_param_value_changed, step, param_name))
            input_widget = check_box
        elif param_type == 'enum':
            combo_box = ComboBox()
            combo_box.addItems(definition.get('options', []))
            combo_box.setCurrentText(step.params.get(param_name, definition.get('default', '')))
            combo_box.currentTextChanged.connect(partial(self._on_param_value_changed, step, param_name))
            input_widget = combo_box
        elif param_type == 'float':
            spin_box = DoubleSpinBox()
            spin_box.setFixedWidth(160)
            min_val, max_val = definition.get('range', (0.0, 1.0))
            spin_box.setRange(min_val, max_val)
            spin_box.setValue(step.params.get(param_name, definition.get('default', 0.0)))
            spin_box.setSingleStep(0.1)
            spin_box.valueChanged.connect(partial(self._on_param_value_changed, step, param_name))
            input_widget = spin_box
        elif param_type == 'enum_template':
            combo_box = ComboBox()
            template_infos = self.logic.get_template_info_list()
            if not template_infos:
                combo_box.setPlaceholderText(gt(Lng.UI_K_9FD41BFF57))
                combo_box.setEnabled(False)
            else:
                template_names = [f"{t.sub_dir}/{t.template_id}" for t in template_infos]
                combo_box.addItems(template_names)
                combo_box.setCurrentText(step.params.get(param_name, definition.get('default', '')))
            combo_box.currentTextChanged.connect(partial(self._on_param_value_changed, step, param_name))
            input_widget = combo_box
        elif param_type == 'enum_screen_name':
            combo_box = ComboBox()
            screen_names = self.logic.get_screen_names()
            combo_box.addItems(screen_names)
            combo_box.setCurrentText(step.params.get(param_name, definition.get('default', '')))
            combo_box.currentTextChanged.connect(partial(self._on_param_value_changed, step, param_name))
            input_widget = combo_box
        elif param_type == 'enum_area_name':
            combo_box = ComboBox()
            # ， _refresh_dependent_widgets
            combo_box.setCurrentText(step.params.get(param_name, definition.get('default', '')))
            combo_box.currentTextChanged.connect(partial(self._on_param_value_changed, step, param_name))
            input_widget = combo_box

        if input_widget:
            row = self._create_param_row(label_text, input_widget)
            _set_tooltip(row)
            self.param_layout.addWidget(row)
            self.param_widgets.append(row)
            self.param_widget_map[param_name] = input_widget

    def _on_param_value_changed(self, step: CvStep, param_name: str, value):
        """
        When a parameter value changes, update the model and trigger dependency refresh.
        """
        # CheckBox， Qt.CheckState ， bool
        if isinstance(value, Qt.CheckState):
            value = (value == Qt.CheckState.Checked)

        # ，，
        if step.params.get(param_name) == value:
            return

        step.params[param_name] = value
        self._refresh_dependent_widgets(step, param_name)

    def _refresh_dependent_widgets(self, step: CvStep, changed_param_name: str):
        """
        Refresh all widgets that depend on a parameter
        """
        param_defs = step.get_params()

        for child_param_name, definition in param_defs.items():
            if definition.get('parent') == changed_param_name:
                child_input_widget = self.param_widget_map.get(child_param_name)
                if not child_input_widget or not isinstance(child_input_widget, ComboBox):
                    continue

                parent_value = step.params.get(changed_param_name)

                new_options = []
                child_param_type = definition.get('type')

                if child_param_type == 'enum_area_name':
                    new_options = self.logic.get_area_names_by_screen(parent_value) if parent_value else []

                child_input_widget.blockSignals(True)
                # ，UI
                current_child_value = step.params.get(child_param_name)
                child_input_widget.clear()
                child_input_widget.addItems(new_options)

                if current_child_value and current_child_value in new_options:
                    child_input_widget.setCurrentText(current_child_value)
                else:
                    # ，UI
                    if current_child_value is not None:
                        step.params[child_param_name] = ''
                    child_input_widget.setCurrentIndex(-1)

                child_input_widget.blockSignals(False)

    def _on_tuple_param_changed(self, step: CvStep, param_name: str, index: int, value: int):
        """
        When a tuple parameter value changes (special handling).
        """
        current_tuple = list(step.params.get(param_name, ()))
        if index < len(current_tuple):
            current_tuple[index] = value
            step.params[param_name] = tuple(current_tuple)

    def _on_simple_param_changed(self, step: CvStep, param_name: str, value):
        """
        Handle simple parameter value change
        """
        step.params[param_name] = value

    def _update_pipeline_list(self):
        """
        Refresh pipeline list display
        """
        self.pipeline_list_widget.clear()
        for step in self.logic.pipeline.steps:
            self.pipeline_list_widget.addItem(step.name)

    def _on_add_step_by_combo(self, index: int):
        """
        Add step after combo box selection
        """
        if index < 0:
            return

        step_name = self.add_step_combo.itemText(index)
        if not step_name:
            return

        # ，
        self.add_step_combo.setCurrentIndex(-1)

        self.logic.add_step(step_name)
        self._update_pipeline_list()
        self.pipeline_list_widget.setCurrentRow(len(self.logic.pipeline.steps) - 1)

    def _on_delete_step(self):
        """
        Delete currently selected step
        """
        current_row = self.pipeline_list_widget.currentRow()
        if current_row < 0:
            return

        self.logic.remove_step(current_row)
        self._update_pipeline_list()

        # ，
        if len(self.logic.pipeline.steps) == 0:
            self._update_param_display()
        else:
            # ，
            new_row = max(0, current_row - 1)
            self.pipeline_list_widget.setCurrentRow(new_row)

    def _on_copy_code_clicked(self):
        """
        Copy pipeline code to clipboard
        """
        code = self.logic.get_pipeline_code()
        clipboard = QApplication.clipboard()
        clipboard.setText(code)
        InfoBar.success(
            title=gt(Lng.OP_SUCCESS),
            content=gt(Lng.UI_K_395C1CA17F),
            duration=3000,
            parent=self,
            position=InfoBarPosition.TOP
        )

    def _on_move_step_up(self):
        """
        Move a step up
        """
        row = self.pipeline_list_widget.currentRow()
        if row > 0:
            self.logic.move_step_up(row)
            self._update_pipeline_list()
            self.pipeline_list_widget.setCurrentRow(row - 1)

    def _on_move_step_down(self):
        """
        Move a step down
        """
        row = self.pipeline_list_widget.currentRow()
        if 0 <= row < self.pipeline_list_widget.count() - 1:
            self.logic.move_step_down(row)
            self._update_pipeline_list()
            self.pipeline_list_widget.setCurrentRow(row + 1)

    def _on_pipeline_selection_changed(self):
        """
        When the pipeline step selection changes, update the parameter panel.
        """
        self._update_param_display()

    def _on_run_pipeline(self):
        """
        Execute the pipeline
        """
        if self.logic.context is None:
            InfoBar.error(
                title=gt(Lng.UI_ERROR),
                content=gt(Lng.UI_K_CD3D612893),
                duration=3000,
                parent=self,
                position=InfoBarPosition.TOP
            )
            return

        if self.logic.active_pipeline_name is None:
            InfoBar.error(
                title=gt(Lng.UI_ERROR),
                content=gt(Lng.UI_K_14FAA47BD1),
                duration=3000,
                parent=self,
                position=InfoBarPosition.TOP
            )
            return

        display_image, results = self.logic.execute_pipeline()
        self._display_image(display_image)

        # ，
        result_lines = []
        if self.logic.context.analysis_results:
            result_lines.extend(self.logic.context.analysis_results)
            result_lines.append("\n" + "="*20 + "\n")

        if self.logic.context.step_execution_times:
            result_lines.append(f"--- {gt(Lng.UI_K_EBAD1DC2AB)} ---")
            for step_name, t in self.logic.context.step_execution_times:
                result_lines.append(f"[{step_name}] - {t:.2f} ms")
            result_lines.append("-" * 20)
            result_lines.append(f"{gt(Lng.UI_K_A05128ED43)}: {self.logic.context.total_execution_time:.2f} ms")

        self.result_text.setPlainText('\n'.join(result_lines))
        self._update_toggle_button_text()

    def _on_toggle_view(self):
        """
        /
        """
        self.logic.toggle_display()
        self._display_image(self.logic.get_display_image())
        self._update_toggle_button_text()

    def _update_toggle_button_text(self):
        """
        Update toggle button text
        """
        self.toggle_view_btn.setText(self.logic.get_current_view_name())

    def _on_open_image(self):
        """
        Handle open image button
        """
        file_path, _ = QFileDialog.getOpenFileName(
            self, gt(Lng.UI_K_819CC023C2), '', 'Image Files (*.png *.jpg *.bmp)'
        )

        if not file_path:
            return

        if self.logic.load_image_from_path(file_path):
            self._display_image(self.logic.get_display_image())
            self._update_toggle_button_text()

    def _on_screenshot_clicked(self) -> None:
        """
        Handle screenshot button
        """
        _, screen = self.ctx.controller.screenshot()
        if screen is not None:
            if self.logic.load_image_from_array(screen):
                self._display_image(self.logic.get_display_image())
                self._update_toggle_button_text()

    def _on_image_pasted(self, image_data) -> None:
        """
        :param image_data:  (str)  numpy  (RGB )
        :return:
        """
        if isinstance(image_data, str):
            # ， logic
            if self.logic.load_image_from_path(image_data):
                self._display_image(self.logic.get_display_image())
                self._update_toggle_button_text()
        else:
            # numpy ， context
            if self.logic.load_image_from_array(image_data):
                self._display_image(self.logic.get_display_image())
                self._update_toggle_button_text()

    def _display_image(self, image_np: np.ndarray):
        """
        UI
        :param image_np: np
        """
        if image_np is None:
            return

        # See code.
        ndim = image_np.ndim
        if ndim not in (2, 3):
            return

        height, width = image_np.shape[0], image_np.shape[1]

        # uint8
        arr = np.ascontiguousarray(image_np.astype(np.uint8, copy=False))

        if ndim == 2:  # See code.
            q_image = QImage(arr.data, width, height, int(arr.strides[0]), QImage.Format.Format_Grayscale8).copy()
        elif ndim == 3:  # See code.
            channel = image_np.shape[2]
            if channel == 3:
                q_image = QImage(arr.data, width, height, int(arr.strides[0]), QImage.Format.Format_RGB888).copy()
            elif channel == 4:
                q_image = QImage(arr.data, width, height, int(arr.strides[0]), QImage.Format.Format_RGBA8888).copy()
            else:
                return

        pixmap = QPixmap.fromImage(q_image)
        self.image_label.setPixmap(pixmap, preserve_state=True)

    def _on_image_right_clicked(self, x: int, y: int):
        """
        Handle image right-click
        """
        if self.logic.context is None:
            return

        color_info = self.logic.get_color_info_at(x, y)
        if color_info is None:
            return

        # See code.
        color_infos = []

        # See code.
        if color_info.get('display_rgb') and color_info.get('display_hsv'):
            color_infos.append({
                'pos': color_info.get('pos'),
                'rgb': color_info.get('display_rgb'),
                'hsv': color_info.get('display_hsv'),
                'title': gt(Lng.UI_K_F83127025E)
            })

        # See code.
        if color_info.get('source_rgb') and color_info.get('source_hsv'):
            color_infos.append({
                'pos': color_info.get('source_pos'),
                'rgb': color_info.get('source_rgb'),
                'hsv': color_info.get('source_hsv'),
                'title': gt(Lng.UI_K_DD4971D3BA)
            })

        # See code.
        if color_infos:
            ColorTip.show_color_tip(self.image_label, color_infos, self)

    def _on_image_rect_selected(self, left: int, top: int, right: int, bottom: int):
        """
        Handle rectangle selection
        """
        if self.logic.context is None:
            return

        # HSV
        hsv_result = self.logic.get_hsv_analysis_in_rect(left, top, right, bottom)

        # See code.
        content = f"({left}, {top}) - ({right}, {bottom})"

        if hsv_result:
            center_hsv = hsv_result['center_hsv']
            diff_hsv = hsv_result['diff_hsv']

            content += f"\nHSV中心: {center_hsv}"
            content += f"\nHSV差值: {diff_hsv}"

        # See code.
        InfoBar.success(
            title=gt(Lng.UI_K_C7A675DFF9),
            content=content,
            duration=5000,
            parent=self,
            position=InfoBarPosition.TOP
        )

    def _on_color_channel_clicked(self):
        """
        Handle color channel button click
        """
        if self.logic.context is None:
            InfoBar.error(
                title=gt(Lng.UI_ERROR),
                content=gt(Lng.UI_K_CD3D612893),
                duration=3000,
                parent=self,
                position=InfoBarPosition.TOP
            )
            return

        # See code.
        display_image = self.logic.get_display_image()
        if display_image is None:
            InfoBar.error(
                title=gt(Lng.UI_ERROR),
                content=gt(Lng.UI_K_EFDA06D72C),
                duration=3000,
                parent=self,
                position=InfoBarPosition.TOP
            )
            return

        # See code.
        dialog = ColorChannelDialog(display_image, self.window())
        dialog.exec()

    def _update_pipeline_combo(self):
        """
        Refresh pipeline combo box
        """
        self.pipeline_combo.blockSignals(True)
        current_text = self.pipeline_combo.currentText()
        self.pipeline_combo.clear()

        pipelines = self.logic.get_pipeline_names()
        all_items = [self._create_new_pipeline_label()] + pipelines
        self.pipeline_combo.addItems(all_items)

        if current_text in all_items or current_text == self._CREATE_NEW_PIPELINE_TEXT:
            self.pipeline_combo.setCurrentText(current_text)
        else:
            self.pipeline_combo.setCurrentIndex(0)
        self.pipeline_combo.blockSignals(False)

    def _update_ui_status(self):
        """
        Update UI control enabled/disabled based on current state.
        """
        is_new = self.logic.active_pipeline_name is None
        self.run_btn.setEnabled(not is_new)
        self.save_pipeline_btn.setEnabled(not is_new)
        self.rename_pipeline_btn.setEnabled(not is_new)
        self.delete_pipeline_btn.setEnabled(not is_new)
        self.save_as_pipeline_btn.setEnabled(True)  # See code.

    def _on_pipeline_combo_changed(self, index: int):
        """
        Handle pipeline combo box change
        """
        if index < 0:
            return

        pipeline_name = self.pipeline_combo.itemText(index)
        if pipeline_name == self._create_new_pipeline_label():
            self.logic.active_pipeline_name = None
            self.logic.pipeline.steps.clear()
        else:
            if not self.logic.load_pipeline(pipeline_name):
                InfoBar.error(gt(Lng.OP_K_ACD5CB847A), f"{gt(Lng.UI_K_27FFCB357E)} {pipeline_name} {gt(Lng.UI_K_866B795EAE)}", parent=self)
                return

        self._update_pipeline_list()
        self._update_param_display()
        self._update_ui_status()

    def _on_save_pipeline(self):
        """
        Save current pipeline
        """
        if self.logic.save_pipeline(self.logic.active_pipeline_name):
            InfoBar.success(gt(Lng.OP_SUCCESS), f"{gt(Lng.UI_K_27FFCB357E)} {self.logic.active_pipeline_name} {gt(Lng.UI_K_F8DFEDCD8A)}", parent=self)
        else:
            InfoBar.error(gt(Lng.OP_K_ACD5CB847A), gt(Lng.UI_K_C357DC6EE7), parent=self)

    def _on_save_as_pipeline(self):
        """
        Save pipeline as
        """
        dialog = PipelineNameDialog(gt(Lng.UI_K_4D554A901C), parent=self.window())
        if dialog.exec():
            text = dialog.name_edit.text()
            if text:
                if self.logic.save_pipeline(text):
                    self._update_pipeline_combo()
                    self.pipeline_combo.setCurrentText(text)
                    self._update_ui_status()
                    InfoBar.success(gt(Lng.OP_SUCCESS), f"{gt(Lng.UI_K_327CE24E63)} {text}", parent=self)
                else:
                    InfoBar.error(gt(Lng.OP_K_ACD5CB847A), gt(Lng.UI_K_7F1A6D4B12), parent=self)

    def _on_rename_pipeline(self):
        """
        Rename pipeline
        """
        old_name = self.logic.active_pipeline_name
        if not old_name:
            return

        dialog = PipelineNameDialog(gt(Lng.UI_K_C8CE4B36CB), default_text=old_name, parent=self.window())
        if dialog.exec():
            new_name = dialog.name_edit.text()
            if new_name and new_name != old_name:
                self.logic.rename_pipeline(old_name, new_name)
                self._update_pipeline_combo()
                self.pipeline_combo.setCurrentText(new_name)
                InfoBar.success(gt(Lng.OP_SUCCESS), f"{gt(Lng.UI_K_31D1C5653F)} {new_name}", parent=self)

    def _on_delete_pipeline_btn_clicked(self):
        """
        Delete currently selected pipeline
        """
        name_to_delete = self.logic.active_pipeline_name
        if not name_to_delete:
            return

        dialog = Dialog(gt(Lng.UI_K_631CD22018), f"{gt(Lng.UI_K_AAB3049804)} `{name_to_delete}` ?\n{gt(Lng.UI_K_F89F4C7674)}", self.window())
        if not dialog.exec():
            return

        self.logic.delete_pipeline(name_to_delete)
        self._update_pipeline_combo()
        self.logic.pipeline.steps.clear()
        self._update_pipeline_list()
        self._update_param_display()
        self._update_ui_status()
        InfoBar.success(gt(Lng.OP_SUCCESS), f"{gt(Lng.UI_K_27FFCB357E)} {name_to_delete} {gt(Lng.UI_K_5CC232620C)}", parent=self)
