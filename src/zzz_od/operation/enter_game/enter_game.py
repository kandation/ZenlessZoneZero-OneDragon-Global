import time
from typing import ClassVar

import cv2
import numpy as np
from cv2.typing import MatLike

from one_dragon.base.config.basic_game_config import TypeInputWay
from one_dragon.base.config.game_account_config import GameRegionEnum
from one_dragon.base.config.one_dragon_config import InstanceRun
from one_dragon.base.controller.pc_clipboard import PcClipboard
from one_dragon.base.geometry.point import Point
from one_dragon.base.matcher.match_result import MatchResultList
from one_dragon.base.matcher.ocr import ocr_utils
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import (
    OperationRoundResult,
    OperationRoundResultEnum,
)
from one_dragon.utils import cv2_utils, str_utils
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import format_log_message
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class EnterGame(ZOperation):

    STATUS_GAME_DATA_UPDATED: ClassVar[str] = '游戏数据已更新'
    STATUS_LOGIN_SUCCESS: ClassVar[str] = '登录成功'
    STATUS_LOADING: ClassVar[str] = '加载中'
    MAX_LOADING_SECONDS: ClassVar[float] = 180
    MAX_RESOURCE_DOWNLOAD_SECONDS: ClassVar[float] = 1200

    def __init__(self, ctx: ZContext, switch: bool = False):
        ZOperation.__init__(self, ctx, op_name=gt(Lng.OP_ENTER_GAME))

        self.force_login: bool = (
            self.ctx.one_dragon_config.instance_run == InstanceRun.ALL.value.value
            and len(self.ctx.one_dragon_config.instance_list_in_od) > 1
        )

        # See code.
        if switch:
            self.force_login = True

        self.already_login: bool = False  # See code.
        self.after_first_enter_click: bool = False  # See code.
        self.after_second_enter_click: bool = False  # See code.
        self.resource_download_start_time: float | None = None  # See code.
        self.use_clipboard: bool = self.ctx.game_config.type_input_way == TypeInputWay.CLIPBOARD.value.value  # See code.

        self.interact_ignore_word_list: list[str] = []  # See code.

    def handle_init(self):
        # OP
        self.already_login = False
        self.after_first_enter_click = False
        self.after_second_enter_click = False
        self.resource_download_start_time = None
        self.interact_ignore_word_list.clear()

    @node_from(from_name=Lng.OP_K_EAEB621DF7)
    @node_from(from_name=Lng.OP_K_7A939204B6)
    @node_from(from_name=Lng.OP_K_FDBA82FDFD)
    @node_from(from_name=Lng.OP_K_37EF6750E2)
    @node_from(from_name=Lng.OP_K_805D8D51CF, status=STATUS_GAME_DATA_UPDATED)
    @node_from(from_name=Lng.OP_K_805D8D51CF, status=Lng.STATUS_K_6E18773D57)
    @node_from(from_name=Lng.OP_K_0508FF47CA, status=Lng.STATUS_K_0BE5AA6087)
    @operation_node(Lng.OP_K_0508FF47CA, node_max_retry_times=60, is_start_node=True)
    def check_screen(self) -> OperationRoundResult:
        # self.screenshot()
        # cv2_utils.show_image(self.last_screenshot, win_name='debug', wait=1)

        if self.last_screenshot is None:
            return self.round_retry('No game screenshot captured', wait=1)

        data_updated_result = self.check_game_data_updated(self.last_screenshot, back_to_check_screen=False)
        if data_updated_result is not None:
            return data_updated_result

        match_word, _ = self.check_enter_click_status_text(self.last_screenshot)
        if match_word is not None:
            return self.round_success(Lng.OP_K_805D8D51CF, wait=1)

        login_result = self.check_login_related(self.last_screenshot)
        if login_result is not None:
            return login_result

        login_result = self.match_login_error(self.last_screenshot)
        if login_result is not None:
            return login_result

        # See code.
        result = self.round_by_find_area(self.last_screenshot, '打开游戏', '国服-账号密码进入游戏-新')
        if result.is_success:
            self.round_by_click_area('打开游戏', '国服-返回按钮')
            return self.round_retry(status=Lng.STATUS_K_ECB09EA021, wait=1)

        return self.round_retry(status=Lng.OP_K_D9665506A3, wait=1)

    def check_login_related(self, screen: MatLike) -> OperationRoundResult | None:
        """
        :param screen: 
        :return:
        """
        # '--',  'B-'
        result = self.round_by_find_area(screen, '打开游戏', '标题-退出登录')
        if result.is_success:
            result2 = self.round_by_find_and_click_area(screen, '打开游戏', '按钮-退出登录-确定')
            if result2.is_success:
                return self.round_wait(result2.status, wait=1)

        # B,
        result = self.round_by_find_area(screen, '打开游戏', 'B服新-登录记录')
        if result.is_success:
            return self.round_success(result.status)

        result = self.round_by_find_area(screen, '打开游戏', '点击进入游戏')
        if result.is_success:
            self.resource_download_start_time = None
            return self.round_success(Lng.OP_K_805D8D51CF, wait=1)

        result = self.round_by_find_and_click_area(screen, '打开游戏', '国服-账号密码')
        if result.is_success:
            return self.round_success(result.status, wait=1)

        result = self.round_by_find_and_click_area(screen, '打开游戏', '国服-账号密码-新')
        if result.is_success:
            return self.round_success(result.status, wait=1)

        result = self.round_by_find_and_click_area(screen, '打开游戏', '按钮-登陆其他账号')
        if result.is_success:
            return self.round_wait(result.status, wait=1)

        # region B, , ,
        result = self.round_by_find_area(screen, '打开游戏', 'B服新-手机号登录')
        if result.is_success:
            return self.round_fail(result.status)
        # B
        result = self.round_by_find_area(screen, '打开游戏', 'B服新-隐私政策提示')
        if result.is_success:
            return self.round_by_find_and_click_area(screen, '打开游戏', 'B服新-同意隐私政策')
        # endregion

        if self.ctx.game_account_config.game_region != GameRegionEnum.CN.value.value \
                and self.ctx.game_account_config.game_region != GameRegionEnum.CNB.value.value:
            return self.check_screen_intl(screen)

        return None

    def check_screen_intl(self, screen: MatLike) -> OperationRoundResult | None:
        result = self.round_by_find_area(screen, '打开游戏', '国际服-点击登录')
        if result.is_success:
            time.sleep(2)  # “”
            result = self.round_by_find_and_click_area(screen, '打开游戏', '国际服-点击登录')
            if result.is_success:
                return self.round_wait(result.status, wait=1)

        # See code.
        result = self.round_by_find_area(screen, '打开游戏', '国际服-密码输入区域')
        if result.is_success:
            return self.round_success(result.status, wait=1)

        return None

    @node_from(from_name=Lng.OP_K_0508FF47CA, status=Lng.STATUS_K_95445D4908)
    @operation_node(Lng.OP_K_EAEB621DF7)
    def input_account_password(self) -> OperationRoundResult:
        if self.ctx.game_account_config.account == '' or self.ctx.game_account_config.password == '':
            return self.round_fail('Account/password not configured')

        self.round_by_click_area('打开游戏', '国服-账号输入区域')
        time.sleep(0.5)
        if self.use_clipboard:
            PcClipboard.copy_and_paste(self.ctx.game_account_config.account)
        else:
            self.ctx.controller.keyboard_controller.keyboard.type(self.ctx.game_account_config.account)
        time.sleep(1.5)

        self.round_by_click_area('打开游戏', '国服-密码输入区域')
        time.sleep(0.5)
        if self.use_clipboard:
            PcClipboard.copy_and_paste(self.ctx.game_account_config.password)
        else:
            self.ctx.controller.keyboard_controller.keyboard.type(self.ctx.game_account_config.password)
        time.sleep(1.5)

        self.round_by_click_area('打开游戏', '国服-同意按钮')
        time.sleep(0.5)

        screen = self.screenshot()
        self.already_login = True
        return self.round_by_find_and_click_area(screen, '打开游戏', '国服-账号密码进入游戏',
                                                 success_wait=5, retry_wait=1)

    @node_from(from_name=Lng.OP_K_0508FF47CA, status=Lng.STATUS_K_C33CF806E3)
    @operation_node(Lng.OP_K_7A939204B6)
    def input_account_password_new(self) -> OperationRoundResult:
        """
        1.6 
        
        @return:
        """
        if self.ctx.game_account_config.account == '' or self.ctx.game_account_config.password == '':
            return self.round_fail('Account/password not configured')

        self.round_by_click_area('打开游戏', '国服-账号输入区域-新')
        time.sleep(0.5)
        if self.use_clipboard:
            PcClipboard.copy_and_paste(self.ctx.game_account_config.account)
        else:
            self.ctx.controller.keyboard_controller.keyboard.type(self.ctx.game_account_config.account)
        time.sleep(1.5)

        self.round_by_click_area('打开游戏', '国服-密码输入区域-新')
        time.sleep(0.5)
        if self.use_clipboard:
            PcClipboard.copy_and_paste(self.ctx.game_account_config.password)
        else:
            self.ctx.controller.keyboard_controller.keyboard.type(self.ctx.game_account_config.password)
        time.sleep(1.5)

        self.round_by_click_area('打开游戏', '国服-同意按钮-新')
        time.sleep(0.5)

        screen = self.screenshot()
        self.already_login = True
        return self.round_by_find_and_click_area(screen, '打开游戏', '国服-账号密码进入游戏-新',
                                                 success_wait=5, retry_wait=1)
    ''' B服登录需要验证码, 先不处理
    @node_from(from_name=Lng.OP_K_0508FF47CA, status=Lng.STATUS_K_A7489B6C01)
    @operation_node(Lng.OP_K_DD442B73A2)
    def input_bilibili_account_password(self) -> OperationRoundResult:
        if self.ctx.game_account_config.account == '' or self.ctx.game_account_config.password == '':
            return self.round_fail('Account/password not configured')

        self.round_by_click_area('打开游戏', 'B服-账号输入区域')
        time.sleep(0.5)
        self.round_by_click_area('打开游戏', 'B服-账号删除区域')
        time.sleep(0.5)
        if self.use_clipboard:
            PcClipboard.copy_and_paste(self.ctx.game_account_config.account)
        else:
            self.ctx.controller.keyboard_controller.keyboard.type(self.ctx.game_account_config.account)
        time.sleep(1.5)

        self.round_by_click_area('打开游戏', 'B服-密码输入区域')
        time.sleep(0.5)
        for _ in range(30):
            self.ctx.controller.btn_controller.tap('backspace')
        time.sleep(2)
        # return self.round_fail()
        if self.use_clipboard:
            PcClipboard.copy_and_paste(self.ctx.game_account_config.password)
        else:
            self.ctx.controller.keyboard_controller.keyboard.type(self.ctx.game_account_config.password)
        time.sleep(1.5)

        # self.round_by_click_area('打开游戏', 'B服-同意按钮')
        # time.sleep(0.5)

        screen = self.screenshot()
        self.already_login = True
        return self.round_by_find_and_click_area(screen, '打开游戏', 'B服-登录',
                                                 success_wait=5, retry_wait=1)
    '''

    @node_from(from_name=Lng.OP_K_0508FF47CA, status=Lng.STATUS_K_B6A32FF54C)
    @operation_node(Lng.OP_K_63EB3239D7)
    def click_drop_button(self) -> OperationRoundResult:
        name = self.ctx.game_account_config.bilibili_account_name.strip()
        if not name:
            return self.round_fail(
                'Bilibili username not configured; cannot switch logged-in Bilibili account',
            )

        return self.round_by_find_and_click_area(self.last_screenshot, '打开游戏', 'B服新-切换账号', success_wait=0.8)

    @node_from(from_name=Lng.OP_K_63EB3239D7)
    @operation_node(Lng.OP_K_FDBA82FDFD)
    def switch_bilibili_account(self) -> OperationRoundResult:
        # region ocr
        area = self.ctx.screen_loader.get_area('打开游戏', 'B服新-账号列表')
        part = cv2_utils.crop_image_only(self.last_screenshot, area.rect)
        # cv2_utils.show_image(part, win_name='debug', wait=1)

        mask = cv2.inRange(part,
                           np.array([220, 220, 220], dtype=np.uint8),
                           np.array([255, 255, 255], dtype=np.uint8))
        to_ocr = cv2.bitwise_and(part, part, mask=cv2_utils.dilate(mask, 5))

        striped_name = self.ctx.game_account_config.bilibili_account_name.strip()
        ocr_result_map = self.ctx.ocr.run_ocr(to_ocr)
        find = False
        for ocr_result, mrl in ocr_result_map.items():
            if striped_name and str_utils.find_by_lcs(striped_name, ocr_result, percent=0.7):
                find = True
                self.ctx.controller.click(mrl.max.center + area.left_top)
                break
        if not find:
            masked = (striped_name[:1] + '*' * max(len(striped_name) - 2, 1) + striped_name[-1:]) if len(striped_name) >= 2 else '*'
            return self.round_retry(
                format_log_message('Logged-in user not found: %(name)s', name=masked),
                wait=1,
            )
        # endregion

        screen = self.screenshot()
        self.already_login = True
        return self.round_by_find_and_click_area(screen, '打开游戏', 'B服-登录',
                                                 success_wait=5, retry_wait=1)

    @node_from(from_name=Lng.OP_K_0508FF47CA, status=Lng.STATUS_K_F3596D97E5)
    @operation_node(Lng.OP_K_C1FF2834BB)
    def input_account_password_intl(self) -> OperationRoundResult:
        if self.ctx.game_account_config.account == '' or self.ctx.game_account_config.password == '':
            return self.round_fail('Account/password not configured')

        self.round_by_click_area('打开游戏', '国际服-账号输入区域')
        time.sleep(0.5)
        if self.use_clipboard:
            PcClipboard.copy_and_paste(self.ctx.game_account_config.account)
        else:
            self.ctx.controller.keyboard_controller.keyboard.type(self.ctx.game_account_config.account)
        time.sleep(1.5)

        self.round_by_click_area('打开游戏', '国际服-密码输入区域')
        time.sleep(0.5)
        if self.use_clipboard:
            PcClipboard.copy_and_paste(self.ctx.game_account_config.password)
        else:
            self.ctx.controller.keyboard_controller.keyboard.type(self.ctx.game_account_config.password)
        time.sleep(1.5)

        screen = self.screenshot()
        self.already_login = True

        return self.round_by_find_and_click_area(screen, '打开游戏', '国际服-账号密码进入游戏',
                                                 success_wait=1)

    @node_from(from_name=Lng.OP_K_C1FF2834BB, status=Lng.STATUS_K_44551D6F66)
    @operation_node(Lng.OP_K_37EF6750E2)
    def check_server(self) -> OperationRoundResult:
        self.round_by_click_area('打开游戏', '国际服-换服', success_wait=1)

        game_region = self.ctx.game_account_config.game_region
        if game_region == GameRegionEnum.EUROPE.value.value:
            area_name = '国际服-换服-欧洲'
        elif game_region == GameRegionEnum.AMERICA.value.value:
            area_name = '国际服-换服-美国'
        elif game_region == GameRegionEnum.ASIA.value.value:
            area_name = '国际服-换服-亚洲'
        else:
            area_name = '国际服-换服-港澳台'

        # See code.
        area = self.ctx.screen_loader.get_area('打开游戏', '国际服-换服-美国')
        start = area.center
        end = start + Point(0, 200)
        self.ctx.controller.drag_to(start=start, end=end)
        time.sleep(1)

        screen = self.screenshot()
        return self.round_by_find_and_click_area(screen, '打开游戏', area_name, success_wait=1)

    def check_game_data_updated(
        self,
        screen: MatLike,
        back_to_check_screen: bool,
    ) -> OperationRoundResult | None:
        """
        Handle the prompt to re-login after resource update is complete.

        Args:
            screen: The game screen.
            back_to_check_screen: Whether to return to the screen recognition node after clicking confirm.

        Returns:
            Return the corresponding result if processed, otherwise return None.
        """
        message_result = self.round_by_find_area(
            screen,
            '打开游戏',
            '游戏数据更新提示',
        )
        if not message_result.is_success:
            return None

        confirm_result = self.round_by_find_and_click_area(
            screen,
            '打开游戏',
            '游戏数据更新-确定',
            retry_wait=1,
        )
        if not confirm_result.is_success:
            return confirm_result

        self.after_second_enter_click = False
        self.resource_download_start_time = None
        if back_to_check_screen:
            return self.round_success(EnterGame.STATUS_GAME_DATA_UPDATED, wait=3)
        return self.round_wait(EnterGame.STATUS_GAME_DATA_UPDATED, wait=3)

    def check_screen_to_interact(self, screen: MatLike) -> OperationRoundResult | None:
        """
        :param screen: 
        :return:
        """
        ocr_result_map = self.ctx.ocr.run_ocr(screen)
        back_btn_result = self.round_by_find_area(screen, '菜单', '返回')

        target_word_list: list[str] = [
            '取消', # issue #957 ''/'' ''
            '确认', # 10
            '领取01', # 10  x*  issue #893
            '已领取01', # "x01""x01"
            '领取02', # See code.
            '已领取02', # See code.
            '领取03', # See code.
            '已领取03', # See code.
            '领取60', # See code.
            '已领取60', # See code.
            '领取120', # See code.
            '已领取120', # See code.
            '01', # 01 02
            '02', # See code.
            '03', # See code.
            '04', # See code.
            '05', # See code.
            '06', # See code.
            '07', # See code.
            '领取',  # 10 issue #893
            '已领取',  # """"
            '待领取',  # """"
            '今日到账',  # issue #893
            '惊喜补给',  # issue #1996
        ]
        ignore_list: list[str] = [
            '已领取',  # """"
            '待领取',  # """"
            '已领取01', # "x01""x01"
            '已领取02', # See code.
            '已领取03', # See code.
            '已领取60', # See code.
            '已领取120', # See code.
            '01', # 01 02
            '02', # See code.
            '03', # See code.
            '04', # See code.
            '05', # See code.
            '06', # See code.
            '07', # See code.
        ] + self.interact_ignore_word_list

        match_word, match_word_mrl = ocr_utils.match_word_list_by_priority(
            ocr_result_map,
            target_word_list,
            ignore_list=ignore_list
        )
        if match_word is not None and match_word_mrl is not None and match_word_mrl.max is not None:
            # 10 """"
            # See code.
            if match_word.find('领取') != -1:
                self.interact_ignore_word_list.append(match_word)

            time.sleep(0.5) # See code.
            self.ctx.controller.click(match_word_mrl.max.center)
            return self.round_wait(status=match_word, wait=1)

        if back_btn_result.is_success:
            # See code.
            self.round_by_click_area('菜单', '返回')
            return self.round_wait(status=back_btn_result.status, wait=1)

        return None

    def match_login_error(self, screen: MatLike) -> OperationRoundResult | None:
        """
        :param screen: 
        :return:
        """
        ocr_result_map = self.ctx.ocr.run_ocr(screen)

        target_word_list: list[str] = [
            '确定',  # issue #991
            '重试',  # merge request #886
        ]

        match_word, match_word_mrl = ocr_utils.match_word_list_by_priority(
            ocr_result_map,
            target_word_list
        )
        if match_word is not None and match_word_mrl is not None and match_word_mrl.max is not None:
            time.sleep(0.5) # See code.
            self.ctx.controller.click(match_word_mrl.max.center)
            return self.round_wait(status=match_word, wait=1)

        return None

    def is_in_big_world(self, screen: MatLike) -> OperationRoundResult | None:
        # See code.
        world_screens = ['大世界-普通', '大世界-勘域']
        current_screen = self.check_and_update_current_screen(
            screen,
            screen_name_list=world_screens,
        )
        if current_screen in world_screens:
            return self.round_success(Lng.STATUS_K_B4A3E3E2E0, wait=1)
        return None

    def is_gray_loading_screen(self, screen: MatLike) -> bool:
        """
        Determine if it's a black-and-white loading screen by checking low saturation of the entire screen.

        Returns:
            Return True if the screen has almost no color.
        """
        if screen.ndim < 3 or screen.shape[2] < 3:
            return False

        height, width = screen.shape[:2]
        to_check = screen[
            height // 10: height * 9 // 10,
            width // 10: width * 9 // 10,
        ]
        hsv = cv2.cvtColor(to_check, cv2.COLOR_RGB2HSV)
        saturation = hsv[:, :, 1]
        value = hsv[:, :, 2]

        visible_mask = value > 20
        visible_count = int(np.count_nonzero(visible_mask))
        if visible_count == 0:
            return True

        colorful_mask = (saturation > 40) & visible_mask
        colorful_ratio = float(np.count_nonzero(colorful_mask)) / visible_count
        return colorful_ratio < 0.03

    def wait_resource_download(self) -> OperationRoundResult:
        """
        Wait while resources are downloading, fail if timeout exceeded.

        Returns:
            Wait or failure result.
        """
        now = time.time()
        if self.resource_download_start_time is None:
            self.resource_download_start_time = now

        downloading_seconds = now - self.resource_download_start_time
        if downloading_seconds < EnterGame.MAX_RESOURCE_DOWNLOAD_SECONDS:
            return OperationRoundResult(result=OperationRoundResultEnum.WAIT, status='资源下载中')

        self.resource_download_start_time = None
        return self.round_fail('Resource download timed out')

    def check_enter_click_status_text(
            self,
            screen: MatLike,
            include_enter_click: bool = False,
    ) -> tuple[str | None, MatchResultList | None]:
        """
        Recognize the status text after clicking 'Enter Game'.

        Only performs OCR matching, does not click, modify flags, or decide node transitions.

        Args:
            screen: The game screen.
            include_enter_click: Whether to include the 'Enter Game' button as a target state.

        Returns:
            Status text and corresponding match result; return None if not recognized.
        """
        area = self.ctx.screen_loader.get_area('打开游戏', '进入游戏点击后状态')
        ocr_result_map = self.ctx.ocr_service.get_ocr_result_map(
            image=screen,
            rect=area.rect,
            color_range=area.color_range,
            crop_first=True,
        )
        target_word_list: list[str] = [
            '加载配置数据中',
            '登录游戏服务器中',
            EnterGame.STATUS_LOGIN_SUCCESS,
            '资源下载中',
        ]
        if include_enter_click:
            target_word_list.insert(0, '点击进入游戏')

        return ocr_utils.match_word_list_by_priority(
            ocr_result_map,
            target_word_list,
        )

    @node_from(from_name=Lng.OP_K_0508FF47CA, status=Lng.OP_K_805D8D51CF)
    @operation_node(Lng.OP_K_805D8D51CF, node_max_retry_times=15)
    def check_enter_click_status(self) -> OperationRoundResult:
        """
        Recognize the loading state after clicking 'Enter Game'.

        The Chinese server account password login button automatically completes the first enter click, possibly entering the configuration loading stage;
        or due to screenshot timing, it may directly enter the login stage after the second click.
        """
        # ，。
        data_updated_result = self.check_game_data_updated(self.last_screenshot, back_to_check_screen=True)
        if data_updated_result is not None:
            return data_updated_result

        if self.force_login and not self.already_login:
            result = self.round_by_find_and_click_area(self.last_screenshot, '打开游戏', '切换账号确定')
            if result.is_success:
                self.after_first_enter_click = False
                self.after_second_enter_click = False
                self.resource_download_start_time = None
                return self.round_success(result.status, wait=5)

            result = self.round_by_find_and_click_area(self.last_screenshot, '打开游戏', '切换账号')
            if result.is_success:
                self.after_second_enter_click = False
                self.resource_download_start_time = None
                return self.round_wait(result.status, wait=1)

            return self.round_retry('Waiting to switch account', wait=1)

        match_word, _ = self.check_enter_click_status_text(
            self.last_screenshot,
            include_enter_click=True,
        )
        if match_word is not None:
            if match_word == '资源下载中':
                return self.wait_resource_download()

            self.resource_download_start_time = None
            if match_word == '点击进入游戏':
                click_result = self.round_by_click_area('打开游戏', '点击进入游戏')
                if click_result.is_success:
                    if self.after_first_enter_click:
                        self.after_second_enter_click = True
                    else:
                        self.after_first_enter_click = True
                    return self.round_wait(status=match_word, wait=1)
                return click_result

            if match_word == '加载配置数据中':
                self.after_first_enter_click = True

            if match_word == '登录游戏服务器中':
                self.after_second_enter_click = True

            if match_word == EnterGame.STATUS_LOGIN_SUCCESS:
                self.after_second_enter_click = True
                return self.round_success(match_word, wait=1)

            return self.round_wait(status=match_word, wait=1)

        if self.after_second_enter_click:
            # 。
            login_error_result = self.match_login_error(self.last_screenshot)
            if login_error_result is not None:
                return login_error_result
            return self.round_success(EnterGame.STATUS_LOADING)

        return self.round_retry('Waiting after enter-game click', wait=1)

    @node_from(from_name=Lng.OP_K_805D8D51CF, status=STATUS_LOGIN_SUCCESS)
    @node_from(from_name=Lng.OP_K_805D8D51CF, status=STATUS_LOADING)
    @operation_node(Lng.OP_K_71FA3BD0E5, timeout_seconds=MAX_LOADING_SECONDS)
    def wait_loading(self) -> OperationRoundResult:
        """
        Wait for the loading scene to finish, then handle post-load pop-ups and overworld recognition.

        Returns:
            Wait if still loading; process if pop-up detected; end if overworld detected.
        """
        result = self.round_by_find_area(self.last_screenshot, '加载中', '加载中')
        if result.is_success:
            return self.round_wait(result.status, wait=2)

        # See code.
        interact_result = self.check_screen_to_interact(self.last_screenshot)
        if interact_result is not None:
            return interact_result

        # See code.
        interact_result = self.is_in_big_world(self.last_screenshot)
        if interact_result is not None:
            return interact_result

        if self.is_gray_loading_screen(self.last_screenshot):
            return self.round_wait(EnterGame.STATUS_LOADING, wait=2)

        # , ,
        return_result = self.round_by_click_area('菜单', '返回')
        if not return_result.is_success:
            return return_result

        return self.round_retry('Waiting for loading or open world after login', wait=2)


def __debug():
    ctx = ZContext()
    ctx.init()
    ctx.run_context.start_running()
    op = EnterGame(ctx, switch=False)
    op.execute()
    ctx.run_context.stop_running()


if __name__ == '__main__':
    # '' ,  EnterGame ,
    # debug,  openAndEnterGame  EnterGame,
    # EnterGame , .
    # debug.
    __debug()
