import time
from collections import deque

from cv2.typing import MatLike

from one_dragon.base.geometry.point import Point
from one_dragon.base.matcher.match_result import MatchResult
from one_dragon.base.matcher.ocr import ocr_utils
from one_dragon.base.operation.application import application_const
from one_dragon.base.operation.context_event_bus import ContextEventItem
from one_dragon.base.operation.one_dragon_context import ContextKeyboardEventEnum
from one_dragon.base.operation.operation_base import OperationResult
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import (
    OperationRoundResult,
)
from one_dragon.utils import cv2_utils, str_utils
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log
from zzz_od.application.commission_assistant import commission_assistant_const
from zzz_od.application.commission_assistant.commission_assistant_config import (
    CommissionAssistantConfig,
    DialogOptionEnum,
    StoryMode,
)
from zzz_od.application.zzz_application import ZApplication
from zzz_od.context.zzz_context import ZContext
from zzz_od.hollow_zero.event import hollow_event_utils
from zzz_od.operation.wait_normal_world import WaitNormalWorld
from one_dragon.i18n import Lng


class CommissionAssistantApp(ZApplication):

    def __init__(self, ctx: ZContext):
        ZApplication.__init__(
            self,
            ctx=ctx,
            app_id=commission_assistant_const.APP_ID,
            op_name=commission_assistant_const.APP_NAME,
        )
        self.config: CommissionAssistantConfig = self.ctx.run_context.get_config(
            app_id=commission_assistant_const.APP_ID,
            instance_idx=self.ctx.current_instance_idx,
            group_id=application_const.DEFAULT_GROUP_ID,
        )
        # self.last_recorded_time: float = self.last_screenshot_time  #
        self.withered_domain_inited: bool = False  # See code.

        self.run_mode: int = 0  # 0= 1= 2=

        self.last_dialog_opts: set[str] = set()  # See code.

        self.chosen_opt_max_sec: float = 2  # , 1.5s
        self.chosen_opt: str | None = None  # ,
        self.chosen_opt_last_time: float = 0  # See code.

        self.fishing_btn_pressed: str | None = None  # See code.
        self.fishing_done: bool = False  # See code.
        self.main_story_click_time: float = 0.  # ,  5s
        self.option_click_interval_min = max(self.config.OPTION_CLICK_INTERVAL_MIN,
                                             self.config.dialog_click_interval)  # ()
        self.dialog_clicked: bool = False  # '......', ocr, , 3

    def handle_init(self):
        self._listen_btn()

    def _unlisten_btn(self) -> None:
        self.ctx.unlisten_event(ContextKeyboardEventEnum.PRESS.value, self._on_key_press)

    def _listen_btn(self) -> None:
        self.ctx.listen_event(ContextKeyboardEventEnum.PRESS.value, self._on_key_press)

    def _on_key_press(self, event: ContextEventItem):
        if not self.ctx.run_context.is_context_running:
            return
        key = event.data
        if key == self.config.dodge_switch:
            if self.run_mode == 0:
                self.run_mode = 1
            else:  # See code.
                self.run_mode = 0
        elif key == self.config.auto_battle_switch:
            if self.run_mode == 0:
                self.run_mode = 2
            else:  # See code.
                self.run_mode = 0

    def _need_pause_in_background(self) -> bool:
        return self.config.pause_in_background and not self.ctx.controller.game_win.is_win_active

    @node_from(from_name=Lng.OP_K_48087C7540)
    @node_from(from_name=Lng.OP_K_F89C1E423B)
    @node_from(from_name=Lng.OP_K_39EE129A50)
    @node_from(from_name=Lng.OP_K_D9665506A3)
    @node_from(from_name=Lng.OP_K_34E96BF784)
    @node_from(from_name=Lng.OP_K_34E96BF784, success=False)
    @operation_node(Lng.OP_K_48087C7540, is_start_node=True)
    def dialog_mode(self) -> OperationRoundResult:
        if self._need_pause_in_background():
            return self.round_wait('等待游戏切换至前台', wait=1)

        if self.run_mode in [1, 2]:
            self._load_auto_op()
            return self.round_success('自动战斗模式')

        result = self.round_by_find_and_click_area(self.screenshot(), '委托助手', '对话框确认', pre_delay=0)
        if result.is_success:
            # See code.
            return self.round_wait(result.status, wait=0.1)

        # start = datetime.now()

        # current_screen
        result = self.round_by_find_area(self.last_screenshot, '战斗画面', '按键-交互')
        if result.is_success:
            return self.round_wait(status='战斗画面-按键-交互', wait=1)

        current_screen = self.check_and_update_current_screen(screen_name_list=['大世界-普通', '大世界-勘域'])
        if current_screen is not None:
            return self.round_wait(status=current_screen, wait=1)

        # See code.
        result = self.round_by_find_area(self.last_screenshot, '委托助手', '左上角返回')
        if result.is_success:
            return self.round_wait('处于二级界面, 等待用户操作', wait=1)

        # See code.
        result = hollow_event_utils.check_in_hollow(self.ctx, self.last_screenshot)
        if result is not None:
            result = self._handle_hollow(self.last_screenshot_time)
            return self.round_wait(result.status, wait=0.5)

        # See code.
        result = self.round_by_find_and_click_area(self.last_screenshot, '零号空洞-事件', '通关-完成', pre_delay=0)
        if result.is_success:
            return self.round_wait(result.status, wait=1)

        # elapsed = timedelta.total_seconds(datetime.now() - start)
        # log.debug(': ' + str(elapsed))

        # See code.
        return self.round_success('检测剧情模式')

    def _do_dialog_click(self, check_center_words: bool = True) -> OperationRoundResult:
        """
        Normal dialog click: options, dialog title/middle area
        """
        if self._click_dialog_options(self.last_screenshot, '右侧选项区域',
                                      color_range=[[240, 240, 240], [255, 255, 255]]):
            return self.round_wait(status='点击右方选项', wait=self.option_click_interval_min)

        center_area = self.ctx.screen_loader.get_area('委托助手', '中间选项区域')
        if not check_center_words:
            # , , .
            # See code.
            center_image, _ = cv2_utils.crop_image(self.last_screenshot, center_area.rect)
            if not cv2_utils.is_colorful(center_image, saturation_threshold=1, color_ratio_threshold=0.01):
                self.ctx.controller.click(press_time=0.001)
                return self.round_wait(status='黑屏点击', wait=self.config.dialog_click_interval)
        elif self._click_dialog_options(self.last_screenshot, '中间选项区域',
                                        color_range=[[240, 240, 240], [255, 255, 255]]):
            # ,
            return self.round_wait(status='点击中间选项', wait=self.option_click_interval_min)

        # ('......')
        with_dialog = self._check_dialog(self.last_screenshot)
        if with_dialog or (
                self.check_main_story() and self.config.story_mode != StoryMode.SKIP.value.value):
            # , ,
            self.ctx.controller.click(press_time=0.001)
            self.dialog_clicked = True
            return self.round_wait(status='对话中点击', wait=self.config.dialog_click_interval)

        # '......'
        # , , retry
        if self.dialog_clicked:
            self.ctx.controller.click(press_time=0.001)
            return self.round_retry(status=Lng.STATUS_K_6AA71A2752, wait=0.2)
        else:
            return self.round_retry(status=Lng.OP_K_D9665506A3, wait=0.2)

    def _check_dialog(self, screen: MatLike) -> bool:
        """
        Detect if there is a dialog currently
        """
        # ()
        # ,
        area = self.ctx.screen_loader.get_area('委托助手', '对话框内容')
        if not cv2_utils.is_in_gray_mask(screen, rect=area.rect):
            return False

        # (rgb)
        ocr_result_list = self.ctx.ocr_service.get_ocr_result_list(
            image=screen,
            rect=area.rect
        )
        for ocr_result in ocr_result_list:
            if str_utils.with_chinese(ocr_result.data):
                return True
        return False

    def _click_dialog_options(self, screen: MatLike, area_name: str,
                              color_range: list[list[int]] | None = None) -> bool:
        """
        Click dialog options
        """
        area = self.ctx.screen_loader.get_area('委托助手', area_name)
        ocr_result_list = self.ctx.ocr_service.get_ocr_result_list(
            image=screen,
            rect=area.rect,
            color_range=color_range
        )
        if len(ocr_result_list) == 0:
            return False

        to_click: Point | None = None
        to_choose_opt: str | None = None

        now: float = time.time()
        for mr in ocr_result_list:
            opt_point = mr.center
            if self.chosen_opt_last_time > 0 \
                    and now - self.chosen_opt_last_time > self.chosen_opt_max_sec + self.option_click_interval_min \
                    and mr.data == self.chosen_opt \
                    and self.check_same_opts(set([i.data for i in ocr_result_list])):
                # See code.
                continue

            if self.config.dialog_option == DialogOptionEnum.LAST.value.value:
                if to_click is None or opt_point.y > to_click.y:  # y
                    to_click = opt_point
                    to_choose_opt = mr.data
            else:
                if to_click is None or opt_point.y < to_click.y:  # y
                    to_click = opt_point
                    to_choose_opt = mr.data

        if to_click is None:
            return False
        if self.chosen_opt_last_time == 0:
            self.chosen_opt_last_time = now
        self.chosen_opt = to_choose_opt
        self.ctx.controller.click(to_click)
        return True

    def check_same_opts(self, ocr_results: set[str]) -> bool:
        """
        @param ocr_results: 
        @return:
        """
        is_same: bool = True
        if len(self.last_dialog_opts) != len(ocr_results):
            is_same = False
        else:
            for ocr_result in ocr_results:
                if ocr_result not in self.last_dialog_opts:
                    is_same = False
                    break

        if not is_same:
            self.last_dialog_opts.clear()
            for ocr_result in ocr_results:
                self.last_dialog_opts.add(ocr_result)

        return is_same

    def _handle_hollow(self, screenshot_time: float) -> OperationRoundResult:
        """
        :param screen: 
        :param screenshot_time:
        """
        # See code.
        # return self.round_wait(status='', wait=1) # Original line, commented out as per previous logic.
        self.ctx.withered_domain.map_service.init_event_yolo()
        if not self.withered_domain_inited:
            self.ctx.withered_domain.init_before_run()
            self.withered_domain_inited = True

        # See code.
        hollow_map = self.ctx.withered_domain.map_service.cal_current_map_by_screen(self.last_screenshot,
                                                                                    screenshot_time)
        if hollow_map is None or hollow_map.contains_entry('当前'):
            return self.round_wait(status='空洞走格子中', wait=1)

        # See code.
        return hollow_event_utils.check_event_text_and_run(self, self.last_screenshot, [])

    def check_game_tutorial(self) -> OperationRoundResult:
        """
        Check if in game tutorial
        """
        area = self.ctx.screen_loader.get_area('委托助手', '玩法引导')
        ocr_result_list = self.ctx.ocr_service.get_ocr_result_list(image=self.last_screenshot, rect=area.rect)
        for mr in ocr_result_list:
            if mr.data in ['战斗引导', '玩法引导']:
                # ,
                return self.round_success(mr.data)
        return self.round_fail()

    def check_knock_knock(self) -> OperationRoundResult:
        """
        Check if in SMS
        """
        result = self.round_by_find_area(self.last_screenshot, '委托助手', '标题-短信')
        if not result.is_success:
            return result

        area = self.ctx.screen_loader.get_area('委托助手', '区域-短信-文本框')
        ocr_result_list = self.ctx.ocr_service.get_ocr_result_list(image=self.last_screenshot, rect=area.rect)
        bottom_text: str | None = None  # See code.
        bottom_mr: MatchResult | None = None  # See code.
        for mr in ocr_result_list:
            if bottom_mr is None or mr.center.y > bottom_mr.center.y:
                bottom_mr = mr
                bottom_text = mr.data

        if bottom_mr is None:
            return self.round_fail()

        if '以上为最新' in bottom_text:
            return self.round_by_find_and_click_area(self.last_screenshot, '委托助手', '按钮-短信-关闭')

        self.ctx.controller.click(bottom_mr.center)
        return self.round_success(bottom_text)

    @node_from(from_name=Lng.OP_K_48087C7540, status=Lng.OP_K_F89C1E423B)
    @operation_node(Lng.OP_K_F89C1E423B)
    def auto_mode(self) -> OperationRoundResult:
        if self.run_mode == 0:
            self.ctx.auto_battle_context.stop_auto_battle()
            return self.round_success()

        self.ctx.auto_battle_context.check_battle_state(self.last_screenshot, self.last_screenshot_time)

        return self.round_wait(wait_round_time=self.ctx.battle_assistant_config.screenshot_interval)

    def _load_auto_op(self) -> None:
        """
        Load battle instructions
        """
        self.ctx.auto_battle_context.init_auto_op(
            sub_dir='auto_battle' if self.run_mode == 2 else 'dodge',
            op_name=self.config.auto_battle if self.run_mode == 2 else self.config.dodge_config
        )
        self.ctx.auto_battle_context.start_auto_battle()

    def check_fishing(self) -> OperationRoundResult | None:
        """
        - 
        -
        """
        if self._need_pause_in_background():
            return self.round_wait('等待游戏切换至前台', wait=1)
        result = self.round_by_find_area(self.last_screenshot, '钓鱼', '按键-返回')
        if not result.is_success:
            return None

        area = self.ctx.screen_loader.get_area('钓鱼', '指令文本区域')
        ocr_result_list = self.ctx.ocr_service.get_ocr_result_list(
            image=self.last_screenshot,
            rect=area.rect
        )
        ocr_word_list = [i.data for i in ocr_result_list]
        if str_utils.find_best_match_by_difflib(gt(Lng.OP_CLICK_CAST_ROD, 'game'), ocr_word_list) is None:
            return None

        self.fishing_done = False
        self.ctx.controller.mouse_move(area.left_top)  # See code.
        return self.round_success('钓鱼', wait=0.1)

    def check_main_story(self) -> bool:
        """
        Determine whether story mode is entered; top right has Menu/Skip/Auto
        """
        area = self.ctx.screen_loader.get_area('委托助手', '文本-剧情右上角')
        ocr_result_map = self.ctx.ocr_service.get_ocr_result_map(
            image=self.last_screenshot,
            rect=area.rect
        )
        keywords = ['菜单', '跳过', '自动']
        match_word, _ = ocr_utils.match_word_list_by_priority(ocr_result_map, keywords)
        if match_word is not None:
            return True
        return False

    @node_from(from_name=Lng.OP_K_48087C7540, status=Lng.STATUS_K_00F3E26D43)
    @operation_node(Lng.OP_K_39EE129A50, node_max_retry_times=5)
    def story_mode(self) -> OperationRoundResult:
        """
        Story mode: top right has Menu/Auto/Skip (visibility or position changes before and after click)
        """

        if self._need_pause_in_background():
            return self.round_wait('等待游戏切换至前台', wait=1)
        # ,
        if self.run_mode != 0:
            return self.round_success('切换自动对话模式')
        # log.debug('@@@@@@@@@@@@@@:%2f', self.last_screenshot_time - self.last_recorded_time)
        # self.last_recorded_time = self.last_screenshot_time

        area = self.ctx.screen_loader.get_area('委托助手', '文本-剧情右上角')

        # See code.
        if self.config.story_mode == StoryMode.AUTO.value.value:
            # Y，（）
            result = self.round_by_find_and_click_area(self.last_screenshot, '委托助手', '中间选项区域', center_x=True,
                                                       pre_delay=0)
            if result.is_success:
                return self.round_wait('点击中间选项', wait=self.option_click_interval_min)
            # -，''
            result = self.round_by_ocr(self.last_screenshot, '自动', area=area)
            if result.is_success:
                # , 1
                return self.round_wait('剧情自动播放中', wait=1)
            # -，''
            result = self.round_by_ocr_and_click(self.last_screenshot, '菜单', area=area, pre_delay=0)
            if result.is_success:
                # ,
                return self.round_wait('尝试展开剧情菜单', wait=1)
            # -，''（）
            result = self.round_by_find_and_click_area(self.last_screenshot, '委托助手', '按钮-自动', pre_delay=0)
            if result.is_success:
                return self.round_wait('尝试切换到自动模式', wait=0.1)

        # See code.
        if self.config.story_mode == StoryMode.SKIP.value.value:
            now = time.time()
            # ()
            result = self.round_by_ocr_and_click(self.last_screenshot, '跳过', area=area, pre_delay=0, success_wait=0.4,
                                                 color_range=[[240, 240, 240], [255, 255, 255]])
            if result.is_success:
                log.info(*log_nt('Node: Delegation -> Story mode: returned state, click skip'))
            else:
                # ()  //,
                result = self.round_by_ocr_and_click_by_priority(['菜单', '自动'], area=area, pre_delay=0,
                                                                 color_range=[[240, 240, 240], [255, 255, 255]])
                if result.is_success:
                    self.main_story_click_time = now
                    self.chosen_opt_last_time = 0.
                    return self.round_wait(f'点击剧情按钮 {result.status}', wait=0.1)

            # See code.
            result = self.round_by_find_and_click_area(self.screenshot(), '委托助手', '对话框确认', pre_delay=0)
            if result.is_success:
                self.chosen_opt_last_time = 0.
                self.main_story_click_time = 0
                return self.round_wait('跳过剧情', wait=0.1)

            # , 5s
            if now - self.main_story_click_time <= 5:
                return self.round_wait('等待跳过键和确认框', wait=0.1)

        # region ,
        # See code.
        result = self.round_by_find_area(self.last_screenshot, '委托助手', '左上角返回')
        if result.is_success:
            return self.round_wait('处于二级界面, 等待用户操作', wait=1)
        # See code.
        result = self.check_game_tutorial()
        if result.is_success:
            return self.round_wait(result.status, wait=1)
        # See code.
        result = self.check_knock_knock()
        if result.is_success:
            return self.round_wait(result.status, wait=0.3)
        # See code.
        result = self.check_fishing()
        if result is not None:
            return result

        # ：''，''
        # ：-，
        # See code.
        result = self._do_dialog_click(check_center_words=(self.config.story_mode != StoryMode.SKIP.value.value))
        # endregion

        return result

    @node_from(from_name=Lng.OP_K_39EE129A50, success=False)
    @operation_node(Lng.OP_K_D9665506A3, screenshot_before_round=False)
    def sleep_after_empty_screen_func(self) -> OperationRoundResult:
        # See code.
        self.dialog_clicked = False
        return self.round_success('等待重新检测', wait=self.config.sleep_after_empty_screen)

    @node_from(from_name=Lng.OP_K_39EE129A50, status=Lng.OP_K_34E96BF784)
    @operation_node('钓鱼', node_max_retry_times=50)  # 5s
    def on_finishing(self) -> OperationRoundResult:
        # See code.
        area = self.ctx.screen_loader.get_area('钓鱼', '指令文本区域')
        ocr_result_map = self.ctx.ocr.crop_and_run_ocr(self.last_screenshot, area.rect)
        ocr_result_list = list(ocr_result_map.keys())

        target_command_list = [
            gt(Lng.OP_CLICK_CAST_ROD, 'game'),
            gt(Lng.GAME_WAIT_FOR_FISH, 'game'),
            gt(Lng.GAME_FISHING_TIMING_CLICK, 'game'),
            gt(Lng.OP_CONTINUOUS_CLICK, 'game'),
            gt(Lng.OP_LONG_PRESS, 'game'),
        ]
        command_idx, _ = str_utils.find_most_similar(target_command_list, ocr_result_list)

        if command_idx != 4:  # See code.
            if self.fishing_btn_pressed == 'd':
                self.ctx.controller.move_d(release=True)
            elif self.fishing_btn_pressed == 'a':
                self.ctx.controller.move_a(release=True)
            self.fishing_btn_pressed = None

        if command_idx is not None:
            self.fishing_done = False

        if command_idx == 0:  # See code.
            self.ctx.controller.interact(press=True, press_time=0.2)
            return self.round_wait(target_command_list[command_idx], wait=0.1)
        elif command_idx == 1:  # See code.
            return self.round_wait(target_command_list[command_idx], wait=0.1)
        elif command_idx == 2:  # See code.
            result = self.round_by_find_area(self.last_screenshot, '钓鱼', '按键-时机上鱼')
            if result.is_success:
                self.ctx.controller.interact(press=True, press_time=0.2)
                return self.round_wait(target_command_list[command_idx], wait=0.1)
            else:
                return self.round_wait(target_command_list[command_idx], wait_round_time=0.1)  # See code.
        elif command_idx == 3:  # See code.
            power = None
            left = self.round_by_find_area(self.last_screenshot, '钓鱼', '按键-左')
            if left.is_success:
                self.ctx.controller.move_a(press=True, press_time=0.05)
                power = self.round_by_find_area(self.last_screenshot, '钓鱼', '按键-强力-左')
            else:
                self.ctx.controller.move_d(press=True, press_time=0.05)
                power = self.round_by_find_area(self.last_screenshot, '钓鱼', '按键-强力-右')

            if power is not None and power.is_success:
                self.ctx.controller.btn_controller.press(key='space', press_time=0.05)
            return self.round_wait(target_command_list[command_idx], wait_round_time=0.1)  # See code.
        elif command_idx == 4:  # See code.
            if self.fishing_btn_pressed is None:
                power = None
                left = self.round_by_find_area(self.last_screenshot, '钓鱼', '按键-左')
                if left.is_success:
                    self.fishing_btn_pressed = 'a'
                    self.ctx.controller.move_a(press=True)
                    power = self.round_by_find_area(self.last_screenshot, '钓鱼', '按键-强力-左')

                right = self.round_by_find_area(self.last_screenshot, '钓鱼', '按键-右')
                if right.is_success:
                    self.fishing_btn_pressed = 'd'
                    self.ctx.controller.move_d(press=True)
                    power = self.round_by_find_area(self.last_screenshot, '钓鱼', '按键-强力-右')

                if power is not None and power.is_success:
                    time.sleep(0.05)  # See code.
                    self.ctx.controller.btn_controller.press(key='space', press_time=0.05)
            return self.round_wait(target_command_list[command_idx], wait_round_time=0.1)

        if command_idx is None:
            result = self.round_by_find_and_click_area(self.last_screenshot, '钓鱼', '按钮-点击空白处关闭')
            if result.is_success:
                return self.round_wait(result.status, wait=0.1)

            result = self.round_by_find_area(self.last_screenshot, '钓鱼', '标题-挑战结果')
            if result.is_success:  # See code.
                result = self.round_by_find_and_click_area(self.last_screenshot, '钓鱼', '按钮-确定')
                if result.is_success:
                    self.fishing_done = True
                    return self.round_wait(result.status, wait=0.1)

            if self.fishing_done:
                return self.round_success('钓鱼结束')

            op = WaitNormalWorld(self.ctx, check_once=True)
            result = self.round_by_op_result(op.execute())
            if result.is_success:
                return self.round_success('钓鱼结束')

        return self.round_retry('未识别到指令', wait=0.1)

    def handle_pause(self):
        ZApplication.handle_pause(self)
        self._unlisten_btn()
        if self.run_mode != 0:
            self.ctx.auto_battle_context.stop_auto_battle()

    def handle_resume(self) -> None:
        ZApplication.handle_resume(self)
        self._listen_btn()
        if self.run_mode != 0:
            self.ctx.auto_battle_context.resume_auto_battle()

    def after_operation_done(self, result: OperationResult):
        ZApplication.after_operation_done(self, result)
        self._unlisten_btn()


def __debug():
    ctx = ZContext()
    ctx.init()
    ctx.run_context.start_running()
    app = CommissionAssistantApp(ctx)
    app.execute()


if __name__ == '__main__':
    __debug()
