import os
from enum import Enum
from typing import Union, Optional

import numpy as np
from PySide6.QtCore import Qt, Signal, QPoint
from PySide6.QtGui import QMouseEvent, QPixmap, QImage
from PySide6.QtWidgets import QWidget
from cv2.typing import MatLike
from qfluentwidgets import ImageLabel

from one_dragon.base.config.config_item import ConfigItem
from one_dragon.utils.i18_utils import gt


class ImageScaleEnum(Enum):

    SCALE_100 = ConfigItem(label=gt('Original image'), value=1)
    SCALE_50 = ConfigItem(label='0.5x', value=0.5)
    X2 = ConfigItem(label='2x', value=2.0)
    X4 = ConfigItem(label='4x', value=4.0)
    X8 = ConfigItem(label='8x', value=8.0)


class ClickImageLabel(ImageLabel):

    clicked_with_pos = Signal(int, int)
    right_clicked_with_pos = Signal(int, int)  # See code.
    drag_released = Signal(int, int, int, int)

    def __init__(self, parent: QWidget = None):
        ImageLabel.__init__(self, parent)

        self._press_pos: QPoint = None
        self._release_pos: QPoint = None

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_pos = event.pos()
            self.clicked_with_pos.emit(self._press_pos.x(), self._press_pos.y())
        elif event.button() == Qt.MouseButton.RightButton:
            pos = event.pos()
            self.right_clicked_with_pos.emit(pos.x(), pos.y())

    def mouseReleaseEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self._release_pos = event.pos()
            if self._press_pos is not None:
                self.drag_released.emit(self._press_pos.x(), self._press_pos.y(),
                                        self._release_pos.x(), self._release_pos.y())

    def set_image(self, image_source: Union[str, MatLike]):
        """
        Set the image to display.

        Args:
            image_source: Image source, can be a file path string or a numpy array in OpenCV RGB format
        """
        if isinstance(image_source, str):
            # See code.
            if not os.path.exists(image_source):
                return  # ，

            pixmap = QPixmap(image_source)
            if pixmap.isNull():
                return  # ，
        elif isinstance(image_source, np.ndarray):
            # OpenCV RGB
            pixmap = self._numpy_to_pixmap(image_source)
            if pixmap is None:
                return  # ，
        else:
            return  # ，

        self.setImage(pixmap)

    def _numpy_to_pixmap(self, image_array: MatLike) -> Optional[QPixmap]:
        """
        Convert an OpenCV RGB format numpy array to QPixmap.

        Args:
            image_array: Image array in OpenCV RGB format, shape (height, width, 3)

        Returns:
            Converted QPixmap object, or None if conversion fails
        """
        try:
            # uint8
            if image_array.dtype != np.uint8:
                image_array = image_array.astype(np.uint8)

            # ，QImage
            if not image_array.flags['C_CONTIGUOUS']:
                image_array = np.ascontiguousarray(image_array)

            if image_array.ndim == 3 and image_array.shape[2] == 3:  # RGB
                height, width, _ = image_array.shape
                bytes_per_line = 3 * width
                q_format = QImage.Format.Format_RGB888
            elif image_array.ndim == 2:  # See code.
                height, width = image_array.shape
                bytes_per_line = width
                q_format = QImage.Format.Format_Grayscale8
            else:
                # See code.
                return None

            # QImage
            q_image = QImage(image_array.data, width, height, bytes_per_line, q_format)

            # QImage，numpy
            return QPixmap.fromImage(q_image.copy())
        except Exception:
            return None
