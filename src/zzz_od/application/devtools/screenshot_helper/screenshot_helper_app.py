import time
from typing import Optional

from one_dragon.base.operation.application import application_const
from one_dragon.base.operation.context_event_bus import ContextEventItem
from one_dragon.base.operation.one_dragon_context import ContextKeyboardEventEnum
from one_dragon.base.operation.operation_base import OperationResult
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils import debug_utils
from one_dragon.utils.log_i18n import log_pt
from one_dragon.utils.log_utils import log
from zzz_od.application.devtools.screenshot_helper import screenshot_helper_const
from zzz_od.application.devtools.screenshot_helper.screenshot_helper_config import (
    ScreenshotHelperConfig,
)
from zzz_od.application.zzz_application import ZApplication
from zzz_od.auto_battle import auto_battle_utils
from zzz_od.context.zzz_context import ZContext
from one_dragon.i18n import Lng


class ScreenshotHelperApp(ZApplication):

    """闪避截图:开发工具,战斗中持续截图(用于训练闪避识别样本)。非玩法。"""

    def __init__(self, ctx: ZContext):
        """
        Auto screenshot when dodging, for saving material to train models
        """
        ZApplication.__init__(
            self,
            ctx=ctx,
            app_id=screenshot_helper_const.APP_ID,
            op_name=screenshot_helper_const.APP_NAME,
        )
        self.config: ScreenshotHelperConfig = self.ctx.run_context.get_config(
            app_id=screenshot_helper_const.APP_ID,
            instance_idx=self.ctx.current_instance_idx,
            group_id=application_const.DEFAULT_GROUP_ID,
        )

        self.to_save_screenshot: bool = False  # See code.
        self.last_save_screenshot_time: float = 0  # See code.
        self.screenshot_cache: list = []  # See code.
        self.cache_start_time: Optional[float] = None  # See code.
        self.cache_max_count: int = 0  # See code.
        self.is_saving_after_key: bool = False  # See code.

    def handle_init(self) -> None:
        """
        Initialization before execution, implemented by subclasses
        Note that initialization should be comprehensive for easy reuse of a command
        """
        ZApplication.handle_init(self)
        length_second = self.config.length_second
        freq_second = self.config.frequency_second
        self.ctx.controller.screenshot_alive_seconds = length_second + 1
        self.ctx.controller.max_screenshot_cnt = length_second // freq_second + 5
        self.cache_max_count = length_second // freq_second + 1
        self.screenshot_cache = []
        self.cache_start_time = time.time()
        self.ctx.listen_event(ContextKeyboardEventEnum.PRESS.value, self._on_key_press)

    @operation_node(Lng.OP_K_79DFED63E2, is_start_node=True)
    def init_context(self) -> OperationRoundResult:
        self.ctx.auto_battle_context.init_auto_op(
            sub_dir='dodge',
            op_name=self.ctx.battle_assistant_config.dodge_assistant_config,
        )
        return self.round_success()

    @node_from(from_name=Lng.OP_K_79DFED63E2)
    @node_from(from_name=Lng.OP_K_596CC7E93F)
    @operation_node(Lng.OP_K_5D4408583C, mute=True)
    def repeat_screenshot(self) -> OperationRoundResult:
        """
        Continuous screenshot
        """
        # See code.
        if self.cache_start_time is None:
            self.cache_start_time = self.last_screenshot_time
        self.screenshot_cache.append(self.last_screenshot)

        if self.config.mini_map_angle_detect:
            mm = self.ctx.world_patrol_service.cut_mini_map(self.last_screenshot)
            angle = mm.view_angle
            log.info(*log_pt('Current angle %(p0)s', angle))
            if angle is None:
                self.save_screenshot()
        # See code.
        if len(self.screenshot_cache) > self.cache_max_count:
            self.screenshot_cache.pop(0)

        if self.config.dodge_detect:
            if self.ctx.auto_battle_context.dodge_context.check_dodge_flash(self.last_screenshot, self.last_screenshot_time):
                debug_utils.save_debug_image(self.last_screenshot, prefix='dodge')
            elif self.ctx.auto_battle_context.dodge_context.check_dodge_audio(self.last_screenshot_time):
                debug_utils.save_debug_image(self.last_screenshot, prefix='dodge')

        if self.to_save_screenshot:
            if not self.config.screenshot_before_key and self.is_saving_after_key:
                # ，
                debug_utils.save_debug_image(self.last_screenshot, prefix='switch')
            return self.round_success()
        else:
            # See code.
            next_time = self.config.frequency_second - (time.time() - self.last_screenshot_time)
            return self.round_wait(wait_round_time=max(0.01, next_time))

    def _on_key_press(self, event: ContextEventItem) -> None:
        """
        Key press listener
        """
        if self.to_save_screenshot:  # See code.
            return
        key: str = event.data
        if time.time() - self.last_save_screenshot_time <= 1:  # See code.
            return
        if key != self.config.key_save:
            return

        self.to_save_screenshot = True

    @node_from(from_name=Lng.OP_K_5D4408583C)
    @operation_node(Lng.OP_K_596CC7E93F)
    def do_save_screenshot(self) -> OperationRoundResult:
        """
        Save screenshot
        """
        if self.config.screenshot_before_key:
            # See code.
            for screen in self.screenshot_cache:
                debug_utils.save_debug_image(screen, prefix='switch')
            self.screenshot_cache = []
            self.cache_start_time = time.time()
            self.to_save_screenshot = False
            self.last_save_screenshot_time = time.time()
        else:
            # See code.
            self.screenshot_cache = []
            self.cache_start_time = time.time()
            self.is_saving_after_key = True
            # ，
            next_time = self.config.frequency_second
            return self.round_wait(wait_round_time=next_time)
        return self.round_success()

    def after_operation_done(self, result: OperationResult):
        ZApplication.after_operation_done(self, result)

        self.ctx.controller.max_screenshot_cnt = 0
