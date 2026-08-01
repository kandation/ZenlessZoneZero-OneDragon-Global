import builtins
import contextlib
import json
import os
import random
import time
import webbrowser

import requests
from PySide6.QtCore import (
    QEvent,
    QRect,
    QRectF,
    QSize,
    Qt,
    QThread,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QImage,
    QPainter,
    QPainterPath,
    QPixmap,
)
from PySide6.QtWidgets import (
    QGraphicsEffect,
    QHBoxLayout,
    QListWidgetItem,
    QSizePolicy,
    QStackedWidget,
    QStyle,
    QStyledItemDelegate,
    QVBoxLayout,
    QWidget,
)
from qfluentwidgets import (
    HorizontalFlipView,
    ListWidget,
    PipsPager,
    PipsScrollButtonDisplayMode,
    SimpleCardWidget,
    Theme,
    qconfig,
)

from one_dragon.utils import os_utils
from one_dragon.utils.log_i18n import log_pt
from one_dragon.utils.log_utils import log
from one_dragon.utils.i18_utils import gt
from one_dragon_qt.services.styles_manager import OdQtStyleSheet
from one_dragon_qt.utils.ui_font import make_ui_font
from one_dragon_qt.utils.image_utils import scale_pixmap_for_high_dpi
from one_dragon_qt.widgets.pivot import PhosPivot


def get_notice_theme_palette():
    """
    Returns the theme-related color configuration.

    Returns:
        dict: {
            'tint': QColor,           # Background semi-transparent color
            'title': str,             # Title text color
            'date': str,              # Date text color
            'shadow': QColor          # Outer shadow color
        }
    """
    if qconfig.theme == Theme.DARK:
        return {
            'tint': QColor(18, 20, 30, 198),
            'title': '#ffffff',
            'date': '#dddddd',
            'shadow': QColor(0, 0, 0, 170),
        }
    # ，
    return {
        'tint': QColor(22, 24, 35, 190),
        'title': '#ffffff',
        'date': '#dddddd',
        'shadow': QColor(0, 0, 0, 150),
    }

class BannerImageLoader(QThread):
    """Asynchronous banner image loader"""
    image_loaded = Signal(QImage, str)  # image, url
    all_images_loaded = Signal()

    def __init__(self, banners, device_pixel_ratio, parent=None):
        super().__init__(parent)
        self.banners = banners
        self.device_pixel_ratio = device_pixel_ratio
        self.loaded_count = 0
        self.total_count = len(banners)

    def run(self):
        """Asynchronously load all banner images"""
        for banner in self.banners:
            try:
                # See code.
                cached_image = self._load_from_cache(banner["image"]["url"])
                if cached_image:
                    self.image_loaded.emit(cached_image, banner["image"]["link"])
                else:
                    # See code.
                    response = requests.get(banner["image"]["url"], timeout=5)
                    if response.status_code == 200:
                        image = QImage.fromData(response.content)
                        # See code.
                        self._save_to_cache(banner["image"]["url"], response.content)
                        self.image_loaded.emit(image, banner["image"]["link"])
            except Exception as e:
                log.error(*log_pt('Load banner image failed: %(p0)s', e))

            self.loaded_count += 1

        self.all_images_loaded.emit()

    def _get_cache_filename(self, url: str) -> str:
        """Generate cache filename based on URL"""
        import hashlib
        # URLMD5，
        url_hash = hashlib.md5(url.encode()).hexdigest()
        # URL
        ext = url.split('.')[-1].lower()
        if ext in ['png', 'jpg', 'jpeg', 'webp', 'gif']:
            return f"{url_hash}.{ext}"
        else:
            return f"{url_hash}.png"  # png

    def _get_cache_path(self, url: str) -> str:
        """Get the full path of the cache file"""
        cache_filename = self._get_cache_filename(url)
        return os.path.join(DataFetcher.CACHE_DIR, cache_filename)

    def _load_from_cache(self, url: str) -> QImage | None:
        """Load image from cache"""
        cache_path = self._get_cache_path(url)
        if os.path.exists(cache_path):
            # （JSON）
            cache_mtime = os.path.getmtime(cache_path)
            if time.time() - cache_mtime < DataFetcher.CACHE_DURATION:
                try:
                    image = QImage(cache_path)
                    if not image.isNull():
                        log.debug(*log_pt('Loaded banner image from cache: %(p0)s', cache_path))
                        return image
                except Exception as e:
                    log.error(*log_pt('Failed to load image from cache: %(p0)s', e))
        return None

    def _save_to_cache(self, url: str, image_data: bytes):
        """Save image to cache"""
        try:
            os.makedirs(DataFetcher.CACHE_DIR, exist_ok=True)
            cache_path = self._get_cache_path(url)
            # See code.
            temp_path = cache_path + '.tmp'
            with open(temp_path, "wb") as f:
                f.write(image_data)
            # See code.
            if os.path.exists(cache_path):
                os.remove(cache_path)
            os.rename(temp_path, cache_path)
            log.debug(*log_pt('Banner image cached: %(p0)s', cache_path))
        except Exception as e:
            log.error(*log_pt('Save banner image to cache failed: %(p0)s', e))
            # See code.
            temp_path = self._get_cache_path(url) + '.tmp'
            if os.path.exists(temp_path):
                with contextlib.suppress(builtins.BaseException):
                    os.remove(temp_path)


class LeftRoundedClipEffect(QGraphicsEffect):
    """QGraphicsEffect: Clip the left rounded corners referring to the clipPath drawing method of PipWindow."""

    def __init__(self, radius: float, parent: QWidget | None = None):
        super().__init__(parent)
        self._radius = radius

    def draw(self, painter: QPainter) -> None:
        src = self.sourceBoundingRect()
        pm = self.sourcePixmap(Qt.CoordinateSystem.LogicalCoordinates)
        if pm.isNull():
            return

        r = min(float(self._radius), src.width() / 2, src.height() / 2)
        d = 2 * r
        x, y, w, h = src.x(), src.y(), src.width(), src.height()

        path = QPainterPath()
        path.moveTo(x + r, y)
        path.lineTo(x + w, y)
        path.lineTo(x + w, y + h)
        path.lineTo(x + r, y + h)
        path.arcTo(QRectF(x, y + h - d, d, d), 270, -90)
        path.lineTo(x, y + r)
        path.arcTo(QRectF(x, y, d, d), 180, -90)
        path.closeSubpath()

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.setClipPath(path)
        painter.drawPixmap(int(x), int(y), pm)
        painter.restore()


class RoundedBannerView(HorizontalFlipView):
    """Banner view that only keeps the left rounded corners"""

    def __init__(self, radius: int = 4, parent=None):
        super().__init__(parent)
        self._radius = radius
        self.setAspectRatioMode(Qt.AspectRatioMode.KeepAspectRatioByExpanding)
        self.setGraphicsEffect(LeftRoundedClipEffect(radius, self))


# , 3,
# ,
class DataFetcher(QThread):
    data_fetched = Signal(dict)

    CACHE_DIR = os_utils.get_path_under_work_dir("notice_cache")
    CACHE_FILE = os.path.join(CACHE_DIR, "notice_cache.json")
    CACHE_DURATION = 259200  # 3
    TIMEOUTNUM = 3  # See code.

    def __init__(self, url, parent=None):
        super().__init__(parent)
        self.url = url

    def run(self):
        # See code.
        self.ensure_cache_dir()

        try:
            response = requests.get(self.url, timeout=DataFetcher.TIMEOUTNUM)
            response.raise_for_status()
            data = response.json()
            self.data_fetched.emit(data)
            self.save_cache(data)
            self.download_related_files(data)
        except requests.RequestException as e:
            if self.is_cache_valid():
                try:
                    with open(DataFetcher.CACHE_FILE, encoding="utf-8") as cache_file:
                        cached_data = json.load(cache_file)
                        self.data_fetched.emit(cached_data)
                except (FileNotFoundError, json.JSONDecodeError) as cache_error:
                    log.error(*log_pt('Failed to read cache file: %(p0)s', cache_error))
                    self.data_fetched.emit({"error": str(e)})
            else:
                self.data_fetched.emit({"error": str(e)})

    def ensure_cache_dir(self):
        """Ensure the cache directory exists"""
        try:
            os.makedirs(DataFetcher.CACHE_DIR, exist_ok=True)
            log.debug(*log_pt('Cache directory ensured: %(p0)s', DataFetcher.CACHE_DIR))
        except Exception as e:
            log.error(*log_pt('Create cache directory failed: %(p0)s', e))

    def is_cache_valid(self):
        if not os.path.exists(DataFetcher.CACHE_FILE):
            return False
        try:
            cache_mtime = os.path.getmtime(DataFetcher.CACHE_FILE)
            return time.time() - cache_mtime < DataFetcher.CACHE_DURATION
        except OSError as e:
            log.error(*log_pt('Failed to check cache file time: %(p0)s', e))
            return False

    def save_cache(self, data):
        try:
            self.ensure_cache_dir()
            with open(DataFetcher.CACHE_FILE, "w", encoding="utf-8") as cache_file:
                json.dump(data, cache_file, ensure_ascii=False, indent=2)
            log.debug(*log_pt('JSON cache saved: %(p0)s', DataFetcher.CACHE_FILE))
        except Exception as e:
            log.error(*log_pt('Save JSON cache failed: %(p0)s', e))

    def download_related_files(self, data):
        for file_url in data.get("related_files", []):
            file_path = os.path.join(DataFetcher.CACHE_DIR, os.path.basename(file_url))
            try:
                self.ensure_cache_dir()
                response = requests.get(file_url, timeout=DataFetcher.TIMEOUTNUM)
                response.raise_for_status()
                with open(file_path, "wb") as file:
                    file.write(response.content)
                log.debug(*log_pt('Related files downloaded: %(p0)s', file_path))
            except requests.RequestException as e:
                log.error(*log_pt('Failed to download related file: %(p0)s', e))
            except Exception as e:
                log.error(*log_pt('Save related files failed: %(p0)s', e))


class AcrylicBackground(QWidget):
    """"Blur" background: semi-transparent base color + light noise + thin stroke"""

    def __init__(self, parent=None, radius: int = 4, tint: QColor | None = None):
        super().__init__(parent)
        self.radius = radius
        self.tint = tint or QColor(245, 245, 245, 130)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, False)
        self._noise_tile = self._generate_noise_tile(64, 64)

    def _generate_noise_tile(self, width: int, height: int) -> QPixmap:
        img = QImage(width, height, QImage.Format.Format_ARGB32)
        for y in range(height):
            for x in range(width):
                v = max(0, min(255, 240 + random.randint(-10, 10)))
                img.setPixel(x, y, QColor(v, v, v, 255).rgba())
        return QPixmap.fromImage(img)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rectF = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(rectF, self.radius, self.radius)

        # See code.
        painter.fillPath(path, self.tint)

        # See code.
        painter.save()
        painter.setClipPath(path)
        painter.setOpacity(0.05)
        painter.drawTiledPixmap(self.rect(), self._noise_tile)
        painter.restore()

        # See code.
        painter.setPen(QColor(255, 255, 255, 36))
        painter.drawPath(path)


class NoticeCard(SimpleCardWidget):
    def __init__(self, notice_url):
        SimpleCardWidget.__init__(self)
        self._acrylic = None
        self.fetcher = None
        self.setBorderRadius(8)
        self.setFixedSize(589, 150)  # ：Banner 225x150 (3:2) +  364x150
        self.mainLayout = QHBoxLayout(self)  # See code.
        self.mainLayout.setContentsMargins(0, 0, 0, 0)
        self.mainLayout.setSpacing(0)

        self.notice_url = notice_url
        self.banners, self.banner_urls, self.posts = [], [], {"announcements": [], "software_research": [], "game_guides": []}
        self._banner_loader = None
        self._is_loading_banners = False

        # See code.
        self.auto_scroll_timer = QTimer()
        self.auto_scroll_timer.timeout.connect(self.scrollNext)
        self.auto_scroll_interval = 5000  # 5
        self.auto_scroll_enabled = True

        # /
        self._notice_enabled = True

        # See code.
        OdQtStyleSheet.NOTICE_CARD.apply(self)

        # See code.
        self._create_components()
        self.setup_ui()
        self.fetch_data()

        # See code.
        qconfig.themeChanged.connect(self._on_theme_changed)
        self.apply_theme_colors()
        self.update()

    def set_notice_enabled(self, enabled: bool):
        """Set whether the notice is enabled"""
        if self._notice_enabled == enabled:
            return

        self._notice_enabled = enabled
        self._apply_visibility_state()

    def _apply_visibility_state(self):
        """Apply visibility state"""
        if self._notice_enabled:
            self.show()
        else:
            self.hide()

    def _create_components(self):
        """Create components"""
        # See code.
        palette = get_notice_theme_palette()
        self._acrylic = AcrylicBackground(self, radius=8, tint=palette['tint'])
        self._acrylic.stackUnder(self)

    def _normalBackgroundColor(self):
        return QColor(0, 0, 0, 24)

    def fetch_data(self):
        # fetcher，
        if self.fetcher is not None:
            if self.fetcher.isRunning():
                self.fetcher.quit()
                self.fetcher.wait()
            self.fetcher.deleteLater()

        self.fetcher = DataFetcher(url=self.notice_url, parent=self)
        # See code.
        self.fetcher.data_fetched.connect(
            self.handle_data,
            Qt.ConnectionType.QueuedConnection
        )
        self.fetcher.start()

    def handle_data(self, content):
        if "error" in content:
            self.update_ui()
            return
        self.load_banners_async(content["data"]["content"]["banners"])
        self.load_posts(content["data"]["content"]["posts"])
        self.update_ui()

    def load_banners_async(self, banners):
        """
        Asynchronously load banner images
        """
        if self._is_loading_banners or not banners:
            return

        # banners，
        self.banners.clear()
        self.banner_urls.clear()

        self._is_loading_banners = True
        pixel_ratio = self.devicePixelRatio()

        self._banner_loader = BannerImageLoader(banners, pixel_ratio, self)
        self._banner_loader.image_loaded.connect(self._on_banner_image_loaded,Qt.ConnectionType.QueuedConnection)
        self._banner_loader.all_images_loaded.connect(self._on_all_banners_loaded,Qt.ConnectionType.QueuedConnection)
        self._banner_loader.finished.connect(self._on_banner_loading_finished,Qt.ConnectionType.QueuedConnection)
        self._banner_loader.start()

    def _on_banner_image_loaded(self, image: QImage, url: str):
        """Callback for a single banner image loaded"""
        pixmap = QPixmap.fromImage(image)
        pixmap = scale_pixmap_for_high_dpi(
            pixmap,
            pixmap.size(),
            self.devicePixelRatioF(),
            Qt.AspectRatioMode.IgnoreAspectRatio,
        )
        self.banners.append(pixmap)
        self.banner_urls.append(url)

        # UI
        self.flipView.addImages([pixmap])

    def _on_all_banners_loaded(self):
        """Callback when all banner images have been loaded"""
        self.update_ui()

    def _on_banner_loading_finished(self):
        """Callback when banner loading thread finishes"""
        self._is_loading_banners = False
        if self._banner_loader:
            self._banner_loader.deleteLater()
            self._banner_loader = None

    def load_posts(self, posts):
        post_types = {
            "POST_TYPE_ANNOUNCE": "announcements",
            "POST_TYPE_RESEARCHS": "software_research",
            "POST_TYPE_GUIDES": "game_guides",
        }
        for post in posts:
            if post_type := post_types.get(post["type"]):
                self.posts[post_type].append({
                    "title": post["title"],
                    "url": post["link"],
                    "date": post["date"]
                })

    def setup_ui(self):
        # See code.
        content_widget = QWidget()
        h_layout = QHBoxLayout(content_widget)
        h_layout.setContentsMargins(0, 0, 0, 0)
        h_layout.setSpacing(0)

        # Banner -  225px， 150px (3:2)
        self.banner_wrapper = QWidget()
        self.banner_wrapper.setFixedSize(QSize(225, 150))
        # See code.
        self.banner_wrapper.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.banner_wrapper.installEventFilter(self)
        banner_layout = QVBoxLayout(self.banner_wrapper)
        banner_layout.setContentsMargins(0, 0, 0, 0)
        banner_layout.setSpacing(0)

        # Banner
        self.flipView = RoundedBannerView(radius=8)
        self.flipView.addImages(self.banners)
        self.flipView.setItemSize(QSize(225, 150))
        self.flipView.setFixedSize(QSize(225, 150))
        self.flipView.itemClicked.connect(self.open_banner_link)
        banner_layout.addWidget(self.flipView)

        # FlipView ， PipsPager
        self.flipView.currentIndexChanged.connect(self._on_banner_index_changed)

        # PipsPager -
        self.pipsPager = PipsPager(self.banner_wrapper)
        self.pipsPager.setPageNumber(len(self.banners) if self.banners else 1)
        self.pipsPager.setVisibleNumber(min(8, len(self.banners) if self.banners else 1))
        self.pipsPager.setNextButtonDisplayMode(PipsScrollButtonDisplayMode.NEVER)
        self.pipsPager.setPreviousButtonDisplayMode(PipsScrollButtonDisplayMode.NEVER)
        self.pipsPager.setCurrentIndex(0)
        self.pipsPager.currentIndexChanged.connect(self._on_pips_index_changed)

        # （）
        self.pipsHolder = QWidget(self.banner_wrapper)
        self.pipsHolder.setObjectName("pipsHolder")
        holder_layout = QHBoxLayout(self.pipsHolder)
        holder_layout.setContentsMargins(10, 4, 10, 4)
        holder_layout.setSpacing(6)
        holder_layout.addWidget(self.pipsPager)
        self.pipsHolder.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.pipsHolder.installEventFilter(self)
        self.pipsHolder.raise_()

        # /
        self._pips_hide_timer = QTimer(self)
        self._pips_hide_timer.setSingleShot(True)
        self._pips_hide_timer.timeout.connect(lambda: self.pipsHolder.hide())

        # See code.
        self._apply_pips_theme_style()
        # pips
        self.pipsHolder.hide()

        # Banner
        h_layout.addWidget(self.banner_wrapper)

        # （5）
        if len(self.banners) > 1:
            QTimer.singleShot(5000, self._start_auto_scroll)

        # See code.
        right_area = QWidget()
        right_layout = QVBoxLayout(right_area)
        right_layout.setContentsMargins(8, 8, 8, 8)
        right_layout.setSpacing(8)

        # - Pivot
        self.pivot = PhosPivot()
        self.pivot.setFixedHeight(36)
        # ： 8 +  12 = 20
        self.pivot.hBoxLayout.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.pivot.hBoxLayout.setContentsMargins(12, 0, 0, 0)
        right_layout.addWidget(self.pivot)

        # See code.
        self.stackedWidget = QStackedWidget(self)
        self.stackedWidget.setContentsMargins(0, 0, 0, 0)
        # See code.
        self.stackedWidget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        # See code.
        widgets = [ListWidget() for _ in range(3)]
        self.announcementsWidget, self.softwareResearchWidget, self.gameGuidesWidget = widgets

        types = ["announcements", "software_research", "game_guides"]
        type_names = [gt('Announcements'), gt('Software Research'), gt('Game Guide')]

        for widget, post_type, name in zip(widgets, types, type_names, strict=False):
            widget.setSpacing(0)
            widget.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            widget.setItemDelegate(NoticePostDelegate(widget))
            self.add_posts_to_widget(widget, post_type)
            widget.itemClicked.connect(
                lambda _, w=widget, t=post_type: self.open_post_link(w, t)
            )
            self.addSubInterface(widget, post_type, name)

        self.stackedWidget.currentChanged.connect(self.onCurrentIndexChanged)
        self.stackedWidget.setCurrentWidget(self.announcementsWidget)
        self.pivot.setCurrentItem(self.announcementsWidget.objectName())
        right_layout.addWidget(self.stackedWidget)

        # ，
        h_layout.addWidget(right_area, stretch=1)

        # See code.
        self.mainLayout.addWidget(content_widget)

    def eventFilter(self, obj, e):
        if obj is getattr(self, 'banner_wrapper', None):
            et = e.type()
            # pips /
            if et in (QEvent.Type.Enter, QEvent.Type.HoverEnter):
                self.pipsHolder.show()
                self._pips_hide_timer.stop()
            elif et in (QEvent.Type.Leave, QEvent.Type.HoverLeave):
                self._pips_hide_timer.start(2000)  # 2s
        # pipsHolder （）
        elif obj is getattr(self, 'pipsHolder', None):
            if e.type() == QEvent.Type.Resize:
                self._update_pips_position()
        return super().eventFilter(obj, e)

    def update_ui(self):
        # ，
        self.flipView.clear()
        self.flipView.addImages(self.banners)

        # PipsPager
        self.pipsPager.setPageNumber(len(self.banners) if self.banners else 1)
        self.pipsPager.setVisibleNumber(min(8, len(self.banners) if self.banners else 1))
        self.pipsPager.setCurrentIndex(0)

        # See code.
        if len(self.banners) > 1 and self.auto_scroll_enabled:
            self._start_auto_scroll()

        # posts
        widgets = [self.announcementsWidget, self.softwareResearchWidget, self.gameGuidesWidget]
        types = ["announcements", "software_research", "game_guides"]

        for widget, post_type in zip(widgets, types, strict=False):
            widget.clear()
            self.add_posts_to_widget(widget, post_type)

    def apply_theme_colors(self):
        """Append text color rules after existing styles to override resource QSS."""
        palette = get_notice_theme_palette()
        extra = (
            f"\nQWidget#title, QLabel#title{{color:{palette['title']} !important;}}"
            f"\nQWidget#date, QLabel#date{{color:{palette['date']} !important;}}\n"
        )
        self.setStyleSheet(self.styleSheet() + extra)

    def _on_theme_changed(self):
        if self._acrylic:
            self._acrylic.tint = get_notice_theme_palette()['tint']
            self._acrylic.update()
        self.apply_theme_colors()
        self._apply_pips_theme_style()

    def _apply_pips_theme_style(self):
        """Apply pipsHolder style based on current theme (light: white background + shadow, dark: black semi-transparent)"""
        is_dark = qconfig.theme == Theme.DARK
        if is_dark:
            bg = 'rgba(0,0,0,110)'
            shadow = '0 0 0 0 rgba(0,0,0,0)'  # See code.
        else:
            # +
            bg = 'rgba(255,255,255,180)'
            # （，Qt  box-shadow ，）
            shadow = "1px solid rgba(0,0,0,35)"
        # See code.
        self.pipsHolder.setStyleSheet(f"""
            QWidget#pipsHolder {{
                background: {bg};
                border-radius: 10px;
                border: {'none' if is_dark else shadow};
            }}
        """)

    def scrollNext(self):
        if self.banners:
            self.flipView.blockSignals(True)
            self.flipView.setCurrentIndex(
                (self.flipView.currentIndex() + 1) % len(self.banners)
            )
            self.flipView.blockSignals(False)

    def _start_auto_scroll(self):
        """Start auto scroll"""
        if self.auto_scroll_enabled and len(self.banners) > 1:
            self.auto_scroll_timer.start(self.auto_scroll_interval)

    def _stop_auto_scroll(self):
        """Stop auto scroll"""
        self.auto_scroll_timer.stop()

    def _pause_auto_scroll(self, duration=10000):
        """Pause auto-scroll for a period (user interaction)"""
        self._stop_auto_scroll()
        if self.auto_scroll_enabled:
            QTimer.singleShot(duration, self._start_auto_scroll)

    def _on_banner_index_changed(self, index):
        """BannerPipsPager"""
        self.pipsPager.setCurrentIndex(index)

    def _on_pips_index_changed(self, index):
        """PipsPagerBanner"""
        if index < len(self.banners):
            self.flipView.setCurrentIndex(index)
            self._pause_auto_scroll()  # See code.

    def _update_pips_position(self):
        """banner  pips  ()"""
        bw = self.banner_wrapper.width()
        bh = self.banner_wrapper.height()
        hw = self.pipsHolder.width()
        hh = self.pipsHolder.height()
        bottom_margin = 12
        self.pipsHolder.move((bw - hw) // 2, bh - hh - bottom_margin)
        self.pipsHolder.raise_()

    def set_auto_scroll_enabled(self, enabled: bool):
        """Set auto scroll enabled"""
        self.auto_scroll_enabled = enabled
        if enabled and len(self.banners) > 1:
            self._start_auto_scroll()
        else:
            self._stop_auto_scroll()

    def set_auto_scroll_interval(self, interval: int):
        """Set auto-scroll interval (milliseconds)"""
        self.auto_scroll_interval = interval
        if self.auto_scroll_timer.isActive():
            self._stop_auto_scroll()
            self._start_auto_scroll()

    def addSubInterface(self, widget: ListWidget, objectName: str, text: str):
        widget.setObjectName(objectName)
        self.stackedWidget.addWidget(widget)
        self.pivot.addItem(
            routeKey=objectName,
            text=text,
            onClick=lambda: self.stackedWidget.setCurrentWidget(widget),
        )

    def onCurrentIndexChanged(self, index):
        widget = self.stackedWidget.widget(index)
        self.pivot.setCurrentItem(widget.objectName())

    def resizeEvent(self, event):
        # See code.
        if self._acrylic:
            self._acrylic.setGeometry(self.rect())
        return SimpleCardWidget.resizeEvent(self, event)

    def open_banner_link(self):
        if self.banner_urls:
            webbrowser.open(self.banner_urls[self.flipView.currentIndex()])

    def open_post_link(self, widget: ListWidget, type: str):
        if self.posts[type]:
            webbrowser.open(self.posts[type][widget.currentIndex().row()]["url"])

    def add_posts_to_widget(self, widget: ListWidget, type: str):
        for post in self.posts[type][:3]:
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.DisplayRole, post["title"])
            item.setData(Qt.ItemDataRole.UserRole, post["date"])
            widget.addItem(item)


class NoticePostDelegate(QStyledItemDelegate):
    """Notice list item delegate - draw directly, avoid creating widgets"""

    def __init__(self, parent=None):
        QStyledItemDelegate.__init__(self, parent)
        self.title_font = make_ui_font(10)
        self.date_font = make_ui_font(10)
        self._hover_row = -1

    def setHoverRow(self, row: int):
        """Set hover row index (compatible with qfluentwidgets ListWidget)"""
        self._hover_row = row

    def setPressedRow(self, row: int):
        """qfluentwidgets ListWidget"""
        pass

    def setSelectedRows(self, indexes):
        """qfluentwidgets ListWidget"""
        pass

    def paint(self, painter: QPainter, option, index):
        # See code.
        painter.save()

        # See code.
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)

        # See code.
        palette = get_notice_theme_palette()
        title = index.data(Qt.ItemDataRole.DisplayRole)
        date = index.data(Qt.ItemDataRole.UserRole)

        # See code.
        rect = option.rect
        left_padding = 12
        right_padding = 12
        gap = 8
        top = rect.top() + 2
        height = rect.height() - 4

        title_left = rect.left() + left_padding
        date_text_width = painter.fontMetrics().horizontalAdvance(str(date))
        date_width = max(64, date_text_width + 4)
        date_left = rect.right() - right_padding - date_width + 1
        title_width = max(0, date_left - gap - title_left)

        title_rect = QRect(title_left, top, title_width, height)
        date_rect = QRect(date_left, top, date_width, height)

        # （，）
        painter.setFont(self.title_font)
        painter.setPen(QColor(palette['title']))
        painter.drawText(title_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, title)

        # （，）
        painter.setFont(self.date_font)
        painter.setPen(QColor(palette['date']))
        painter.drawText(date_rect, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, date)

        # See code.
        if option.state & QStyle.StateFlag.State_MouseOver or index.row() == self._hover_row:
            painter.fillRect(rect, QColor(255, 255, 255, 20))

        painter.restore()

    def sizeHint(self, option, index):
        return QSize(330, 26)
