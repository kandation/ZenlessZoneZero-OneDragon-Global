import time

from one_dragon.base.geometry.point import Point
from one_dragon.base.geometry.rectangle import Rect
from one_dragon.base.matcher.ocr import ocr_utils
from one_dragon.base.operation.application import application_const
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils import cal_utils, str_utils
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_nt, log_pt
from one_dragon.utils.log_utils import log
from zzz_od.application.suibian_temple.suibian_temple_config import (
    BangbooPrice,
    SuibianTempleConfig,
)
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class SuibianTempleBooBox(ZOperation):

    def __init__(self, ctx: ZContext):
        """
        Suibian Temple - Bangboo Nest

        Must be called from Suibian Temple main interface, returns to Suibian Temple main interface after completion

        Steps
        1. Go to Neighborhood
        2. Enter Bangboo Nest
        3. Check bangboo, buy if S-rank, refresh otherwise
        4. Exhaust attempts, return to Suibian Temple main interface

        Args:
            ctx: context
        """
        ZOperation.__init__(self, ctx,
                            op_name=f'{gt(Lng.GAME_K_4FF67D888A, "game")} {gt(Lng.GAME_K_2B40493127, "game")}')

        self.config: SuibianTempleConfig = self.ctx.run_context.get_config(
            app_id='suibian_temple',
            instance_idx=self.ctx.current_instance_idx,
            group_id=application_const.DEFAULT_GROUP_ID,
        )

        self.bought_bangboo: bool = False  # See code.
        self.bought_count: int = 0  # See code.
        self.refresh_count: int = 0  # See code.
        self.max_refresh_count: int = 50  # See code.

        self.done_bangboo_pos: list[Rect] = []  # /
        self.current_bangboo_pos: Rect | None = None  # See code.
        self.current_bangboo_price: str = ''  # /

    @operation_node(Lng.OP_K_D72043C596, is_start_node=True, node_max_retry_times=5)
    def goto_boo_box(self) -> OperationRoundResult:
        current_screen_name = self.check_and_update_current_screen(self.last_screenshot, screen_name_list=['随便观-邦巢'])
        if current_screen_name is not None:
            return self.round_success(status=current_screen_name)

        target_cn_list: list[str] = [
            '邻里街坊',
            '邦巢',
        ]
        ignore_cn_list: list[str] = [
        ]
        result = self.round_by_ocr_and_click_by_priority(target_cn_list, ignore_cn_list=ignore_cn_list)
        if result.is_success:
            return self.round_wait(status=result.status, wait=1)

        return self.round_retry(status=Lng.STATUS_K_5D77797D30, wait=1)

    @node_from(from_name=Lng.OP_K_D72043C596)
    @node_from(from_name=Lng.OP_K_8711C56C7B, success=False)  # See code.
    @node_from(from_name=Lng.OP_K_8711C56C7B, status=Lng.STATUS_K_9D419757B1)
    @node_from(from_name=Lng.OP_K_8711C56C7B, status=Lng.STATUS_K_55E5C6D00D)
    @node_from(from_name=Lng.OP_K_8F5E3E8AB3, status=Lng.STATUS_K_F323E72F34)
    @node_from(from_name=Lng.OP_K_B27E27406E, status=Lng.STATUS_K_9BFE4C5CA1)
    @node_from(from_name=Lng.OP_K_36A6249FD8, status=Lng.STATUS_K_D8073BF072)
    @node_from(from_name=Lng.OP_K_36A6249FD8, status=Lng.STATUS_K_680717C779)
    @operation_node(Lng.OP_K_8F5E3E8AB3)
    def check_bangboo(self) -> OperationRoundResult:
        """
        Main logic for checking bangboo: buy if S-rank, refresh if no S-rank
        """
        # See code.
        in_boobox_interface = False

        if not in_boobox_interface:
            result = self.round_by_find_area(self.last_screenshot, '随便观-邦巢', '按钮-聘用')
            if result.is_success:
                in_boobox_interface = True

        if not in_boobox_interface:
            return self.round_retry(status=Lng.STATUS_K_47DDCDA40E, wait=2)

        list_area = self.ctx.screen_loader.get_area('随便观-邦巢', '区域-邦布列表')
        # S - ，
        bangboo_ocr_list = self.ctx.ocr_service.get_ocr_result_list(
            self.last_screenshot,
            rect=list_area.rect,
            crop_first=False,
        )

        s_bangboo_list: list[tuple[str, Rect]] = []

        # S（，）
        s_rank_prices = [
            str(i)
            for i in BangbooPrice
            if i != BangbooPrice.NONE
        ]

        # S，
        for price in s_rank_prices:
            for ocr_result in bangboo_ocr_list:
                if price not in ocr_result.data:
                    continue
                s_bangboo_list.append((ocr_result.data, ocr_result.rect))

        # S，
        if len(s_bangboo_list) > 0:
            # See code.
            price_info = ','.join([i[0] for i in s_bangboo_list])
            log.info(*log_pt('Found S-rank Bangboo, price: %(p0)s', price_info))

            # See code.
            for bangboo in s_bangboo_list:
                pos = bangboo[1]
                chosen = False  # See code.
                for done in self.done_bangboo_pos:
                    if cal_utils.cal_overlap_percent(done, pos) > 0.7:
                        chosen = True
                        break

                if chosen:
                    continue

                self.current_bangboo_pos = pos
                self.current_bangboo_price = bangboo[0]
                self.done_bangboo_pos.append(pos)

                # ，150
                click_pos = pos.center + Point(0, -150)
                self.ctx.controller.click(click_pos)
                time.sleep(0.5)  # See code.
                return self.round_success(status=Lng.STATUS_K_00C0ADB89C, wait=1)

        # See code.
        whole_ocr_list = self.ctx.ocr_service.get_ocr_result_list(self.last_screenshot)
        for ocr_result in whole_ocr_list:
            if '次数用尽' in ocr_result.data:
                log.info(*log_pt('Nest purchase completed - purchased Bangboo count: %(p0)s, refresh count: %(p1)s', self.bought_count, self.refresh_count))
                return self.round_success(status=Lng.STATUS_K_0253001221)

        # See code.
        if self.refresh_count >= self.max_refresh_count:
            log.info(*log_pt('Reached max refresh limit (%(p0)s) - purchased Bangboo count: %(p1)s, refresh count: %(p2)s', self.max_refresh_count, self.bought_count, self.refresh_count))
            return self.round_success(status=Lng.STATUS_K_0253001221)

        # S，
        self.refresh_count += 1
        log.info(*log_pt('Attempting to click refresh area (attempt %(p0)s)', self.refresh_count))
        # See code.
        current_screen = self.check_and_update_current_screen(self.last_screenshot)
        log.info(*log_pt('Current screen: %(p0)s', current_screen))

        self.round_by_click_area('随便观-邦巢', '按钮-刷新')

        # See code.
        self.done_bangboo_pos.clear()

        return self.round_wait(status="刷新邦布完成", wait=1.5)

    @node_from(from_name=Lng.OP_K_8F5E3E8AB3, status=Lng.STATUS_K_00C0ADB89C)
    @operation_node(Lng.OP_K_8711C56C7B)
    def check_bangboo_type(self) -> OperationRoundResult:
        type_list = [
            '游历',
            '制造',
            '售卖',
        ]
        current_type: str | None = None

        name_area = self.ctx.screen_loader.get_area('随便观-邦巢', '标题-邦布名称')
        ocr_result_list = self.ctx.ocr_service.get_ocr_result_list(
            self.last_screenshot,
            rect=name_area.rect,
        )
        for ocr_result in ocr_result_list:
            for t in type_list:
                if t in ocr_result.data:
                    current_type = t
                    break

        if current_type == '游历':
            price = BangbooPrice[self.config.boo_box_adventure_price]
        elif current_type == '制造':
            price = BangbooPrice[self.config.boo_box_craft_price]
        elif current_type == '售卖':
            price = BangbooPrice[self.config.boo_box_sell_price]
        else:
            return self.round_retry(status=Lng.STATUS_K_3623A5A152, wait=0.3)

        if price == BangbooPrice.NONE:
            return self.round_success(status=Lng.STATUS_K_9D419757B1)
        if str_utils.get_positive_digits(self.current_bangboo_price, err=0) < int(price):
            return self.round_success(status=Lng.STATUS_K_55E5C6D00D)

        return self.round_success(status=Lng.STATUS_K_BA44FE943B)

    @node_from(from_name=Lng.OP_K_8711C56C7B, status=Lng.STATUS_K_BA44FE943B)
    @operation_node(Lng.OP_K_C3F01AB0B9)
    def click_hire(self) -> OperationRoundResult:
        """Click the hire button at the bottom right"""
        click_result = self.round_by_find_and_click_area(
            self.last_screenshot,
            '随便观-邦巢',
            '按钮-聘用'
        )

        if click_result.is_success:
            self.bought_count += 1
            log.info(*log_pt('Successfully purchased S-rank bangboo #%(p0)s', self.bought_count))
            return self.round_success(status=Lng.OP_K_C3F01AB0B9, wait=2)
        else:
            return self.round_retry(status=Lng.STATUS_K_E037FC4028, wait=1)

    @node_from(from_name=Lng.OP_K_C3F01AB0B9, status=Lng.OP_K_C3F01AB0B9)
    @operation_node(Lng.OP_K_36A6249FD8)
    def handle_purchase_animation(self) -> OperationRoundResult:
        """Handle purchase process: click skip button, then detect confirm button"""
        result = self.round_by_find_area(self.last_screenshot, '随便观-邦巢', '标题-无法聘用')
        if result.is_success:
            result = self.round_by_find_and_click_area(self.last_screenshot, '随便观-邦巢', '取消', success_wait=1)
            if result.is_success:
                log.info(*log_nt('Max Bangboo count reached, stop Bangnest purchase'))
                return self.round_success(status=Lng.STATUS_K_541FD2D395)

        ocr_result_map = self.ctx.ocr.run_ocr(self.last_screenshot)

        # ""，
        if any('获得' in text for text in ocr_result_map):
            # ""，
            word, mrl = ocr_utils.match_word_list_by_priority(ocr_result_map, ['确认'])
            if word == '确认' and mrl.max is not None:
                self.ctx.controller.click(mrl.max.center)
                return self.round_wait(status='确认后继续检查邦布', wait=2)

        # （）
        if any('聘用' in text for text in ocr_result_map):
            return self.round_success(status=Lng.STATUS_K_680717C779)

        # , ,
        area = self.ctx.screen_loader.get_area('随便观-邦巢', '按钮-跳过')
        self.ctx.controller.drag_to(start=area.left_top, end=area.center, duration=0.2)
        self.ctx.controller.click()
        return self.round_wait(status='点击跳过', wait=0.5)

    @node_from(from_name=Lng.OP_K_36A6249FD8, status=Lng.STATUS_K_EC0F964D79)
    @operation_node(Lng.OP_K_B27E27406E)
    def return_interface(self) -> OperationRoundResult:
        """Return to the Boo Box interface"""
        ocr_result_map = self.ctx.ocr.run_ocr(self.last_screenshot)

        target_word_list: list[str] = ['返回']
        word, mrl = ocr_utils.match_word_list_by_priority(ocr_result_map, target_word_list)

        if word == '返回' and mrl.max is not None:
            self.ctx.controller.click(mrl.max.center)
            return self.round_wait(status='继续检查邦布', wait=2)

        return self.round_retry(status=Lng.STATUS_K_85B437B427, wait=1)

    @node_from(from_name=Lng.OP_K_8F5E3E8AB3, status=Lng.STATUS_K_0253001221)
    @node_from(from_name=Lng.OP_K_36A6249FD8, status=Lng.STATUS_K_541FD2D395)
    @operation_node(Lng.OP_K_A4C6E4E021)
    def back_to_entry(self) -> OperationRoundResult:
        current_screen_name = self.check_and_update_current_screen(self.last_screenshot, screen_name_list=['随便观-入口'])
        if current_screen_name is not None:
            return self.round_success()

        result = self.round_by_find_and_click_area(self.last_screenshot, '菜单', '返回')
        if result.is_success:
            return self.round_wait(status=result.status, wait=1)
        else:
            return self.round_retry(status=result.status, wait=1)


def __debug():
    ctx = ZContext()
    ctx.init()
    ctx.init_ocr()
    ctx.run_context.start_running()
    ctx.run_context.current_instance_idx = ctx.current_instance_idx
    ctx.run_context.current_app_id = 'suibian_temple'
    ctx.run_context.current_group_id = 'one_dragon'
    op = SuibianTempleBooBox(ctx)
    op.execute()


if __name__ == '__main__':
    __debug()
