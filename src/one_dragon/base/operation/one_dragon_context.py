import inspect
import logging
import threading
from enum import Enum
from functools import cached_property
from pathlib import Path

import cv2
from pynput import keyboard

from one_dragon.base.config.basic_model_config import BasicModelConfig
from one_dragon.base.config.custom_config import UILanguageEnum
from one_dragon.base.controller.controller_base import ControllerBase
from one_dragon.base.controller.pc_button.pc_button_listener import PcButtonListener
from one_dragon.base.matcher.ocr.ocr_matcher import OcrMatcher
from one_dragon.base.matcher.ocr.ocr_service import OcrService
from one_dragon.base.matcher.ocr.onnx_ocr_matcher import (
    OnnxOcrMatcher,
    OnnxOcrParam,
    build_ocr_param_for_game_language,
)
from one_dragon.base.matcher.template_matcher import TemplateMatcher
from one_dragon.base.operation.application.application_factory_manager import (
    ApplicationFactoryManager,
)
from one_dragon.base.operation.application.application_group_manager import (
    ApplicationGroupManager,
)
from one_dragon.base.operation.application.application_run_context import (
    ApplicationRunContext,
)
from one_dragon.base.operation.application.plugin_info import PluginSource
from one_dragon.base.operation.context_event_bus import ContextEventBus
from one_dragon.base.operation.context_lazy_signal import ContextLazySignal
from one_dragon.base.operation.overlay_debug_bus import OverlayDebugBus
from one_dragon.base.operation.one_dragon_env_context import (
    ONE_DRAGON_CONTEXT_EXECUTOR,
    OneDragonEnvContext,
)
from one_dragon.base.push.push_service import PushService
from one_dragon.base.screen.screen_loader import ScreenContext
from one_dragon.base.screen.template_loader import TemplateLoader
from one_dragon.utils import debug_utils, file_utils, i18_utils, log_utils, thread_utils
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log


class ContextKeyboardEventEnum(Enum):

    PRESS = 'context_keyboard_press'


class ContextInstanceEventEnum(Enum):

    instance_active = 'instance_active'


class OneDragonContext(ContextEventBus, OneDragonEnvContext):

    def __init__(self):
        ContextEventBus.__init__(self)
        OneDragonEnvContext.__init__(self)

        self.signal: ContextLazySignal = ContextLazySignal()

        if self.one_dragon_config.current_active_instance is None:
            self.one_dragon_config.create_new_instance(True)
        self.current_instance_idx = self.one_dragon_config.current_active_instance.idx
        self.overlay_debug_bus: OverlayDebugBus = OverlayDebugBus()

        self.screen_loader: ScreenContext = ScreenContext()
        self.template_loader: TemplateLoader = TemplateLoader()
        self.tm: TemplateMatcher = TemplateMatcher(self.template_loader)
        self.tm.overlay_debug_bus = self.overlay_debug_bus

        self.ocr = self._create_ocr_matcher()
        self.ocr.overlay_debug_bus = self.overlay_debug_bus
        self.ocr_service: OcrService = OcrService(ocr_matcher=self.ocr)
        self.controller: ControllerBase | None = None

        self.keyboard_controller = keyboard.Controller()
        self.btn_listener = PcButtonListener(on_button_tap=self._on_key_press, listen_keyboard=True, listen_mouse=True)
        self.btn_listener.start()

        # See code.
        self.run_context: ApplicationRunContext = ApplicationRunContext(self)
        self.app_group_manager: ApplicationGroupManager = ApplicationGroupManager(self)

        self.push_service: PushService = PushService(self)

        # See code.
        self._init_lock = threading.Lock()
        self._application_registered: bool = False  # See code.
        self.ready_for_application: bool = False  # See code.

    # -------------------  @cached_property -------------------#

    # -------------------   -------------------#

    @cached_property
    def application_plugin_dirs(self) -> list[tuple[Path, PluginSource]]:
        """
        Application plugin directory list

        Default returns:
        1. The 'application' directory at the same level as the subclass's directory (built-in applications)
        2. The 'plugins' directory under the project root (external plugins, supports relative imports)

        For example: if the subclass is in zzz_od/context/zzz_context.py, returns:
        - (zzz_od/application, BUILTIN)
        - ({project_root}/plugins, THIRD_PARTY)

        Returns:
            list[tuple[Path, PluginSource]]: Application plugin directory list
        """
        dirs: list[tuple[Path, PluginSource]] = []

        # See code.
        cls_file = inspect.getfile(self.__class__)
        parent_dir = Path(cls_file).parent.parent

        # application ： application
        # ：zzz_od/context/zzz_context.py -> zzz_od/application
        application_dir = parent_dir / 'application'
        if application_dir.is_dir():
            dirs.append((application_dir, PluginSource.BUILTIN))

        # plugins （）
        # src
        src_dir = file_utils.find_src_dir(cls_file)
        if src_dir is not None:
            project_root = src_dir.parent
            plugins_dir = project_root / 'plugins'
            if plugins_dir.is_dir():
                dirs.append((plugins_dir, PluginSource.THIRD_PARTY))

        return dirs

    @cached_property
    def factory_manager(self) -> ApplicationFactoryManager:
        """Application factory manager"""
        return ApplicationFactoryManager(self, self.application_plugin_dirs)

    # -------------------  / -------------------#

    @cached_property
    def one_dragon_config(self):
        from one_dragon.base.config.one_dragon_config import OneDragonConfig
        return OneDragonConfig()

    @cached_property
    def custom_config(self):
        from one_dragon.base.config.custom_config import CustomConfig
        return CustomConfig()

    @cached_property
    def pip_config(self):
        from one_dragon.base.config.pip_config import PipConfig
        return PipConfig()

    @cached_property
    def cv_service(self):
        from one_dragon.base.cv_process.cv_service import CvService
        return CvService(self)

    @cached_property
    def model_config(self) -> BasicModelConfig:
        return BasicModelConfig()

    # -------------------    reload_instance_config  -------------------#

    @cached_property
    def game_account_config(self):
        from one_dragon.base.config.game_account_config import GameAccountConfig
        return GameAccountConfig(self.current_instance_idx)

    @cached_property
    def notify_config(self):
        from one_dragon.base.config.notify_config import NotifyConfig
        return NotifyConfig(self.current_instance_idx, self.run_context.notify_app_map)

    @cached_property
    def standalone_app_config(self):
        """Configuration for the application running interface (stores the user's added application list)"""
        from one_dragon.base.config.standalone_app_config import StandaloneAppConfig
        return StandaloneAppConfig(self.current_instance_idx)

    # -------------------   -------------------#

    def register_application_factory(self) -> None:
        """
        Register application

        Use the factory manager to automatically scan and register application factories.
        """
        # See code.
        non_default_factories, default_factories = self.factory_manager.discover_factories()

        if non_default_factories:
            self.run_context.registry_application(non_default_factories, default_group=False)

        if default_factories:
            self.run_context.registry_application(default_factories, default_group=True)

    def _load_plugin_screens(self) -> None:
        """
        Load plugin screen_info

        Traverse all registered plugins and load screen YAML from their screen_info/ subdirectory.
        Screens without an app_id automatically use the plugin's app_id.
        Should be called after screen_loader.reload().
        """
        for plugin_info in self.factory_manager.plugin_infos:
            if plugin_info.plugin_dir is None:
                continue
            screen_dir = plugin_info.plugin_dir / 'screen_info'
            self.screen_loader.load_extra_screen_dir(
                str(screen_dir), default_app_id=plugin_info.app_id
            )

    def refresh_application_registration(self) -> None:
        """
        Refresh application registration

        Rescan the plugin directory to refresh the registration of all applications.
        Can be called at runtime to load new applications or update existing ones.
        """
        log.info(*log_nt('Refreshing application registration...'))

        # See code.
        self.run_context.clear_applications()

        # See code.
        non_default_factories, default_factories = self.factory_manager.discover_factories(reload_modules=True)

        if non_default_factories:
            self.run_context.registry_application(non_default_factories, default_group=False)

        if default_factories:
            self.run_context.registry_application(default_factories, default_group=True)

        # screen
        self.screen_loader.reload()
        self._load_plugin_screens()

        # See code.
        self.app_group_manager.set_default_apps(self.run_context.default_group_apps)

        # ，
        self.app_group_manager.clear_config_cache()

        # See code.
        if 'notify_config' in self.__dict__:
            del self.__dict__['notify_config']

        log.info(*log_nt('Application registration refresh complete'))

    # -------------------   -------------------#

    def init(self) -> None:
        if not self._init_lock.acquire(blocking=False):
            return

        try:
            self.ready_for_application = False

            if self.custom_config.ui_language == UILanguageEnum.AUTO.value.value:
                i18_utils.detect_and_set_default_language()
            else:
                i18_utils.init_ui_language(self.custom_config.ui_language)

            log_utils.set_log_level(logging.DEBUG if self.env_config.is_debug else logging.INFO)

            if not self._application_registered:  # See code.
                self.register_application_factory()
                self.app_group_manager.set_default_apps(self.run_context.default_group_apps)
                self._application_registered = True

            self.screen_loader.reload()
            self._load_plugin_screens()

            # See code.
            self.reload_instance_config()

            self.init_ocr()

            # See code.
            self.init_controller()

            self.init_for_application()

            self.ready_for_application = True

            self.run_context.check_and_update_all_run_record(self.current_instance_idx)

            self.push_service.init_push_channels()

            # ghproxy
            if self.env_config.is_gh_proxy:
                self.gh_proxy_service.update_proxy_url()

            self.init_others()
        except Exception:
            log.error(*log_nt('Initialization error'), exc_info=True)
        finally:
            self._init_lock.release()

    def init_controller(self) -> None:
        """
        Initialize controller
        Implemented by subclasses
        """
        pass

    def init_for_application(self) -> None:
        """
        Additional initialization needed before executing the application
        Should load game level
        Implemented by subclasses
        """
        pass

    def init_others(self) -> None:
        """
        Other non-essential initialization
        Implemented by subclasses
        """
        pass

    def init_async(self) -> None:
        """
        Asynchronous initialization
        """
        f = ONE_DRAGON_CONTEXT_EXECUTOR.submit(self.init)
        f.add_done_callback(thread_utils.handle_future_result)

    def _on_key_press(self, key: str):
        """
        Triggered on key press, emits an event with the key as event body
        :param key: key pressed
        :return:
        """
        # log.info(' %s' % key)
        if key == self.key_start_running:
            self.run_context.switch_context_pause_and_run()
        elif key == self.key_stop_running:
            self.run_context.stop_running()
        elif key == self.key_screenshot:
            self.screenshot_and_save_debug(self.env_config.copy_screenshot)

        self.dispatch_event(ContextKeyboardEventEnum.PRESS.value, key)

    @property
    def is_game_window_ready(self) -> bool:
        """
        Whether the game window has appeared
        :return:
        """
        return self.controller is not None and self.controller.is_game_window_ready

    @property
    def key_start_running(self) -> str:
        return self.env_config.key_start_running

    @property
    def key_stop_running(self) -> str:
        return self.env_config.key_stop_running

    @property
    def key_screenshot(self) -> str:
        return self.env_config.key_screenshot

    @property
    def key_debug(self) -> str:
        return self.env_config.key_debug

    def screenshot_and_save_debug(self, copy_screenshot: bool) -> None:
        """
        debug
        """
        if self.controller is None or not self.controller.is_game_window_ready:
            return
        if self.controller.game_win is not None:
            self.controller.game_win.active()
        _, img = self.controller.screenshot(independent=True)
        base_file_name = debug_utils.save_debug_image(img, copy_screenshot=copy_screenshot)
        self._save_overlay_patched_image(img, base_file_name)

    def _save_overlay_patched_image(self, base_image, base_file_name: str) -> None:
        try:
            from one_dragon_qt.overlay.overlay_config import OverlayConfig
        except Exception:
            return

        config = OverlayConfig()
        if not config.patched_capture_enabled:
            return

        overlay_rgba = self._capture_overlay_rgba()
        if overlay_rgba is None:
            return

        patched = self._compose_overlay_patched_image(base_image, overlay_rgba)
        if patched is None:
            return

        debug_utils.save_debug_image(
            patched,
            file_name=f"{base_file_name}{config.patched_capture_suffix}",
            copy_screenshot=False,
        )

    @staticmethod
    def _compose_overlay_patched_image(base_image, overlay_rgba):
        if base_image is None or overlay_rgba is None:
            return None
        if len(overlay_rgba.shape) != 3 or overlay_rgba.shape[2] < 4:
            return None

        target_h, target_w = base_image.shape[:2]
        if target_h <= 0 or target_w <= 0:
            return None

        if overlay_rgba.shape[0] != target_h or overlay_rgba.shape[1] != target_w:
            overlay_rgba = cv2.resize(
                overlay_rgba,
                (target_w, target_h),
                interpolation=cv2.INTER_LINEAR,
            )

        overlay_rgb = overlay_rgba[:, :, :3].astype("float32")
        overlay_bgr = overlay_rgb[:, :, ::-1]  # RGBA -> BGR
        alpha = (overlay_rgba[:, :, 3:4].astype("float32") / 255.0).clip(0.0, 1.0)
        base_rgb = base_image.astype("float32")
        patched = base_rgb * (1.0 - alpha) + overlay_bgr * alpha
        return patched.astype("uint8")

    @staticmethod
    def _capture_overlay_rgba():
        try:
            from one_dragon_qt.overlay.overlay_manager import OverlayManager
        except Exception:
            return None
        manager = OverlayManager.instance()
        if manager is None:
            return None
        return manager.capture_overlay_rgba()

    def switch_instance(self, instance_idx: int) -> None:
        """
        :param instance_idx:
        :return:
        """
        self.one_dragon_config.active_instance(instance_idx)
        self.current_instance_idx = self.one_dragon_config.current_active_instance.idx
        self.reload_instance_config()
        self.on_switch_instance()
        self.dispatch_event(ContextInstanceEventEnum.instance_active.value, instance_idx)

    def on_switch_instance(self) -> None:
        """
        Callback after switching instances, used to update controller configuration
        Implemented by subclasses for specific logic
        """
        pass

    def reload_instance_config(self):
        """
        Reload configuration related to account instances, not application-specific configuration
        Note: if there is a cache, it needs to be cleared
        Subclasses need to inherit and load more configurations
        """
        log.info(*log_nt('Loading instance config %(instance)d', instance=self.current_instance_idx))

        to_clear_props = [
            'game_account_config',
            'notify_config',
            'standalone_app_config',
        ]
        for prop in to_clear_props:
            if prop in self.__dict__:
                del self.__dict__[prop]

        self.sync_ocr_text_language()
        self.sync_ocr_engine()

    def _ocr_det_limit_side_len(self) -> float:
        return float(max(
            self.project_config.screen_standard_width,
            self.project_config.screen_standard_height,
        ))

    def _game_language_for_ocr(self) -> str | None:
        try:
            return self.game_account_config.game_language
        except Exception:
            return None

    def _create_ocr_matcher(self) -> OnnxOcrMatcher:
        param = build_ocr_param_for_game_language(
            self._game_language_for_ocr(),
            use_gpu=self.model_config.ocr_use_gpu,
            det_limit_side_len=self._ocr_det_limit_side_len(),
        )
        matcher = OnnxOcrMatcher(param)
        matcher.overlay_debug_bus = self.overlay_debug_bus
        return matcher

    def sync_ocr_engine(self) -> None:
        """Recreate OCR matcher when game client language changes (e.g. cn → th model)."""
        new_param = build_ocr_param_for_game_language(
            self._game_language_for_ocr(),
            use_gpu=self.model_config.ocr_use_gpu,
            det_limit_side_len=self._ocr_det_limit_side_len(),
        )
        if isinstance(self.ocr, OnnxOcrMatcher):
            old = self.ocr._ocr_param
            if (
                old.ocr_model_name == new_param.ocr_model_name
                and old.rec_char_dict_path == new_param.rec_char_dict_path
                and old.use_gpu == new_param.use_gpu
                and old.det_limit_side_len == new_param.det_limit_side_len
            ):
                return
        log.info(*log_nt(
            'Switching OCR model to %(model)s for game language',
            model=new_param.ocr_model_name,
        ))
        self.ocr = OnnxOcrMatcher(new_param)
        self.ocr.overlay_debug_bus = self.overlay_debug_bus
        self.ocr_service = OcrService(ocr_matcher=self.ocr)

    def sync_ocr_text_language(self) -> str:
        """Align OCR catalog locale with game client language (not UI language)."""
        from one_dragon.i18n.ocr_text import sync_ocr_locale_from_account

        try:
            game_language = self.game_account_config.game_language
        except Exception:
            game_language = None
        return sync_ocr_locale_from_account(game_language)

    def sync_game_text_language(self) -> str:
        """Deprecated alias for :meth:`sync_ocr_text_language`."""
        return self.sync_ocr_text_language()

    def init_ocr(self) -> None:
        """
        OCR
        :return:
        """
        self.ocr.update_use_gpu(self.model_config.ocr_use_gpu)
        self.ocr.init_model(
            ghproxy_url=self.env_config.gh_proxy_url if self.env_config.is_gh_proxy else None,
            proxy_url=self.env_config.personal_proxy if self.env_config.is_personal_proxy else None,
        )

    def after_app_shutdown(self) -> None:
        """
        App 
        @return:
        """
        self.btn_listener.stop()
        if self.controller is not None:
            self.controller.cleanup_after_app_shutdown()
        self.one_dragon_config.clear_temp_instance_indices()
        ContextEventBus.after_app_shutdown(self)
        OneDragonEnvContext.after_app_shutdown(self)
        from one_dragon.base.conditional_operation.operator import ConditionalOperator
        ConditionalOperator.after_app_shutdown()
        from one_dragon.base.conditional_operation.operation_executor import OperationExecutor
        OperationExecutor.after_app_shutdown()
        from one_dragon.base.conditional_operation.state_record_service import StateRecordService
        StateRecordService.after_app_shutdown()
        from one_dragon.utils import gpu_executor
        gpu_executor.shutdown(wait=False)
        from one_dragon.base.operation.application_base import Application
        Application.after_app_shutdown()
        self.run_context.after_app_shutdown()
        self.push_service.after_app_shutdown()
        self.overlay_debug_bus.clear()
