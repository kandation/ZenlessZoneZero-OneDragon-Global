import contextlib

import numpy as np
from PySide6.QtCore import QPoint, QRect, QSize, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QDragEnterEvent,
    QDragLeaveEvent,
    QDragMoveEvent,
    QDropEvent,
    QImage,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QPen,
    QPixmap,
    QResizeEvent,
    QWheelEvent,
)
from PySide6.QtWidgets import QApplication, QLabel, QSizePolicy

from one_dragon_qt.utils.image_utils import scale_pixmap_for_high_dpi


class ZoomableClickImageLabel(QLabel):

    left_clicked_with_pos = Signal(int, int)
    right_clicked_with_pos = Signal(int, int)
    rect_selected = Signal(int, int, int, int)  # x,y  x,y
    image_pasted = Signal(object)  # ， numpy  (RGB )  (str)

    def __init__(self, parent=None):
        super().__init__(parent)

        # ，
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        # See code.
        self.scale_factor = 1.0
        self.min_scale = 0.05
        self.max_scale = 8.0
        self.original_pixmap: QPixmap = None
        self.current_scaled_pixmap = QPixmap()  # See code.

        # See code.
        self.is_dragging = False
        self.drag_started = False  # See code.
        self.last_drag_pos = QPoint()
        self.image_offset = QPoint(0, 0)  # See code.
        self.drag_threshold = 5  # See code.

        # See code.
        self.setAcceptDrops(True)
        # （ Ctrl+V ）
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        # See code.
        self.is_drag_over = False

        # See code.
        self.is_selecting = False
        self.selection_start = QPoint()
        self.selection_end = QPoint()

    def mousePressEvent(self, event: QMouseEvent):
        """
        鼠标按下事件，处理Ctrl+左键拖动、左键矩形选择、右键粘贴/单击
        """
        if event.button() == Qt.MouseButton.LeftButton:
            # Ctrl
            if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
                # Ctrl+
                self.is_dragging = True
                self.drag_started = False
                self.last_drag_pos = event.pos()
                self.is_selecting = False
            else:
                # See code.
                self.is_selecting = True
                self.selection_start = event.pos()
                self.selection_end = event.pos()
                self.is_dragging = False
                self.drag_started = False
        elif event.button() == Qt.MouseButton.RightButton:
            # See code.
            image_pos = self.map_display_to_image_coords(event.pos())
            if image_pos is not None:
                self.right_clicked_with_pos.emit(image_pos.x(), image_pos.y())

    def mouseMoveEvent(self, event: QMouseEvent):
        """
        鼠标移动事件，处理Ctrl+左键拖动图片和普通左键矩形选择
        """
        if self.is_dragging and (event.buttons() & Qt.MouseButton.LeftButton) and (event.modifiers() & Qt.KeyboardModifier.ControlModifier):
            # Ctrl+
            # See code.
            delta = event.pos() - self.last_drag_pos

            # ，
            if not self.drag_started:
                total_distance = delta.manhattanLength()
                if total_distance >= self.drag_threshold:
                    self.drag_started = True
                    self.setCursor(Qt.CursorShape.ClosedHandCursor)
                else:
                    return  # ，

            # See code.
            new_offset = self.image_offset + delta
            limited_offset = self._limit_image_bounds(new_offset)

            # See code.
            if limited_offset != self.image_offset:
                self.image_offset = limited_offset
                self.last_drag_pos = event.pos()
                # ，
                self.update()
        elif self.is_selecting and (event.buttons() & Qt.MouseButton.LeftButton):
            # See code.
            self.selection_end = event.pos()
            self.update()  # See code.

    def mouseReleaseEvent(self, event: QMouseEvent):
        """
        鼠标释放事件，结束拖动、结束矩形选择或触发点击
        """
        if event.button() == Qt.MouseButton.LeftButton:
            if self.is_dragging and self.drag_started:
                # Ctrl+
                self.is_dragging = False
                self.drag_started = False
                self.setCursor(Qt.CursorShape.ArrowCursor)
            elif self.is_selecting:
                # See code.
                self.is_selecting = False

                # See code.
                start_pos = self.map_display_to_image_coords(self.selection_start)
                end_pos = self.map_display_to_image_coords(self.selection_end)

                if start_pos is not None and end_pos is not None:
                    # （）
                    x1, y1 = start_pos.x(), start_pos.y()
                    x2, y2 = end_pos.x(), end_pos.y()

                    left = min(x1, x2)
                    top = min(y1, y2)
                    right = max(x1, x2)
                    bottom = max(y1, y2)

                    # （），
                    if abs(right - left) > 2 or abs(bottom - top) > 2:  # See code.
                        self.rect_selected.emit(left, top, right, bottom)
                    else:
                        # ，
                        self.left_clicked_with_pos.emit(x1, y1)

                # See code.
                self.update()
            else:
                # （）
                image_pos = self.map_display_to_image_coords(event.pos())
                if image_pos is not None:
                    self.left_clicked_with_pos.emit(image_pos.x(), image_pos.y())

                # See code.
                self.is_dragging = False
                self.drag_started = False
                self.setCursor(Qt.CursorShape.ArrowCursor)

    def dragEnterEvent(self, event: QDragEnterEvent):
        """拖拽进入事件，检查是否包含可接受的图片数据"""
        mime = event.mimeData()
        if mime is None:
            event.ignore()
            return

        accept = False
        if mime.hasImage():
            accept = True
        elif mime.hasUrls():
            urls = mime.urls()
            if urls:
                local_file = urls[0].toLocalFile()
                if local_file and self._is_supported_image_file(local_file):
                    accept = True

        if accept:
            event.acceptProposedAction()
            self.is_drag_over = True
            self.update()
        else:
            event.ignore()

    def dragMoveEvent(self, event: QDragMoveEvent):
        """拖拽移动事件，持续接受"""
        event.acceptProposedAction()

    def dragLeaveEvent(self, event: QDragLeaveEvent):
        """拖拽离开事件，移除视觉反馈"""
        self.is_drag_over = False
        self.update()
        event.accept()

    def dropEvent(self, event: QDropEvent):
        """放置事件，加载图片"""
        self.is_drag_over = False
        mime = event.mimeData()

        if self._try_emit_image_from_mime(mime):
            event.acceptProposedAction()
        else:
            event.ignore()

    def keyPressEvent(self, event: QKeyEvent):
        """键盘事件处理，支持 Ctrl+V 粘贴"""
        # Ctrl+V
        if event.key() == Qt.Key.Key_V and (event.modifiers() & Qt.KeyboardModifier.ControlModifier):
            clipboard = QApplication.clipboard()
            if self._try_emit_image_from_mime(clipboard.mimeData()):
                event.accept()
                return
        super().keyPressEvent(event)

    def _try_emit_image_from_mime(self, mime) -> bool:
        """
        尝试从 MIME 数据中提取图片并发出信号
        :param mime: QMimeData 对象
        :return: 是否成功提取并发出信号
        """
        if mime is None:
            return False

        # URL （，）
        if mime.hasUrls():
            urls = mime.urls()
            if urls:
                local_file = urls[0].toLocalFile()
                if local_file and self._is_supported_image_file(local_file):
                    self.image_pasted.emit(local_file)
                    return True

        # image （）
        if mime.hasImage():
            arr = self._qimage_to_numpy(mime.imageData())
            if arr is not None:
                self.image_pasted.emit(arr)
                return True

        return False

    def _qimage_to_numpy(self, image_data) -> np.ndarray | None:
        """
        将 QImage 转换为 numpy 数组 (RGB 格式)
        :param image_data: QImage 或 QPixmap
        :return: numpy 数组 (RGB) 或 None
        """
        if image_data is None:
            return None

        try:
            # QPixmap， QImage
            if isinstance(image_data, QPixmap):
                if image_data.isNull():
                    return None
                image_data = image_data.toImage()

            if not isinstance(image_data, QImage) or image_data.isNull():
                return None

            # RGB888
            image = image_data.convertToFormat(QImage.Format.Format_RGB888)
            width = image.width()
            height = image.height()
            bytes_per_line = image.bytesPerLine()

            # QImage
            ptr = image.bits()
            arr = np.array(ptr).reshape(height, bytes_per_line)
            # （）
            arr = arr[:, :width * 3].reshape(height, width, 3)
            return arr.copy()
        except Exception:
            return None

    def setPixmap(self, pixmap: QPixmap, preserve_state: bool = False):
        """
        保存原始图像并进行初次缩放
        :param pixmap: 要设置的图像
        :param preserve_state: 是否保留当前的缩放和位置状态
        """
        old_pixmap = self.original_pixmap
        self.original_pixmap = pixmap

        # See code.
        should_preserve = (preserve_state and
                          old_pixmap is not None and
                          pixmap is not None and
                          old_pixmap.size() == pixmap.size())

        if not should_preserve:
            self.image_offset = QPoint(0, 0)  # See code.
            # ，
            if self.width() > 0 and self.original_pixmap is not None:
                self.scale_factor = self.width() / self.original_pixmap.width()
                # See code.
                self.scale_factor = max(self.min_scale, min(self.max_scale, self.scale_factor))
            else:
                self.scale_factor = 1.0

        # See code.
        self.image_offset = self._limit_image_bounds(self.image_offset)
        # See code.
        self.update_scaled_pixmap()

    def setImage(self, image, preserve_state: bool = False):
        """
        设置图像的接口，兼容Cv2Image和QPixmap
        :param image: 图像对象
        :param preserve_state: 是否保留当前的缩放和位置状态
        """
        if image is None:
            self.original_pixmap = None
            self.current_scaled_pixmap = QPixmap()
            self.update()
            return

        # Cv2Image，QPixmap
        if hasattr(image, 'to_qpixmap'):
            pixmap = image.to_qpixmap()
        elif isinstance(image, QPixmap):
            pixmap = image
        else:
            # See code.
            try:
                pixmap = QPixmap(image)
            except Exception:
                return

        self.setPixmap(pixmap, preserve_state)

    def wheelEvent(self, event: QWheelEvent):
        """
        实现以鼠标位置为基点的滚轮缩放
        """
        if self.original_pixmap is None or self.original_pixmap.isNull():
            return

        # See code.
        mouse_pos = event.position().toPoint()

        # ，int()
        image_x = (mouse_pos.x() - self.image_offset.x()) / self.scale_factor
        image_y = (mouse_pos.y() - self.image_offset.y()) / self.scale_factor

        # See code.
        old_scale = self.scale_factor
        if event.angleDelta().y() > 0:
            new_scale = self.scale_factor * 1.1  # See code.
        else:
            new_scale = self.scale_factor / 1.1  # See code.

        # See code.
        new_scale = max(self.min_scale, min(self.max_scale, new_scale))

        # （），
        if abs(new_scale - old_scale) < 1e-9:
            return

        # ，
        self.scale_factor = new_scale

        new_offset_x = round(mouse_pos.x() - image_x * self.scale_factor)
        new_offset_y = round(mouse_pos.y() - image_y * self.scale_factor)
        self.image_offset = QPoint(new_offset_x, new_offset_y)

        # See code.
        self.image_offset = self._limit_image_bounds(self.image_offset)
        self.update_scaled_pixmap()

    def resizeEvent(self, event: QResizeEvent):
        """
        控件尺寸变化时，重新应用边界限制并更新显示
        """
        super().resizeEvent(event)
        if self.original_pixmap is not None and not self.original_pixmap.isNull():
            # See code.
            self.image_offset = self._limit_image_bounds(self.image_offset)
            # See code.
            self.update()

    def update_scaled_pixmap(self):
        """
        根据缩放比例更新用于绘制的pixmap，并请求重绘。
        这个函数只在缩放比例变化时调用。
        """
        if self.original_pixmap is None or self.original_pixmap.isNull():
            return

        # See code.
        new_width = int(self.original_pixmap.width() * self.scale_factor)
        new_height = int(self.original_pixmap.height() * self.scale_factor)
        target_size = QSize(new_width, new_height)

        self.current_scaled_pixmap = scale_pixmap_for_high_dpi(
            self.original_pixmap,
            target_size,
            self.devicePixelRatio()
        )

        # ，paintEvent
        self.update()

    def paintEvent(self, event: QPaintEvent):
        """
        在控件上高效地绘制图像和选择矩形。
        """
        # ，， pixmap
        if (self.current_scaled_pixmap.isNull()
            and self.original_pixmap is not None
            and not self.original_pixmap.isNull()
        ):
            # current_scaled_pixmap（/）
            with contextlib.suppress(Exception):
                self.update_scaled_pixmap()

        # ，paintEvent
        if self.current_scaled_pixmap.isNull():
            super().paintEvent(event)
            return

        painter = QPainter(self)
        # See code.
        painter.eraseRect(self.rect())

        # ，
        painter.drawPixmap(self.image_offset, self.current_scaled_pixmap)

        # ，
        if self.is_selecting:
            # See code.
            pen = QPen(Qt.GlobalColor.red, 2, Qt.PenStyle.DashLine)
            painter.setPen(pen)

            # See code.
            x1, y1 = self.selection_start.x(), self.selection_start.y()
            x2, y2 = self.selection_end.x(), self.selection_end.y()

            left = min(x1, x2)
            top = min(y1, y2)
            width = abs(x2 - x1)
            height = abs(y2 - y1)

            # See code.
            rect = QRect(left, top, width, height)
            painter.drawRect(rect)

        # ，（ + ）
        if getattr(self, 'is_drag_over', False):
            highlight_color = QColor(30, 144, 255)  # DodgerBlue
            # See code.
            painter.fillRect(self.rect(), QColor(highlight_color.red(), highlight_color.green(), highlight_color.blue(), 30))
            # See code.
            pen = QPen(highlight_color, 3, Qt.PenStyle.DashLine)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(self.rect().adjusted(1, 1, -2, -2))

    def map_display_to_image_coords(self, display_pos: QPoint) -> QPoint:
        """
        将显示坐标转换为原始图像坐标
        :param display_pos: 在控件上点击的坐标
        :return: 在原始图片上的坐标
        """
        if self.original_pixmap is None:
            return None

        # ，
        adjusted_pos = display_pos - self.image_offset

        # See code.
        image_x = int(adjusted_pos.x() / self.scale_factor)
        image_y = int(adjusted_pos.y() / self.scale_factor)

        return QPoint(image_x, image_y)

    def _is_supported_image_file(self, file_path: str) -> bool:
        """检查文件是否为支持的图片格式"""
        if not file_path:
            return False
        supported_exts = {'.png', '.jpg', '.jpeg', '.bmp', '.gif', '.webp'}
        try:
            lower = file_path.lower()
            for ext in supported_exts:
                if lower.endswith(ext):
                    return True
        except Exception:
            return False
        return False

    def _limit_image_bounds(self, offset: QPoint) -> QPoint:
        """
        限制图像偏移量，确保图像不会完全离开屏幕
        :param offset: 原始偏移量
        :return: 限制后的偏移量
        """
        if self.original_pixmap is None:
            return offset

        # See code.
        scaled_width = int(self.original_pixmap.width() * self.scale_factor)
        scaled_height = int(self.original_pixmap.height() * self.scale_factor)

        # See code.
        widget_width = self.width()
        widget_height = self.height()

        # # X
        # if scaled_width <= widget_width:
        # # ，
        #     min_x = 0
        #     max_x = widget_width - scaled_width
        #     limited_x = max(min_x, min(max_x, offset.x()))
        # else:
        # # ，
        #     min_x = -(scaled_width - widget_width // 2)
        #     max_x = widget_width // 2
        #     limited_x = max(min_x, min(max_x, offset.x()))

        # # Y
        # if scaled_height <= widget_height:
        # # ，
        #     min_y = 0
        #     max_y = widget_height - scaled_height
        #     limited_y = max(min_y, min(max_y, offset.y()))
        # else:
        # # ，
        #     min_y = -(scaled_height - widget_height // 2)
        #     max_y = widget_height // 2
        #     limited_y = max(min_y, min(max_y, offset.y()))

        # X
        if scaled_width <= widget_width:
            # ，
            min_x = 0
            max_x = widget_width - scaled_width
            limited_x = max(min_x, min(max_x, offset.x()))
        else:
            # ，
            min_x = -(scaled_width - widget_width)  # See code.
            max_x = 0  # See code.
            limited_x = max(min_x, min(max_x, offset.x()))

        # Y
        if scaled_height <= widget_height:
            # ，
            min_y = 0
            max_y = widget_height - scaled_height
            limited_y = max(min_y, min(max_y, offset.y()))
        else:
            # ，
            min_y = -(scaled_height - widget_height)  # See code.
            max_y = 0  # See code.
            limited_y = max(min_y, min(max_y, offset.y()))

        return QPoint(limited_x, limited_y)
