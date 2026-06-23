# coding: utf-8
import cv2
import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QHBoxLayout, QDialog, QPushButton, QFrame, QScrollArea


class ColorChannelDialog(QDialog):
    """
    Color channel display dialog
    Displays channel decomposition of four color spaces: RGB, HSV, YUV, LAB
    """

    def __init__(self, image: np.ndarray, parent: QWidget):
        super().__init__(parent=parent)
        self.setWindowTitle('色彩通道分析')
        self.setMinimumSize(1000, 700)
        self.resize(1200, 800)

        # See code.
        self.image = image

        # UI
        self._init_ui()

        # See code.
        self._generate_channel_images()

    def _init_ui(self):
        """UI"""
        main_layout = QVBoxLayout(self)
        
        # See code.
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        
        # See code.
        content_widget = QWidget()
        self.content_layout = QVBoxLayout(content_widget)
        self.content_layout.setSpacing(20)
        
        scroll_area.setWidget(content_widget)
        main_layout.addWidget(scroll_area)
        
        # See code.
        self.confirm_button = QPushButton('确定')
        self.confirm_button.clicked.connect(self.accept)
        main_layout.addWidget(self.confirm_button, 0, Qt.AlignmentFlag.AlignRight)

    def _generate_channel_images(self):
        """Generate channel images for various color spaces"""
        if self.image is None:
            return
            
        # RGB
        if len(self.image.shape) == 2:
            # ，RGB
            rgb_image = cv2.cvtColor(self.image, cv2.COLOR_GRAY2RGB)
        else:
            rgb_image = self.image.copy()
        
        # See code.
        color_spaces = {
            'RGB': self._get_rgb_channels(rgb_image),
            'HSV': self._get_hsv_channels(rgb_image),
            'YUV': self._get_yuv_channels(rgb_image),
            'LAB': self._get_lab_channels(rgb_image)
        }
        
        # See code.
        for space_name, (channels, channel_names) in color_spaces.items():
            self._create_color_space_row(space_name, channels, channel_names)

    def _get_rgb_channels(self, image: np.ndarray) -> tuple:
        """RGB"""
        r_channel = image[:, :, 0]
        g_channel = image[:, :, 1]
        b_channel = image[:, :, 2]
        return ([r_channel, g_channel, b_channel], ['R', 'G', 'B'])

    def _get_hsv_channels(self, image: np.ndarray) -> tuple:
        """HSV"""
        hsv_image = cv2.cvtColor(image, cv2.COLOR_RGB2HSV)
        h_channel = hsv_image[:, :, 0]
        s_channel = hsv_image[:, :, 1]
        v_channel = hsv_image[:, :, 2]
        return ([h_channel, s_channel, v_channel], ['H', 'S', 'V'])

    def _get_yuv_channels(self, image: np.ndarray) -> tuple:
        """YUV"""
        yuv_image = cv2.cvtColor(image, cv2.COLOR_RGB2YUV)
        y_channel = yuv_image[:, :, 0]
        u_channel = yuv_image[:, :, 1]
        v_channel = yuv_image[:, :, 2]
        return ([y_channel, u_channel, v_channel], ['Y', 'U', 'V'])

    def _get_lab_channels(self, image: np.ndarray) -> tuple:
        """LAB"""
        lab_image = cv2.cvtColor(image, cv2.COLOR_RGB2LAB)
        l_channel = lab_image[:, :, 0]
        a_channel = lab_image[:, :, 1]
        b_channel = lab_image[:, :, 2]
        return ([l_channel, a_channel, b_channel], ['L', 'A', 'B'])

    def _create_color_space_row(self, space_name: str, channels: list, channel_names: list):
        """Create a row for color space display"""
        # See code.
        row_frame = QFrame()
        row_frame.setFrameShape(QFrame.Shape.StyledPanel)
        row_layout = QVBoxLayout(row_frame)
        
        # See code.
        title_label = QLabel(f"{space_name} 色彩空间")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("font-weight: bold; font-size: 14px; margin: 5px;")
        row_layout.addWidget(title_label)
        
        # See code.
        channels_layout = QHBoxLayout()
        channels_layout.setSpacing(10)
        
        for i, (channel, name) in enumerate(zip(channels, channel_names)):
            channel_widget = self._create_channel_widget(channel, f"{space_name} - {name}")
            channels_layout.addWidget(channel_widget)
        
        row_layout.addLayout(channels_layout)
        self.content_layout.addWidget(row_frame)

    def _create_channel_widget(self, channel: np.ndarray, title: str) -> QWidget:
        """Create a single channel display widget"""
        widget = QFrame()
        widget.setFrameShape(QFrame.Shape.StyledPanel)
        layout = QVBoxLayout(widget)
        layout.setSpacing(8)
        layout.setContentsMargins(10, 10, 10, 10)

        # See code.
        title_label = QLabel(title)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("font-size: 12px; font-weight: bold; margin: 5px;")
        layout.addWidget(title_label)

        # See code.
        image_label = QLabel()
        image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        image_label.setMinimumSize(250, 180)
        image_label.setMaximumSize(350, 250)
        image_label.setScaledContents(True)
        image_label.setStyleSheet("border: 2px solid #ccc; background-color: #f5f5f5;")

        # QPixmap
        pixmap = self._channel_to_pixmap(channel)
        image_label.setPixmap(pixmap)

        layout.addWidget(image_label)
        return widget

    def _channel_to_pixmap(self, channel: np.ndarray) -> QPixmap:
        """Convert a single-channel image to QPixmap"""
        # uint8
        if channel.dtype != np.uint8:
            channel = np.clip(channel, 0, 255).astype(np.uint8)
        channel_copy = channel.copy()
        # QImage
        height, width = channel.shape
        q_image = QImage(channel_copy.data, width, height, width, QImage.Format.Format_Grayscale8)
        
        # QPixmap
        return QPixmap.fromImage(q_image)
