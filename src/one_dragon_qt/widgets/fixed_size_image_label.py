from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel, QSizePolicy

from one_dragon_qt.utils.image_utils import scale_pixmap_for_high_dpi


class FixedSizeImageLabel(QLabel):
    """
    Fixed-size image label, supports high DPI scaling and maintains aspect ratio.
    Can fix width to adapt height, or fix height to adapt width.
    """

    def __init__(self, fixed_width: int = 150, fixed_height: int = None, parent=None):
        super().__init__(parent)

        self.fixed_width = fixed_width
        self.fixed_height = fixed_height
        self.original_pixmap: QPixmap = None
        self.aspect_ratio_mode = "width_fixed" if fixed_height is None else "both_fixed"

        # See code.
        if self.aspect_ratio_mode == "width_fixed":
            # ，
            self.setFixedWidth(fixed_width)
            self.setMinimumHeight(20)  # See code.
            self.setMaximumHeight(16777215)  # See code.
            # ：，
            self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum)
        else:
            # See code.
            self.setFixedSize(fixed_width, fixed_height)
            # ：
            self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

        # See code.
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)

    def setPixmap(self, pixmap: QPixmap):
        """
        Set the image, automatically apply high DPI scaling and maintain aspect ratio.
        """
        if pixmap is None or pixmap.isNull():
            # See code.
            super().setPixmap(QPixmap())
            self.original_pixmap = None
            # See code.
            if self.aspect_ratio_mode == "width_fixed":
                self.resize(self.fixed_width, 20)
                self.setMinimumHeight(20)
                self.setMaximumHeight(20)
            return

        self.original_pixmap = pixmap

        # ，
        logical_target_height = None
        if self.aspect_ratio_mode == "width_fixed":
            original_width = pixmap.width()
            original_height = pixmap.height()
            if original_width > 0:
                aspect_ratio = original_height / original_width
                logical_target_height = int(self.fixed_width * aspect_ratio)

        scaled_pixmap = self._scale_pixmap_keep_ratio(pixmap)

        # ，
        if self.aspect_ratio_mode == "width_fixed" and logical_target_height is not None:
            # See code.
            self.setFixedHeight(logical_target_height)
            self.setMinimumHeight(logical_target_height)
            self.setMaximumHeight(logical_target_height)

        # See code.
        super().setPixmap(scaled_pixmap)

    def setImage(self, image):
        """
        Interface for setting images, compatible with Cv2Image and QPixmap.
        """
        if image is None:
            self.setPixmap(None)
            return

        if isinstance(image, QPixmap):
            pixmap = image
        else:
            # QImageQPixmap
            try:
                pixmap = QPixmap.fromImage(image)
            except Exception:
                return

        self.setPixmap(pixmap)

    def _scale_pixmap_keep_ratio(self, pixmap: QPixmap) -> QPixmap:
        """
        Scale the image proportionally, maintaining aspect ratio.
        """
        if pixmap is None or pixmap.isNull():
            return pixmap

        if self.aspect_ratio_mode == "width_fixed":
            # ：
            original_width = pixmap.width()
            original_height = pixmap.height()

            if original_width == 0:
                return pixmap

            # See code.
            aspect_ratio = original_height / original_width
            target_height = int(self.fixed_width * aspect_ratio)
            target_size = QSize(self.fixed_width, target_height)

        else:
            # ：
            target_size = QSize(self.fixed_width, self.fixed_height)

        # DPI，
        return scale_pixmap_for_high_dpi(
            pixmap,
            target_size,
            self.devicePixelRatio(),
            Qt.AspectRatioMode.KeepAspectRatio
        )

    def setFixedSize(self, width: int, height: int):
        """
        Override the setFixedSize method, also update internal fixed size parameters.
        """
        self.fixed_width = width
        self.fixed_height = height
        self.aspect_ratio_mode = "both_fixed"
        super().setFixedSize(width, height)

        # ，
        if self.original_pixmap is not None:
            scaled_pixmap = self._scale_pixmap_keep_ratio(self.original_pixmap)
            super().setPixmap(scaled_pixmap)

    def resizeEvent(self, event):
        """
        Handle widget resize event, reapply scaling.
        """
        super().resizeEvent(event)
        if self.original_pixmap is not None:
            # See code.
            if self.aspect_ratio_mode == "width_fixed":
                original_width = self.original_pixmap.width()
                original_height = self.original_pixmap.height()
                if original_width > 0:
                    aspect_ratio = original_height / original_width
                    logical_target_height = int(self.fixed_width * aspect_ratio)
                    self.setFixedHeight(logical_target_height)
                    self.setMinimumHeight(logical_target_height)
                    self.setMaximumHeight(logical_target_height)

            scaled_pixmap = self._scale_pixmap_keep_ratio(self.original_pixmap)
            super().setPixmap(scaled_pixmap)
