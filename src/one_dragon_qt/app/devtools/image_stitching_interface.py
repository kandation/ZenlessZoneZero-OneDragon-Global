import cv2
import numpy as np
from PySide6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QFileDialog, QMessageBox
from qfluentwidgets import (FluentIcon, PushButton, SpinBox, ComboBox,
                            BodyLabel)

from one_dragon.base.operation.one_dragon_context import OneDragonContext
from one_dragon.utils import cv2_utils
from one_dragon.utils.log_i18n import log_nt, log_pt
from one_dragon.utils.log_utils import log
from one_dragon_qt.widgets.image_viewer_widget import ImageViewerWidget
from one_dragon_qt.widgets.setting_card.multi_push_setting_card import MultiPushSettingCard
from one_dragon_qt.widgets.vertical_scroll_interface import VerticalScrollInterface
from one_dragon.i18n import Lng
from one_dragon.utils.i18_utils import gt


class ImageStitchingInterface(VerticalScrollInterface):
    """Image stitching interface"""

    def __init__(self, ctx: OneDragonContext, parent=None):
        self.ctx: OneDragonContext = ctx
        
        VerticalScrollInterface.__init__(
            self,
            content_widget=None,
            object_name='image_stitching_interface',
            nav_text_cn=Lng.UI_K_20C9AB3C3E,
            parent=parent,
        )
        
        # See code.
        self.base_image: np.ndarray | None = None  # See code.
        self.second_image: np.ndarray | None = None  # See code.
        self.merged_image: np.ndarray | None = None  # See code.
        
        # See code.
        self.stitch_direction: str = 'left'  # : left, right, top, bottom
        self.second_image_x: int = 0  # X
        self.second_image_y: int = 0  # Y
        self.overlap_width_ratio: float = 0.9  # See code.
        self.overlap_height_ratio: float = 0.9  # See code.

        # See code.
        self.saved_scale_percent: int = 100  # See code.
        self.should_preserve_scale: bool = False  # See code.

    def get_content_widget(self) -> QWidget:
        """
        Get main content widget.

        Create and return the main interface component with control panel and image display panel.

        Returns:
            QWidget: Configured main content widget.
        """
        # ，
        main_widget = QWidget()
        main_layout = QHBoxLayout(main_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(12)

        main_layout.addWidget(self._init_control_panel())
        main_layout.addWidget(self._init_image_display_panel(), stretch=1)

        return main_widget

    def _init_control_panel(self) -> QWidget:
        """
        Initialize control panel.

Creates a panel containing all control components, including image loading, stitching settings, matching controls, etc.

Returns:
    QWidget: Configured control panel widget.
        """
        control_widget = QWidget()
        control_layout = QVBoxLayout(control_widget)
        control_layout.setContentsMargins(0, 0, 0, 0)
        control_layout.setSpacing(12)

        # See code.
        self.load_base_btn = PushButton(text=gt('Load base map'))
        self.load_base_btn.clicked.connect(self.on_load_base_clicked)
        
        self.load_second_btn = PushButton(text=gt('Load second image'))
        self.load_second_btn.clicked.connect(self.on_load_second_clicked)
        
        load_card = MultiPushSettingCard(
            icon=FluentIcon.FOLDER,
            title=gt(Lng.UI_K_616A663A51),
            btn_list=[self.load_base_btn, self.load_second_btn]
        )
        control_layout.addWidget(load_card)

        # See code.
        self.direction_combo = ComboBox()
        self.direction_combo.addItems(['左边', '右边', '上边', '下边'])
        self.direction_combo.currentTextChanged.connect(self.on_direction_changed)

        direction_card = MultiPushSettingCard(
            icon=FluentIcon.ALIGNMENT,
            title=gt(Lng.UI_K_F764DD0D77),
            content=gt(Lng.UI_K_3EF6B08F81),
            btn_list=[self.direction_combo]
        )
        control_layout.addWidget(direction_card)

        # See code.
        self.overlap_width_input = SpinBox()
        self.overlap_width_input.setRange(0, 100)
        self.overlap_width_input.setValue(90)
        self.overlap_width_input.setSuffix('%')
        self.overlap_width_input.valueChanged.connect(self.on_overlap_changed)

        self.overlap_height_input = SpinBox()
        self.overlap_height_input.setRange(0, 100)
        self.overlap_height_input.setValue(90)
        self.overlap_height_input.setSuffix('%')
        self.overlap_height_input.valueChanged.connect(self.on_overlap_changed)

        overlap_card = MultiPushSettingCard(
            icon=FluentIcon.ZOOM,
            title=gt(Lng.UI_K_8F33FD0D6A),
            content=gt(Lng.UI_K_B774ED1FF3),
            btn_list=[
                BodyLabel('宽度:'), self.overlap_width_input,
                BodyLabel('高度:'), self.overlap_height_input
            ]
        )
        control_layout.addWidget(overlap_card)

        # See code.
        self.auto_match_btn = PushButton(text=gt('Auto Match'))
        self.auto_match_btn.clicked.connect(self.on_auto_match_clicked)
        
        match_card = MultiPushSettingCard(
            icon=FluentIcon.SEARCH,
            title=gt(Lng.UI_K_57B114BD7E),
            btn_list=[self.auto_match_btn]
        )
        control_layout.addWidget(match_card)

        # See code.
        self.offset_x_input = SpinBox()
        self.offset_x_input.setRange(-999, 999)
        self.offset_x_input.setValue(0)

        self.offset_y_input = SpinBox()
        self.offset_y_input.setRange(-999, 999)
        self.offset_y_input.setValue(0)

        self.apply_x_offset_btn = PushButton(text=gt('X offset'))
        self.apply_x_offset_btn.clicked.connect(self.on_apply_x_offset_clicked)

        self.apply_y_offset_btn = PushButton(text=gt('Y offset'))
        self.apply_y_offset_btn.clicked.connect(self.on_apply_y_offset_clicked)

        offset_card = MultiPushSettingCard(
            icon=FluentIcon.MOVE,
            title=gt(Lng.UI_K_33DA57577B),
            content=gt(Lng.UI_K_2477695EA0),
            btn_list=[
                BodyLabel('ΔX:'), self.offset_x_input, self.apply_x_offset_btn,
                BodyLabel('ΔY:'), self.offset_y_input, self.apply_y_offset_btn
            ]
        )
        control_layout.addWidget(offset_card)

        # See code.
        self.merge_btn = PushButton(text=gt('Merge images'))
        self.merge_btn.clicked.connect(self.on_merge_clicked)

        self.save_btn = PushButton(text=gt('Save Results'))
        self.save_btn.clicked.connect(self.on_save_clicked)

        self.clear_btn = PushButton(text=gt('Clear Image'))
        self.clear_btn.clicked.connect(self.on_clear_clicked)

        merge_card = MultiPushSettingCard(
            icon=FluentIcon.SAVE,
            title=gt(Lng.UI_K_F16D5ED2E8),
            btn_list=[self.merge_btn, self.save_btn, self.clear_btn]
        )
        control_layout.addWidget(merge_card)

        control_layout.addStretch(1)
        return control_widget

    def _init_image_display_panel(self) -> QWidget:
        """
        Initialize image display panel.

Creates a panel for displaying images, containing an image viewer widget.

Returns:
    QWidget: Configured image display panel.
        """
        display_widget = QWidget()
        display_layout = QVBoxLayout(display_widget)
        display_layout.setContentsMargins(0, 0, 0, 0)
        display_layout.setSpacing(12)

        # See code.
        self.image_viewer = ImageViewerWidget()
        display_layout.addWidget(self.image_viewer)

        return display_widget

    def _ensure_rgb_format(self, image: np.ndarray) -> np.ndarray:
        """
        Ensure the image is in RGB format.

        Convert input image to RGB, supports automatic conversion from grayscale and other formats.

        Args:
            image: Input image array.

        Returns:
            np.ndarray: RGB image array, or None if input is None.
        """
        if image is None:
            return None

        if image.ndim == 2:
            # RGB
            return cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
        elif image.ndim == 3:
            # 3，
            return image
        else:
            # ，
            return image

    def on_load_base_clicked(self):
        """
        Handle load base image button click event.

Opens a file dialog for the user to select the base image file, loads and displays the image.
Supports multiple image formats, automatically converts to RGB format.
        """
        file_path, _ = QFileDialog.getOpenFileName(
            self, '选择底图', '',
            'Image Files (*.png *.jpg *.jpeg *.bmp *.tiff)'
        )

        if file_path:
            try:
                image = cv2_utils.read_image(file_path)
                if image is None:
                    raise ValueError("无法读取图像文件")

                # RGB
                self.base_image = self._ensure_rgb_format(image)

                log.info(*log_pt('Load base map success: %(p0)s, shape: %(p1)s', file_path, self.base_image.shape))
                self._update_display()
                self._update_button_states()

            except Exception as e:
                QMessageBox.warning(self, '错误', f'加载底图失败: {str(e)}')

    def on_load_second_clicked(self):
        """
        Handle load second image button click event.

Opens a file dialog for the user to select the second image file, loads and displays the image.
Supports multiple image formats, automatically converts to RGB format.
After loading, automatically performs initial stitching based on the stitching direction.
        """
        file_path, _ = QFileDialog.getOpenFileName(
            self, '选择第二张图', '',
            'Image Files (*.png *.jpg *.jpeg *.bmp *.tiff)'
        )

        if file_path:
            try:
                image = cv2_utils.read_image(file_path)
                if image is None:
                    raise ValueError("无法读取图像文件")

                # RGB
                self.second_image = self._ensure_rgb_format(image)

                # See code.
                self.second_image_x, self.second_image_y = self._calculate_initial_position()

                # （）
                self.should_preserve_scale = True

                log.info(*log_pt('Load second image success: %(p0)s, shape: %(p1)s', file_path, self.second_image.shape))
                log.info(*log_pt('Auto stitch position: (%(p0)s, %(p1)s)', self.second_image_x, self.second_image_y))

                self._update_display()
                self._update_button_states()

            except Exception as e:
                QMessageBox.warning(self, '错误', f'加载第二张图失败: {str(e)}')

    def on_direction_changed(self, text: str):
        """
        Handle stitching direction change event.

When the user selects a different stitching direction, updates internal state and logs.

Args:
    text: The direction text selected by the user (in Chinese).
        """
        direction_map = {
            '左边': 'left',
            '右边': 'right',
            '上边': 'top',
            '下边': 'bottom'
        }
        self.stitch_direction = direction_map.get(text, 'left')
        log.info(*log_pt('Splice direction set to: %(p0)s', text))

    def on_overlap_changed(self):
        """
        Handle overlap ratio change event.

When the user adjusts the width or height overlap ratio, updates internal state and logs.
The overlap ratio is used to determine the region size for image matching.
        """
        self.overlap_width_ratio = self.overlap_width_input.value() / 100.0
        self.overlap_height_ratio = self.overlap_height_input.value() / 100.0
        log.info(*log_pt('Overlap ratio set: width %(p0)s%, height %(p1)s%', self.overlap_width_input.value(), self.overlap_height_input.value()))

    def on_auto_match_clicked(self):
        """
        Handle auto match button click event.

Executes the image auto-matching algorithm to compute the optimal position of the second image relative to the base image.
On successful match, updates the absolute coordinates of the second image and refreshes the display.
        """
        if self.base_image is None or self.second_image is None:
            QMessageBox.warning(self, '错误', '请先加载两张图像')
            return

        try:
            # ，
            match_offset_x, match_offset_y = self._perform_image_matching()

            # See code.
            self.second_image_x += match_offset_x
            self.second_image_y += match_offset_y

            # See code.
            self.should_preserve_scale = True

            # See code.
            self._update_display()

            log.info(*log_pt('Auto-match done, offset: (%(p0)s, %(p1)s)', match_offset_x, match_offset_y))
            log.info(*log_pt('New position of second image: (%(p0)s, %(p1)s)', self.second_image_x, self.second_image_y))

        except Exception as e:
            QMessageBox.warning(self, '错误', f'自动匹配失败: {str(e)}')
            log.error(*log_pt('Auto-match failed: %(p0)s', str(e)))

    def on_apply_x_offset_clicked(self):
        """
        Handle apply X offset button click event.

Cumulatively applies the X offset from the input box to the current position of the second image.
Each click offsets in the X direction based on the current position, achieving cumulative effect.
        """
        if self.second_image is None:
            QMessageBox.warning(self, '错误', '请先加载第二张图')
            return

        # X
        delta_x = self.offset_x_input.value()

        # See code.
        self.second_image_x += delta_x

        # See code.
        self.should_preserve_scale = True

        # See code.
        self._update_display()
        log.info(*log_pt('App X offset: Δ%(p0)s, new position: (%(p1)s, %(p2)s)', delta_x, self.second_image_x, self.second_image_y))

    def on_apply_y_offset_clicked(self):
        """
        Handle apply Y offset button click event.

Cumulatively applies the Y offset from the input box to the current position of the second image.
Each click offsets in the Y direction based on the current position, achieving cumulative effect.
        """
        if self.second_image is None:
            QMessageBox.warning(self, '错误', '请先加载第二张图')
            return

        # Y
        delta_y = self.offset_y_input.value()

        # See code.
        self.second_image_y += delta_y

        # See code.
        self.should_preserve_scale = True

        # See code.
        self._update_display()
        log.info(*log_pt('App Y offset: Δ%(p0)s, new position: (%(p1)s, %(p2)s)', delta_y, self.second_image_x, self.second_image_y))

    def on_merge_clicked(self):
        """
        Handle merge images button click event.

Merges the current base image and the second image into a new image at the current position.
The merged image becomes the new base image, and the second image is cleared.
        """
        if self.base_image is None or self.second_image is None:
            QMessageBox.warning(self, '错误', '请先加载两张图像')
            return

        try:
            # See code.
            self.merged_image = self._merge_images()

            # See code.
            self.base_image = self.merged_image.copy()
            self.second_image = None

            # See code.
            self.second_image_x = 0
            self.second_image_y = 0

            # （）
            self.should_preserve_scale = False

            # See code.
            self._update_display()
            self._update_button_states()

            log.info(*log_nt('Image merge completed'))

        except Exception as e:
            QMessageBox.warning(self, '错误', f'图像合并失败: {str(e)}')
            log.error(*log_pt('Image merge failed: %(p0)s', str(e)))

    def on_save_clicked(self):
        """
        Handle save result button click event.

Opens a file save dialog to save the current base image to the file specified by the user.
Supports saving in multiple image formats.
        """
        if self.base_image is None:
            QMessageBox.warning(self, '错误', '没有可保存的图像')
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self, '保存图像', '',
            'PNG Files (*.png);;JPG Files (*.jpg);;All Files (*)'
        )

        if file_path:
            try:
                cv2_utils.save_image(self.base_image, file_path)
                log.info(*log_pt('Image saved successfully: %(p0)s', file_path))
                QMessageBox.information(self, '成功', '图像保存成功')

            except Exception as e:
                QMessageBox.warning(self, '错误', f'保存失败: {str(e)}')

    def on_clear_clicked(self):
        """
        Handle the clear image button click event.

        Clear all loaded images (base image, second image, merged result) and reset all parameters.
        A confirmation dialog is shown before the operation to prevent accidental actions.
        """
        reply = QMessageBox.question(self, '确认清空',
                                   '确定要清空所有图像吗？',
                                   QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            self.base_image = None
            self.second_image = None
            self.merged_image = None

            # See code.
            self.second_image_x = 0
            self.second_image_y = 0

            # （）
            self.should_preserve_scale = False

            # See code.
            self._update_display()
            self._update_button_states()

            log.info(*log_nt('All images cleared'))

    def _update_display(self):
        """
        Update the image display.

        Update the display content based on the current loaded image state.
        If only the base image is loaded, display it; if two images are loaded, show the overlap preview.
        Keep the current zoom level and scroll position.
        """
        if self.base_image is None:
            # See code.
            empty_image = np.zeros((200, 200, 3), dtype=np.uint8)
            empty_image.fill(240)  # See code.
            self.image_viewer.set_image(empty_image)
            self.should_preserve_scale = False
            return

        # （）
        if self.should_preserve_scale:
            self.saved_scale_percent = self.image_viewer.scale_spinbox.value()

        # ，
        if self.second_image is not None:
            display_image = self._create_overlay_image()
        else:
            display_image = self.base_image.copy()

        # RGB，
        self.image_viewer.set_image(display_image)

        # （）
        if self.should_preserve_scale:
            # QTimer，
            from PySide6.QtCore import QTimer
            QTimer.singleShot(10, lambda: self._restore_scale_state())

    def _restore_scale_state(self):
        """
        Restore the zoom state.

        Force the image viewer's zoom level to the saved state.
        """
        if self.should_preserve_scale and hasattr(self.image_viewer, 'scale_spinbox'):
            current_scale = self.image_viewer.scale_spinbox.value()
            if current_scale != self.saved_scale_percent:
                self.image_viewer.scale_spinbox.setValue(self.saved_scale_percent)
                log.info(*log_pt('Restore zoom state: %(p0)s% (current: %(p1)s%)', self.saved_scale_percent, current_scale))

    def _update_button_states(self):
        """
        Update button states.

        Update the enabled/disabled state of each button based on the current image load state.
        Ensure the user can only perform actions at appropriate times.
        """
        has_base = self.base_image is not None
        has_second = self.second_image is not None
        has_both = has_base and has_second
        has_any = has_base or has_second

        self.auto_match_btn.setEnabled(has_both)
        self.apply_x_offset_btn.setEnabled(has_second)
        self.apply_y_offset_btn.setEnabled(has_second)
        self.merge_btn.setEnabled(has_both)
        self.save_btn.setEnabled(has_base)
        self.clear_btn.setEnabled(has_any)

    def _calculate_initial_position(self) -> tuple[int, int]:
        """
        Calculate the initial position of the second image.

        Calculate the initial position coordinates of the second image relative to the base image based on the currently selected stitching direction.

        Returns:
            tuple[int, int]: The initial X and Y coordinates of the second image
        """
        if self.base_image is None or self.second_image is None:
            return 0, 0

        base_h, base_w = self.base_image.shape[:2]
        second_h, second_w = self.second_image.shape[:2]

        if self.stitch_direction == 'left':
            # See code.
            x = -second_w
            y = 0
        elif self.stitch_direction == 'right':
            # See code.
            x = base_w
            y = 0
        elif self.stitch_direction == 'top':
            # See code.
            x = 0
            y = -second_h
        elif self.stitch_direction == 'bottom':
            # See code.
            x = 0
            y = base_h
        else:
            x = 0
            y = 0

        return x, y

    def _perform_image_matching(self) -> tuple[int, int]:
        """
        Execute the image matching algorithm.

        Use template matching to find the best match position in the overlapping region of the two images.

        Returns:
            tuple[int, int]: The matched offset (adjustment relative to the initial position)

        Raises:
            ValueError: If the matching region cannot be extracted or the match quality is too low
        """
        if self.base_image is None or self.second_image is None:
            return 0, 0

        # See code.
        base_region, second_region = self._extract_matching_regions()

        if base_region is None or second_region is None:
            raise ValueError("无法提取匹配区域")

        # See code.
        base_gray = cv2.cvtColor(base_region, cv2.COLOR_RGB2GRAY)
        second_gray = cv2.cvtColor(second_region, cv2.COLOR_RGB2GRAY)

        # See code.
        result = cv2.matchTemplate(base_gray, second_gray, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(result)

        if max_val < 0.3:  # See code.
            raise ValueError(f"匹配度过低: {max_val:.3f}")

        # See code.
        offset_x, offset_y = self._calculate_offset_from_match(max_loc)

        log.info(*log_pt('Match success, match rate: %(p0)s', max_val))
        return offset_x, offset_y

    def _extract_matching_regions(self) -> tuple[np.ndarray | None, np.ndarray | None]:
        """
        Extract image regions for matching.

        Based on the stitching direction and overlap ratio, extract the corresponding regions from the base image and the second image for template matching.

        Returns:
            tuple[np.ndarray | None, np.ndarray | None]: The base image matching region and the second image matching region
        """
        if self.base_image is None or self.second_image is None:
            return None, None

        base_h, base_w = self.base_image.shape[:2]
        second_h, second_w = self.second_image.shape[:2]

        if self.stitch_direction == 'left':
            # ，
            overlap_w = max(1, int(min(base_w, second_w) * self.overlap_width_ratio))
            overlap_h = max(1, int(min(base_h, second_h) * self.overlap_height_ratio))

            # See code.
            base_start_y = max(0, (base_h - overlap_h) // 2)
            second_start_y = max(0, (second_h - overlap_h) // 2)

            base_region = self.base_image[base_start_y:base_start_y + overlap_h, :overlap_w]
            second_region = self.second_image[second_start_y:second_start_y + overlap_h, second_w - overlap_w:]

        elif self.stitch_direction == 'right':
            # ，
            overlap_w = max(1, int(min(base_w, second_w) * self.overlap_width_ratio))
            overlap_h = max(1, int(min(base_h, second_h) * self.overlap_height_ratio))

            base_start_y = max(0, (base_h - overlap_h) // 2)
            second_start_y = max(0, (second_h - overlap_h) // 2)

            base_region = self.base_image[base_start_y:base_start_y + overlap_h, base_w - overlap_w:]
            second_region = self.second_image[second_start_y:second_start_y + overlap_h, :overlap_w]

        elif self.stitch_direction == 'top':
            # ，
            overlap_w = max(1, int(min(base_w, second_w) * self.overlap_width_ratio))
            overlap_h = max(1, int(min(base_h, second_h) * self.overlap_height_ratio))

            base_start_x = max(0, (base_w - overlap_w) // 2)
            second_start_x = max(0, (second_w - overlap_w) // 2)

            base_region = self.base_image[:overlap_h, base_start_x:base_start_x + overlap_w]
            second_region = self.second_image[second_h - overlap_h:, second_start_x:second_start_x + overlap_w]

        elif self.stitch_direction == 'bottom':
            # ，
            overlap_w = max(1, int(min(base_w, second_w) * self.overlap_width_ratio))
            overlap_h = max(1, int(min(base_h, second_h) * self.overlap_height_ratio))

            base_start_x = max(0, (base_w - overlap_w) // 2)
            second_start_x = max(0, (second_w - overlap_w) // 2)

            base_region = self.base_image[base_h - overlap_h:, base_start_x:base_start_x + overlap_w]
            second_region = self.second_image[:overlap_h, second_start_x:second_start_x + overlap_w]

        else:
            return None, None

        return base_region, second_region

    def _calculate_offset_from_match(self, match_loc: tuple[int, int]) -> tuple[int, int]:
        """
        Calculate offset from template match result.

        Convert the best match position obtained from template matching into the offset of the second image relative to its initial position.

        Args:
            match_loc: The best match position coordinates from template matching

        Returns:
            tuple[int, int]: The calculated X and Y direction offsets
        """
        match_x, match_y = match_loc

        if self.stitch_direction in ['left', 'right']:
            # ，
            offset_x = 0
            offset_y = match_y
        else:
            # ，
            offset_x = match_x
            offset_y = 0

        return offset_x, offset_y

    def _create_overlay_image(self) -> np.ndarray:
        """
        Create overlay image for display.

        Overlay the base image and the second image with transparency at the current position to preview the stitching result.

        Returns:
            np.ndarray: The overlay image array
        """
        if self.base_image is None or self.second_image is None:
            return self.base_image

        base_h, base_w = self.base_image.shape[:2]
        second_h, second_w = self.second_image.shape[:2]

        # See code.
        second_x = self.second_image_x
        second_y = self.second_image_y

        # See code.
        min_x = min(0, second_x)
        min_y = min(0, second_y)
        max_x = max(base_w, second_x + second_w)
        max_y = max(base_h, second_y + second_h)

        canvas_w = max_x - min_x
        canvas_h = max_y - min_y

        # See code.
        canvas = np.zeros((canvas_h, canvas_w, 3), dtype=np.uint8)

        # See code.
        base_start_x = -min_x
        base_start_y = -min_y
        canvas[base_start_y:base_start_y + base_h, base_start_x:base_start_x + base_w] = self.base_image

        # （）
        second_start_x = second_x - min_x
        second_start_y = second_y - min_y

        # See code.
        if (second_start_x < canvas_w and second_start_y < canvas_h and
            second_start_x + second_w > 0 and second_start_y + second_h > 0):

            # See code.
            x1 = max(0, second_start_x)
            y1 = max(0, second_start_y)
            x2 = min(canvas_w, second_start_x + second_w)
            y2 = min(canvas_h, second_start_y + second_h)

            # See code.
            src_x1 = x1 - second_start_x
            src_y1 = y1 - second_start_y
            src_x2 = src_x1 + (x2 - x1)
            src_y2 = src_y1 + (y2 - y1)

            # See code.
            alpha = 0.5
            canvas[y1:y2, x1:x2] = (
                canvas[y1:y2, x1:x2] * (1 - alpha) +
                self.second_image[src_y1:src_y2, src_x1:src_x2] * alpha
            ).astype(np.uint8)

        return canvas

    def _merge_images(self) -> np.ndarray:
        """
        Intelligently merge two images.

        Merge the base image and the second image at the current position to generate a new image.
        The second image will only fill into the blank areas (black or near-black areas) of the base image,
        without overwriting existing colored content.

        Returns:
            np.ndarray: The merged image array
        """
        if self.base_image is None or self.second_image is None:
            return self.base_image

        base_h, base_w = self.base_image.shape[:2]
        second_h, second_w = self.second_image.shape[:2]

        # See code.
        second_x = self.second_image_x
        second_y = self.second_image_y

        # See code.
        min_x = min(0, second_x)
        min_y = min(0, second_y)
        max_x = max(base_w, second_x + second_w)
        max_y = max(base_h, second_y + second_h)

        canvas_w = max_x - min_x
        canvas_h = max_y - min_y

        # See code.
        canvas = np.zeros((canvas_h, canvas_w, 3), dtype=np.uint8)

        # See code.
        base_start_x = -min_x
        base_start_y = -min_y
        canvas[base_start_y:base_start_y + base_h, base_start_x:base_start_x + base_w] = self.base_image

        # （）
        second_start_x = second_x - min_x
        second_start_y = second_y - min_y

        if (second_start_x < canvas_w and second_start_y < canvas_h and
            second_start_x + second_w > 0 and second_start_y + second_h > 0):

            x1 = max(0, second_start_x)
            y1 = max(0, second_start_y)
            x2 = min(canvas_w, second_start_x + second_w)
            y2 = min(canvas_h, second_start_y + second_h)

            src_x1 = x1 - second_start_x
            src_y1 = y1 - second_start_y
            src_x2 = src_x1 + (x2 - x1)
            src_y2 = src_y1 + (y2 - y1)

            # See code.
            canvas_region = canvas[y1:y2, x1:x2]
            second_region = self.second_image[src_y1:src_y2, src_x1:src_x2]

            # ：（RGB）
            # 30，
            threshold = 30
            base_is_dark = np.all(canvas_region <= threshold, axis=2)

            # See code.
            for c in range(3):  # RGB
                canvas_region[:, :, c] = np.where(
                    base_is_dark,
                    second_region[:, :, c],  # See code.
                    canvas_region[:, :, c]   # See code.
                )

        return canvas
