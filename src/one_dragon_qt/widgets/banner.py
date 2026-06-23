import os

import cv2
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import (
    QColor,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPixmap,
)
from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtMultimediaWidgets import QGraphicsVideoItem
from PySide6.QtWidgets import QGraphicsScene, QGraphicsView, QWidget

from one_dragon_qt.utils.color_utils import extract_dominant_hue, hue_to_theme_color
from one_dragon_qt.utils.image_utils import scale_pixmap_for_high_dpi

DEFAULT_THEME_COLOR: tuple[int, int, int] = (64, 158, 255)


class GradientOverlay(QWidget):
    """Banner  +"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def paintEvent(self, event):
        """Draw fixed black gradient masks at the top and right"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        clip_path = QPainterPath()
        clip_path.addRect(self.rect())
        painter.setClipPath(clip_path)

        # ，
        top_h = max(22, min(44, int(self.height() * 0.07)))
        right_w = max(76, min(120, int(self.width() * 0.1)))

        top_gradient = QLinearGradient(0, 0, 0, top_h)
        top_gradient.setColorAt(0.0, QColor(0, 0, 0, 110))
        top_gradient.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.fillRect(0, 0, self.width(), top_h, top_gradient)

        right_gradient = QLinearGradient(self.width() - right_w, 0, self.width(), 0)
        right_gradient.setColorAt(0.0, QColor(0, 0, 0, 0))
        right_gradient.setColorAt(1.0, QColor(0, 0, 0, 170))
        painter.fillRect(self.width() - right_w, 0, right_w, self.height(), right_gradient)


class Banner(QWidget):
    """Displays a fixed-size banner widget with rounded corners, supporting images and videos."""

    def __init__(self, media_path: str, parent=None):
        QWidget.__init__(self, parent)
        self.media_path = media_path
        self.is_video = False
        self.banner_image = None
        self.scaled_image = None
        self.theme_color: tuple[int, int, int] = DEFAULT_THEME_COLOR

        # See code.
        self.media_player = None
        self.graphics_view = None
        self.scene = None
        self.video_item = None
        self._was_playing = False
        self._video_fallback_image = None

        # widget
        self._overlay = GradientOverlay(self)
        self._overlay.setGeometry(self.rect())
        self._overlay.show()

        self.set_media(media_path)

    def set_media(self, media_path: str) -> None:
        """Initialize media (image or video)."""
        self.media_path = media_path
        if not os.path.isfile(media_path):
            self.is_video = False
            self.banner_image = self._create_fallback_image()
            self.theme_color = DEFAULT_THEME_COLOR
            self._update_scaled_image()
            return

        # （）
        self.is_video = self._is_video_file(media_path)

        if self.is_video:
            self._init_video(media_path)
        else:
            self._cleanup_video()
            self.banner_image = self._load_image(media_path)
            self.theme_color = self._extract_theme_color(self.banner_image)
            self._update_scaled_image()

    def _extract_first_video_frame(self, video_path: str) -> QImage | None:
        """Extract the first frame directly from the source video file to avoid theme color being affected by the current frame of the player."""
        capture = cv2.VideoCapture(video_path)
        if not capture.isOpened():
            return None

        try:
            ok, frame = capture.read()
            if not ok or frame is None:
                return None

            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w, c = rgb_frame.shape
            bytes_per_line = c * w
            return QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format.Format_RGB888).copy()
        finally:
            capture.release()

    def _is_video_file(self, file_path: str) -> bool:
        """Check if the file is a video format"""
        # See code.
        ext = os.path.splitext(file_path)[1].lower()
        if ext in ['.webm', '.mp4', '.avi', '.mov', '.mkv']:
            return True

        # ，（magic bytes）
        try:
            with open(file_path, 'rb') as f:
                header = f.read(12)
        except OSError:
            return False

        if not header:
            return False

        # WebM: 1A 45 DF A3
        if header[:4] == b'\x1a\x45\xdf\xa3':
            return True

        # MP4/MOV: 4 ftyp
        if len(header) >= 8 and header[4:8] == b'ftyp':
            return True

        # AVI: RIFF....AVI
        if header[:4] == b'RIFF' and header[8:12] == b'AVI ':
            return True

        return False

    def _init_video(self, video_path: str) -> None:
        """Initialize video playback using hardware acceleration."""
        try:
            self._cleanup_video()
            self.banner_image = self._extract_first_video_frame(video_path)
            self.theme_color = self._extract_theme_color(self.banner_image)
            # See code.
            self._update_video_fallback_image()

            # （Qt ）
            self.media_player = QMediaPlayer(self)

            # See code.
            self.graphics_view = QGraphicsView(self)
            self.graphics_view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.graphics_view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.graphics_view.setFrameShape(QGraphicsView.Shape.NoFrame)
            self.graphics_view.setStyleSheet("background: transparent;")

            # See code.
            self.graphics_view.setRenderHints(
                QPainter.RenderHint.Antialiasing |
                QPainter.RenderHint.SmoothPixmapTransform |
                QPainter.RenderHint.TextAntialiasing
            )
            self.graphics_view.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.MinimalViewportUpdate)
            self.graphics_view.setOptimizationFlag(QGraphicsView.OptimizationFlag.DontSavePainterState, True)
            self.graphics_view.setCacheMode(QGraphicsView.CacheModeFlag.CacheBackground)

            # See code.
            self.graphics_view.setGeometry(self.rect())

            # See code.
            self.graphics_view.lower()

            self.scene = QGraphicsScene(self)
            self.graphics_view.setScene(self.scene)

            self.video_item = QGraphicsVideoItem()
            self.scene.addItem(self.video_item)

            # See code.
            self.media_player.setVideoOutput(self.video_item)

            # See code.
            self.media_player.setSource(QUrl.fromLocalFile(video_path))

            # See code.
            infinite_loops = getattr(QMediaPlayer, "Infinite", None)
            if infinite_loops is None and hasattr(QMediaPlayer, "Loops"):
                infinite_loops = getattr(QMediaPlayer.Loops, "Infinite", -1)
            if infinite_loops is None:
                infinite_loops = -1
            self.media_player.setLoops(int(infinite_loops))

            # ，
            self.video_item.nativeSizeChanged.connect(self._on_video_size_changed)

            # See code.
            self.graphics_view.show()

            # See code.
            self.media_player.play()

        except Exception:
            # See code.
            self.is_video = False
            self._cleanup_video()
            self.banner_image = self._create_fallback_image()
            self._update_scaled_image()

    def _on_video_size_changed(self, size) -> None:
        """When the video size changes (load complete), adjust the view and extract the first frame."""
        # See code.
        self._resize_video_view()

    def _cleanup_video(self) -> None:
        """Clean up video player resources"""
        if self.media_player:
            self.media_player.stop()
            self.media_player.deleteLater()
            self.media_player = None
            self._was_playing = False

        if self.graphics_view:
            self.graphics_view.deleteLater()
            self.graphics_view = None

        if self.scene:
            self.scene.deleteLater()
            self.scene = None

        self.video_item = None

    def pause_media(self) -> None:
        """Pause video playback"""
        if self.is_video and self.media_player:
            self._was_playing = self.media_player.playbackState() == QMediaPlayer.PlaybackState.PlayingState
            if self._was_playing:
                self.media_player.pause()
        else:
            self._was_playing = False

    def resume_media(self) -> None:
        """Resume media playback"""
        if self.is_video and self.media_player and self._was_playing:
            self.media_player.play()
            self._was_playing = False

    def release_media(self) -> None:
        """Release current media resources, facilitating external file updates."""
        if not self.is_video:
            return

        self._cleanup_video()
        self.is_video = False
        self.banner_image = self._create_fallback_image()
        self.scaled_image = None
        self._update_scaled_image()
        self.update()

    def _resize_video_view(self) -> None:
        """Resize the video view"""
        if not self.graphics_view or not self.video_item:
            return

        # （ widget）
        self.graphics_view.setGeometry(self.rect())

        # See code.
        video_size = self.video_item.nativeSize()
        if video_size.isEmpty():
            # ，
            return

        # （）
        # （）
        if self.width() == 0 or self.height() == 0:
            return

        widget_ratio = self.width() / self.height()
        video_ratio = video_size.width() / video_size.height()

        if widget_ratio > video_ratio:
            # ，
            scale = self.width() / video_size.width()
        else:
            # ，
            scale = self.height() / video_size.height()

        # See code.
        self.video_item.setSize(video_size * scale)

        # See code.
        scene = self.graphics_view.scene()
        if scene:
            scene.setSceneRect(self.video_item.boundingRect())

        # See code.
        self.graphics_view.centerOn(self.video_item)

    def _load_image(self, image_path: str) -> QImage:
        """Load image, or create a gradient fallback image"""
        if os.path.isfile(image_path):
            return QImage(image_path)
        return self._create_fallback_image()

    def _create_fallback_image(self) -> QImage:
        """Create a gradient fallback image"""
        fallback_image = QImage(2560, 1280, QImage.Format.Format_RGB32)
        fallback_image.fill(Qt.GlobalColor.gray)
        return fallback_image

    @staticmethod
    def _extract_theme_color(image: QImage | None) -> tuple[int, int, int]:
        hue = extract_dominant_hue(image)
        if hue is None:
            return DEFAULT_THEME_COLOR
        return hue_to_theme_color(hue)

    def _update_scaled_image(self) -> None:
        """Update the scaled image"""
        if self.is_video or not self.banner_image:
            return

        if self.banner_image.isNull():
            return

        original_pixmap = QPixmap.fromImage(self.banner_image)
        self.scaled_image = scale_pixmap_for_high_dpi(
            original_pixmap,
            self.size(),
            self.devicePixelRatio(),
            Qt.AspectRatioMode.KeepAspectRatioByExpanding
        )
        self.update()

    def _update_video_fallback_image(self) -> None:
        """Update the video fallback first frame (displayed at the bottom of the Widget during video loading/resume)."""
        if not self.banner_image or self.banner_image.isNull():
            self._video_fallback_image = None
            return
        original_pixmap = QPixmap.fromImage(self.banner_image)
        self._video_fallback_image = scale_pixmap_for_high_dpi(
            original_pixmap,
            self.size(),
            self.devicePixelRatio(),
            Qt.AspectRatioMode.KeepAspectRatioByExpanding
        )

    def paintEvent(self, event):
        """Override paintEvent to draw the scaled image (in video mode, draw the first frame as fallback bottom image)"""
        img = self._video_fallback_image if self.is_video else self.scaled_image
        if not img:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        # See code.
        path = QPainterPath()
        path.addRect(self.rect())
        painter.setClipPath(path)

        # ，
        pixel_ratio = img.devicePixelRatio()
        logical_width = img.width() // pixel_ratio
        logical_height = img.height() // pixel_ratio
        x = int((self.width() - logical_width) // 2)
        y = int((self.height() - logical_height) // 2)

        # See code.
        painter.drawPixmap(x, y, img)

    def resizeEvent(self, event):
        """resizeEvent"""
        if self.is_video:
            self._resize_video_view()
            self._update_video_fallback_image()
            # See code.
            if self.graphics_view:
                self.graphics_view.lower()
        else:
            self._update_scaled_image()

        if self._overlay:
            self._overlay.setGeometry(self.rect())
            self._overlay.show()
        QWidget.resizeEvent(self, event)

    def set_percentage_size(self, width_percentage, height_percentage):
        """Set the size of the Banner as a percentage of the window size"""
        parent = self.parentWidget()
        if parent:
            new_width = int(parent.width() * width_percentage)
            new_height = int(parent.height() * height_percentage)
            self.setFixedSize(new_width, new_height)
            if self.is_video:
                self._resize_video_view()
            else:
                self._update_scaled_image()
