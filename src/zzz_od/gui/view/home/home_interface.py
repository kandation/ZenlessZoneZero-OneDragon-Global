import contextlib
import time
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path

import requests
from PySide6.QtCore import QSize, Qt, QThread, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QFont
from PySide6.QtWidgets import (
    QHBoxLayout,
    QSizePolicy,
    QSpacerItem,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)
from qfluentwidgets import (
    FluentIcon,
    InfoBar,
    InfoBarPosition,
    PillPushButton,
    setCustomStyleSheet,
)

from one_dragon.base.config.custom_config import BackgroundTypeEnum
from one_dragon.utils import app_utils, os_utils
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_pt
from one_dragon.utils.log_utils import log
from one_dragon_qt.services.theme_manager import ThemeManager
from one_dragon_qt.utils.color_utils import get_foreground_color
from one_dragon_qt.utils.layout_utils import apply_shadow
from one_dragon_qt.utils.ui_font import make_ui_font
from one_dragon_qt.widgets.banner import Banner
from one_dragon_qt.widgets.base_interface import BaseInterface
from one_dragon_qt.widgets.icon_button import IconButton
from one_dragon_qt.widgets.notice_card import NoticeCard
from zzz_od.context.zzz_context import ZContext
from zzz_od.gui.dialog.pre_flight_check_dialog import (
    PreFlightCheckDialog,
    check_pre_flight,
)
from one_dragon.i18n import Lng


class ButtonGroup(QWidget):
    """Vertical button group displaying home page and GitHub buttons"""

    def __init__(self, ctx: ZContext, parent=None):
        QWidget.__init__(self, parent=parent)
        self.ctx = ctx

        self.setFixedSize(70, 250)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        layout.setSpacing(24)
        layout.setContentsMargins(8, 8, 8, 8)

        # See code.
        self.buttons = []

        # See code.
        home_button = IconButton(
            FluentIcon.HOME.icon(color=QColor("#fff")),
            tip_title=gt('Official Website'),
            tip_content=Lng.UI_K_4654665534,
            isTooltip=True,
        )
        home_button.setIconSize(QSize(30, 30))
        home_button.clicked.connect(self.open_home)
        layout.addWidget(home_button)
        self.buttons.append(home_button)

        # GitHub
        github_button = IconButton(
            FluentIcon.GITHUB.icon(color=QColor("#fff")),
            tip_title="GitHub",
            tip_content=Lng.UI_K_023B51B5A7,
            isTooltip=True,
        )
        github_button.setIconSize(QSize(30, 30))
        github_button.clicked.connect(self.open_github)
        layout.addWidget(github_button)
        self.buttons.append(github_button)

        # See code.
        doc_button = IconButton(
            FluentIcon.LIBRARY.icon(color=QColor("#fff")),
            tip_title=gt('Help Document'),
            tip_content=Lng.UI_K_DDF8E84C81,
            isTooltip=True,
        )
        doc_button.setIconSize(QSize(30, 30))
        doc_button.clicked.connect(self.open_doc)
        layout.addWidget(doc_button)
        self.buttons.append(doc_button)

        # See code.
        chat_button = IconButton(
            FluentIcon.CHAT.icon(color=QColor("#fff")),
            tip_title=gt('Official Channel'),
            tip_content=Lng.UI_K_B6C1FCCC1D,
            isTooltip=True,
        )
        chat_button.setIconSize(QSize(30, 30))
        chat_button.clicked.connect(self.open_chat)
        layout.addWidget(chat_button)
        self.buttons.append(chat_button)


    def open_home(self):
        """Open home link"""
        QDesktopServices.openUrl(QUrl(self.ctx.project_config.home_page_link))

    def open_github(self):
        """Open GitHub link"""
        QDesktopServices.openUrl(QUrl(self.ctx.project_config.github_homepage))

    def open_chat(self):
        """Open channel link"""
        QDesktopServices.openUrl(QUrl(self.ctx.project_config.qq_link))

    def open_doc(self):
        """Open Tencent Docs link, thanks to all previous contributors"""
        QDesktopServices.openUrl(QUrl(self.ctx.project_config.doc_link))


class BaseThread(QThread):
    """Base thread class providing unified _is_running management"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._is_running = False

    def run(self):
        self._is_running = True
        try:
            self._run_impl()  # See code.
        finally:
            self._is_running = False

    def _run_impl(self):
        """Subclass specific logic implementation"""
        raise NotImplementedError

    def stop(self):
        """Safely stop thread"""
        self._is_running = False
        if self.isRunning():
            self.quit()
            self.wait(3000)  # 3
            if self.isRunning():
                self.terminate()
                self.wait()


class CheckRunner(BaseThread):
    """General check update thread"""

    need_update = Signal(bool)

    def __init__(self, ctx: ZContext, check_func: Callable[[ZContext], bool], parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.check_func = check_func

    def _run_impl(self):
        try:
            self.need_update.emit(self.check_func(self.ctx))
        except Exception as e:
            log.error(*log_pt('Check runner failed: %(p0)s', e))

class BackgroundImageDownloader(BaseThread):
    """Background image downloader"""
    image_downloaded = Signal(bool)
    download_starting = Signal()

    def __init__(self, ctx: ZContext, download_type: str, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.download_type = download_type

        ui_dir = Path(os_utils.get_path_under_work_dir('assets', 'ui'))

        if download_type == "version_poster":
            self.save_path = ui_dir / 'version_poster.webp'
            self.url = "https://hyp-api.mihoyo.com/hyp/hyp-connect/api/getGames?launcher_id=jGHBHlcOq1&language=zh-cn"
            self.config_key = f'last_{download_type}_fetch_time'
            self.error_msg = "版本海报异步获取失败"
        elif download_type == "static_background":
            self.save_path = ui_dir / 'static_background.webp'
            self.url = "https://hyp-api.mihoyo.com/hyp/hyp-connect/api/getAllGameBasicInfo?launcher_id=jGHBHlcOq1&language=zh-cn"
            self.config_key = f'last_{download_type}_fetch_time'
            self.error_msg = "静态背景异步获取失败"
        elif download_type == "dynamic_background":
            self.save_path = ui_dir / 'dynamic_background.webm'
            self.url = "https://hyp-api.mihoyo.com/hyp/hyp-connect/api/getAllGameBasicInfo?launcher_id=jGHBHlcOq1&language=zh-cn"
            self.config_key = f'last_{download_type}_fetch_time'
            self.error_msg = "动态背景异步获取失败"

    def _run_impl(self):
        if not self.save_path.exists():
            self.get()

        last_fetch_time_str = getattr(self.ctx.custom_config, self.config_key)
        if last_fetch_time_str:
            try:
                last_fetch_time = datetime.strptime(last_fetch_time_str, '%Y-%m-%d %H:%M:%S')
                if datetime.now() - last_fetch_time >= timedelta(days=1):
                    self.get()
            except ValueError:
                self.get()
        else:
            self.get()

    def get(self):
        if not self._is_running:
            return

        success = False
        try:
            with requests.get(self.url, timeout=5) as resp:
                data = resp.json()

            result = self._extract_media_url(data)
            if not result:
                return

            # See code.
            if self.download_type == "dynamic_background":
                success = self._download_dynamic_background_video(result)
            else:
                # See code.
                with requests.get(result, timeout=5) as img_resp:
                    if img_resp.status_code == 200:
                        self._save_image(img_resp.content)
                        success = True

            if success:
                setattr(self.ctx.custom_config, self.config_key, datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
                # See code.
                self.image_downloaded.emit(True)

        except Exception as e:
            log.error(*log_pt('%(p0)s: %(p1)s', self.error_msg, e))

    def _extract_media_url(self, data):
        """/URL"""
        if self.download_type == "version_poster":
            for game in data.get("data", {}).get("games", []):
                if game.get("biz") != "nap_cn":
                    continue

                display = game.get("display", {})
                background = display.get("background", {})
                if background:
                    return background.get("url")
        elif self.download_type == "static_background":
            for game in data.get("data", {}).get("game_info_list", []):
                if game.get("game", {}).get("biz") != "nap_cn":
                    continue

                backgrounds = game.get("backgrounds", [])
                if backgrounds:
                    return backgrounds[0]["background"]["url"]
        elif self.download_type == "dynamic_background":
            for game in data.get("data", {}).get("game_info_list", []):
                if game.get("game", {}).get("biz") != "nap_cn":
                    continue

                backgrounds = game.get("backgrounds", [])
                for bg in backgrounds:
                    if bg.get("type") == "BACKGROUND_TYPE_VIDEO":
                        video_url = bg.get("video", {}).get("url")
                        if video_url:
                            return video_url
        return None

    def _save_image(self, content: bytes):
        """Save image, ensure temporary files are cleaned up correctly"""
        temp_path: Path = self.save_path.with_suffix(self.save_path.suffix + '.tmp')
        try:
            with temp_path.open('wb') as f:
                f.write(content)
                f.flush()
            temp_path.replace(self.save_path)
        except Exception:
            if temp_path.exists():
                try:
                    temp_path.unlink()
                except Exception as cleanup_err:
                    log.warning(*log_pt('Clean temporary files failed: %(p0)s', cleanup_err))
            raise

    def _download_dynamic_background_video(self, video_url: str) -> bool:
        """Download dynamic background video, ensure temporary files are cleaned up on cancel"""
        self.download_starting.emit()

        temp_path: Path = self.save_path.with_suffix(self.save_path.suffix + '.tmp')
        download_success = False
        cancelled = False
        status_ok = False

        try:
            with requests.get(video_url, stream=True, timeout=30) as r:
                try:
                    r.raise_for_status()
                    status_ok = True
                except Exception:
                    status_ok = False

                if status_ok:
                    with temp_path.open('wb') as f:
                        for chunk in r.iter_content(chunk_size=256 * 1024):
                            if not self._is_running:
                                cancelled = True
                                break
                            if chunk:
                                f.write(chunk)
                        if not cancelled:
                            f.flush()
                            download_success = True
        finally:
            if temp_path.exists() and not download_success:
                with contextlib.suppress(Exception):
                    temp_path.unlink()

        if not status_ok or cancelled or not download_success:
            return False

        try:
            temp_path.replace(self.save_path)
        except Exception:
            if temp_path.exists():
                with contextlib.suppress(Exception):
                    temp_path.unlink()
            raise

        return True

class HomeInterface(BaseInterface):
    """Home interface"""

    def __init__(self, ctx: ZContext, parent=None):
        # See code.
        BaseInterface.__init__(
            self,
            object_name="home_interface",
            nav_text_cn=Lng.UI_DASHBOARD,
            nav_icon=FluentIcon.HOME,
            parent=parent,
        )
        self.ctx: ZContext = ctx
        self.main_window = parent
        self._saved_area_margins = None
        self._ready: bool = False

        # ，
        self._last_reload_banner_signal = False
        self._last_applied_theme_color: tuple[int, int, int] | None = None

        # See code.
        self._last_auto_check_time = 0
        self._auto_check_interval = 300  # 5

        self._init_check_runners()
        self._init_ui()

    def _init_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        self._banner_widget = Banner(self.choose_banner_media())
        main_layout.addWidget(self._banner_widget)

        v_layout = QVBoxLayout(self._banner_widget)
        # ， 16px
        v_layout.setContentsMargins(0, 0, 0, 0)
        v_layout.setSpacing(5)
        v_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignJustify)

        # 64px
        v_layout.addItem(QSpacerItem(10, 64, QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum))

        # ( +  + )
        bottom_bar = QWidget()
        bottom_bar.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        h2_layout = QHBoxLayout(bottom_bar)

        h2_layout.setContentsMargins(32, 32, 0, 32)

        # See code.
        self.notice_container = NoticeCard(self.ctx.project_config.notice_url)
        apply_shadow(self.notice_container, blur=28, offset_x=0, offset_y=8, alpha=150)
        h2_layout.addWidget(self.notice_container, alignment=Qt.AlignmentFlag.AlignBottom)

        h2_layout.addStretch()

        # See code.
        self.start_button = PillPushButton(FluentIcon.PLAY_SOLID, gt(Lng.UI_LAUNCH_ONEDRAGON))
        self.start_button.setObjectName("start_button")
        self.start_button.setFont(make_ui_font(16, QFont.Weight.Bold))
        self.start_button.setFixedHeight(48)
        self.start_button.setMinimumWidth(180)
        self.start_button.clicked.connect(self._on_start_game)
        apply_shadow(self.start_button, blur=24, offset_x=0, offset_y=6, alpha=140)

        # See code.
        self._black_icon = FluentIcon.PLAY_SOLID.icon(color=QColor("#000000"))
        self._yellow_icon = FluentIcon.PLAY_SOLID.icon(color=QColor("#FFDB29"))

        # See code.
        self.start_button.enterEvent = self._on_button_enter
        self.start_button.leaveEvent = self._on_button_leave

        # See code.
        h2_layout.addWidget(self.start_button, alignment=Qt.AlignmentFlag.AlignBottom)

        # See code.
        self.button_group = ButtonGroup(self.ctx)
        self.button_group.setMaximumHeight(320)
        self._apply_button_group_shadows()
        h2_layout.addWidget(self.button_group, alignment=Qt.AlignmentFlag.AlignVCenter)

        # See code.
        v_layout.addWidget(bottom_bar)

        QTimer.singleShot(0, self._update_start_button_style_from_banner)

    def _apply_button_group_shadows(self) -> None:
        """Apply hard shadow to floating icons on the right side of the home page to enhance visibility on complex backgrounds"""
        for button in self.button_group.buttons:
            apply_shadow(button)

    def _init_check_runners(self):
        """Initialize check update threads"""
        self._check_code_runner = CheckRunner(
            self.ctx,
            lambda ctx: not ctx.git_service.is_current_branch_latest()[0],
            self
        )
        self._check_code_runner.need_update.connect(
            self._need_to_update_code,
            Qt.ConnectionType.QueuedConnection
        )

        self._check_model_runner = CheckRunner(
            self.ctx,
            lambda ctx: ctx.model_config.using_old_model(),
            self
        )
        self._check_model_runner.need_update.connect(
            self._need_to_update_model,
            Qt.ConnectionType.QueuedConnection
        )

        def check_launcher_update(ctx: ZContext) -> bool:
            current_version = app_utils.get_launcher_version()
            latest_stable, latest_beta = ctx.git_service.get_latest_tag()

            # -beta
            if current_version and '-beta' in current_version:
                # ：；，
                target_latest = latest_beta or latest_stable
            else:
                # ：；，
                target_latest = latest_stable or current_version

            return current_version != target_latest

        self._check_launcher_runner = CheckRunner(
            self.ctx,
            check_launcher_update,
            self
        )
        self._check_launcher_runner.need_update.connect(
            self._need_to_update_launcher,
            Qt.ConnectionType.QueuedConnection
        )

        self._check_banner_runner = CheckRunner(
            self.ctx,
            lambda ctx: ctx.signal.reload_banner,
            self
        )
        self._check_banner_runner.need_update.connect(
            self.reload_banner,
            Qt.ConnectionType.QueuedConnection
        )

        # See code.
        self._version_poster_downloader = BackgroundImageDownloader(self.ctx, "version_poster", self)
        self._version_poster_downloader.image_downloaded.connect(
            self.reload_banner,
            Qt.ConnectionType.QueuedConnection
        )

        self._static_background_downloader = BackgroundImageDownloader(self.ctx, "static_background", self)
        self._static_background_downloader.image_downloaded.connect(
            self.reload_banner,
            Qt.ConnectionType.QueuedConnection
        )

        self._dynamic_background_downloader = BackgroundImageDownloader(self.ctx, "dynamic_background", self)
        self._dynamic_background_downloader.image_downloaded.connect(
            self.reload_banner,
            Qt.ConnectionType.QueuedConnection
        )
        self._dynamic_background_downloader.download_starting.connect(
            self._on_dynamic_background_download_start,
            Qt.ConnectionType.BlockingQueuedConnection
        )

    def showEvent(self, event) -> None:
        """Apply title bar style immediately when the home page is first shown to avoid needing to switch pages for it to take effect"""
        QWidget.showEvent(self, event)
        self._set_title_bar_home_mode(True)

    def _on_dynamic_background_download_start(self) -> None:
        """Release current player before downloading new video in background"""
        if not self._banner_widget:
            return

        if self.ctx.custom_config.background_type != BackgroundTypeEnum.DYNAMIC.value.value:
            return

        if hasattr(self._banner_widget, "release_media"):
            self._banner_widget.release_media()

    def on_interface_shown(self) -> None:
        """Start check update threads when interface is shown"""
        super().on_interface_shown()

        if self._banner_widget:
            self._banner_widget.resume_media()

        # 0，；
        if self.main_window:
            if self._saved_area_margins is None:
                self._saved_area_margins = self.main_window.areaLayout.contentsMargins()
            self.main_window.areaLayout.setContentsMargins(0, 0, 0, 0)
            self._set_title_bar_home_mode(True)

        # See code.
        current_time = time.time()
        should_check = (current_time - self._last_auto_check_time) > self._auto_check_interval

        if should_check:
            if not self._check_code_runner.isRunning():
                self._check_code_runner.start()
            if not self._check_model_runner.isRunning():
                self._check_model_runner.start()
            if not self._check_launcher_runner.isRunning():
                self._check_launcher_runner.start()
            self._last_auto_check_time = current_time

        # Banner ，
        if not self._check_banner_runner.isRunning():
            self._check_banner_runner.start()

        # See code.
        background_type = self.ctx.custom_config.background_type
        if background_type == BackgroundTypeEnum.VERSION_POSTER.value.value:
            if not self._version_poster_downloader.isRunning():
                self._version_poster_downloader.start()
        elif background_type == BackgroundTypeEnum.STATIC.value.value:
            if not self._static_background_downloader.isRunning():
                self._static_background_downloader.start()
        elif background_type == BackgroundTypeEnum.DYNAMIC.value.value:
            if not self._dynamic_background_downloader.isRunning():
                self._dynamic_background_downloader.start()

        # See code.
        self._check_banner_reload_signal()

        # ，navbar
        self._update_start_button_style_from_banner()

        self._refresh_ready_state()

    def on_interface_leave(self) -> None:
        """Restore margin and title bar before visual transition to prevent new page from flickering old style"""
        if self.main_window and self._saved_area_margins is not None:
            self.main_window.areaLayout.setContentsMargins(self._saved_area_margins)
            self._saved_area_margins = None
            self._set_title_bar_home_mode(False)

    def on_interface_hidden(self) -> None:
        """Cleanup when interface is hidden"""
        super().on_interface_hidden()
        if self._banner_widget:
            self._banner_widget.pause_media()

        # ，
        if self._version_poster_downloader.isRunning():
            self._version_poster_downloader.stop()
        if self._static_background_downloader.isRunning():
            self._static_background_downloader.stop()
        if self._dynamic_background_downloader.isRunning():
            self._dynamic_background_downloader.stop()

    def _need_to_update_code(self, with_new: bool):
        if not with_new:
            self._show_info_bar(gt('Code is Up to Date'), gt("Enjoy it & have fun!"))
            return
        else:
            self._show_info_bar("有新版本啦", "稍安勿躁~")

    def _need_to_update_model(self, with_new: bool):
        if with_new:
            self._show_info_bar("有新模型啦", "到[设置-资源下载]更新吧~", 5000)

    def _need_to_update_launcher(self, with_new: bool):
        if with_new:
            self._show_info_bar("有新启动器啦", "到[设置-资源下载]更新吧~", 5000)

    def _show_info_bar(self, title: str, content: str, duration: int = 20000):
        """Show info bar (manually positioned to avoid title bar obstruction)"""
        bar = InfoBar.success(
            title=gt(title),
            content=gt(content),
            orient=Qt.Orientation.Horizontal,
            isClosable=True,
            position=InfoBarPosition.NONE,
            duration=duration,
            parent=self,
        )
        bar.setCustomBackgroundColor("white", "#202020")
        bar.move(self.width() - bar.width() - 24, 48)
        bar.show()

    def _refresh_ready_state(self) -> None:
        issues = check_pre_flight(self.ctx)
        self._ready = len(issues) == 0
        self._apply_button_icon()
        if self._ready:
            self.start_button.setText(gt(Lng.UI_LAUNCH_ONEDRAGON))
        else:
            self.start_button.setText(f'{len(issues)} {gt(Lng.UI_K_667D1FC8F5)} ')

    def _find_widget_by_name(self, name: str) -> QWidget | None:
        stacked = self.main_window.stackedWidget
        for i in range(stacked.count()):
            w = stacked.widget(i)
            if w.objectName() == name:
                return w
        return None

    @staticmethod
    def _find_sub_widget(stacked: QStackedWidget, name: str) -> QWidget | None:
        for i in range(stacked.count()):
            w = stacked.widget(i)
            if w.objectName() == name:
                return w
        return None

    def _on_start_game(self):
        """Handle start game button click"""
        self._refresh_ready_state()
        issues = check_pre_flight(self.ctx)
        if issues:
            messages = [msg for msg, _, _ in issues]
            dialog = PreFlightCheckDialog(messages, self)
            if dialog.exec():
                _, target_name, sub_name = issues[0]
                target = self._find_widget_by_name(target_name)
                if target is not None:
                    self.main_window.switchTo(target)
                    if sub_name is not None and hasattr(target, 'stacked_widget'):
                        sub = self._find_sub_widget(target.stacked_widget, sub_name)
                        if sub is not None:
                            target.stacked_widget.setCurrentWidget(sub)
                return

        self.ctx.signal.start_onedragon = True
        target = self._find_widget_by_name('one_dragon_interface')
        if target is not None:
            self.main_window.switchTo(target)

    def _on_button_enter(self, event):
        """Handle button hover event"""
        self.start_button.setIcon(self._yellow_icon)
        # enterEvent
        PillPushButton.enterEvent(self.start_button, event)

    def _on_button_leave(self, event):
        """Button leave hover event"""
        self.start_button.setIcon(self._black_icon)
        # leaveEvent
        PillPushButton.leaveEvent(self.start_button, event)

    def reload_banner(self, show_notification: bool = False) -> None:
        """
        :param show_notification: 
        :return:
        """
        # widget
        if not self._banner_widget or not self._banner_widget.isVisible():
            return

        try:
            # （Banner.set_media ）
            self._banner_widget.set_media(self.choose_banner_media())
            # See code.
            self._update_start_button_style_from_banner()
            self.ctx.signal.reload_banner = False
            if show_notification:
                self._show_info_bar("背景已更新", "新的背景已成功应用", 3000)
        except Exception as e:
            log.error(*log_pt('Error refreshing background: %(p0)s', e))

    def choose_banner_media(self) -> str:
        """Select homepage background media file"""
        # See code.
        custom_banner_path = Path(os_utils.get_path_under_work_dir('custom', 'assets', 'ui')) / 'banner'
        ui_dir = Path(os_utils.get_path_under_work_dir('assets', 'ui'))
        version_poster_path = ui_dir / 'version_poster.webp'
        static_background_path = ui_dir / 'static_background.webp'
        dynamic_background_path = ui_dir / 'dynamic_background.webm'
        index_banner_path = ui_dir / 'index.png'

        # ： >  > index.png
        # （）
        if self.ctx.custom_config.custom_banner and custom_banner_path.exists() and custom_banner_path.is_file():
            return str(custom_banner_path)

        # See code.
        background_type = self.ctx.custom_config.background_type
        if background_type == BackgroundTypeEnum.VERSION_POSTER.value.value and version_poster_path.exists():
            return str(version_poster_path)
        elif background_type == BackgroundTypeEnum.STATIC.value.value and static_background_path.exists():
            return str(static_background_path)
        elif background_type == BackgroundTypeEnum.DYNAMIC.value.value and dynamic_background_path.exists():
            return str(dynamic_background_path)
        else:
            return str(index_banner_path)

    def _check_banner_reload_signal(self):
        """Check background reload signal"""
        if self.ctx.signal.reload_banner != self._last_reload_banner_signal:
            if self.ctx.signal.reload_banner:
                self._update_start_button_style_from_banner()
            self._last_reload_banner_signal = self.ctx.signal.reload_banner

    def _update_start_button_style_from_banner(self) -> None:
        """Extract dominant color from current background and apply it to the start button"""
        if not hasattr(self, 'start_button'):
            return

        theme_color = self._get_theme_color()

        # See code.
        if theme_color == self._last_applied_theme_color:
            return
        self._last_applied_theme_color = theme_color

        self.ctx.custom_config.theme_color = theme_color
        ThemeManager.set_theme_color(theme_color)
        self._apply_button_style(theme_color)

    def _set_title_bar_home_mode(self, enable: bool) -> None:
        """Switch title bar to home mode. When enabled, additionally check if the current page is home to avoid affecting other pages"""
        if not self.main_window or not hasattr(self.main_window, "titleBar"):
            return
        if enable:
            if not hasattr(self.main_window, "stackedWidget"):
                return
            if self.main_window.stackedWidget.currentWidget() is not self:
                return
        self.main_window.titleBar.set_home_mode(enable)

    def _get_theme_color(self) -> tuple[int, int, int]:
        """Get theme color, prefer custom color, otherwise read from banner"""
        if self.ctx.custom_config.custom_theme_color:
            return self.ctx.custom_config.theme_color

        return self._banner_widget.theme_color

    def _apply_button_style(self, theme_color: tuple[int, int, int]) -> None:
        """Apply style to start button"""
        r, g, b = theme_color
        foreground = get_foreground_color(r, g, b)
        theme_bg = f"rgb({r}, {g}, {b})"
        hover_bg = foreground

        self._apply_button_icon()

        qss = f"""
        PillPushButton#start_button {{
            background-color: {theme_bg};
            color: {foreground};
            border-radius: 28px;
            height: 48px;
            min-height: 48px;
            padding-top: 2px;
        }}
        PillPushButton#start_button:hover {{
            background-color: {hover_bg};
            color: {theme_bg};
            padding-top: 2px;
        }}
        """
        setCustomStyleSheet(self.start_button, qss, qss)

    def _apply_button_icon(self) -> None:
        if not hasattr(self, 'start_button'):
            return
        icon = FluentIcon.PLAY_SOLID if self._ready else FluentIcon.SETTING
        r, g, b = self._get_theme_color()
        foreground = get_foreground_color(r, g, b)
        self._black_icon = icon.icon(color=QColor(foreground))
        self._yellow_icon = icon.icon(color=QColor(r, g, b))
        self.start_button.setIcon(self._black_icon)
